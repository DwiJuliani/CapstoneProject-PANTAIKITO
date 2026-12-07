"""Sample the Drive rasters and our composite at matching coordinates.

The Drive rasters are 3-band uint8; the colour signature tells us what they
contain. This script pulls the actual pixel values and a colour histogram so
the band roles can be identified without guessing.
"""
from pathlib import Path
from collections import Counter

import numpy as np
import rasterio
import pyproj

D = Path("/tmp/gdrive_tif")
OURS = Path("/home/ubuntu/bengkulu_shoreline/data/composites")

f = D / "data2023.tif"
with rasterio.open(f) as s:
    tr = s.transform
    rgb = np.dstack([s.read(i) for i in (1, 2, 3)]).astype(int)

# histogram of each band
for i, nm in enumerate("RGB"):
    v = rgb[:, :, i].ravel()
    print(f"{nm}: mean {v.mean():6.1f}  p10 {np.percentile(v,10):5.0f} "
          f"p50 {np.percentile(v,50):5.0f} p90 {np.percentile(v,90):5.0f} "
          f"max {v.max():5.0f}")

# how many pixels are "near-black" (all three under 40)?
dark = (rgb < 40).all(axis=2)
print("near-black pixels:", f"{dark.mean()*100:.1f}%")

# saturated greens vs blues vs reds
g = (rgb[:, :, 1] > 150) & (rgb[:, :, 0] < 100) & (rgb[:, :, 2] < 100)
b = (rgb[:, :, 2] > 150) & (rgb[:, :, 0] < 100) & (rgb[:, :, 1] < 100)
r = (rgb[:, :, 0] > 150) & (rgb[:, :, 1] < 100) & (rgb[:, :, 2] < 100)
w = (rgb > 200).all(axis=2)
print(f"strong green {g.mean()*100:.2f}%  strong blue {b.mean()*100:.2f}%  "
      f"strong red {r.mean()*100:.2f}%  near-white {w.mean()*100:.2f}%")

# 3 x 3 window around a known coastline point (from the layout: the spit area)
lon, lat = 102.29, -3.87
col, row = ~tr * (lon, lat)
row, col = int(row), int(col)
print(f"\n9x9 window at {lon},{lat} -> row {row} col {col}")
print(rgb[max(row-4,0):row+5, max(col-4,0):col+5])

# compare with our composite at the same point
with rasterio.open(OURS / "2023_composite.tif") as s:
    t2 = s.transform
    c2, r2 = ~t2 * (lon, lat)
    r2, c2 = int(r2), int(c2)
    val = s.read(1)[r2, c2]
    nobs = s.read(2)[r2, c2]
print(f"\nour 2023 composite at same point: mndwi={val:.3f} n_obs={nobs}")
