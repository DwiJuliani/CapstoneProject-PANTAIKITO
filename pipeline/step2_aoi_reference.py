"""Clip OSM water polygons to the Bengkulu City AOI and derive a reference coastline.

The OSM water-polygon layer is the authoritative land/sea boundary in OSM
(everything mapped as water is a polygon); its edge gives a shoreline at
mean high water. Producing a reference shoreline here is for VALIDATION only -
it is never used as training input.

Input : data/reference/water-polygons-split-4326/water_polygons.shp
Output: data/reference/bengkulu_water.gpkg
        data/reference/bengkulu_coastline_osm.geojson
"""
import json
from pathlib import Path
import geopandas as gpd
from shapely.geometry import box

ROOT = Path(__file__).resolve().parent          # ~/bengkulu_shoreline
REF = ROOT / "data" / "reference"
assert REF.exists(), f"missing {REF}"

# AOI bbox: Kota Bengkulu (Fauzi et al.), buffered 0.05 deg to keep the
# full river network that feeds the coast.
AOI = box(102.18, -4.09, 102.45, -3.66)

src = REF / "water-polygons-split-4326" / "water_polygons.shp"
print("reading", src)
water = gpd.read_file(src, bbox=AOI)
print("water polygons in bbox:", len(water))
water = water.to_crs(4326)

out_gpkg = REF / "bengkulu_water.gpkg"
water.to_file(out_gpkg, layer="water", driver="GPKG")
print("wrote", out_gpkg)

# Reference coastline = boundary of the water polygons that touch the
# Indian Ocean side of the AOI, simplified to 1e-5 deg (~1.1 m) so node
# density stays manageable.
merged = water.union_all()
coastline = merged.boundary
print("coastline length (deg):", round(coastline.length, 4))

import shapely
parts = shapely.get_parts(shapely.geometry.MultiLineString([coastline])
                          if coastline.geom_type == "LineString" else coastline)
feats = [
    {"type": "Feature", "properties": {"id": i},
     "geometry": shapely.geometry.mapping(p)}
    for i, p in enumerate(parts) if p.length > 0.001
]
gj = {"type": "FeatureCollection", "features": feats}
out_gj = REF / "bengkulu_coastline_osm.geojson"
out_gj.write_text(json.dumps(gj))
print("wrote", out_gj, "segments:", len(feats))
