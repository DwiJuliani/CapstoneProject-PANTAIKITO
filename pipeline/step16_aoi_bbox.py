"""Define the study AOI as a coastal bounding box, not an administrative polygon.

Why: three independent public sources for the Kota Bengkulu polygon (BIG 2018,
BIG Taswil 2023 via lapakgis, Kemendagri 2023 via Alf-Anas) all return an area of
1,934-2,198 km2 against an official 144.52 km2. See audit_boundaries.py. The
geometry in that data family is unusable, so the boundary of the study area is
defined here explicitly and the limitation is documented rather than hidden.

The box is derived from the official city extent, not chosen by eye:
  official area        144.52 km2   (Pemkot Bengkulu / SIIKOLU)
  LUASWH attribute     150.35 km2   (inside the BIG Taswil layer itself)
  official extent      102.2447-102.3792 E, 3.7303-4.0167 S
The box is that extent with a small seaward margin so the shoreline and the
transects have room on both sides of the waterline.

Output: data/boundary/aoi_bbox.gpkg, aoi_bbox.json
"""
import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import box

OUT = Path("/home/ubuntu/bengkulu_shoreline/data/boundary")
OUT.mkdir(parents=True, exist_ok=True)
CRS_M = "EPSG:32730"

# Kota Bengkulu official extent, with 0.03 deg (~3.3 km) of margin on land and
# 0.05 deg (~5.5 km) seaward so transects are not clipped by the box edge.
LAND_MARGIN = 0.03
SEA_MARGIN = 0.05

E_MIN, E_MAX = 102.2447, 102.3792        # official longitude span
S_MIN, S_MAX = -4.0167, -3.7303          # official latitude span

bbox = [E_MIN - LAND_MARGIN, S_MIN - LAND_MARGIN,
        E_MAX + LAND_MARGIN, S_MAX + LAND_MARGIN]
# the seaward side is west, so widen only the western edge
bbox[0] = E_MIN - SEA_MARGIN

geom = box(*bbox)
gdf = gpd.GeoDataFrame(
    {"name": ["Kota Bengkulu coastal AOI"], "basis": ["official extent + margin"]},
    geometry=[geom], crs=4326)
gdf.to_file(OUT / "aoi_bbox.gpkg", driver="GPKG", layer="aoi")

area_km2 = gdf.to_crs(CRS_M).area.iloc[0] / 1e6
# coastline length inside the box, measured on the OSM reference line
coast = gpd.read_file("/home/ubuntu/bengkulu_shoreline/data/reference/"
                      "bengkulu_coastline_osm.geojson").to_crs(CRS_M)
clipped = coast.geometry.iloc[0].intersection(gdf.to_crs(CRS_M).geometry.iloc[0])
coast_km = (clipped.length if not clipped.is_empty else 0) / 1000

meta = {
    "name": "Kota Bengkulu coastal AOI",
    "type": "bounding box (no reliable administrative polygon available)",
    "bbox_wgs84": [round(float(v), 5) for v in bbox],
    "bbox_order": ["west", "south", "east", "north"],
    "box_area_km2": round(float(area_km2), 2),
    "coastline_inside_km": round(float(coast_km), 2),
    "official_city_area_km2": 144.52,
    "luaswh_attribute_km2": 150.35,
    "derivation": {
        "official_extent": [102.2447, -4.0167, 102.3792, -3.7303],
        "land_margin_deg": LAND_MARGIN,
        "sea_margin_deg": SEA_MARGIN,
    },
    "kecamatan_names_from_attribute": [
        "Muara Bangka Hulu", "Sungai Serut", "Teluk Segara", "Ratu Samban",
        "Ratu Agung", "Gading Cempaka", "Kampung Melayu", "Singaran Pati",
        "Selebar",
    ],
    "limitation": ("Administrative polygons for Kota Bengkulu in the available "
                   "public datasets are 13-15x too large (1,934-2,198 km2 vs "
                   "144.52 km2 official). The study area is therefore delimited "
                   "geometrically. Kecamatan names are still used for segment "
                   "labelling, but delineation is by position along the coast."),
    "sources_audited": {
        "BIG 50K 2018": 1934.37,
        "BIG Taswil 2023 (lapakgis)": 2198.03,
        "Kemendagri 2023 (Alf-Anas)": 2198.03,
    },
}
(OUT / "aoi_bbox.json").write_text(json.dumps(meta, indent=2))
print(json.dumps(meta, indent=2))
