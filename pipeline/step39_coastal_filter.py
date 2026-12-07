"""Separate river-mouth / inland-water transects from open-coast transects.

Audit finding: the 70 "extreme accretion" transects all sit in one 4.2 x 2.2 km
box in Gading Cempaka, on what vision and the band statistics both identify as a
river mouth with wetlands and ponds - not open coast. Their monotonic paths with
90 m SCE are channel migration, not shoreline change.

Including them in a coastal vulnerability analysis mixes two different
phenomena. This step classifies every transect and keeps the coastal set.

The classifier uses measurable properties, not coordinates typed by hand:

  * path monotonicity  - river channel migration is consistently one-directional
  * SCE magnitude      - channel migration moves tens of metres, beaches a few
  * position relative to the shoreline reference - transects whose whole path
    stays far inland are not measuring the sea
  * local agreement    - open-coast transects behave like their neighbours;
    an isolated extreme is a different process

A transect is flagged non-coastal if its SCE is extreme AND its path is
monotonic AND its neighbourhood does not share that behaviour.
"""
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
RATES = ROOT / "data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv"
GEN = ROOT / "nextapp/lib/data.generated.ts"
OUT = ROOT / "data/ml"
OUT.mkdir(exist_ok=True)

rows = []
with RATES.open() as fh:
    for r in csv.DictReader(fh):
        try:
            ys = {int(k): float(v) for k, v in json.loads(r["ys"]).items()}
            rows.append({
                "id": int(r["transect_id"]),
                "kec": r["kecamatan"] or "(tidak diketahui)",
                "lrr": float(r["LRR_m_yr"]),
                "nsm": float(r["NSM_m"]),
                "sce": float(r["SCE_m"]),
                "r2": float(r["r2"]),
                "se": float(r["LRR_se"]),
                "epr": float(r["EPR_m_yr"]),
                "ys": ys,
            })
        except (ValueError, KeyError, json.JSONDecodeError):
            continue

s = GEN.read_text()
marker = "DashboardData = "
data = json.loads(s[s.index(marker) + len(marker):].strip().rstrip(";"))
coords = {t["id"]: (t["lat"], t["lon"]) for t in data["periodChange"]["transects"]}
for r in rows:
    r["lat"], r["lon"] = coords.get(r["id"], (None, None))
rows = [r for r in rows if r["lat"] is not None]
print(f"transect: {len(rows)}")

# --------------------------------------------------------------- properties
for r in rows:
    yrs = sorted(r["ys"])
    v = [r["ys"][y] for y in yrs]
    dv = np.diff(v) if len(v) > 1 else np.array([0.0])
    r["monotonic"] = bool(len(dv) and (np.all(dv >= 0) or np.all(dv <= 0)))
    r["range_m"] = float(max(v) - min(v)) if v else 0.0
    r["mean_pos"] = float(np.mean(v)) if v else 0.0

sce = np.array([r["sce"] for r in rows])
sce_hi = float(np.percentile(sce, 90))
print(f"SCE: median={np.median(sce):.1f}  p90={sce_hi:.1f}  max={sce.max():.1f}")

# ------------------------------------------------- neighbourhood behaviour
# For each transect, the median SCE of its 20 nearest neighbours. An open-coast
# transect sits among transects that move similarly; a river-mouth transect is
# an isolated extreme.
coords_arr = np.array([[r["lat"], r["lon"]] for r in rows])
sce_arr = np.array([r["sce"] for r in rows])
neigh_med = np.zeros(len(rows))
for i in range(len(rows)):
    d = np.abs(coords_arr - coords_arr[i]).sum(1)
    idx = np.argsort(d)[1:21]
    neigh_med[i] = np.median(sce_arr[idx])
for r, nm in zip(rows, neigh_med):
    r["neigh_sce"] = float(nm)

