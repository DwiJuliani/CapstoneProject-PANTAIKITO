"""Render a small preview of the five Drive GeoTIFFs side by side.

Each raster is 493 x 841 with a 30 m pixel (0.0002695 deg). Downsampling by 3
gives a ~164 x 280 preview that fits in a single image.
"""
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image, ImageDraw

D = Path("/tmp/gdrive_tif")
OUT = Path("/tmp/gdrive_preview.png")

names = ["2019", "2020", "2021", "2022", "2023"]
tiles = []
for nm in names:
    with rasterio.open(D / f"data{nm}.tif") as s:
        a = np.dstack([s.read(i) for i in (1, 2, 3)]).astype(np.uint8)
    im = Image.fromarray(a).resize((164, 280), Image.BILINEAR)
    tiles.append((nm, im))

pad = 22
W = len(tiles) * (164 + 6) + 6
H = 280 + pad + 6
canvas = Image.new("RGB", (W, H), (255, 255, 255))
dr = ImageDraw.Draw(canvas)
for i, (nm, im) in enumerate(tiles):
    x = 6 + i * (164 + 6)
    canvas.paste(im, (x, pad))
    dr.text((x + 60, 5), nm, fill=(0, 0, 0))
canvas.save(OUT)
print("wrote", OUT, canvas.size)
