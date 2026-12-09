#!/usr/bin/env python3
"""Build dashboard_final/data.js from the pipeline's own output files.

Every number in the dashboard is read from a pipeline file here -- nothing is
typed by hand.  A verification block at the end prints measured values next to
the values quoted in BAB III so any drift is visible.
"""
import csv
import json
import math
import statistics as st
from collections import defaultdict
from pathlib import Path

B = Path("/home/ubuntu/bengkulu_shoreline")
OUT = B / "dashboard_final"
OUT.mkdir(exist_ok=True)

PERIODS = [(2021, 2023), (2023, 2024), (2024, 2025), (2025, 2026)]
TOTAL = (2021, 2026)


def pct(sorted_vals, q):
    """Linear-interpolated percentile (numpy default), q in [0,100]."""
    k = (len(sorted_vals) - 1) * q / 100.0
    f, c = math.floor(k), math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


# ------------------------------------------------------------------ rates
rates = []
with open(B / "data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv", newline="") as fh:
    for r in csv.DictReader(fh):
        rates.append({
            "id": int(r["transect_id"]),
            "kec": r["kecamatan"] or "(tidak diketahui)",
            "lrr": float(r["LRR_m_yr"]), "epr": float(r["EPR_m_yr"]),
            "nsm": float(r["NSM_m"]), "sce": float(r["SCE_m"]),
            "r2": float(r["r2"]), "se": float(r["LRR_se"]),
            "ys": {int(k): v for k, v in json.loads(r["ys"]).items()},
        })

# ---------------------------------------------------- shoreline points
pts = defaultdict(dict)          # year -> tid -> (lon, lat, dist)
per_year = defaultdict(int)
with open(B / "dist/shoreline_points.csv", newline="") as fh:
    for r in csv.DictReader(fh):
        y, t = int(r["year"]), int(r["transect_id"])
        pts[y][t] = (float(r["lon"]), float(r["lat"]), float(r["dist_m"]))
        per_year[y] += 1
years = sorted(pts)

coord = {}
for r in rates:
    for y in (2026, 2025, 2024, 2023, 2021):
        if r["id"] in pts[y]:
            lon, lat, _ = pts[y][r["id"]]
            coord[r["id"]] = (round(lat, 5), round(lon, 5), y)
            break

# position series check: ys (rates csv) vs dist_m (points csv)
mism = 0
chk = 0
for r in rates:
    for y, v in r["ys"].items():
        if r["id"] in pts[y]:
            chk += 1
            if abs(pts[y][r["id"]][2] - v) > 0.2:
                mism += 1

# ------------------------------------------------------------- zones
zones = json.loads((B / "data/ml/zones_clean.json").read_text())
zone_of = zones["zone_of"]
zone_rank = {z["label"]: i for i, z in enumerate(sorted(zones["zones"], key=lambda z: -z["severity"]))}

# ------------------------------------------------------- shoreline lines
def build_line(year):
    tids = sorted(pts[year])
    segs, cur, prev = [], [], None
    for t in tids:
        lon, lat, _ = pts[year][t]
        if prev is not None:
            plon, plat, pt = prev
            gap = abs(t - pt)
            dm = math.hypot((lon - plon) * 111320 * math.cos(math.radians(lat)), (lat - plat) * 110574)
            if gap > 3 or dm > 450:
                if len(cur) > 1:
                    segs.append(cur)
                cur = []
        cur.append([round(lat, 5), round(lon, 5)])
        prev = (lon, lat, t)
    if len(cur) > 1:
        segs.append(cur)
    return segs


shorelines = [{"year": y, "segs": build_line(y),
               "style": "observed" if y >= 2021 else "historical"} for y in years]

# ----------------------------------------------------------- transects
T = []
for r in rates:
    c = coord.get(r["id"])
    z = zone_of.get(str(r["id"]))
    ch = {}
    for a, b in PERIODS + [TOTAL]:
        if a in r["ys"] and b in r["ys"]:
            ch[f"{a}-{b}"] = round(r["ys"][b] - r["ys"][a], 2)
    T.append({
        "id": r["id"], "kec": r["kec"],
        "lat": c[0] if c else None, "lon": c[1] if c else None,
        "lrr": r["lrr"], "epr": r["epr"], "nsm": r["nsm"], "sce": r["sce"],
        "r2": r["r2"], "se": r["se"],
        "ys": {str(k): v for k, v in r["ys"].items()},
        "ch": ch,
        "zone": (z["label"] if z else None),
        "coastal": bool(z),
    })
no_coord = sum(1 for t in T if t["lat"] is None)

# ------------------------------------------------ cross-checks (measured)
def _area_from(delta_fn, rows):
    ab = ak = 0.0
    used = 0
    for r in rows:
        d = delta_fn(r)
        if d is None:
            continue
        used += 1
        ha = abs(d) * 100.0 / 10000.0
        if d < 0:
            ab += ha
        else:
            ak += ha
    return {"n": used, "abrasi": round(ab, 2), "akresi": round(ak, 2), "net": round(ak - ab, 2)}


