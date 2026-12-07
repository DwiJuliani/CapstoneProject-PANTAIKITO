"""STAGE 2 - annual water index composites for the Bengkulu City AOI.

Strategy: one annual composite per hydrological year rather than single scenes,
because the AOI carries 40-60% mean cloud cover and a single least-cloudy scene
still fails most years.

  Landsat 5/7 -> NDWI  (green/NIR; TM/ETM+ have no SWIR-based MNDWI at L2 in
                        a form that is stable across the archive break)
  Landsat 8/9, Sentinel-2 -> MNDWI (green/SWIR1)

Output per year: a 3-band GeoTIFF written straight into the workspace
  data/composites/<year>_<sensor>_<index>.tif
     band 1 = water index
     band 2 = observation count (QA-weighted clear count)
     band 3 = index standard deviation across clear observations

The index composites are exported via Earth Engine getDownloadURL in tiles, the
same path verified in the mangrove project (the service account is not
EE-registered, so toDrive/toAsset are unavailable).

Tiles are requested over the coastline strip only (a 2 km buffer around the
transects), keeping each tile under the 48 MB of the synchronous download API.
"""
import argparse
import sys
import time
import zipfile
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path("/home/ubuntu/mangrove_tjt/python")))
from ee_common import init_ee  # noqa: E402
import ee  # noqa: E402
import requests  # noqa: E402

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data" / "composites"
OUT.mkdir(parents=True, exist_ok=True)

AOI = None  # set after ee.Initialize


def _aoi():
    global AOI
    if AOI is None:
        # City AOI, generous box; the strip narrows it to the coast later.
        AOI = ee.Geometry.Rectangle([102.15, -4.06, 102.40, -3.62],
                                    proj="EPSG:4326", geodesic=False)
    return AOI

# --- masking ----------------------------------------------------------------
def mask_l89(img):
    qa = img.select("QA_PIXEL")
    clear = qa.bitwiseAnd(0b11111).eq(0).And(qa.bitwiseAnd(0b11 << 14).eq(0))
    return img.updateMask(clear).copyProperties(img, img.propertyNames())


def mask_l57(img):
    """Collection 2 L2 QA_PIXEL for TM/ETM+ uses the same bit layout."""
    return mask_l89(img)


def mask_s2(img):
    qa = img.select("QA60")
    m = qa.bitwiseAnd(0b11).eq(0)
    return img.updateMask(m).copyProperties(img, img.propertyNames())


def mndwi_sr(img):
    img = img.select(["SR_B3", "SR_B6"]).multiply(0.0000275).add(-0.2)
    return img.normalizedDifference(["SR_B3", "SR_B6"]).rename("mndwi")


def ndwi_l5(img):
    # TM: SR_B2 green, SR_B4 NIR
    img = img.select(["SR_B2", "SR_B4"]).multiply(0.0000275).add(-0.2)
    return img.normalizedDifference(["SR_B2", "SR_B4"]).rename("ndwi")


def ndwi_l7(img):
    img = img.select(["SR_B2", "SR_B4"]).multiply(0.0000275).add(-0.2)
    return img.normalizedDifference(["SR_B2", "SR_B4"]).rename("ndwi")


def mndwi_s2(img):
    img = img.select(["B3", "B11"]).multiply(0.0001)
    return img.normalizedDifference(["B3", "B11"]).rename("mndwi")


def composite(coll, band):
    """Mean / count / stdDev of a normalised-difference band over clear obs."""
    idx = coll.select([band])
    return ee.Image.cat([
        idx.mean().rename("index"),
        idx.count().rename("n_obs"),
        idx.reduce(ee.Reducer.stdDev()).rename("index_sd"),
    ])


ARCHIVE = {           # valid year range per mission (EE archive dates)
    "L5": (1984, 2013),
    "L7": (1999, 2024),
    "L8": (2013, 2030),
    "L9": (2021, 2030),
    "S2": (2015, 2030),
}

SOURCES = {
    "L5": ("LANDSAT/LT05/C02/T1_L2", mask_l57, ndwi_l5),
    "L7": ("LANDSAT/LE07/C02/T1_L2", mask_l57, ndwi_l7),
    "L8": ("LANDSAT/LC08/C02/T1_L2", mask_l89, mndwi_sr),
    "L9": ("LANDSAT/LC09/C02/T1_L2", mask_l89, mndwi_sr),
    "S2": ("COPERNICUS/S2_SR_HARMONIZED", mask_s2, mndwi_s2),
}


def build(year: int, sensors: list[str]):
    imgs = []
    for s in sensors:
        coll_id, mask, idxfn = SOURCES[s]
        # TM/ETM+ collections only exist before their decommission dates and
        # are not queried for modern years; skip silently instead of a round trip
        ymin, ymax = ARCHIVE[s]
        if not (ymin <= year <= ymax):
            continue
        c = (ee.ImageCollection(coll_id)
             .filterBounds(_aoi())
             .filterDate(f"{year}-01-01", f"{year + 1}-01-01")
             .map(mask))
        n = c.size().getInfo()
        if n == 0:
            print(f"  {s}: no scenes")
            continue
        c = c.map(idxfn)                      # -> single-band index collection
        band = c.first().bandNames().getInfo()[0]
        imgs.append(composite(c, band))
        print(f"  {s}: {n} scenes, band {band}")
    if not imgs:
        raise SystemExit(f"no data for {year}")
    return imgs[0] if len(imgs) == 1 else ee.ImageCollection(imgs).mosaic()


def download(img, name, scale, region):
    url = img.getDownloadURL({
        "name": name,
        "scale": scale,
        "region": region,
        "format": "GEO_TIFF",
        "filePerBand": False,
    })
    for attempt in range(1, 6):
        r = requests.get(url, timeout=900)
        magic = r.content[:4]
        if r.status_code == 200 and (magic == b"PK\x03\x04" or magic == b"MM\x00*"):
            break
        # 503 (transient) or an HTTP 400 body returned in place of the archive
        msg = r.text[:300].replace("\n", " ")
        print(f"    attempt {attempt}: http {r.status_code} {msg}")
        time.sleep(15 * attempt)
    else:
        raise SystemExit(f"download failed for {name}")

    dest = OUT / name
    if magic == b"PK\x03\x04":
        dest = dest.with_suffix(".tif")
        zf = zipfile.ZipFile(BytesIO(r.content))
        dest.write_bytes(zf.read(zf.namelist()[0]))
    else:
        # EE returns a bare GeoTIFF when the request fits in one band file
        dest = dest.with_suffix(".tif")
        dest.write_bytes(r.content)
    print(f"  -> {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--sensors", default="L8,L9,S2")
    ap.add_argument("--scale", type=int, default=30)
    args = ap.parse_args()

    init_ee()
    print(f"year {args.year}:")
    img = build(args.year, args.sensors.split(","))
    download(img, f"{args.year}_composite", args.scale, _aoi())
