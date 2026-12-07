"""Compare our composites against the five Drive GeoTIFFs.

Checks that the two pipelines see the same scene, then classifies the Drive
rasters by unique colour to determine whether they are already-processed
class maps or photographic composites.
"""
from pathlib import Path
from collections import Counter

import numpy as np
import rasterio

D = Path("/tmp/gdrive_tif")
OURS = Path("/home/ubuntu/bengkulu_shoreline/data/composites")

# ---- 1. is it a photo composite or a class map? ----------------------------
f = D / "data2023.tif"
with rasterio.open(f) as s:
    rgb = np.dstack([s.read(i) for i in (1, 2, 3)])
flat = rgb.reshape(-1, 3)
cnt = Counter(map(tuple, flat[::7]))
print("top colours in data2023.tif (sampled 1/7):")
for c, n in cnt.most_common(8):
    print(f"   RGB{c}  {n:6d}  {n / len(flat[::7]) * 100:5.1f}%")
print("unique colours total:", len(set(map(tuple, flat))))

# ---- 2. spatial agreement with our 2023 composite -------------------------
with rasterio.open(OURS / "2023_composite.tif") as s:
    ours_b = s.bounds
    ours_idx = s.read(1, masked=True)
    ours_n = s.read(2, masked=True)
print("\nour 2023 composite bounds:", [round(v, 5) for v in ours_b])
print("drive bounds             :", [round(v, 5) for v in
                                     rasterio.open(f).bounds])

# ---- 3. pick a well-covered pixel and read both ---------------------------
names = ["2019", "2020", "2021", "2022", "2023"]
print("\nper-year: water fraction in the Drive raster (blue-dominant pixels)")
for nm in names:
    with rasterio.open(D / f"data{nm}.tif") as s:
        a = np.dstack([s.read(i).astype(int) for i in (1, 2, 3)])
    blue = (a[:, :, 2] > a[:, :, 0] + 20) & (a[:, :, 2] > a[:, :, 1] + 20)
    green = (a[:, :, 1] > a[:, :, 0] + 20) & (a[:, :, 1] > a[:, :, 2] + 20)
    print(f"  {nm}: blue(air)={blue.mean() * 100:5.1f}%  "
          f"green(darat)={green.mean() * 100:5.1f}%  "
          f"other={100 - blue.mean() * 100 - green.mean() * 100:5.1f}%")