_area_file = json.loads((B / "data/vector/kota5/area_change.json").read_text())
area_recheck = {
    "file": {"n": sum(r["n_transects"] for r in _area_file["per_kecamatan"]),
             "abrasi": _area_file["total_abrasi_ha"], "akresi": _area_file["total_akresi_ha"],
             "net": _area_file["net_ha"]},
    "from_ys": _area_from(lambda r: (r["ys"][2026] - r["ys"][2021]) if (2021 in r["ys"] and 2026 in r["ys"]) else None, rates),
    "from_nsm": _area_from(lambda r: r["nsm"], rates),
}
integrity = {"compared": chk, "mismatched": mism, "no_coordinate": no_coord}

# ------------------------------------------------------------- summary
lrr = sorted(t["lrr"] for t in T)
n = len(lrr)
summary = {
    "n": n, "mean": st.mean(lrr), "median": st.median(lrr),
    "eroding": sum(1 for v in lrr if v < 0), "p10": pct(lrr, 10), "p90": pct(lrr, 90),
    "observations": [2021, 2023, 2024, 2026],
}
summary["erodingPct"] = round(summary["eroding"] / n * 100, 1)
summary["accreting"] = n - summary["eroding"]

kec_order = ["Muara Bangka Hulu", "Teluk Segara", "Ratu Samban", "Ratu Agung", "Gading Cempaka", "Kampung Melayu"]
by = defaultdict(list)
for t in T:
    by[t["kec"]].append(t)
area = json.loads((B / "data/vector/kota5/area_change.json").read_text())
area_by = {r["kecamatan"]: r for r in area["per_kecamatan"]}
kecs = []
for k in kec_order:
    v = sorted(x["lrr"] for x in by[k])
    a = area_by.get(k, {})
    lats = [x["lat"] for x in by[k] if x["lat"] is not None]
    kecs.append({
        "label": k, "n": len(v), "mean": st.mean(v), "median": st.median(v),
        "erodingPct": round(sum(1 for x in v if x < 0) / len(v) * 100, 1),
        "p10": pct(v, 10), "p90": pct(v, 90),
        "abrasiHa": a.get("abrasi_ha"), "akresiHa": a.get("akresi_ha"), "netHa": a.get("net_ha"),
        "latMin": min(lats), "latMax": max(lats),
        "zones": zones["zone_by_kecamatan"].get(k, {}),
    })

# period summary
period_rows = []
for a, b in PERIODS:
    d = [t["ch"][f"{a}-{b}"] for t in T if f"{a}-{b}" in t["ch"]]
    ds = sorted(d)
    period_rows.append({"period": f"{a}-{b}", "n": len(d), "mean": st.mean(d), "median": st.median(d),
                        "erodingPct": round(sum(1 for x in d if x < 0) / len(d) * 100, 1)})

# ----------------------------------------------------------- inventory
inv = defaultdict(lambda: defaultdict(lambda: [0, []]))
with open(B / "data/inventory_scenes.csv", newline="") as fh:
    for r in csv.DictReader(fh):
        y = int(r["year"])
        if 2021 <= y <= 2026:
            inv[y][r["sensor"]][0] += int(r["n_scenes"])
            if r["mean_cloud_pct"] not in ("", "nan"):
                try:
                    inv[y][r["sensor"]][1].append(float(r["mean_cloud_pct"]))
                except ValueError:
                    pass
inventory = {str(y): {s: {"n": v[0], "cloud": (round(st.mean(v[1]), 1) if v[1] else None)}
                      for s, v in d.items()} for y, d in sorted(inv.items())}

# --------------------------------------------------------------- waves
waves = []
with open(B / "data/ancillary/wave_summary.csv", newline="") as fh:
    for r in csv.DictReader(fh):
        lat, lon = r["station"].split("_")
        waves.append({"lat": float(lat), "lon": float(lon), "hours": int(r["n_hours"]),
                      "mean": float(r["hs_mean"]), "p50": float(r["hs_p50"]), "p90": float(r["hs_p90"]),
                      "p99": float(r["hs_p99"]), "max": float(r["hs_max"])})

# ------------------------------------------------------------------ ML
ml1 = json.loads((B / "data/ml/ml_results.json").read_text())
mlong = json.loads((B / "data/ml/ml_long_series.json").read_text())

# projection totals, summed from the per-kecamatan rows in ml_results.json
proj_tot = {}
for yr, rows_ in ml1["model3"]["per_period"].items():
    proj_tot[yr] = {
        "abrasi": round(sum(v["abrasi_ha"] for v in rows_.values()), 2),
        "akresi": round(sum(v["akresi_ha"] for v in rows_.values()), 2),
        "net": round(sum(v["net_ha"] for v in rows_.values()), 2),
        "perKec": rows_,
    }
