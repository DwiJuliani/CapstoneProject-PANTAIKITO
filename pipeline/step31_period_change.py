"""Per-transect shoreline change for each transition period.

Deltares-style view: pick a period, colour every stretch of coast by how much it
moved. For that the map needs, per transect, the signed movement between two
observations.

Inputs:
  data/vector/kota5/kotabengkulu_shorelines_5yr.gpkg   positions per year
  data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv  kecamatan per transect
Output:
  data/vector/kota5/period_change.json
    { "periods": [...], "transects": [ {id, lat, lon, kecamatan, changes: {"2021-2023": m, ...}} ] }
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

import geopandas as gpd

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
K5 = ROOT / "data" / "vector" / "kota5"

OBS = [2021, 2023, 2024, 2026]
PERIODS = [f"{a}-{b}" for a, b in zip(OBS[:-1], OBS[1:])]

# ---- kecamatan per transect -------------------------------------------------
seg = {}
for r in csv.DictReader(open(K5 / "kotabengkulu_rates_5yr_segmented.csv")):
    seg[int(r["transect_id"])] = r.get("kecamatan", "") or None

# ---- shoreline positions ----------------------------------------------------
g = gpd.read_file(K5 / "kotabengkulu_shorelines_5yr.gpkg").to_crs(4326)
pos = defaultdict(dict)          # tid -> {year: dist_m}
loc = {}                         # tid -> (lat, lon) of the transect origin
for tid, y, d, geom in zip(g["transect_id"], g["year"], g["dist_m"], g.geometry):
    tid, y, d = int(tid), int(y), float(d)
    pos[tid][y] = d
    if tid not in loc:
        loc[tid] = (round(geom.y, 5), round(geom.x, 5))

# ---- signed change per period ----------------------------------------------
rows = []
for tid in sorted(pos):
    ch = {}
    for a, b in zip(OBS[:-1], OBS[1:]):
        if a in pos[tid] and b in pos[tid]:
            ch[f"{a}-{b}"] = round(pos[tid][b] - pos[tid][a], 2)
    if not ch:
        continue
    lat, lon = loc[tid]
    rows.append({
        "id": tid,
        "lat": lat,
        "lon": lon,
        "kecamatan": seg.get(tid),
        "changes": ch,
    })

counts = {p: sum(1 for r in rows if p in r["changes"]) for p in PERIODS}
print(f"transects with at least one period: {len(rows)}")
for p in PERIODS:
    print(f"  {p}: {counts[p]} transect")

# ---- also a per-period kecamatan summary ------------------------------------
summary = {}
for p in PERIODS:
    buckets = defaultdict(list)
    for r in rows:
        v = r["changes"].get(p)
        if v is None:
            continue
        buckets[r["kecamatan"] or "(tidak diketahui)"].append(v)
    summary[p] = [
        {
            "kecamatan": k,
            "n": len(v),
            "mean_m": round(sum(v) / len(v), 2),
            "median_m": round(sorted(v)[len(v) // 2], 2),
            "eroding_pct": round(sum(1 for x in v if x < 0) / len(v) * 100, 1),
            "max_ero_m": round(min(v), 2),
            "max_acc_m": round(max(v), 2),
        }
        for k, v in sorted(buckets.items())
    ]

out = {"periods": PERIODS, "observations": OBS,
       "transects": rows, "per_period_kecamatan": summary}
(K5 / "period_change.json").write_text(json.dumps(out, separators=(",", ":")))
print(f"\nwrote {K5 / 'period_change.json'} "
      f"({(K5 / 'period_change.json').stat().st_size / 1024:.0f} KB)")
print("\ncontoh ringkasan 2021-2023:")
for r in summary["2021-2023"][:8]:
    print(f"  {r['kecamatan']:22s} n={r['n']:4d} mean {r['mean_m']:+7.2f} m "
          f"erosi {r['eroding_pct']:5.1f}%")