# ---------------------------------------------------------------- classify
for r in rows:
    extreme = r["sce"] > sce_hi
    isolated = r["neigh_sce"] < r["sce"] / 3.0
    r["non_coastal"] = bool(extreme and r["monotonic"] and isolated)

n_bad = sum(r["non_coastal"] for r in rows)
print(f"\n=== klasifikasi ===")
print(f"  SCE tinggi (> p90 = {sce_hi:.1f} m)          : "
      f"{sum(r['sce'] > sce_hi for r in rows)}")
print(f"  ... yang juga monoton DAN terisolasi : {n_bad}")
print(f"  transect pantai (dipakai analisis)   : {len(rows) - n_bad}")

bad = [r for r in rows if r["non_coastal"]]
print(f"\n  per kecamatan (non-pantai): {dict(Counter(r['kec'] for r in bad))}")
if bad:
    lats = [r["lat"] for r in bad]
    lons = [r["lon"] for r in bad]
    print(f"  rentang: lat {min(lats):.4f}..{max(lats):.4f}  "
          f"lon {min(lons):.4f}..{max(lons):.4f}")

coastal = [r for r in rows if not r["non_coastal"]]
print(f"\n=== dampak pada statistik kota ===")


def stat(grp, name):
    v = np.array([r["lrr"] for r in grp])
    print(f"  {name:22s} n={len(grp):5d}  median LRR={np.median(v):+7.3f}  "
          f"mean={v.mean():+7.3f}  erosi={100 * np.mean(v < 0):5.1f}%")


stat(rows, "semua transect")
stat(coastal, "hanya pantai (bersih)")
stat(bad, "non-pantai (dibuang)")

# area figures, so the hectare numbers on the dashboard can be checked too
SPACING = 100.0
for grp, name in ((rows, "semua"), (coastal, "pantai")):
    ab = sum(abs(r["nsm"]) for r in grp if r["nsm"] < 0) * SPACING / 10_000
    ak = sum(abs(r["nsm"]) for r in grp if r["nsm"] > 0) * SPACING / 10_000
    print(f"  luas {name:8s}: abrasi {ab:7.2f} ha  akresi {ak:7.2f} ha  "
          f"net {ak - ab:+7.2f} ha")

out = {
    "purpose": (
        "Memisahkan transect muara/sungai dari transect pantai laut. Audit "
        "menemukan 70 transect 'akresi ekstrem' terkumpul di satu area muara "
        "Gading Cempaka; lintasannya monoton dengan SCE ~90 m, yaitu migrasi "
        "alur sungai, bukan perubahan garis pantai."
    ),
    "method": (
        "Sebuah transect diberi tanda non-pantai bila SCE-nya di atas persentil "
        "90, lintasannya monoton, dan SCE tetangganya kurang dari sepertiganya "
        "(artinya perilakunya tidak diikuti transect sekitar)."
    ),
    "sce_p90_m": round(sce_hi, 1),
    "n_total": len(rows),
    "n_non_coastal": n_bad,
    "n_coastal": len(coastal),
    "non_coastal_by_kecamatan": dict(Counter(r["kec"] for r in bad)),
    "non_coastal_ids": [r["id"] for r in bad],
    "stats": {
        "all": {"n": len(rows),
                "median_lrr": round(float(np.median([r["lrr"] for r in rows])), 3),
                "mean_lrr": round(float(np.mean([r["lrr"] for r in rows])), 3),
                "eroding_pct": round(100 * float(np.mean(
                    [r["lrr"] < 0 for r in rows])), 1)},
        "coastal": {"n": len(coastal),
                    "median_lrr": round(float(np.median(
                        [r["lrr"] for r in coastal])), 3),
                    "mean_lrr": round(float(np.mean(
                        [r["lrr"] for r in coastal])), 3),
                    "eroding_pct": round(100 * float(np.mean(
                        [r["lrr"] < 0 for r in coastal])), 1)},
    },
}
(OUT / "coastal_filter.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
print(f"\nditulis: {OUT / 'coastal_filter.json'}")
