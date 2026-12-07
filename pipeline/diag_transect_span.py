"""Why do our transects span 63.9 km when the city coast is ~17 km?

Diagnostic only - prints facts, changes nothing.

Checks:
  1. How far is each transect midpoint from the OSM reference coastline?
  2. Are there clusters far from the coast (i.e. transects on inland water)?
  3. What does the distribution look like along the coast?
"""
from pathlib import Path

import geopandas as gpd
import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
CRS = "EPSG:32730"

# transects actually used in the 5-year product
tr = gpd.read_file(ROOT / "data" / "vector" / "kota5" /
                   "kotabengkulu_transects_5yr.gpkg").to_crs(CRS)
print(f"transects in the 5-year product: {len(tr)}")
mid = gpd.GeoDataFrame({"tid": tr["transect_id"]},
                       geometry=tr.geometry.interpolate(0.5, normalized=True),
                       crs=CRS)

# reference coastline
coast = gpd.read_file(ROOT / "data" / "reference" /
                      "bengkulu_coastline_osm.geojson").to_crs(CRS)
line = max([g for g in coast.geometry if g.geom_type == "LineString"],
           key=lambda g: g.length)
print(f"reference coastline loaded: {line.length / 1000:.1f} km "
      "(this is the whole west coast, not just the city)")

# distance from each transect midpoint to that line
dist = mid.geometry.apply(lambda p: line.distance(p))
print(f"\ndistance to the reference coastline (m):")
for q in (50, 75, 90, 95, 99, 100):
    print(f"  p{q:3d}: {np.percentile(dist, q):9.1f}")
print(f"  transects within   1 km of the coast: {(dist < 1000).sum()}")
print(f"  transects within   2 km             : {(dist < 2000).sum()}")
print(f"  transects within   5 km             : {(dist < 5000).sum()}")

# where are the far ones?
far = mid[dist > 5000]
if len(far):
    print(f"\n{len(far)} transects more than 5 km from the reference line:")
    b = far.total_bounds
    print(f"  their bbox (UTM): {[round(v) for v in b]}")
    ll = far.to_crs(4326).total_bounds
    print(f"  their bbox (deg): {[round(v, 4) for v in ll]}")
    print("  first few:", far["tid"].head(10).tolist())

# where are the near ones?
near = mid[dist < 1000]
if len(near):
    b = near.total_bounds
    print(f"\n{len(near)} transects within 1 km:")
    print(f"  bbox (UTM): {[round(v) for v in b]}  "
          f"span {(b[3] - b[1]) / 1000:.1f} km north-south")
    ll = near.to_crs(4326).total_bounds
    print(f"  bbox (deg): {[round(v, 4) for v in ll]}")
