"""Benchmark shoreline extraction cost: rasterio sampling vs profile length."""
import time
from pathlib import Path
import numpy as np
import geopandas as gpd
import rasterio

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
tr = gpd.read_file(ROOT / "data/vectors/transects_250m.gpkg")
tif = ROOT / "data/composites/2026_composite.tif"

with rasterio.open(tif) as src:
    arr = src.read(1, masked=True).astype("float32").filled(np.nan)
    transform = src.transform
    shape = (src.height, src.width)

step = 5.0
half = 500.0
t0 = time.time()
n_pts = 0
for tid, geom in list(zip(tr["transect_id"], tr.geometry))[:50]:
    n = int(geom.length / step)
    dists = np.arange(n + 1) * step - half
    pts = [geom.interpolate(d + half) for d in dists]
    xs = np.array([p.x for p in pts]); ys = np.array([p.y for p in pts])
    rr, cc = rasterio.transform.rowcol(transform, xs, ys)
    prof = np.array([arr[r, c] if (0 <= r < shape[0] and 0 <= c < shape[1])
                     else np.nan for r, c in zip(rr, cc)])
    n_pts += len(prof)
dt = time.time() - t0
print(f"50 transects: {dt:.2f} s   ({dt / 50 * 1000:.0f} ms each, {n_pts} samples)")
print(f"projected for {len(tr)}: {dt / 50 * len(tr):.0f} s")