val = json.loads((B / "data/ml/validation_clean.json").read_text())
thesis_src = json.loads((B / "nextapp/lib/data.generated.ts").read_text().split("DashboardData = ", 1)[1].strip().rstrip(";"))["thesis"]

data = {
    "meta": {"title": "Monitoring Kemunduran Garis Pantai Kota Bengkulu",
             "window": "2021-2026", "crs": "WGS 84 / EPSG:4326",
             "sensor": "Landsat 8/9 + Sentinel-2 (MNDWI); histori 1996-2018 Landsat 5/7 (NDWI)",
             "bounds": [[-3.98151, 102.21903], [-3.75487, 102.35189]],
             "areaRecheck": area_recheck, "integrity": integrity},
    "summary": summary, "kecamatan": kecs, "periods": period_rows,
    "area": area, "years": years, "pointsPerYear": {str(y): per_year[y] for y in years},
    "inventory": inventory, "waves": waves,
    "vulnerability": {
        "zones": zones["zones"], "k_search": zones["k_search"], "chosen_k": zones["chosen_k"],
        "silhouette": zones["silhouette"], "features": zones["features"],
        "n_coastal": zones["n_coastal"], "n_excluded": zones["n_excluded"],
        "excluded_box": zones["excluded_box"], "validation": val,
        "purpose": zones["purpose"], "stats_coastal": zones["stats_coastal"], "stats_all": zones["stats_all"],
    },
    "ml": {"model1": ml1["model1"], "projection": ml1["model2"], "projTotals": proj_tot, "scope": ml1["scope"],
           "long": mlong},
    "thesis": thesis_src,
    "shorelines": shorelines, "transects": T,
}

js = "window.SHORE_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
(OUT / "data.js").write_text(js)
(OUT / "data.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))

# --------------------------------------------------------- verification
print("=== BUILD OK ===")
print(f"data.js {len(js)/1024:.0f} KB | transects {len(T)} | no coordinate {no_coord} | coastal {sum(1 for t in T if t['coastal'])}")
print(f"ys vs dist_m position check: {chk} compared, {mism} mismatched >0.2 m")
print(f"summary: mean {summary['mean']:.3f} median {summary['median']:.3f} eroding {summary['eroding']} ({summary['erodingPct']}%) p10 {summary['p10']:.2f} p90 {summary['p90']:.2f}")
print("   Word  : mean -0.041 median -0.177 eroding 779 (67.9%) p10 -5.78 p90 +5.41")
print("periods :", [(p['period'], round(p['mean'], 2), round(p['median'], 2)) for p in period_rows], " Word means -6.92/+7.13/-3.13")
print("points/yr:", dict(per_year), "total", sum(per_year.values()))
print("inventory 2021:", inventory.get("2021"))
print("area file:", area["total_abrasi_ha"], area["total_akresi_ha"], area["net_ha"])

# area discrepancy investigation
full = [r for r in rates if 2021 in r["ys"] and 2026 in r["ys"]]
print(f"transects with both 2021 and 2026 observed: {len(full)} of {len(rates)}")
for label, key in (("ys[2026]-ys[2021]", "ys"), ("NSM_m column", "nsm")):
    ab = ak = 0.0
    used = 0
    for r in rates:
        if key == "ys":
            if 2021 not in r["ys"] or 2026 not in r["ys"]:
                continue
            d = r["ys"][2026] - r["ys"][2021]
        else:
            d = r["nsm"]
        used += 1
        ha = abs(d) * 100.0 / 10000.0
        if d < 0:
            ab += ha
        else:
            ak += ha
    print(f"area recompute via {label} (n={used}): abrasi {ab:.2f} akresi {ak:.2f} net {ak - ab:+.2f}")
print("area_change.json rows sum n_transects:", sum(r["n_transects"] for r in area["per_kecamatan"]))
ab = ak = 0.0
with open(B / "data/vector/kota5/kotabengkulu_rates_5yr.csv", newline="") as fh:
    rr = list(csv.DictReader(fh))
for r in rr:
    d = float(r["NSM_m"])
    ha = abs(d) * 100.0 / 10000.0
    if d < 0:
        ab += ha
    else:
        ak += ha
print(f"area recompute via rates_5yr.csv NSM ({len(rr)} rows): abrasi {ab:.2f} akresi {ak:.2f} net {ak - ab:+.2f}")
print("per-kec recompute vs file:")
for k in kec_order:
    ab = sum(abs(t['nsm']) for t in by[k] if t['nsm'] < 0) * 100 / 10000
    ak = sum(abs(t['nsm']) for t in by[k] if t['nsm'] >= 0) * 100 / 10000
    a = area_by[k]
    print(f"  {k:18s} recompute abrasi {ab:6.2f} akresi {ak:6.2f} | file abrasi {a['abrasi_ha']:6.2f} akresi {a['akresi_ha']:6.2f}")
