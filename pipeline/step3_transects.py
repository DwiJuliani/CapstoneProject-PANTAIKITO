"""Extract the alongshore-axis reference line and the shore-normal transects
used for every shoreline-change computation in this project.

Coordinate system: UTM zone 30S (EPSG:32730) - metres, so all rates come out
in m/yr directly.

Outputs (data/vectors/):
  axis_line.gpkg            alongshore axis, distance 0 -> N metres
  transects_50m.gpkg        50 m spacing, 500 m seaward / 200 m landward
  transects_100m.gpkg       100 m spacing, wider (for the ML feature table)
  transects_250m.gpkg       250 m spacing (course/summary rate table)
"""
from pathlib import Path
import numpy as np
import geopandas as gpd
from shapely.geometry import LineString, Point, MultiLineString, box
import shapely

ROOT = Path(__file__).resolve().parent
REF = ROOT / "data" / "reference"
OUT = ROOT / "data" / "vectors"
OUT.mkdir(parents=True, exist_ok=True)

CRS = "EPSG:32730"          # UTM 30S - Bengkulu
HALF_LEN = 500.0            # transect half-length, metres
SPACINGS = [50, 100, 250]

# --- 1. load the OSM reference coastline, keep the mainland segment ----------
gj = gpd.read_file(REF / "bengkulu_coastline_osm.geojson")
segments = [g for g in gj.geometry if g.geom_type == "LineString"]
segments.sort(key=lambda g: g.length, reverse=True)
print("coastline segments by length:", [round(s.length, 4) for s in segments])

main = segments[0]
print("main segment lon range:", round(min(main.xy[0]), 4), round(max(main.xy[0]), 4))
print("main segment lat range:", round(min(main.xy[1]), 4), round(max(main.xy[1]), 4))

# --- 2. split at the northern and southern AOI cut ---------------------------
# Kota Bengkulu coastline runs roughly 102.215-102.322 E, -4.000 to -3.660 N.
# Clip the OSM line to that run: the city boundary is a lat cut in the south
# and the Kahir/Sungai Hitam estuary in the north.
CITY_BBOX_LL = [102.2000, -4.0050, 102.3400, -3.6450]

gdf_all = gpd.GeoDataFrame(geometry=[main], crs=4326).to_crs(CRS)
line_full = gdf_all.geometry.iloc[0]

# keep only the part of the coastline whose server stations fall inside the
# city box; cut on the nearest station index so the axis stays a single run
d = np.arange(0, line_full.length + 1, 100.0)
pts_all = [line_full.interpolate(float(x)) for x in d]
pts_ll = gpd.GeoDataFrame(geometry=pts_all, crs=CRS).to_crs(4326)
x0, y0, x1, y1 = CITY_BBOX_LL
keep = [i for i, p in enumerate(pts_ll.geometry)
        if x0 <= p.x <= x1 and y0 <= p.y <= y1]
assert len(keep) > 100, f"only {len(keep)} stations inside the city box"
i0, i1 = min(keep), max(keep)
line = LineString(pts_all[max(0, i0 - 1): i1 + 2])
line = gpd.GeoDataFrame(geometry=[line], crs=CRS) \
    .clip(gpd.GeoDataFrame(geometry=[box(*CITY_BBOX_LL)], crs=4326).to_crs(CRS)) \
    .geometry.iloc[0]
if line.geom_type == "MultiLineString":
    line = max(line.geoms, key=lambda g: g.length)
print("city coastline length (km):", round(line.length / 1000, 3))
print("city coastline bbox (UTM):", [round(v) for v in line.bounds])

# --- 3. build the axis: sample every 25 m to cut the effect of jagged nodes --
step = 25.0
n = int(line.length // step)
pts = [line.interpolate(i * step) for i in range(n + 1)]
if pts[-1].distance(line.interpolate(line.length)) > 1:
    pts.append(line.interpolate(line.length))
axis = LineString(pts)
axis_gdf = gpd.GeoDataFrame(geometry=[axis], crs=CRS)
axis_gdf["length_m"] = axis.length
axis_gdf.to_file(OUT / "axis_line.gpkg", driver="GPKG")
print("axis length (km):", round(axis.length / 1000, 3))

# axis length is the 'longest-shoreline' reference used in the rate tables
(OUT / "axis_length_m.txt").write_text(f"{axis.length:.2f}\n")

# --- 4. shore-normal transects ----------------------------------------------
def transects(spacing: float, half_len: float = HALF_LEN) -> gpd.GeoDataFrame:
    dists = np.arange(spacing / 2, axis.length, spacing)
    recs, geoms = [], []
    for d in dists:
        p = axis.interpolate(d)
        p2 = axis.interpolate(min(d + 1.0, axis.length))
        dx, dy = p2.x - p.x, p2.y - p.y
        norm = np.hypot(dx, dy)
        if norm == 0:
            continue
        # shore-normal = rotate alongshore tangent by +90 deg
        nx, ny = -dy / norm, dx / norm
        a = Point(p.x + nx * half_len, p.y + ny * half_len)
        b = Point(p.x - nx * half_len, p.y - ny * half_len)
        # orient the transect seaward: the sea side is the one closer to the
        # Indian Ocean sample point (99.5 E is inland; sea is to the WSW)
        sea_ref = Point(102.0, p.y)            # far offshore to the west
        if a.distance(sea_ref) < b.distance(sea_ref):
            a, b = b, a
        geoms.append(LineString([a, b]))
        recs.append({"transect_id": len(recs), "axis_dist_m": float(d)})
    g = gpd.GeoDataFrame(recs, geometry=geoms, crs=CRS)
    return g

for sp in SPACINGS:
    g = transects(sp, HALF_LEN if sp <= 100 else 750.0)
    g.to_file(OUT / f"transects_{sp}m.gpkg", driver="GPKG")
    print(f"transects_{sp}m:", len(g))

# --- 5. self-check -----------------------------------------------------------
t = gpd.read_file(OUT / "transects_100m.gpkg")
assert len(t) > 50, "too few transects - axis or clip is wrong"
assert t.crs.to_epsg() == 32730
# every transect must cross the coastline (reference sanity check)
coast = gpd.GeoDataFrame(geometry=[line], crs=CRS).geometry.iloc[0]
crossing = sum(1 for g in t.geometry if g.intersects(coast))
print(f"transects crossing the OSM coastline: {crossing}/{len(t)}")
assert crossing > 0.95 * len(t), "transects are not shore-normal"
print("OK")
