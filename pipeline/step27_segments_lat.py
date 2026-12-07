"""Split the coastline into the six coastal kecamatan, using latitude.

Fix for step26: that version bucketed on UTM northing. In UTM zone 30S,
Bengkulu sits ~2.75 deg west of the central meridian (105 E), so northing is
rotated relative to true north and the northing span (63.9 km) badly overstates
the coast length. Latitude is the correct axis here.

Boundaries come from the thesis layout `layout_per_segm.png`, which shows a 500 m
graticule. The layout northing limits are converted to latitude by matching the
two extremes to the known coastal extent, then the boundaries are applied as
latitude bands.

Output: data/vector/kota5/segments.json
        data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
OUT5 = ROOT / "data" / "vector" / "kota5"
CRS = "EPSG:32730"

# --- layout graticule limits (northing, from layout_per_segm.png) ------------
LAYOUT_N_TOP = 9563350.0      # northern coastal limit on the layout
LAYOUT_N_BOT = 9546900.0      # southern coastal limit on the layout

# --- the same extremes in latitude, from our own transects -------------------
tr = gpd.read_file(OUT5 / "kotabengkulu_transects_5yr.gpkg").to_crs(4326)
mid = gpd.GeoSeries(tr.geometry.interpolate(0.5, normalized=True).values,
                    crs=tr.crs)
lat_top = float(mid.y.max())
lat_bot = float(mid.y.min())
print(f"our transects : lat {lat_bot:.4f} .. {lat_top:.4f} "
      f"({(lat_top - lat_bot) * 111.32:.1f} km)")
print(f"layout span   : northing {LAYOUT_N_TOP:.0f} .. {LAYOUT_N_BOT:.0f} "
      f"({(LAYOUT_N_TOP - LAYOUT_N_BOT) / 1000:.1f} km)")

# Northing DECREASES as latitude DECREASES, so the mapping is affine:
#   layout_n = LAYOUT_N_TOP - (lat_top - lat) / (lat_top - lat_bot) * span
def lat_of(n: float) -> float:
    span = LAYOUT_N_TOP - LAYOUT_N_BOT
    frac = (LAYOUT_N_TOP - n) / span
    return lat_top - frac * (lat_top - lat_bot)


# boundaries straight off the layout, northern edge per kecamatan
LAYOUT_EDGES = [
    ("Muara Bangka Hulu", 9563350),
    ("Teluk Segara",      9561740),
    ("Ratu Samban",       9559000),
    ("Ratu Agung",        9558000),
    ("Gading Cempaka",    9557200),
    ("Kampung Melayu",    9551000),
]
BOUNDS = [(name, lat_of(n)) for name, n in LAYOUT_EDGES]
SOUTH_LAT = lat_of(LAYOUT_N_BOT)
print("\nconverted boundaries (lat, north edge per kecamatan):")
for name, la in BOUNDS:
    print(f"  {name:22s} {la:+.4f}")
print(f"  {'(southern end)':22s} {SOUTH_LAT:+.4f}")

# --- assign transects --------------------------------------------------------
rates = list(csv.DictReader(open(OUT5 / "kotabengkulu_rates_5yr.csv")))
trm = gpd.GeoDataFrame(
    {"tid": tr["transect_id"].astype(int)},
    geometry=tr.geometry.interpolate(0.5, normalized=True), crs=4326)
trm["lat"] = trm.geometry.y
lat_by_tid = dict(zip(trm["tid"], trm["lat"]))

buckets = defaultdict(list)
for r in rates:
    la = lat_by_tid.get(int(r["transect_id"]))
    if la is None:
        continue
    placed = False
    for i, (name, north_lat) in enumerate(BOUNDS):
        south_lat = BOUNDS[i + 1][1] if i + 1 < len(BOUNDS) else SOUTH_LAT
        if south_lat <= la <= north_lat:
            buckets[name].append(r)
            placed = True
            break
    if not placed:
        buckets["(luar batas)"].append(r)

segments = []
print(f"\n{'kecamatan':22s} {'n':>5s} {'median':>9s} {'mean':>9s} "
      f"{'erosi':>8s}  lat range")
print("-" * 78)
for name, _ in BOUNDS:
    rows = buckets.get(name, [])
    if not rows:
        print(f"{name:22s} {'0':>5s}  (no transects)")
        continue
    lr = sorted(float(x["LRR_m_yr"]) for x in rows)
    lats = [lat_by_tid[int(x["transect_id"])] for x in rows]
    seg = {
        "kecamatan": name,
        "n_transects": len(rows),
        "median_lrr": round(lr[len(lr) // 2], 3),
        "mean_lrr": round(sum(lr) / len(lr), 3),
        "eroding_pct": round(sum(1 for v in lr if v < 0) / len(lr) * 100, 1),
        "p10_lrr": round(lr[int(len(lr) * 0.1)], 2),
        "p90_lrr": round(lr[int(len(lr) * 0.9)], 2),
        "lat_min": round(min(lats), 4),
        "lat_max": round(max(lats), 4),
    }
    segments.append(seg)
    print(f"{name:22s} {len(rows):5d} {seg['median_lrr']:+9.3f} "
          f"{seg['mean_lrr']:+9.3f} {seg['eroding_pct']:7.1f}%  "
          f"{seg['lat_min']:.3f}..{seg['lat_max']:.3f}")

outside = buckets.get("(luar batas)", [])
if outside:
    print(f"\n{len(outside)} transects fell outside every band "
          "(north of the first or south of the last boundary)")

total = sum(s["n_transects"] for s in segments)
print(f"\nassigned {total} of {len(rates)} transects")

payload = {
    "source": "layout_per_segm.png (thesis layout, 500 m graticule)",
    "axis": "latitude (UTM northing is rotated at this longitude and was wrong)",
    "boundary_accuracy_m": 250,
    "coastal_kecamatan_north_to_south": [n for n, _ in BOUNDS],
    "non_coastal": ["Sungai Serut", "Singaran Pati", "Selebar"],
    "note": ("Sungai Serut does not touch the coast; the segment the earlier "
             "dashboard labelled 'Sungai Serut' is Kampung Melayu."),
    "segments": segments,
}
(OUT5 / "segments.json").write_text(json.dumps(payload, indent=2,
                                               ensure_ascii=False))
print("wrote", OUT5 / "segments.json")

for r in rates:
    la = lat_by_tid.get(int(r["transect_id"]))
    r["kecamatan"] = ""
    for i, (name, north_lat) in enumerate(BOUNDS):
        south_lat = BOUNDS[i + 1][1] if i + 1 < len(BOUNDS) else SOUTH_LAT
        if la is not None and south_lat <= la <= north_lat:
            r["kecamatan"] = name
            break
with open(OUT5 / "kotabengkulu_rates_5yr_segmented.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rates[0]))
    w.writeheader()
    w.writerows(rates)
print("wrote kotabengkulu_rates_5yr_segmented.csv")
