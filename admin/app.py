#!/usr/bin/env python3
"""Admin panel for the Kota Bengkulu shoreline dashboard.

Serves the existing static dashboard and adds a password-protected /admin
where a new shoreline year can be uploaded (GeoJSON, EPSG:4326) or a single
transect edited by hand. Every write recomputes LRR/EPR/NSM/SCE/r2/se with the
same formulas as step6_rates.py, then rewrites data.json + data.js atomically.

Environment:
    DASH_DIR    dashboard directory to serve (default ../dashboard_final)
    ADMIN_PORT  listen port (default 8088)
"""
import json
import math
import os
import secrets
import shutil
import sqlite3
import threading
import time
from datetime import datetime
from functools import wraps
from pathlib import Path

import numpy as np
from flask import (Flask, abort, jsonify, redirect, render_template_string,
                   request, send_from_directory, session, url_for)
from pyproj import Transformer
from shapely import wkb
from shapely.geometry import LineString, MultiLineString, Point, shape
from shapely.ops import unary_union

BASE = Path(__file__).resolve().parent.parent
APP_DIR = BASE / "admin"
DASH = Path(os.environ.get("DASH_DIR", str(BASE / "dashboard_final"))).resolve()
DATA_JSON = DASH / "data.json"
DATA_JS = DASH / "data.js"
TRANSECTS_GPKG = BASE / "data" / "vector" / "kota5" / "kotabengkulu_transects_5yr.gpkg"
BACKUP_DIR = Path(os.environ.get("ADMIN_BACKUP_DIR", str(APP_DIR / "backups")))
WRITE_LOCK = threading.Lock()
AUDIT_LOG = APP_DIR / "audit.log"
PASS_FILE = Path.home() / ".bengkulu-admin-pass"
SECRET_FILE = Path.home() / ".bengkulu-admin-secret"

PERIODS = [(2021, 2023), (2023, 2024), (2024, 2026)]
TOTAL = (2021, 2026)
BBOX = (-4.05, 102.15, -3.70, 102.42)  # lat_min, lon_min, lat_max, lon_max

TO_M = Transformer.from_crs("EPSG:4326", "EPSG:32730", always_xy=True)

