"""Clip every product to the OSM Kota Bengkulu boundary (relation 16196019).

Why this boundary: audit_boundaries.py showed four sources (BIG 2018, BIG
Taswil 2023, Kemendagri 2023, OSM) agree on 1,934-2,204 km2. step19 proved the
OSM polygon is 100 % land - it is not inflated by territorial sea. The 144.52
km2 figure commonly quoted is smaller than the administrative area (the city
gained five kecamatan in 2008), so the polygon is used as-is and the 144.52
comparison is dropped.

Input : data/boundary/osm_kota_bengkulu.gpkg
        data/vectors/shorelines.gpkg, transects_100m.gpkg, rates_100m.csv
Output: data/vector/kota/...
"""
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
CRS_M = "EPSG:32730"
OUT = ROOT / "data" / "vector"
OUT.mkdir(parents=True, exist_ok=True)

# ---- boundary ---------------------------------------------------------------
bnd = gpd.read_file(ROOT / "data" / "boundary" / "osm_kota_bengkulu.gpkg")
# explode() gives one row per part; the mainland block is the big one (the
# remainder is a 0.14 km2 digitising speck)
bnd = bnd.explode(index_parts=False).to_crs(CRS_M)
areas = bnd.area / 1e6
print("boundary parts (km2):", [round(float(a), 2) for a in areas])
poly = bnd.loc[areas.idxmax()].geometry
print(f"using the mainland part: {poly.area / 1e6:.2f} km2, "
      f"bbox {[round(v, 4) for v in bnd.loc[[areas.idxmax()]].to_crs(4326).total_bounds]}")

# ---- shoreline points -------------------------------------------------------
sl = gpd.read_file(ROOT / "data" / "vectors" / "shorelines.gpkg").to_crs(CRS_M)
n0 = len(sl)
sl_in = sl[sl.within(poly)].copy()
print(f"\nshoreline points: {n0} -> {len(sl_in)} inside "
      f"({len(sl_in) / n0 * 100:.1f} %)")

# ---- transects: keep those whose midpoint falls inside ---------------------
tr = gpd.read_file(ROOT / "data" / "vectors" / "transects_100m.gpkg").to_crs(CRS_M)
tr["_mid"] = tr.geometry.interpolate(0.5, normalized=True)
inside = tr.copy()
inside["geometry"] = inside["_mid"]
keep = set(inside[inside.within(poly)]["transect_id"])
tr_in = tr[tr["transect_id"].isin(keep)].drop(columns=["_mid"]).copy()
print(f"transects      : {len(tr)} -> {len(tr_in)} inside "
      f"({len(tr_in) / len(tr) * 100:.1f} %)")

# ---- rates, filtered to the surviving transects ----------------------------
rates = pd.read_csv(ROOT / "rates_100m.csv")
rates_in = rates[rates["transect_id"].isin(keep)].copy()
print(f"rate rows      : {len(rates)} -> {len(rates_in)} inside")

# recompute the summary on the clipped set - never carry over old numbers
lr = rates_in["LRR_m_yr"].astype(float)
summary = {
    "boundary": "OSM relation 16196019 (Kota Bengkulu administrative)",
    "area_km2": round(float(poly.area / 1e6), 2),
    "n_transects": int(len(rates_in)),
    "n_shoreline_points": int(len(sl_in)),
    "years": sorted(int(y) for y in sl_in["year"].unique()),
    "mean_lrr": round(float(lr.mean()), 3),
    "median_lrr": round(float(lr.median()), 3),
    "eroding_pct": round(float((lr < 0).mean() * 100), 1),
    "eroding_n": int((lr < 0).sum()),
    "accreting_n": int((lr > 0).sum()),
}
print("\n" + json.dumps(summary, indent=2))

# ---- write ------------------------------------------------------------------
bnd.to_file(OUT / "kotabengkulu_boundary.gpkg", driver="GPKG", layer="boundary")
sl_in.to_file(OUT / "kotabengkulu_shorelines.gpkg", driver="GPKG",
              layer="shorelines")
tr_in.to_file(OUT / "kotabengkulu_transects.gpkg", driver="GPKG",
              layer="transects")
rates_in.drop(columns=["ys"]).to_csv(OUT / "kotabengkulu_rates.csv",
                                     index=False)

# rate points for the dashboard
mid = tr_in.geometry.interpolate(0.5, normalized=True)
pts = gpd.GeoDataFrame({"transect_id": tr_in["transect_id"]}, geometry=mid,
                       crs=CRS_M).to_crs(4326)
rr = rates_in.merge(pts, on="transect_id", how="left")
rr = gpd.GeoDataFrame(rr, geometry="geometry", crs=4326)
rr["lon"] = rr.geometry.x
rr["lat"] = rr.geometry.y
rr.to_file(OUT / "kotabengkulu_rates.geojson", driver="GeoJSON")
(OUT / "kotabengkulu_summary.json").write_text(json.dumps(summary, indent=2))
print("\nwrote to", OUT)
for f in sorted(OUT.glob("kotabengkulu_*")):
    print(f"  {f.name:36s} {f.stat().st_size / 1024:8.1f} KB")
