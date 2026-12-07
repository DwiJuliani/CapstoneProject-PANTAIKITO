"""Locate exactly where step6_rates hangs, with progress prints and a timeout."""
import json
import signal
import sys
from pathlib import Path

import numpy as np
import geopandas as gpd
import rasterio

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
tr = gpd.read_file(ROOT / "data/vectors/transects_250m.gpkg")
tif = ROOT / "data/composites/2016_composite.tif"


def alarm(sig, frm):
    import traceback
    traceback.print_stack(frm)
    sys.exit(9)


signal.signal(signal.SIGALRM, alarm)
signal.alarm(90)

with rasterio.open(tif) as src:
    arr = src.read(1, masked=True).astype("float32").filled(np.nan)
    transform = src.transform
    shape = (src.height, src.width)
print("raster read ok", arr.shape)

step, half = 5.0, 500.0
n_none = 0
import time
t0 = time.time()
for k, (tid, geom) in enumerate(zip(tr["transect_id"], tr.geometry)):
    if k % 100 == 0:
        print(f"  {k}/{len(tr)}  {time.time() - t0:.1f}s", flush=True)
    n = int(geom.length / step)
    dists = np.arange(n + 1) * step - half
    pts = [geom.interpolate(d + half) for d in dists]
    xs = np.array([p.x for p in pts]); ys = np.array([p.y for p in pts])
    rr, cc = rasterio.transform.rowcol(transform, xs, ys)
    prof = np.array([arr[r, c] if (0 <= r < shape[0] and 0 <= c < shape[1])
                     else np.nan for r, c in zip(rr, cc)])
    if np.isnan(prof).all():
        n_none += 1
print("done", len(tr), "transects, all-nan:", n_none, f"{time.time() - t0:.1f}s")
