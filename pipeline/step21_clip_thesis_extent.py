"""Clip the 1996-2026 products to the Kota Bengkulu extent used by the thesis.

The thesis raster (data2019..2023.tif) has bounds
    102.21903 .. 102.35189 E   -3.98151 .. -3.75487 S
which is the whole city (verified against the OSM administrative polygon:
south edge identical, north edge 1.7 km shorter). Using that box keeps this
dataset spatially identical to the thesis, so the two can be compared without
explaining away an AOI difference.

Fix vs step20: shoreline points sit ON the boundary, so `within()` threw away
97 % of them. Here the box is buffered 150 m for the shoreline/transect test,
and a tight box is used for the rate points.

Output: data/vector/kota/...
  kotabengkulu_shorelines.gpkg   shoreline points inside the extent
  kotabengkulu_transects.gpkg    transects inside the extent
  kotabengkulu_rates.csv/.geojson
  kotabengkulu_summary.json
"""
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
CRS_M = "EPSG:32730"
OUT = ROOT / "data" / "vector" / "kota"
OUT.mkdir(parents=True, exist_ok=True)

# ---- the thesis extent, in metres -------------------------------------------
from shapely.geometry import box
import pyproj

TIF_BOUNDS = (102.21903, -3.98151, 102.35189, -3.75487)   # W S E N (from the tif)
tr = pyproj.Transformer.from_crs(4326, CRS_M, always_xy=True)
x1, y1 = tr.transform(TIF_BOUNDS[0], TIF_BOUNDS[1])
x2, y2 = tr.transform(TIF_BOUNDS[2], TIF_BOUNDS[3])
extent = box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
print(f"thesis extent: {extent.bounds[2] - extent.bounds[0]:.0f} m x "
      f"{extent.bounds[3] - extent.bounds[1]:.0f} m "
      f"= {(extent.area) / 1e6:.0f} km2 of box")

BUFFER = 150.0          # metres of tolerance for features sitting on the edge
soft = extent.buffer(BUFFER)

# ---- shoreline points -------------------------------------------------------
sl = gpd.read_file(ROOT / "data" / "vectors" / "shorelines.gpkg").to_crs(CRS_M)
n0 = len(sl)
sl_in = sl[sl.within(soft)].copy()
print(f"\nshoreline points: {n0} -> {len(sl_in)} inside "
      f"({len(sl_in) / n0 * 100:.1f} %)")
per_year = sl_in.groupby("year").size()
print("  per year:", per_year.to_dict())

# ---- transects --------------------------------------------------------------
trs = gpd.read_file(ROOT / "data" / "vectors" / "transects_100m.gpkg").to_crs(CRS_M)
mid = trs.geometry.interpolate(0.5, normalized=True)
inside_mid = gpd.GeoDataFrame({"transect_id": trs["transect_id"]},
                              geometry=mid, crs=CRS_M)
keep = set(inside_mid[inside_mid.within(soft)]["transect_id"])
tr_in = trs[trs["transect_id"].isin(keep)].copy()
print(f"transects      : {len(trs)} -> {len(tr_in)} inside "
      f"({len(tr_in) / len(trs) * 100:.1f} %)")

# ---- rates ------------------------------------------------------------------
rates = pd.read_csv(ROOT / "rates_100m.csv")
rates_in = rates[rates["transect_id"].isin(keep)].copy()
lr = rates_in["LRR_m_yr"].astype(float)
print(f"rate rows      : {len(rates)} -> {len(rates_in)}")

summary = {
    "extent": {
        "source": "cakupan data tesis (data2019..2023.tif)",
        "bbox_wgs84": list(TIF_BOUNDS),
        "bbox_order": ["west", "south", "east", "north"],
        "note": ("Identical to the thesis raster extent, so this dataset and the "
                 "thesis cover the same ground. Verified against the OSM "
                 "administrative polygon 16196019: south edge matches, north "
                 "edge 1.7 km shorter."),
    },
    "n_transects": int(len(rates_in)),
    "n_shoreline_points": int(len(sl_in)),
    "points_per_year": {int(k): int(v) for k, v in per_year.items()},
    "years": sorted(int(y) for y in sl_in["year"].unique()),
    "mean_lrr": round(float(lr.mean()), 3),
    "median_lrr": round(float(lr.median()), 3),
    "eroding_pct": round(float((lr < 0).mean() * 100), 1),
    "eroding_n": int((lr < 0).sum()),
    "accreting_n": int((lr > 0).sum()),
}
print("\n" + json.dumps(summary, indent=2, ensure_ascii=False))

# ---- write ------------------------------------------------------------------
sl_in.to_file(OUT / "kotabengkulu_shorelines.gpkg", driver="GPKG",
              layer="shorelines")
tr_in.to_file(OUT / "kotabengkulu_transects.gpkg", driver="GPKG",
              layer="transects")
rates_in.drop(columns=["ys"]).to_csv(OUT / "kotabengkulu_rates.csv",
                                     index=False)

mid2 = tr_in.geometry.interpolate(0.5, normalized=True)
pts = gpd.GeoDataFrame({"transect_id": tr_in["transect_id"]}, geometry=mid2,
                       crs=CRS_M).to_crs(4326)
rr = gpd.GeoDataFrame(rates_in.merge(pts, on="transect_id", how="left"),
                      geometry="geometry", crs=4326)
rr["lon"] = rr.geometry.x
rr["lat"] = rr.geometry.y
rr.to_file(OUT / "kotabengkulu_rates.geojson", driver="GeoJSON")
(OUT / "kotabengkulu_summary.json").write_text(
    json.dumps(summary, indent=2, ensure_ascii=False))
print("\nwrote", OUT)
for f in sorted(OUT.iterdir()):
    print(f"  {f.name:36s} {f.stat().st_size / 1024:8.1f} KB")
