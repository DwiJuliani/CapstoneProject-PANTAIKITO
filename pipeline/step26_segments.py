"""Split the Kota Bengkulu coastline into the six coastal kecamatan.

The latitudinal limits were read off `layout_per_segm.png` (the thesis own
layout, MD5 52ca36b0debc7dc55f22a8a399903b63). That image carries a 500 m
graticule, so the limits are accurate to roughly +/- 250 m - which is recorded
as a limitation rather than presented as a survey.

The map shows six kecamatan touching the sea, north to south:
    Muara Bangka Hulu, Teluk Segara, Ratu Samban, Ratu Agung,
    Gading Cempaka, Kampung Melayu
Sungai Serut does NOT touch the coast (it sits inland to the east), so the
segment the old dashboard labelled "Sungai Serut" is really Kampung Melayu.

Output: data/vector/kota5/segments.json
        data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
import pyproj

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
OUT5 = ROOT / "data" / "vector" / "kota5"
CRS = "EPSG:32730"

# UTM northing limits (metres, EPSG:32730), read off the layout graticule.
# Each entry: kecamatan, northing of the northern edge.
# The last one closes the list with the southern edge of the city.
NORTH_EDGES = [
    ("Muara Bangka Hulu", 9563350),
    ("Teluk Segara",      9561740),
    ("Ratu Samban",       9559000),
    ("Ratu Agung",        9558000),
    ("Gading Cempaka",    9557200),
    ("Kampung Melayu",    9551000),
]
SOUTH_EDGE = 9546900        # southern end of Kampung Melayu on the coast

# ---- rates ------------------------------------------------------------------
rates = list(csv.DictReader(open(OUT5 / "kotabengkulu_rates_5yr.csv")))

# transect midpoints carry the northing needed for the split
tr = gpd.read_file(OUT5 / "kotabengkulu_transects_5yr.gpkg").to_crs(CRS)
mid = tr.geometry.interpolate(0.5, normalized=True)
northing = {int(t): float(p.y) for t, p in zip(tr["transect_id"], mid)}

buckets = defaultdict(list)
for r in rates:
    y = northing.get(int(r["transect_id"]))
    if y is None:
        continue
    for name, top in NORTH_EDGES:
        if y <= top:
            buckets[name].append(r)

segments = []
print(f"{'kecamatan':22s} {'n':>5s} {'median LRR':>11s} {'mean LRR':>10s} "
      f"{'eroding':>9s}")
print("-" * 62)
for name, top in NORTH_EDGES:
    rows = buckets.get(name, [])
    if not rows:
        continue
    lr = [float(x["LRR_m_yr"]) for x in rows]
    lr_s = sorted(lr)
    seg = {
        "kecamatan": name,
        "n_transects": len(rows),
        "median_lrr": round(lr_s[len(lr_s) // 2], 3),
        "mean_lrr": round(sum(lr) / len(lr), 3),
        "eroding_pct": round(sum(1 for v in lr if v < 0) / len(lr) * 100, 1),
        "p10_lrr": round(lr_s[int(len(lr_s) * 0.1)], 2),
        "p90_lrr": round(lr_s[int(len(lr_s) * 0.9)], 2),
    }
    segments.append(seg)
    print(f"{name:22s} {len(rows):5d} {seg['median_lrr']:+11.3f} "
          f"{seg['mean_lrr']:+10.3f} {seg['eroding_pct']:8.1f}%")

payload = {
    "source": "layout_per_segm.png (thesis layout, 500 m graticule)",
    "accuracy": "+/- 250 m on the boundaries",
    "method": ("transects assigned to a kecamatan by their northing; the "
               "boundaries are straight latitude lines read off the layout"),
    "coastal_kecamatan_north_to_south": [n for n, _ in NORTH_EDGES],
    "non_coastal": ["Sungai Serut", "Singaran Pati", "Selebar"],
    "note": ("Sungai Serut does not touch the coast; the segment the earlier "
             "dashboard called 'Sungai Serut' corresponds to Kampung Melayu."),
    "segments": segments,
}
(OUT5 / "segments.json").write_text(json.dumps(payload, indent=2,
                                               ensure_ascii=False))
print("\nwrote", OUT5 / "segments.json")

# tag every rate row with its kecamatan
for r in rates:
    y = northing.get(int(r["transect_id"]))
    r["kecamatan"] = next((n for n, top in NORTH_EDGES if y is not None and y <= top),
                          "")
with open(OUT5 / "kotabengkulu_rates_5yr_segmented.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rates[0]))
    w.writeheader()
    w.writerows(rates)
print("wrote kotabengkulu_rates_5yr_segmented.csv")
