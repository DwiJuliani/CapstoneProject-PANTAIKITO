"""Audit the 72 extreme-accretion transects before any model uses this data.

Layer 2 collapsed because k-means found only "72 outliers vs everything else".
Those 72 have LRR around +22.9 m/yr, which is not credible natural accretion for
a 20 km urban coast. This step finds out where they are, what they look like
against the water index, and whether they are extraction artefacts.

Method:
  1. locate them (lat/lon, kecamatan, cluster along the coast)
  2. look at their per-year positions - a real accretion trend is monotonic;
     an artefact jumps once and back
  3. compare their SCE (total positional range) against the rest
  4. inspect the source raster at those coordinates: if the pixel is
     permanently water or permanently land, the Otsu threshold mis-classified
     the transect
"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
RATES = ROOT / "data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv"
GEN = ROOT / "nextapp/lib/data.generated.ts"

rows = []
with RATES.open() as fh:
    for r in csv.DictReader(fh):
        try:
            rows.append({
                "id": int(r["transect_id"]),
                "kec": r["kecamatan"] or "(tidak diketahui)",
                "lrr": float(r["LRR_m_yr"]),
                "nsm": float(r["NSM_m"]),
                "sce": float(r["SCE_m"]),
                "r2": float(r["r2"]),
                "se": float(r["LRR_se"]),
                "ys": {int(k): float(v) for k, v in json.loads(r["ys"]).items()},
            })
        except (ValueError, KeyError, json.JSONDecodeError):
            continue

s = GEN.read_text()
marker = "DashboardData = "
data = json.loads(s[s.index(marker) + len(marker):].strip().rstrip(";"))
coords = {t["id"]: (t["lat"], t["lon"]) for t in data["periodChange"]["transects"]}
for r in rows:
    r["lat"], r["lon"] = coords.get(r["id"], (None, None))

print(f"total transect: {len(rows)}")

# ---------------------------------------------------------------- classify
EXTREME = 10.0   # m/yr - beyond this, the value needs justification
ext = [r for r in rows if r["lrr"] > EXTREME]
neg_ext = [r for r in rows if r["lrr"] < -EXTREME]
normal = [r for r in rows if -EXTREME <= r["lrr"] <= EXTREME]

print(f"\n=== sebaran LRR ===")
allv = np.array([r["lrr"] for r in rows])
for p in (1, 5, 25, 50, 75, 95, 99):
    print(f"  p{p:<3d} {np.percentile(allv, p):+9.2f} m/th")
print(f"  min {allv.min():+.2f}  max {allv.max():+.2f}")
print(f"\n  LRR > +{EXTREME:.0f} (akresi ekstrem) : {len(ext)}")
print(f"  LRR < -{EXTREME:.0f} (abrasi ekstrem)  : {len(neg_ext)}")
print(f"  sisanya                        : {len(normal)}")

print("\n=== lokasi akresi ekstrem ===")
print(f"  {'id':>5s} {'kecamatan':22s} {'lat':>9s} {'lon':>10s} "
      f"{'LRR':>8s} {'SCE':>7s} {'r2':>5s} {'SE':>6s}")
for r in sorted(ext, key=lambda x: -x["lrr"])[:40]:
    print(f"  {r['id']:5d} {r['kec']:22s} {r['lat']:9.4f} {r['lon']:10.4f} "
          f"{r['lrr']:8.2f} {r['sce']:7.1f} {r['r2']:5.2f} {r['se']:6.2f}")

print("\n  per kecamatan:", dict(Counter(r["kec"] for r in ext)))

# are they clustered in space? check whether they form a few tight groups
locs = np.array([[r["lat"], r["lon"]] for r in ext])
if len(locs) > 1:
    print(f"\n  rentang lintang: {locs[:,0].min():.4f} .. {locs[:,0].max():.4f}")
    print(f"  rentang bujur  : {locs[:,1].min():.4f} .. {locs[:,1].max():.4f}")

# ------------------------------------------------- monotonic or jumpy?
print("\n=== bentuk lintasan: mulus atau melompat? ===")


def shape(r):
    """Classify the year-to-year path."""
    yrs = sorted(r["ys"])
    if len(yrs) < 3:
        return "kurang data"
    v = [r["ys"][y] for y in yrs]
    dv = np.diff(v)
    sign_changes = np.sum(np.sign(dv[:-1]) != np.sign(dv[1:])) if len(dv) > 1 else 0
    rng = max(v) - min(v)
    return {
        "n": len(v),
        "range_m": round(rng, 1),
        "monotonic": bool(len(dv) > 0 and (np.all(dv >= 0) or np.all(dv <= 0))),
        "sign_changes": int(sign_changes),
        "max_step_m": round(float(np.max(np.abs(dv))), 1),
        "values": [round(x, 1) for x in v],
    }


print("  contoh 8 transect akresi ekstrem:")
for r in sorted(ext, key=lambda x: -x["lrr"])[:8]:
    sh = shape(r)
    print(f"    id={r['id']:5d} LRR={r['lrr']:+7.2f} lompatan={sh['max_step_m']:7.1f} m "
          f"ganti arah={sh['sign_changes']}  {sh['values']}")

mono = sum(1 for r in ext if isinstance(shape(r), dict) and shape(r)["monotonic"])
print(f"\n  dari {len(ext)} akresi ekstrem, yang lintasannya monoton: {mono}")
print("  (monoton = akresi sungguhan; melompat = artefak ekstraksi)")

# compare SCE between groups
print("\n=== SCE (rentang posisi total) per kelompok ===")
for name, grp in (("akresi ekstrem", ext), ("normal", normal),
                  ("abrasi ekstrem", neg_ext)):
    if not grp:
        continue
    sce = np.array([r["sce"] for r in grp])
    se = np.array([r["se"] for r in grp])
    print(f"  {name:16s} n={len(grp):5d}  SCE median={np.median(sce):7.1f} m  "
          f"SE median={np.median(se):6.2f}")

audit = {
    "n_total": len(rows),
    "threshold_m_per_yr": EXTREME,
    "n_extreme_accretion": len(ext),
    "n_extreme_erosion": len(neg_ext),
    "n_normal": len(normal),
    "accretion_by_kecamatan": dict(Counter(r["kec"] for r in ext)),
    "accretion_monotonic": mono,
    "accretion_transects": [
        {"id": r["id"], "kec": r["kec"], "lat": r["lat"], "lon": r["lon"],
         "lrr": r["lrr"], "sce": r["sce"], "r2": r["r2"], "se": r["se"],
         "shape": shape(r)}
        for r in sorted(ext, key=lambda x: -x["lrr"])
    ],
}
(ROOT / "data/ml/audit_extremes.json").write_text(
    json.dumps(audit, indent=2, ensure_ascii=False))
print("\nditulis: data/ml/audit_extremes.json")
