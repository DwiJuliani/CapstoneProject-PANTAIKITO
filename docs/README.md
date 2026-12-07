# Bengkulu City shoreline change - data package

Capstone support package for: *Development of a GIS-Based Dashboard Using
Machine Learning for Monitoring and Predicting Shoreline Change in Bengkulu
Province* (G1A024046, G1A024048, G1A024084).

**Scope of this package: DATA ONLY.** No model, no dashboard, no site deploy.
The point is to unblock the data stage.

Everything is reproducible from the scripts in this directory. Every number in
`AUDIT.md` is labelled TERUKUR (measured here) or SUMBER EKSTERNAL (quoted from
a paper and not verified).

## What is in here

| path | content | status |
|---|---|---|
| `step1_inventory.py` | Landsat 5/7/8/9 + Sentinel-2 scene count and least-cloudy scene per year, 1988-2026 | done, `data/inventory_scenes.csv` |
| `step2_aoi_reference.py` | OSM water polygons clipped to the AOI, reference coastline | done |
| `step3_transects.py` | alongshore axis + shore-normal transects at 50/100/250 m | done |
| `step4_water_index.py` | annual MNDWI composites + Otsu water classification | to run |
| `step5_shoreline.py` | sub-pixel shoreline position per transect per year | to run |
| `step6_rates.py` | DSAS-equivalent NSM / EPR / SCE / LRR per transect | to run |
| `step7_features.py` | ML feature table (position, rate, season, cumulative exposure) | to run |
| `audit.py` | regenerates `AUDIT.md` | runnable |

## Data sources

1. **Landsat 5 TM / 7 ETM+ / 8 OLI / 9 OLI-2 Collection 2 Level 2** -
   `LANDSAT/LT05|LE07|LC08|LC09/C02/T1_L2`, via Earth Engine. Archive to 1984
   for TM, so the 2006-2015 window used by Syukhriani et al. (2017) is fully
   reproducible with the same sensor family.
2. **Sentinel-2 MSI Level-2A** - `COPERNICUS/S2_SR_HARMONIZED` on the same
   harmonics grid, 10 m, 2017 onward. Used to densify the post-2015 record and
   to give a cross-sensor agreement check.
3. **OSM water polygons** (`osmdata.openstreetmap.de/download/water-polygons-split-4326.zip`,
   905 MB) - the reference land/sea boundary in this package. Used to build the
   alongshore axis and transects, and available as an independent shoreline for
   validation. It is *not* used as a training label.
4. **Published comparison values** - Syukhriani et al. (2017) and Kurniawati et
   al. (2016); see section 3 of `AUDIT.md`.

## AOI

Kota Bengkulu, Sumatra. The administration sits at 102.2447-102.3792 E,
3.7303-4.0167 S; the coastline inside this package runs 102.192-102.322 E,
-3.9995 to -3.6400 N, open to the Indian Ocean. Administrative boundaries from
BIG are not included yet (see open items).

## Data gaps and how to handle them (read before submitting)

1. **Tidal phase.** Shoreline position from a satellite image is the waterline
   at that instant, not mean high water. Bengkulu is mixed-diurnal with a
   several-decimetre tidal range (station data in the literature: ~0.6-0.85 m).
   With a 0.5-1.5 % beach slope this is tens of metres of horizontal error -
   larger than the signal being measured. Fix before publishing numbers:
   (a) sort candidate scenes by acquisition time against a tidal prediction and
   keep only scenes within the same tidal window each year; and/or
   (b) correct each measured position by h_measured / tan(slope) using a
   published tidal record. This package does not yet do either.
2. **Cloud.** The AOI is on the wet west coast. Mean cloud cover per scene is
   40-60 % for most years (see the inventory table). Use annual compositing on
   the water index, then Otsu, not single-scene thresholding.
3. **Sensor mix.** Landsat 7 after 2003 has the SLC-off striping; TM has no
   SWIR and therefore no MNDWI (use NDWI with green/NIR instead). Prefer L5/L7
   pre-1999, L8/L9 or S2 for the modern period, and state which sensor produced
   each shoreline.
4. **No field validation.** Agreement with published rates is not validation -
   both may share the same bias. At minimum, chase the highest-resolution
   imagery available for Bengkulu (CNES/Airbus, Maxar basemaps via a tile
   endpoint) for two or three dates and digitise a short stretch by hand.

## Local install

```
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python pypdf      # already used
# Earth Engine + geospatial stack (see mangrove_env for a known-good set)
```

Earth Engine runs with the existing service account key and project:
`GEE_PROJECT=core-craft-509312-m6 GEE_SA_KEY=<path>/ee-mangrove.json`.

The OSM water-polygon shapefile (905 MB download, 2 GB unpacked) was used once
to derive `data/reference/bengkulu_coastline_osm.geojson` and then deleted -
re-download it from `osmdata.openstreetmap.de/download/water-polygons-split-4326.zip`
if the coastline needs to be rebuilt.

## Results, 5-year window (2021-2026)

`rates_100m.csv` - 2,240 transects. Full write-up in `data/summary_5y.md`.

- Mean LRR **-1.36 m/yr**, median -0.28 m/yr
- **74.2 %** of transects eroding, 25.8 % accreting
- 787 transects eroding faster than -2 m/yr; 181 accreting faster than +2 m/yr
- Worst single stretch -40 m/yr near -3.7500, 102.2558
- Fastest accretion around -3.8965, 102.2961 (a cluster of nine 100 m cells)

Sign convention: negative LRR = landward (erosion). These are waterline
positions from annual composites, **not** corrected to mean high water - see
the Data gaps section before quoting any of it.
