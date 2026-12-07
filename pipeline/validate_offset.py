"""Inspect GeoPackage CRS and test along-axis offset under several projections."""
import json
import sqlite3
import statistics as st

from pyproj import Transformer
from shapely import wkb
from shapely.geometry import LineString, Point

for path in ("data/vectors/shorelines.gpkg", "data/vectors/transects_100m.gpkg",
             "data/vector/kota5/kotabengkulu_transects_5yr.gpkg"):
    con = sqlite3.connect(path)
    rows = con.execute(
        "SELECT table_name, column_name, geometry_type_name, srs_id FROM gpkg_geometry_columns"
    ).fetchall()
    print(path, rows)
    for r in rows:
        n = con.execute(f'SELECT COUNT(*) FROM "{r[0]}"').fetchone()[0]
        cols = [c[1] for c in con.execute(f'PRAGMA table_info("{r[0]}")')]
        print("   ", r[0], "rows", n, "cols", cols)
    con.close()

feats = json.load(open("dist/transects.geojson"))["features"]
pts = {}
for f in json.load(open("dist/all_shorelines.geojson"))["features"]:
    p = f["properties"]
    pts.setdefault(p["transect_id"], {})[p["year"]] = (f["geometry"]["coordinates"], p["dist_m"])


def test(epsg):
    tr = Transformer.from_crs("EPSG:4326", epsg, always_xy=True)

    def prj(c):
        x, y = tr.transform(c[0], c[1])
        return Point(x, y)

    trs = {}
    for f in feats:
        tid = f["properties"]["transect_id"]
        cs = [prj(c) for c in f["geometry"]["coordinates"]]
        trs[tid] = LineString([(p.x, p.y) for p in cs])
    rows = []
    for tid, per_year in pts.items():
        line = trs.get(tid)
        if line is None or len(per_year) < 2:
            continue
        offs = [d - line.project(prj(c)) for (c, d) in per_year.values()]
        rows.append(max(offs) - min(offs))
    lens = [g.length for g in trs.values()]
    print(epsg, "n", len(rows), "median spread %.3f" % st.median(rows),
          "mean %.3f" % st.mean(rows), "p90 %.3f" % sorted(rows)[int(len(rows) * .9)],
          "| transect len median %.1f m" % st.median(lens))


for epsg in ("EPSG:32730", "EPSG:32748", "EPSG:3857"):
    test(epsg)