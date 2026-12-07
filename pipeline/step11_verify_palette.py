"""Verify the two class colours found in the layout PNG against the rasters.

The layout PNG carries the author's own colour ramp:
    Daratan (land)  = rgb(137, 252, 0)   bright green
    Air     (water) = rgb( 33, 150, 243) material blue

The raster exports do not contain those exact values, so each raster pixel is
assigned to the NEAREST ramp colour and the residual distance is reported.
A clean bimodal separation (most pixels close to one of the two colours, few in
between) means the classification is unambiguous. A large ambiguous band means
it is not, and the result must not be used.
"""
import json
from pathlib import Path

import numpy as np
import rasterio

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
D = Path("/tmp/gdrive_tif")

LAND = np.array([137, 252, 0], dtype=float)      # Daratan, from the legend
WATER = np.array([33, 150, 243], dtype=float)    # Air, from the legend
YEARS = ["2019", "2020", "2021", "2022", "2023"]

out = {}
for y in YEARS:
    f = D / f"data{y}.tif"
    with rasterio.open(f) as s:
        a = np.dstack([s.read(i) for i in (1, 2, 3)]).astype(float)
    px = a.reshape(-1, 3)
    d_land = np.linalg.norm(px - LAND, axis=1)
    d_water = np.linalg.norm(px - WATER, axis=1)
    is_water = d_water < d_land
    margin = np.abs(d_land - d_water)
    amb = ((margin < 100) & (np.minimum(d_land, d_water) > 120)).mean()

    n_land = int((~is_water).sum())
    n_water = int(is_water.sum())
    out[y] = {
        "water_pct": round(float(is_water.mean() * 100), 2),
        "n_water": n_water, "n_land": n_land,
        "median_dist_water_px": round(float(np.median(d_water[is_water])), 1),
        "median_dist_land_px": round(float(np.median(d_land[~is_water])), 1),
        "ambiguous_pct": round(float(amb * 100), 2),
    }
    print(f"{y}: water {out[y]['water_pct']:5.2f}%  "
          f"med dist water {out[y]['median_dist_water_px']:6.1f}  "
          f"land {out[y]['median_dist_land_px']:6.1f}  "
          f"ambiguous {out[y]['ambiguous_pct']:5.2f}%")

(ROOT / "data" / "palette_verify.json").write_text(json.dumps(out, indent=2))
print("\nwrote data/palette_verify.json")
