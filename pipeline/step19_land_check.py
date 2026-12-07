"""Test the hypothesis: the Kota Bengkulu polygon includes territorial sea.

All four sources (BIG 2018, BIG Taswil 2023, Kemendagri 2023, OSM 16196019)
report 1,934-2,204 km2 against an official land area of 144.52 km2. A polygon
that spans 102.18-102.37 E cannot gain that area on land, because the city is
only ~14 km wide. So the polygon probably extends WEST into the Indian Ocean.

Test: intersect the OSM polygon with a land mask and see if the land part comes
out near 144.52 km2.
"""
import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import box, LineString
from shapely.ops import unary_union

CRS_M = "EPSG:32730"
ROOT = Path("/home/ubuntu/bengkulu_shoreline")
OFFICIAL = 144.52

# ---- OSM city polygon -------------------------------------------------------
nom = json.loads(Path("/tmp/nom.json").read_text())
gj = {"type": "FeatureCollection",
      "features": [{"type": "Feature", "properties": {}, "geometry": nom[0]["geojson"]}]}
city = gpd.GeoDataFrame.from_features(gj["features"], crs=4326)
city = city.explode(index_parts=False)
city = city.loc[[city.to_crs(CRS_M).area.idxmax()]].to_crs(CRS_M)
city_geom = city.geometry.iloc[0]
b = city_geom.bounds
print(f"city polygon: {city_geom.area / 1e6:.2f} km2")
print(f"  bbox (UTM): {[round(v) for v in b]}  "
      f"= {b[2] - b[0]:.0f} m wide, {b[3] - b[1]:.0f} m tall")

# ---- land mask from the OSM water polygons ---------------------------------
water = gpd.read_file(ROOT / "data" / "reference" / "bengkulu_water.gpkg",
                      layer="water").to_crs(CRS_M)
print(f"water polygons loaded: {len(water)}")
# the sea is the single largest water body; land = everything that is not sea
water["_a"] = water.area
sea = water.sort_values("_a", ascending=False).geometry.iloc[0]
print(f"largest water body: {sea.area / 1e6:.1f} km2")

land = city_geom.difference(sea)
sea_part = city_geom.intersection(sea)
print(f"\ncity polygon on land : {land.area / 1e6:.2f} km2")
print(f"city polygon on water: {sea_part.area / 1e6:.2f} km2")
print(f"official land area   : {OFFICIAL} km2")
print(f"ratio land/official  : {(land.area / 1e6) / OFFICIAL:.2f}x")

# ---- where does the polygon sit relative to the shoreline? -----------------
coast = gpd.read_file(ROOT / "data" / "reference" /
                      "bengkulu_coastline_osm.geojson").to_crs(CRS_M)
line = max([g for g in coast.geometry if g.geom_type == "LineString"],
           key=lambda g: g.length)
sub = line.intersection(box(*b))
print(f"\nshoreline inside the city bbox: {sub.length / 1000:.2f} km")

out = ROOT / "data" / "boundary"
out.mkdir(exist_ok=True)
verdict = ("CONFIRMED: the polygon includes the territorial sea. Land part "
           f"{land.area / 1e6:.0f} km2 vs official {OFFICIAL} km2."
           if abs(land.area / 1e6 - OFFICIAL) / OFFICIAL < 0.35 else
           "NOT CONFIRMED: the land part does not match either.")
json.dump({
    "osm_id": nom[0]["osm_id"],
    "polygon_km2": round(float(city_geom.area / 1e6), 2),
    "land_part_km2": round(float(land.area / 1e6), 2),
    "sea_part_km2": round(float(sea_part.area / 1e6), 2),
    "official_land_km2": OFFICIAL,
    "bbox_width_m": round(b[2] - b[0]),
    "bbox_height_m": round(b[3] - b[1]),
    "shoreline_in_bbox_km": round(float(sub.length / 1000), 2),
    "verdict": verdict,
}, open(out / "osm_boundary_landcheck.json", "w"), indent=2)
print("\n" + verdict)