app = Flask(__name__, static_folder=str(DASH), static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 40 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# --------------------------------------------------------------------- auth
def _secret_key() -> str:
    if SECRET_FILE.exists():
        return SECRET_FILE.read_text().strip()
    key = secrets.token_hex(32)
    SECRET_FILE.write_text(key)
    SECRET_FILE.chmod(0o600)
    return key


def _password() -> str:
    if PASS_FILE.exists():
        return PASS_FILE.read_text().strip()
    pw = secrets.token_urlsafe(9)
    PASS_FILE.write_text(pw + "\n")
    PASS_FILE.chmod(0o600)
    return pw


app.secret_key = _secret_key()

_attempts = {}


def login_required(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not session.get("admin"):
            if request.path.startswith("/admin/api/"):
                return jsonify(error="unauthorized"), 401
            return redirect(url_for("login"))
        return fn(*a, **kw)
    return inner


def audit(action, detail=""):
    rec = {"ts": datetime.now().isoformat(timespec="seconds"),
           "ip": request.remote_addr, "action": action, "detail": detail}
    with open(AUDIT_LOG, "a") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------- data io
def load_data():
    return json.loads(DATA_JSON.read_text())


def backup(tag):
    BACKUP_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dst = BACKUP_DIR / f"{stamp}-{tag}"
    dst.mkdir()
    shutil.copy2(DATA_JSON, dst / "data.json")
    if DATA_JS.exists():
        shutil.copy2(DATA_JS, dst / "data.js")
    return dst.name


def save_data(data, tag):
    with WRITE_LOCK:
        name = backup(tag)
        tmp = DATA_JSON.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        tmp.replace(DATA_JSON)
        js = "window.SHORE_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
        tmpj = DATA_JS.with_suffix(".js.tmp")
        tmpj.write_text(js)
        tmpj.replace(DATA_JS)
        return name


# ----------------------------------------------------------------- geometry
def gpkg_wkb(blob: bytes) -> bytes:
    flags = blob[3]
    env = (flags >> 1) & 0x07
    env_len = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}.get(env, 0)
    return blob[8 + env_len:]


def load_transects():
    """transect_id -> shapely LineString in EPSG:32730 (metres)."""
    con = sqlite3.connect(TRANSECTS_GPKG)
    out = {}
    for tid, geom in con.execute("SELECT transect_id, geom FROM transects"):
        out[int(tid)] = wkb.loads(gpkg_wkb(geom))
    con.close()
    return out


TRANSECTS = load_transects()


def extract_lines(gj):
    """Collect LineString geometries from any GeoJSON shape."""
    if isinstance(gj, str):
        gj = json.loads(gj)
    kind = gj.get("type")
    if kind == "FeatureCollection":
        feats = gj.get("features", [])
    elif kind == "Feature":
        feats = [gj]
    elif kind in ("LineString", "MultiLineString"):
        feats = [{"geometry": gj}]
    else:
        raise ValueError("GeoJSON harus LineString, MultiLineString, Feature, atau FeatureCollection")

    lines = []
    for feat in feats:
        geom = shape(feat["geometry"])
        if geom.geom_type == "LineString":
            lines.append(geom)
        elif geom.geom_type == "MultiLineString":
            lines.extend(list(geom.geoms))
        elif geom.geom_type in ("Polygon", "MultiPolygon"):
            lines.extend(list(geom.boundary.geoms) if geom.geom_type == "MultiPolygon" else [geom.boundary])
    if not lines:
        raise ValueError("tidak ada LineString di GeoJSON")
    return lines


def project_lines_utm(lines):
    """Reproject [[lon,lat],...] lines to EPSG:32730 metres."""
    out = []
    for ln in lines:
        coords = [TO_M.transform(x, y) for x, y in ln.coords]
        out.append(LineString(coords))
    return out


def shoreline_to_points(utm_lines, expected=None, max_jump=150.0):
    """Intersect the uploaded shoreline with every transect.

    Returns {transect_id: (dist_m, lon, lat)} using the pipeline convention
    dist_m = transect.project(point) - 500 (transect start = seaward end).

    When `expected` maps tid -> dist_m of the most recent year, a candidate
    more than `max_jump` metres away from it is rejected: on a messy polyline
    the transect can cross the same shoreline twice and the seaward branch is
    not always the right one.
    """
    union = unary_union(utm_lines)
    hits = {}
    rejected = 0
    for tid, line in TRANSECTS.items():
        inter = line.intersection(union)
        if inter.is_empty:
            inter = line.intersection(union.buffer(1.0))
        if inter.is_empty:
            continue
        if inter.geom_type == "Point":
            pts = [inter]
        elif inter.geom_type == "MultiPoint":
            pts = list(inter.geoms)
        elif inter.geom_type in ("LineString", "MultiLineString"):
            geoms = [inter] if inter.geom_type == "LineString" else list(inter.geoms)
            pts = [g.interpolate(0.5, normalized=True) for g in geoms]
        else:
            continue

        cands = [line.project(q) - 500.0 for q in pts]
        if expected and tid in expected:
            cands = [c for c in cands if abs(c - expected[tid]) <= max_jump]
            if not cands:
                rejected += 1
                continue
            d = min(cands, key=lambda c: abs(c - expected[tid]))
        else:
            # seaward end first: the pipeline samples from the start of the line
            d = min(cands)
        p = line.interpolate(d + 500.0)
        lon, lat = Transformer.from_crs("EPSG:32730", "EPSG:4326",
                                        always_xy=True).transform(p.x, p.y)
        hits[tid] = (round(d, 1), round(lon, 7), round(lat, 7))
    return hits, rejected


def build_segs(points):
    """Order shoreline points by transect id and split at gaps (>3 ids or >450 m)."""
    segs, cur = [], []
    prev = None
    for tid, (lat, lon) in points:
        if prev is not None:
            ptid, plat, plon = prev
            dm = math.hypot((lon - plon) * 111320 * math.cos(math.radians(lat)),
                            (lat - plat) * 110574)
            if abs(tid - ptid) > 3 or dm > 450:
                if len(cur) > 1:
                    segs.append(cur)
                cur = []
        cur.append([lat, lon])
        prev = (tid, lat, lon)
    if len(cur) > 1:
        segs.append(cur)
    return segs


# ------------------------------------------------------------------- stats
def pct(sorted_vals, q):
    k = (len(sorted_vals) - 1) * q / 100.0
    f, c = math.floor(k), math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def lrr_stats(t, y):
    if len(t) < 3:
        return None, None, None
    tm = t - t.mean()
    A = np.vstack([tm, np.ones_like(tm)]).T
    slope, intercept = np.linalg.lstsq(A, y, rcond=None)[0]
    pred = A @ [slope, intercept]
    ss_res = float(((y - pred) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot else 0.0
    se = float(np.sqrt(ss_res / max(len(t) - 2, 1) / max(float((tm ** 2).sum()), 1e-9)))
    return float(slope), float(r2), se


def recompute_transect(tr):
    ys = {int(k): float(v) for k, v in tr["ys"].items() if v is not None}
    if not ys:
        return
    years = sorted(ys)
    t = np.array(years, float)
    y = np.array([ys[k] for k in years], float)

    if len(years) >= 3:
        slope, r2, se = lrr_stats(t, y)
        tr["lrr"], tr["r2"], tr["se"] = round(slope, 3), round(r2, 3), round(se, 3)
    else:
        tr["lrr"] = tr["r2"] = tr["se"] = None

    tr["epr"] = round((y[-1] - y[0]) / (t[-1] - t[0]), 3) if len(years) >= 2 else None
    tr["nsm"] = round(y[-1] - y[0], 2) if len(years) >= 2 else None
    tr["sce"] = round(float(y.max() - y.min()), 2) if len(years) >= 2 else None
    tr["ys"] = {str(k): round(float(v), 1) for k, v in ys.items()}

    ch = {}
    for a, b in PERIODS + [TOTAL]:
        if a in ys and b in ys:
            ch[f"{a}-{b}"] = round(ys[b] - ys[a], 2)
    tr["ch"] = ch


def recompute(data):
    for tr in data["transects"]:
        recompute_transect(tr)

    lrr = sorted(t["lrr"] for t in data["transects"] if t["lrr"] is not None)
    if not lrr:
        return
    n = len(lrr)
    s = data["summary"]
    s.update({
        "n": n,
        "mean": float(np.mean(lrr)),
        "median": float(np.median(lrr)),
        "eroding": sum(1 for v in lrr if v < 0),
        "p10": pct(lrr, 10),
        "p90": pct(lrr, 90),
    })
    s["erodingPct"] = round(s["eroding"] / n * 100, 1)
    s["accreting"] = n - s["eroding"]
    s["observations"] = sorted({int(y) for t in data["transects"] for y in t["ys"]})

    # per kecamatan
    by = {}
    for t in data["transects"]:
        by.setdefault(t.get("kec") or "(tidak diketahui)", []).append(t)
    for row in data.get("kecamatan", []):
        items = [x["lrr"] for x in by.get(row["label"], []) if x["lrr"] is not None]
        if not items:
            continue
        items.sort()
        row["n"] = len(items)
        row["mean"] = float(np.mean(items))
        row["median"] = float(np.median(items))
        row["erodingPct"] = round(sum(1 for v in items if v < 0) / len(items) * 100, 1)
        row["p10"] = pct(items, 10)
        row["p90"] = pct(items, 90)

    # period rows
    for row in data.get("periods", []):
        key = row["period"]
        vals = [t["ch"][key] for t in data["transects"] if key in t.get("ch", {})]
        if not vals:
            continue
        row["n"] = len(vals)
        row["mean"] = float(np.mean(vals))
        row["median"] = float(np.median(vals))
        row["erodingPct"] = round(sum(1 for v in vals if v < 0) / len(vals) * 100, 1)


# --------------------------------------------------------------------- pages
LOGIN_HTML = """<!doctype html><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Admin — Dashboard Garis Pantai</title>
<style>
 body{font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
      background:#f5f7f9;color:#12212e;display:grid;place-items:center;height:100vh;margin:0}
 form{background:#fff;border:1px solid #dfe6ec;border-radius:10px;padding:26px;width:320px}
 h1{font-size:16px;margin:0 0 4px}p{color:#65788a;font-size:12px;margin:0 0 18px}
 input{width:100%;padding:9px 11px;border:1px solid #dfe6ec;border-radius:6px;font:inherit;box-sizing:border-box}
 button{width:100%;margin-top:12px;padding:9px;border:0;border-radius:6px;background:#12212e;color:#fff;font:inherit;cursor:pointer}
 .err{color:#d93b3b;font-size:12px;margin-top:10px}
</style>
<form method=post>
  <h1>Admin Dashboard</h1>
  <p>Perubahan Garis Pantai Kota Bengkulu</p>
  <input type=password name=password placeholder=Password autofocus required>
  <button>Masuk</button>
  {% if error %}<div class=err>{{ error }}</div>{% endif %}
</form>"""

ADMIN_HTML = r"""<!doctype html><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Admin — Data Garis Pantai</title>
<style>
 :root{--ink:#12212e;--mut:#65788a;--line:#dfe6ec;--bg:#f5f7f9;--ero:#d93b3b;--acc:#1f9d55}
 *{box-sizing:border-box}
 body{margin:0;font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--ink)}
 header{background:#fff;border-bottom:1px solid var(--line);padding:12px 20px;display:flex;align-items:center;gap:14px}
 header h1{font-size:15px;margin:0}
 header .sp{flex:1}
 a.btn,button{font:inherit;font-size:12.5px;padding:6px 11px;border:1px solid var(--line);background:#fff;border-radius:6px;cursor:pointer;color:var(--ink);text-decoration:none}
 button.primary{background:var(--ink);color:#fff;border-color:var(--ink)}
 button.danger{color:var(--ero);border-color:#f0c9c9}
 main{max-width:1080px;margin:0 auto;padding:18px}
 .card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:14px}
 .card h2{font-size:12px;text-transform:uppercase;letter-spacing:.6px;color:var(--mut);margin:0 0 12px}
 .row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
 input,select,textarea{font:inherit;padding:8px 10px;border:1px solid var(--line);border-radius:6px;background:#fff;color:var(--ink)}
 input[type=number]{width:110px}
 textarea{width:100%;min-height:150px;font-family:ui-monospace,monospace;font-size:12px}
 table{width:100%;border-collapse:collapse}
 td,th{padding:6px 8px;border-bottom:1px solid #eef2f5;text-align:left;font-size:13px}
 th{font-size:11px;text-transform:uppercase;letter-spacing:.4px;color:var(--mut)}
 .kpi{display:flex;gap:14px;flex-wrap:wrap}
 .kpi div{flex:1;min-width:120px;border:1px solid var(--line);border-radius:8px;padding:10px 12px}
 .kpi b{display:block;font-size:20px;line-height:1.2}
 .kpi span{font-size:11px;color:var(--mut)}
 .msg{padding:9px 12px;border-radius:7px;font-size:12.5px;margin-top:10px;display:none}
 .msg.ok{display:block;background:#e8f7ee;color:#14663a}
 .msg.err{display:block;background:#fdeaea;color:#a52020}
 .tabs{display:flex;gap:8px;margin-bottom:14px}
 .tabs button.on{background:var(--ink);color:#fff;border-color:var(--ink)}
 .hidden{display:none}
 code{font-family:ui-monospace,monospace;font-size:12px;background:#eef2f5;padding:1px 4px;border-radius:3px}
</style>
<header>
  <h1>Admin — Data Garis Pantai Kota Bengkulu</h1><div class=sp></div>
  <a class=btn href="/" target=_blank>Lihat dashboard</a>
  <a class=btn href="/admin/logout">Keluar</a>
</header>
<main>
  <div class="kpi" id="kpi"></div>

  <div class="tabs">
    <button data-tab="year" class=on>Tambah Tahun</button>
    <button data-tab="transect">Transek</button>
    <button data-tab="backup">Backup</button>
  </div>

  <section data-panel="year" class=card>
    <h2>Tambah / Ganti Tahun Shoreline</h2>
    <div class=row style="margin-bottom:10px">
      <input type=number id=year placeholder=Tahun min=1990 max=2100>
      <input type=file id=file accept=".geojson,.json" style="max-width:260px">
      <button class=primary onclick="addYear()">Proses</button>
    </div>
    <div style="font-size:12px;color:var(--mut);margin-bottom:8px">
      GeoJSON LineString / MultiLineString, koordinat WGS84 (lon, lat). Bisa juga tempel teks di bawah.
    </div>
    <textarea id=gj placeholder='{"type":"FeatureCollection","features":[...]}'></textarea>
    <div class="msg" id=yearmsg></div>
  </section>

  <section data-panel="transect" class="card hidden">
    <h2>Edit Transek</h2>
    <div class=row style="margin-bottom:10px">
      <input type=number id=tid placeholder="ID" style="width:120px">
      <button onclick="loadTransect()">Muat</button>
      <select id=kec style="max-width:220px"><option value="">(kecamatan)</option></select>
      <button class=primary onclick="saveTransect()">Simpan</button>
      <button class=danger onclick="delTransect()">Hapus</button>
    </div>
    <table id=ystab><thead><tr><th>Tahun</th><th>Posisi (m)</th><th></th></tr></thead><tbody></tbody></table>
    <div class=row style="margin-top:10px">
      <input type=number id=newyear placeholder="Tahun baru" style="width:120px">
      <input type=number id=newval placeholder="Nilai m" style="width:120px">
      <button onclick="addY()">Tambah observasi</button>
    </div>
    <div style="font-size:12px;color:var(--mut);margin-top:10px">
      LRR/EPR/NSM/SCE dihitung ulang otomatis saat simpan. Konvensi: negatif = erosi (garis pantai mundur ke darat).
    </div>
    <div class="msg" id=tmsg></div>
  </section>

  <section data-panel="backup" class="card hidden">
    <h2>Backup</h2>
    <div class=row style="margin-bottom:10px"><button onclick="loadBackups()">Muat daftar</button></div>
    <table id=btab><thead><tr><th>Nama</th><th>Waktu</th><th></th></tr></thead><tbody></tbody></table>
  </section>
</main>
<script>
const $=id=>document.getElementById(id);
const msg=(el,t,ok)=>{el.textContent=t;el.className='msg '+(ok?'ok':'err')};
async function api(path,opts={}){
  const r=await fetch(path,{headers:{'Content-Type':'application/json'},...opts});
  const t=await r.text();let j={};try{j=JSON.parse(t)}catch(e){j={error:t}}
  if(!r.ok)throw new Error(j.error||r.status);return j;
}
async function loadState(){
  const s=await api('/admin/api/state');
  $('kpi').innerHTML=`
    <div><b>${s.transects}</b><span>transek</span></div>
    <div><b>${s.years.join(', ')}</b><span>tahun tersedia</span></div>
    <div><b>${s.mean.toFixed(2)}</b><span>rata-rata LRR (m/th)</span></div>
    <div><b>${s.erodingPct}%</b><span>mengalami erosi</span></div>
    <div><b>${(s.size/1024).toFixed(0)} KB</b><span>data.json</span></div>`;
}
document.querySelectorAll('.tabs button').forEach(b=>b.onclick=()=>{
  document.querySelectorAll('.tabs button').forEach(x=>x.classList.remove('on'));
  b.classList.add('on');
  document.querySelectorAll('[data-panel]').forEach(p=>p.classList.add('hidden'));
  document.querySelector(`[data-panel=${b.dataset.tab}]`).classList.remove('hidden');
  if(b.dataset.tab==='backup')loadBackups();
});
$('file').onchange=e=>{const f=e.target.files[0];if(!f)return;const r=new FileReader();r.onload=()=>$('gj').value=r.result;r.readAsText(f)};
async function addYear(){
  try{
    const year=parseInt($('year').value);let gj=$('gj').value.trim();
    if(!year)throw new Error('isi tahun');
    if(!gj)throw new Error('tempel atau pilih GeoJSON');
    msg($('yearmsg'),'Memproses…',true);
    const r=await api('/admin/api/year',{method:'POST',body:JSON.stringify({year,geojson:gj})});
    msg($('yearmsg'),`Tahun ${r.year}: ${r.points} titik, ${r.matched} transek cocok. Backup: ${r.backup}`,true);
    loadState();
  }catch(e){msg($('yearmsg'),e.message,false)}
}
async function loadTransect(){
  try{
    const id=parseInt($('tid').value);if(!id)throw new Error('isi ID');
    const r=await api('/admin/api/transect/'+id);
    const t=r.transect;
    $('kec').value=t.kec||'';
    const tb=$('ystab').querySelector('tbody');tb.innerHTML='';
    Object.entries(t.ys).sort().forEach(([y,v])=>{
      const tr=document.createElement('tr');
      tr.innerHTML=`<td>${y}</td><td><input type=number step=0.1 value="${v}" data-y="${y}" style="width:110px"></td>
                    <td><button class=danger onclick="this.closest('tr').remove()">hapus</button></td>`;
      tb.appendChild(tr);
    });
    msg($('tmsg'),`Transek ${id}: LRR ${t.lrr} m/th, EPR ${t.epr}, NSM ${t.nsm}, SCE ${t.sce}, r² ${t.r2}`,true);
  }catch(e){msg($('tmsg'),e.message,false)}
}
function addY(){
  const y=$('newyear').value,v=$('newval').value;
  if(!y||v==='')return;
  const tb=$('ystab').querySelector('tbody');
  const tr=document.createElement('tr');
  tr.innerHTML=`<td>${y}</td><td><input type=number step=0.1 value="${v}" data-y="${y}" style="width:110px"></td>
                <td><button class=danger onclick="this.closest('tr').remove()">hapus</button></td>`;
  tb.appendChild(tr);$('newyear').value='';$('newval').value='';
}
async function saveTransect(){
  try{
    const id=parseInt($('tid').value);
    const ys={};
    $('ystab').querySelectorAll('tbody tr').forEach(tr=>{
      const inp=tr.querySelector('input');ys[inp.dataset.y]=parseFloat(inp.value);
    });
    const r=await api('/admin/api/transect/'+id,{method:'PUT',
      body:JSON.stringify({ys,kec:$('kec').value})});
    msg($('tmsg'),`Tersimpan. LRR ${r.transect.lrr} m/th, r² ${r.transect.r2}, backup ${r.backup}`,true);
    loadState();
  }catch(e){msg($('tmsg'),e.message,false)}
}
async function delTransect(){
  try{
    const id=parseInt($('tid').value);
    if(!confirm('Hapus transek '+id+'?'))return;
    const r=await api('/admin/api/transect/'+id,{method:'DELETE'});
    msg($('tmsg'),'Dihapus. Backup '+r.backup,true);$('ystab').querySelector('tbody').innerHTML='';loadState();
  }catch(e){msg($('tmsg'),e.message,false)}
}
async function loadBackups(){
  const r=await api('/admin/api/backups');
  const tb=$('btab').querySelector('tbody');tb.innerHTML='';
  r.backups.forEach(b=>{
    const tr=document.createElement('tr');
    tr.innerHTML=`<td><code>${b.name}</code></td><td>${b.time}</td>
      <td><button onclick="restore('${b.name}')">Restore</button></td>`;
    tb.appendChild(tr);
  });
}
async function restore(name){
  if(!confirm('Restore '+name+'? Data sekarang akan dibackup dulu.'))return;
  try{
    const r=await api('/admin/api/restore',{method:'POST',body:JSON.stringify({name})});
    alert('Restored. Backup data sebelumnya: '+r.backup);loadState();
  }catch(e){alert(e.message)}
}
loadState();
</script>"""


@app.route("/admin/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        ip = request.remote_addr or "?"
        now = time.time()
        hits = [t for t in _attempts.get(ip, []) if now - t < 60]
        if len(hits) >= 5:
            error = "Terlalu banyak percobaan. Tunggu 1 menit."
        elif secrets.compare_digest(request.form.get("password", ""), _password()):
            session["admin"] = True
            audit("login", "ok")
            return redirect(url_for("admin"))
        else:
            hits.append(now)
            _attempts[ip] = hits
            error = "Password salah."
            audit("login", "fail")
    return render_template_string(LOGIN_HTML, error=error)


@app.route("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/admin")
@login_required
def admin():
    return render_template_string(ADMIN_HTML)


@app.route("/admin/api/state")
@login_required
def api_state():
    d = load_data()
    s = d["summary"]
    return jsonify(transects=len(d["transects"]), years=d["years"],
                   mean=s["mean"], erodingPct=s["erodingPct"],
                   size=DATA_JSON.stat().st_size,
                   kecamatan=[k["label"] for k in d.get("kecamatan", [])])


@app.route("/admin/api/year", methods=["POST"])
@login_required
def api_add_year():
    try:
        payload = request.get_json(force=True)
        year = int(payload["year"])
        if not (1990 <= year <= 2100):
            raise ValueError("tahun tidak masuk akal")

        raw = payload["geojson"]
        lines = extract_lines(raw)
        utm = project_lines_utm(lines)

        # bounds sanity check (WGS84)
        minx = min(c[0] for ln in lines for c in ln.coords)
        maxx = max(c[0] for ln in lines for c in ln.coords)
        miny = min(c[1] for ln in lines for c in ln.coords)
        maxy = max(c[1] for ln in lines for c in ln.coords)
        lat0, lon0, lat1, lon1 = BBOX
        if not (lon0 - 0.2 <= minx <= lon1 + 0.2 and lat0 - 0.2 <= miny <= lat1 + 0.2):
            raise ValueError(f"koordinat di luar AOI Bengkulu: lon {minx:.3f}..{maxx:.3f}, lat {miny:.3f}..{maxy:.3f}")

        data = load_data()
        by_id = {t["id"]: t for t in data["transects"]}

        # expectation = position of the most recent known year
        expected = {}
        for tr in data["transects"]:
            known = [int(y) for y, v in tr["ys"].items() if v is not None and int(y) != year]
            if known:
                expected[tr["id"]] = float(tr["ys"][str(max(known))])

        hits, rejected = shoreline_to_points(utm, expected=expected)
        if not hits:
            raise ValueError("shoreline tidak memotong satu pun transek — cek CRS/posisi")

        matched = 0
        pts = []
        for tid, (dist, lon, lat) in hits.items():
            tr = by_id.get(tid)
            if tr is None:
                continue
            tr["ys"][str(year)] = dist
            matched += 1
            pts.append((tid, (lat, lon)))

        pts.sort()
        segs = build_segs(pts)

        data["shorelines"] = [s for s in data["shorelines"] if s["year"] != year]
        data["shorelines"].append({"year": year, "segs": segs, "style": "observed"})
        data["shorelines"].sort(key=lambda s: s["year"])
        if year not in data["years"]:
            data["years"] = sorted(data["years"] + [year])
        data["pointsPerYear"][str(year)] = len(pts)

        recompute(data)
        name = save_data(data, f"year-{year}")
        audit("add_year", f"{year} points={len(hits)} matched={matched} segs={len(segs)}")
        return jsonify(ok=True, year=year, points=len(hits), matched=matched,
                       rejected=rejected, segments=len(segs), backup=name)
    except Exception as e:
        audit("add_year_error", str(e))
        return jsonify(error=str(e)), 400


@app.route("/admin/api/year/<int:year>", methods=["DELETE"])
@login_required
def api_del_year(year):
    data = load_data()
    data["shorelines"] = [s for s in data["shorelines"] if s["year"] != year]
    data["years"] = [y for y in data["years"] if y != year]
    data["pointsPerYear"].pop(str(year), None)
    for tr in data["transects"]:
        tr["ys"].pop(str(year), None)
    recompute(data)
    name = save_data(data, f"del-year-{year}")
    audit("del_year", str(year))
    return jsonify(ok=True, backup=name)


@app.route("/admin/api/transect/<int:tid>")
@login_required
def api_get_transect(tid):
    data = load_data()
    for tr in data["transects"]:
        if tr["id"] == tid:
            return jsonify(transect=tr)
    return jsonify(error="transek tidak ditemukan"), 404


@app.route("/admin/api/transect/<int:tid>", methods=["PUT"])
@login_required
def api_put_transect(tid):
    try:
        payload = request.get_json(force=True)
        data = load_data()
        tr = next((t for t in data["transects"] if t["id"] == tid), None)
        if tr is None:
            return jsonify(error="transek tidak ditemukan"), 404
        if "ys" in payload:
            clean = {}
            for y, v in payload["ys"].items():
                y = int(y)
                if 1990 <= y <= 2100 and v is not None and v != "":
                    clean[str(y)] = float(v)
            tr["ys"] = clean
        if "kec" in payload and payload["kec"]:
            tr["kec"] = payload["kec"]
        if "lat" in payload and "lon" in payload:
            tr["lat"] = float(payload["lat"])
            tr["lon"] = float(payload["lon"])
        recompute(data)
        name = save_data(data, f"transect-{tid}")
        audit("edit_transect", f"{tid} years={sorted(tr['ys'])}")
        return jsonify(ok=True, transect=tr, backup=name)
    except Exception as e:
        return jsonify(error=str(e)), 400


@app.route("/admin/api/transect/<int:tid>", methods=["DELETE"])
@login_required
def api_del_transect(tid):
    data = load_data()
    before = len(data["transects"])
    data["transects"] = [t for t in data["transects"] if t["id"] != tid]
    if len(data["transects"]) == before:
        return jsonify(error="transek tidak ditemukan"), 404
    recompute(data)
    name = save_data(data, f"del-transect-{tid}")
    audit("del_transect", str(tid))
    return jsonify(ok=True, backup=name)


@app.route("/admin/api/backups")
@login_required
def api_backups():
    BACKUP_DIR.mkdir(exist_ok=True)
    items = []
    for p in sorted(BACKUP_DIR.iterdir(), reverse=True)[:40]:
        if p.is_dir():
            items.append({"name": p.name,
                          "time": datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M")})
    return jsonify(backups=items)


@app.route("/admin/api/restore", methods=["POST"])
@login_required
def api_restore():
    try:
        name = request.get_json(force=True)["name"]
        src = BACKUP_DIR / name
        if not src.is_dir() or not (src / "data.json").exists():
            raise ValueError("backup tidak ditemukan")
        data = json.loads((src / "data.json").read_text())
        tag = f"before-restore-{name}"
        save_data(data, tag)
        audit("restore", name)
        return jsonify(ok=True, backup=tag)
    except Exception as e:
        return jsonify(error=str(e)), 400


@app.route("/admin/api/recompute", methods=["POST"])
@login_required
def api_recompute():
    data = load_data()
    recompute(data)
    name = save_data(data, "recompute")
    audit("recompute", "")
    return jsonify(ok=True, backup=name)


@app.errorhandler(404)
def _404(e):
    if request.path.startswith("/admin"):
        return jsonify(error="not found"), 404
    return send_from_directory(DASH, "index.html")


if __name__ == "__main__":
    port = int(os.environ.get("ADMIN_PORT", "8088"))
    try:
        from waitress import serve
        serve(app, host="127.0.0.1", port=port, threads=8)
    except ImportError:
        app.run(host="127.0.0.1", port=port, debug=False, threaded=True)