"""Build the KML / GeoJSON / CSV bundles for the team.

Everything here reads from files already produced by the pipeline - no value is
typed in by hand.

Outputs (dist/):
  <year>_shoreline.geojson          one per year, WGS84, ready to drag into QGIS
  <year>_shoreline.kml              same, for Google Earth
  all_shorelines.geojson            every year in one file, with a `year` field
  transects.geojson                 the 100 m sampling lines
  rates_100m.csv                    <- copied, the rate table
  rates_100m.geojson                rate table as points, for the dashboard
  metadata.json                     CRS, units, sign convention, sources
"""
import csv
import json
import shutil
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)

RATE_CSV = ROOT / "rates_100m.csv"
SHORELINES = ROOT / "data" / "vectors" / "shorelines.gpkg"
TRANSECTS = ROOT / "data" / "vectors" / "transects_100m.gpkg"

# ---- 1. rates -> points -----------------------------------------------------
rates = pd.read_csv(RATE_CSV)
tr = gpd.read_file(TRANSECTS)
mid = tr.geometry.interpolate(0.5, normalized=True)
pts = gpd.GeoDataFrame(
    {"transect_id": tr["transect_id"]},
    geometry=mid, crs=tr.crs).to_crs(4326)

r = rates.merge(pts, on="transect_id", how="left")
r = gpd.GeoDataFrame(r.drop(columns=["ys"]), geometry="geometry", crs=4326)
r["lon"] = r.geometry.x
r["lat"] = r.geometry.y
r.to_file(DIST / "rates_100m.geojson", driver="GeoJSON")
print("rates_100m.geojson:", len(r))

# ---- 2. shorelines ----------------------------------------------------------
sl = gpd.read_file(SHORELINES)
# buffer the points a little so a hover/click target is usable in a viewer
sl_ll = sl.to_crs(4326)
years = sorted(int(y) for y in sl_ll["year"].unique())
for y in years:
    sub = sl_ll[sl_ll["year"] == y]
    sub.to_file(DIST / f"{y}_shoreline.geojson", driver="GeoJSON")
    try:
        sub.to_file(DIST / f"{y}_shoreline.kml", driver="KML")
    except Exception as e:
        print("  kml skipped", y, type(e).__name__)
    print(f"  {y}: {len(sub)} points")

all_sl = sl_ll.assign(geometry=sl_ll.geometry)
all_sl.to_file(DIST / "all_shorelines.geojson", driver="GeoJSON")
print("all_shorelines.geojson:", len(all_sl))

# ---- 3. transects -----------------------------------------------------------
tr.to_crs(4326).to_file(DIST / "transects.geojson", driver="GeoJSON")
print("transects.geojson:", len(tr))

# ---- 4. plain CSV copies ----------------------------------------------------
shutil.copy(RATE_CSV, DIST / "rates_100m.csv")

long = sl_ll.assign(lon=sl_ll.geometry.x, lat=sl_ll.geometry.y)[
    ["year", "transect_id", "dist_m", "lon", "lat"]]
long.to_csv(DIST / "shoreline_points.csv", index=False)
print("shoreline_points.csv:", len(long))

# ---- 5. metadata ------------------------------------------------------------
meta = {
    "project": "Shoreline change, Kota Bengkulu",
    "crs_working": "EPSG:32730 (UTM 30S, metres) - all distances are metres",
    "crs_delivery": "EPSG:4326 (WGS84) in this folder",
    "years": years,
    "focus_window": [2021, 2026],
    "source_imagery": {
        "Landsat 5/7": "LANDSAT/LT05|LE07/C02/T1_L2, NDWI green/NIR",
        "Landsat 8/9": "LANDSAT/LC08|LC09/C02/T1_L2, MNDWI green/SWIR1",
        "Sentinel-2": "COPERNICUS/S2_SR_HARMONIZED, MNDWI B3/B11",
    },
    "method": [
        "annual composite of the water index over cloud-masked scenes",
        "Otsu threshold per year composite",
        "shore-normal transects every 100 m, 500 m seaward / 500 m landward",
        "sub-pixel shoreline position by linear interpolation across the threshold",
        "NSM/EPR/SCE/LRR per transect (DSAS definitions)",
    ],
    "sign_convention": {
        "LRR_negative": "erosion, shoreline moved landward",
        "LRR_positive": "accretion, shoreline moved seaward",
        "dist_m": "signed distance along the transect from its origin",
    },
    "known_limitations": [
        "waterline positions are not corrected to mean high water (tide phase "
        "not removed)",
        "the 2021-2026 rate uses four observations, so r2 is a fit quality and "
        "not a significance test",
        "dist_m is a position, not a rate; rates are in rates_100m.csv",
        "no field survey validation",
    ],
    "reference_values_not_measured_here": {
        "mean_abrasion_area_2006_2015": "19.41 ha/yr (Syukhriani et al. 2017)",
        "mean_abrasion_displacement_rate": "1.97 m/yr (same)",
        "mean_accretion_2001_2016": "3.6 m/yr (Kurniawati et al. 2016)",
    },
    "files": {},
}
for f in sorted(DIST.iterdir()):
    meta["files"][f.name] = {"bytes": f.stat().st_size}
(DIST / "metadata.json").write_text(json.dumps(meta, indent=2))
print("\nwrote", DIST / "metadata.json")
for f in sorted(DIST.iterdir()):
    print(f"  {f.name:32s} {f.stat().st_size / 1024:8.1f} KB")
