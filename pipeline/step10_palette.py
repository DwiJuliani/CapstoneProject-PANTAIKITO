"""Derive the class palette of the Drive rasters empirically.

Approach without guessing:
  1. Load the official label image (Layout Map Klasifikasi FixBgt2.png) and read
     the legend swatches - the legend defines the colours the author used.
  2. Match the legend colours against the colour histogram of data2023.tif.
  3. Report the overlap; a colour present in BOTH the legend and the raster is
     an identified class colour.

Output: palette_match.json + a printed table. Nothing is assumed: if a legend
colour has no matching raster pixels, say so.
"""
import json
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
import rasterio

Image.MAX_IMAGE_PIXELS = None

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
PNG = Path("/tmp/gdrive_imgs/layout_klasifikasi.png")
TIF = Path("/tmp/gdrive_tif/data2023.tif")
OUT = ROOT / "data" / "palette_match.json"


def raster_histogram(path: Path, step: int = 3):
    with rasterio.open(path) as s:
        r = s.read(1).astype(np.int16)
        g = s.read(2).astype(np.int16)
        b = s.read(3).astype(np.int16)
    flat = np.stack([r.ravel(), g.ravel(), b.ravel()], axis=1)[::step]
    cnt = Counter(map(tuple, flat))
    return cnt, flat


def legend_swatches(path: Path):
    """Find saturated blocks of colour in the PNG legend strip."""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    # the legend sits along the bottom band of each panel row; scan the whole
    # image and keep colours that occupy a compact block (not photo texture)
    a = np.array(im.resize((w // 6, h // 6), Image.BILINEAR))
    cnt = Counter(map(tuple, a.reshape(-1, 3)[::5]))
    total = sum(cnt.values())
    out = []
    for c, n in cnt.most_common(60):
        r, g, b = c
        mx, mn = max(c), min(c)
        sat = (mx - mn) / mx if mx else 0
        if n / total > 0.0008 and sat > 0.25:
            out.append({"rgb": list(map(int, c)), "share_pct": round(n / total * 100, 3)})
    return out


def main():
    print("reading legend from", PNG.name)
    pal = legend_swatches(PNG)
    print(f"legend candidate colours: {len(pal)}")
    for p in pal[:20]:
        print("   ", p["rgb"], f"{p['share_pct']}%")

    print("\nreading raster histogram from", TIF.name)
    hist, flat = raster_histogram(TIF)
    print(f"unique colours in raster: {len(hist)}")

    print("\nmatching legend colours against raster colours (exact):")
    matched = []
    for p in pal:
        key = tuple(p["rgb"])
        if key in hist:
            matched.append({**p, "raster_px": hist[key]})
            print(f"   EXACT  {p['rgb']}  raster px {hist[key]}")
    if not matched:
        print("   no exact match - colours differ between the PNG export and the")
        print("   raster (different colour management / resampling)")

    OUT.write_text(json.dumps({"legend": pal, "exact_matches": matched,
                               "raster_unique_colours": len(hist)}, indent=2))
    print("\nwrote", OUT)


if __name__ == "__main__":
    main()
