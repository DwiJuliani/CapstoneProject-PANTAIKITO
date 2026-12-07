"""Inspect the five GeoTIFFs from the shared Google Drive folder.

Answers: what CRS, what resolution, how many bands, what values (binary mask?
classes?), what geographic extent, and does it match Kota Bengkulu.
"""
from pathlib import Path

import numpy as np
import rasterio

D = Path("/tmp/gdrive_tif")
for f in sorted(D.glob("*.tif")):
    with rasterio.open(f) as s:
        print("=" * 62)
        print(f.name)
        print("  crs      :", s.crs)
        print("  size     :", s.width, "x", s.height, "bands:", s.count)
        print("  dtype    :", s.dtypes)
        print("  nodata   :", s.nodata)
        print("  res      :", s.res)
        print("  bounds   :", [round(v, 5) for v in s.bounds])
        try:
            c = s.crs.to_epsg()
            if c == 4326:
                print("  bbox deg : W %.4f E %.4f S %.4f N %.4f" %
                      (s.bounds.left, s.bounds.right, s.bounds.bottom, s.bounds.top))
            else:
                import pyproj
                t = pyproj.Transformer.from_crs(s.crs, 4326, always_xy=True)
                xs, ys = t.transform([s.bounds.left, s.bounds.right],
                                     [s.bounds.bottom, s.bounds.top])
                print("  bbox deg : W %.4f E %.4f S %.4f N %.4f" %
                      (min(xs), max(xs), min(ys), max(ys)))
        except Exception as e:
            print("  bbox deg : ?", e)
        for b in range(1, s.count + 1):
            a = s.read(b, masked=True)
            vals = np.unique(a.compressed())
            print(f"  band {b}: valid={a.count()} min={a.min()} max={a.max()}"
                  f" uniq={vals[:12]}{'...' if len(vals) > 12 else ''}"
                  f" n_uniq={len(vals)}")
