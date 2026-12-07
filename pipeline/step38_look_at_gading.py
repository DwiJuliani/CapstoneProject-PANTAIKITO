"""Re-render the audit area with a correct contrast stretch.

First attempt produced flat colour blocks because the percentile stretch was
computed over the whole 3-band stack at once, so a bright band (likely the NIR
or SWIR channel sitting in the stack) dominated and everything else collapsed.
Fix: stretch each band independently, and report the actual pixel statistics so
the result can be judged rather than assumed.
"""
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import from_bounds
from PIL import Image, ImageDraw

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
OUT = ROOT / "data/ml/audit"
OUT.mkdir(parents=True, exist_ok=True)

LON0, LON1 = 102.2750, 102.3100
LAT0, LAT1 = -3.9300, -3.8750

print("=== statistik tiap kanal untuk area audit ===")
for year in (2021, 2026):
    p = ROOT / f"data/composites/{year}_composite.tif"
    with rasterio.open(p) as src:
        win = from_bounds(LON0, LAT0, LON1, LAT1, src.transform)
        arr = src.read(window=win)
        print(f"{year}: bands={src.count} dtype={src.dtypes[0]} shape={arr.shape}")
        for b in range(arr.shape[0]):
            band = arr[b]
            print(f"   band{b}: min={band.min():7.1f} p2={np.percentile(band,2):7.1f} "
                  f"p50={np.percentile(band,50):7.1f} "
                  f"p98={np.percentile(band,98):7.1f} max={band.max():7.1f}")

print("\n=== render dengan stretch per kanal ===")
tiles = []
for year in (2021, 2026):
    p = ROOT / f"data/composites/{year}_composite.tif"
    with rasterio.open(p) as src:
        win = from_bounds(LON0, LAT0, LON1, LAT1, src.transform)
        arr = src.read(window=win)
    bands = []
    for b in range(min(3, arr.shape[0])):
        band = arr[b].astype(np.float32)
        lo, hi = np.percentile(band, 2), np.percentile(band, 98)
        if hi <= lo:
            lo, hi = band.min(), max(band.max(), band.min() + 1)
        bands.append(np.clip((band - lo) / (hi - lo), 0, 1))
    img = np.stack(bands, axis=-1)
    rgb = Image.fromarray((img * 255).astype(np.uint8))
    rgb = rgb.resize((700, 600), Image.LANCZOS)
    d = ImageDraw.Draw(rgb)
    d.rectangle([0, 0, 130, 26], fill=(0, 0, 0))
    d.text((8, 7), f"{year}", fill=(255, 255, 255))
    tiles.append(rgb)
    rgb.save(OUT / f"gading_{year}_fix.png")
    uniq = len(np.unique((img * 255).astype(np.uint8).reshape(-1, 3), axis=0))
    print(f"  {year}: {uniq} warna unik  -> {OUT / f'gading_{year}_fix.png'}")

canvas = Image.new("RGB", (1420, 640), "white")
canvas.paste(tiles[0], (0, 20))
canvas.paste(tiles[1], (720, 20))
d = ImageDraw.Draw(canvas)
d.text((8, 4), "Gading Cempaka: 2021 (kiri) vs 2026 (kanan)", fill=(0, 0, 0))
canvas.save(OUT / "gading_2021_vs_2026_fix.png")
print("\ngabungan:", OUT / "gading_2021_vs_2026_fix.png")
