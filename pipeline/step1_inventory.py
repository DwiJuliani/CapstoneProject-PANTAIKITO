
"""Shoreline change - Bengkulu City. Stage 1: AOI + Landsat/S2 inventory."""
import sys, json, csv
sys.path.insert(0, '/home/ubuntu/mangrove_tjt/python')
from ee_common import init_ee
import ee

init_ee()
print("EE INIT OK")

# ---- AOI: Kota Bengkulu -----------------------------------------------------
# Bounding box from Fauzi et al. (UMS): 102 14 42 - 102 22 45 E ; 3 43 49 - 4 01 00 S
AOI_BBOX = [102.2350, -4.0300, 102.3900, -3.7200]
aoi = ee.Geometry.Rectangle(AOI_BBOX, proj='EPSG:4326', geodesic=False)
print("AOI area (km2):", round(aoi.area(1).divide(1e6).getInfo(), 2))

# ---- Landsat annual composites ---------------------------------------------
def mask_l89(img):
    qa = img.select('QA_PIXEL')
    clear = qa.bitwiseAnd(0b11111).eq(0).And(qa.bitwiseAnd(0b11 << 14).eq(0))
    sat = img.select('QA_RADSAT').eq(0)
    return img.updateMask(clear.And(sat)).copyProperties(img, img.propertyNames())

def sr_l89(img):
    # Collection 2 L2 scale/offset -> reflectance
    return img.select('SR_B.*').multiply(0.0000275).add(-0.2)\
              .copyProperties(img, img.propertyNames())

def cloud_pct_l89(img):
    n = img.select('QA_PIXEL').bitwiseAnd(0b11111).neq(0)\
           .reduceRegion(ee.Reducer.mean(), aoi, 60, maxPixels=1e8)\
           .getNumber('QA_PIXEL')
    return ee.Number(ee.Algorithms.If(n, n.multiply(100), -1))

def cloud_pct_s2(img):
    return img.select('QA60').bitwiseAnd(0b11).neq(0)\
              .reduceRegion(ee.Reducer.mean(), aoi, 60, maxPixels=1e8)\
              .getNumber('QA60').multiply(100)

rows = []
YEARS = list(range(1988, 2027))
for y in YEARS:
    for coll, tag in (('LANDSAT/LC08/C02/T1_L2','L8'),
                      ('LANDSAT/LC09/C02/T1_L2','L9'),
                      ('LANDSAT/LE07/C02/T1_L2','L7'),
                      ('LANDSAT/LT05/C02/T1_L2','L5')):
        try:
            c = (ee.ImageCollection(coll)
                   .filterBounds(aoi)
                   .filterDate(f'{y}-01-01', f'{y+1}-01-01'))
            n = c.size().getInfo()
        except Exception as e:
            print('ERR', tag, y, str(e)[:80]); continue
        if n == 0: continue
        cp = c.map(lambda im: im.set('cloud_pct_aoi', cloud_pct_l89(im)))
        mean_cloud = round((cp.aggregate_mean('cloud_pct_aoi').getInfo() or -1), 2)
        # least cloudy scene
        best = c.sort('CLOUD_COVER').first()
        rows.append(dict(year=y, sensor=tag, n_scenes=n,
                         mean_cloud_pct=mean_cloud,
                         min_cloud=round((best.get('CLOUD_COVER').getInfo() or -1),2),
                         scene_id=best.get('LANDSAT_PRODUCT_ID').getInfo()))
    # Sentinel-2 SR
    try:
        s2 = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                .filterBounds(aoi).filterDate(f'{y}-01-01', f'{y+1}-01-01'))
        n2 = s2.size().getInfo()
        if n2:
            b2 = s2.sort('CLOUDY_PIXEL_PERCENTAGE').first()
            rows.append(dict(year=y, sensor='S2', n_scenes=n2,
                             mean_cloud_pct=None,
                             min_cloud=round((b2.get('CLOUDY_PIXEL_PERCENTAGE').getInfo() or -1),2),
                             scene_id=b2.get('PRODUCT_ID').getInfo()))
    except Exception as e:
        print('ERR S2', y, str(e)[:80])

with open('/home/ubuntu/bengkulu_shoreline/inventory_scenes.csv','w',newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=['year','sensor','n_scenes','mean_cloud_pct','min_cloud','scene_id'])
    w.writeheader(); w.writerows(rows)
print(f"wrote {len(rows)} rows")
for r in rows:
    if r['year'] >= 2000 and r['sensor'] in ('L8','L9','S2'):
        print(r['year'], r['sensor'], r['n_scenes'], r['min_cloud'])
