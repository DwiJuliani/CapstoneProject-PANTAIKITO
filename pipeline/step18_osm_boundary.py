"""Measure the OSM administrative boundary for Kota Bengkulu.

Nominatim returns the boundary relation (OSM id 16196019) with its polygon.
This script measures that polygon the same way the public SHP files were
measured, so the result is directly comparable with audit_boundaries.py.

If the OSM polygon is also too large, then the error is in the SOURCE DATA that
everyone reuses, not in any single download - which is the finding that matters
for the report.
"""
import json
from pathlib import Path

import geopandas as gpd

CRS_M = "EPSG:32730"
OFFICIAL = 144.52

nom = json.loads(Path("/tmp/nom.json").read_text())
if not nom:
    raise SystemExit("Nominatim returned nothing")
r = nom[0]
print("match:", r["display_name"])
print("osm relation id:", r["osm_id"])

gj = {"type": "FeatureCollection",
      "features": [{"type": "Feature", "properties": {}, "geometry": r["geojson"]}]}
g = gpd.GeoDataFrame.from_features(gj["features"], crs=4326)
parts = g.explode(index_parts=False).to_crs(CRS_M)
areas = (parts.area / 1e6).sort_values(ascending=False)
print("\nparts by area (km2):", [round(a, 2) for a in areas.head(6)])

main = parts.loc[areas.index[0]]
main_km2 = main.area / 1e6
print(f"\nOSM Kota Bengkulu area : {main_km2:.2f} km2")
print(f"official reference     : {OFFICIAL} km2")
print(f"ratio                  : {main_km2 / OFFICIAL:.1f}x")
print(f"bbox (W S E N)         : "
      f"{[round(v, 4) for v in g.total_bounds]}")

# coastline length inside the OSM polygon, from the OSM reference line
coast = gpd.read_file("/home/ubuntu/bengkulu_shoreline/data/reference/"
                      "bengkulu_coastline_osm.geojson")
line = max([x for x in coast.geometry if x.geom_type == "LineString"],
           key=lambda x: x.length)
clip = line.intersection(main.to_crs(4326))
cl = gpd.GeoDataFrame(geometry=[clip], crs=4326).to_crs(CRS_M)
print(f"coastline inside polygon: {cl.length.sum() / 1000:.2f} km")

out = Path("/home/ubuntu/bengkulu_shoreline/data/boundary")
g.to_file(out / "osm_kota_bengkulu.gpkg", driver="GPKG", layer="osm_boundary")
print("\nwrote", out / "osm_kota_bengkulu.gpkg")

verdict = ("USABLE" if abs(main_km2 - OFFICIAL) / OFFICIAL < 0.25
           else "ALSO WRONG - the error is in the shared source data")
json.dump({"osm_id": r["osm_id"], "area_km2": round(float(main_km2), 2),
           "official_km2": OFFICIAL, "ratio": round(float(main_km2 / OFFICIAL), 2),
           "coastline_km": round(float(cl.length.sum() / 1000), 2),
           "verdict": verdict},
          open(out / "osm_boundary_check.json", "w"), indent=2)
print("verdict:", verdict)
