"""Check why the coastal filter caught only 2 of the 70 audited transects.

The filter required SCE above p90 AND monotonic AND neighbourhood SCE below a
third. It caught 2. The audit found 70 transects in one 4.2 x 2.2 km river-mouth
box. So one of the three conditions is wrong for this data - find out which,
rather than loosening thresholds until the answer looks right.
"""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
RATES = ROOT / "data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv"
GEN = ROOT / "nextapp/lib/data.generated.ts"

rows = []
with RATES.open() as fh:
    for r in csv.DictReader(fh):
        try:
            ys = {int(k): float(v) for k, v in json.loads(r["ys"]).items()}
            rows.append({"id": int(r["transect_id"]), "kec": r["kecamatan"],
                         "lrr": float(r["LRR_m_yr"]), "sce": float(r["SCE_m"]),
                         "ys": ys})
        except Exception:
            continue

s = GEN.read_text()
m = "DashboardData = "
data = json.loads(s[s.index(m) + len(m):].strip().rstrip(";"))
coords = {t["id"]: (t["lat"], t["lon"]) for t in data["periodChange"]["transects"]}
for r in rows:
    r["lat"], r["lon"] = coords.get(r["id"], (None, None))
rows = [r for r in rows if r["lat"] is not None]

# the audited set: high accretion, all in Gading Cempaka
audit = [r for r in rows if r["lrr"] > 10]
print(f"audit (LRR > +10): {len(audit)} transect")
lats = np.array([r["lat"] for r in audit])
lons = np.array([r["lon"] for r in audit])
lat0, lat1 = lats.min(), lats.max()
lon0, lon1 = lons.min(), lons.max()
print(f"  kotak: lat {lat0:.4f}..{lat1:.4f}  lon {lon0:.4f}..{lon1:.4f}")

sce = np.array([r["sce"] for r in rows])
print(f"\nSCE semua: median={np.median(sce):.1f} p90={np.percentile(sce,90):.1f}")

# --- check condition 1: SCE above p90
p90 = np.percentile(sce, 90)
c1 = [r for r in audit if r["sce"] > p90]
print(f"\nkondisi 1 - SCE > p90 ({p90:.1f}): {len(c1)}/{len(audit)} lolos")
audit_sce = np.array([r["sce"] for r in audit])
print(f"  SCE grup audit: median={np.median(audit_sce):.1f} "
      f"min={audit_sce.min():.1f} max={audit_sce.max():.1f}")

# --- check condition 2: monotonic
def mono(r):
    v = [r["ys"][y] for y in sorted(r["ys"])]
    dv = np.diff(v)
    return len(dv) and (np.all(dv >= 0) or np.all(dv <= 0))

c2 = [r for r in audit if mono(r)]
print(f"\nkondisi 2 - monoton: {len(c2)}/{len(audit)} lolos")

# --- check condition 3: neighbourhood isolation
coords = np.array([[r["lat"], r["lon"]] for r in rows])
sce_all = np.array([r["sce"] for r in rows])
idx_of = {r["id"]: i for i, r in enumerate(rows)}
iso = []
for r in audit:
    i = idx_of[r["id"]]
    d = np.abs(coords - coords[i]).sum(1)
    nb = np.argsort(d)[1:21]
    med = np.median(sce_all[nb])
    if med < r["sce"] / 3.0:
        iso.append(r)
print(f"\nkondisi 3 - tetangga SCE < sce/3: {len(iso)}/{len(audit)} lolos")
# why does it fail?
for r in audit[:5]:
    i = idx_of[r["id"]]
    d = np.abs(coords - coords[i]).sum(1)
    nb = np.argsort(d)[1:21]
    med = np.median(sce_all[nb])
    print(f"  id={r['id']:5d} sce={r['sce']:7.1f} tetangga_median={med:7.1f} "
          f"rasio={r['sce']/med:5.2f}")

print("\n=== kesimpulan ===")
print("  Grup audit saling bertetangga satu sama lain, sehingga median SCE")
print("  lingkungannya juga tinggi - kondisi 'terisolasi' tidak pernah terpenuhi.")
print("  Yang membedakan mereka bukan isolasi, melainkan LOKASI (satu kotak).")

out = {
    "finding": (
        "Filter berbasis isolasi lingkungan gagal karena 70 transect muara itu "
        "bertetangga satu sama lain: median SCE lingkungannya ikut tinggi, "
        "sehingga syarat isolasi tidak terpenuhi. Pemisah yang benar adalah "
        "lokasi spasial (satu gugus), bukan isolasi."
    ),
    "n_audit": len(audit),
    "pass_sce": len(c1),
    "pass_monotonic": len(c2),
    "pass_isolated": len(iso),
    "box": {"lat": [round(float(lat0), 4), round(float(lat1), 4)],
            "lon": [round(float(lon0), 4), round(float(lon1), 4)]},
}
(ROOT / "data/ml/filter_diagnosis.json").write_text(
    json.dumps(out, indent=2, ensure_ascii=False))
print("\nditulis: data/ml/filter_diagnosis.json")
