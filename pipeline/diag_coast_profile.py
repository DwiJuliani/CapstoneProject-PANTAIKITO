"""Inspect the OSM coastline geometry inside the Bengkulu City AOI.

Produces a plain-text profile (no plots) so the shape of the coastline can be
verified against the published literature before it is used as the axis.
"""
from pathlib import Path
import numpy as np
import geopandas as gpd
from shapely.geometry import box

ROOT = Path(__file__).resolve().parent
coast = gpd.read_file(ROOT / "data" / "reference" / "bengkulu_coastline_osm.geojson")
main = max([g for g in coast.geometry if g.geom_type == "LineString"],
           key=lambda g: g.length)
city = box(102.18, -4.09, 102.45, -3.64)
line = main.intersection(city)
if line.geom_type == "MultiLineString":
    print("segments in city box:")
    for g in sorted(line.geoms, key=lambda g: -g.length):
        print("   len_deg=%.4f bbox=%s" % (g.length, [round(v, 4) for v in g.bounds]))
    line = max(line.geoms, key=lambda g: g.length)

print("\nselected segment length (deg): %.4f" % line.length)
print("bbox:", [round(v, 4) for v in line.bounds])

# sample every 0.002 deg of axis and print lat -> lon so the run can be read
g = gpd.GeoDataFrame(geometry=[line], crs=4326).to_crs(32730)
forced = line
pts = [forced.interpolate(i / 400 * forced.length) for i in range(401)]
lons = [p.x for p in pts]
lats = [p.y for p in pts]
print("\nlat range: %.4f .. %.4f" % (min(lats), max(lats)))
print("lon range: %.4f .. %.4f" % (min(lons), max(lons)))

print("\nprofile (lat, lon) every ~5%% of length:")
for i in range(0, 401, 20):
    print("  %6.1f%%  lat=%9.4f  lon=%9.4f" % (i / 4, lats[i], lons[i]))

# check: does it run monotonically south? a city shoreline should
dlat = np.diff(lats)
print("\nmonotonic south:", bool(np.all(dlat <= 0)), " steps north:", int((dlat > 0).sum()))
print("total (lat) span deg: %.4f  ~km %.1f" % (max(lats) - min(lats),
      (max(lats) - min(lats)) * 111.32))
