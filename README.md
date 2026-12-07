# Pantaikito — Bengkulu City shoreline change dashboard

Source code, dataset and processing pipeline for the shoreline-monitoring dashboard
published at **https://pantaikito.site/** (mirror: `https://shoreline.aulrixz.store/`).

The dashboard shows how the coastline of Kota Bengkulu moved between 2021 and 2026:
Landsat 5/7/8/9 and Sentinel-2 water-index composites, sub-pixel shoreline extraction
on 1,147 shore-normal transects, DSAS-equivalent change rates (LRR / EPR / NSM / SCE),
per-kecamatan area change, K-Means vulnerability zonation, wave context from Open-Meteo,
and WRB soil + SRTM terrain layers rendered on a Leaflet map.

## Repository layout

| path | content |
|---|---|
| `site/` | production build served by the domain: `index.html`, `app-pages.js`, `app-map.js`, `terrain.js`, `terrain-map.js`, `sources.js`, `style.css`, `data.json`, `data.js`, `vendor/`, `terrain/elev.png` |
| `dataset/` | 12 analysis outputs (CSV/JSON) + data dictionary + pipeline notes |
| `pipeline/` | every Python stage that produced the dataset (`step1` … `step45`, builders, verifiers) |
| `data_vectors/` | vector products: transects, shoreline points, per-year lines, kecamatan segments |
| `data_ml/` | ML feature tables and model outputs |
| `data_boundary/` | AOI and administrative boundary inputs |
| `data_reference/` | reference coastline / validation inputs |
| `docs/` | pipeline technical note, data dictionary, feature notes, audit |
| `admin/` | optional Flask admin panel for uploading a new observation year |

## Quick start

Run the published dashboard locally — no data processing required:

```bash
git clone https://github.com/auli4hafidzah-hue/pantaikito.git
cd pantaikito/site
python3 -m http.server 8080
# open http://localhost:8080/
```

The site is fully static: `index.html` loads `data.js`, `sources.js`, `terrain.js`
and `vendor/` from the same directory. No build step, no server-side code.

Rebuild the dashboard payload from the dataset:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

python3 pipeline/build_dashboard_data.py   # writes site/data.json + site/data.js
python3 pipeline/build_sources.py          # writes site/sources.js
python3 pipeline/build_terrain_layers.py   # writes site/terrain.js (needs data/terrain/raw)
```

## Full pipeline

The acquisition stages need a Google Earth Engine project. Authenticate once with
`earthengine authenticate`, export the project id, then run the stages in order:

```bash
export GEE_PROJECT=your-gee-project-id
python3 pipeline/step1_inventory.py        # scene inventory per year
python3 pipeline/step4_water_index.py      # annual MNDWI/NDWI composites (30 m, UTM 30S)
python3 pipeline/step6_rates.py            # sub-pixel waterline + DSAS rates
python3 pipeline/build_dashboard_data.py   # dashboard payload
```

Two operational notes, because the scripts were written for the author's machine:

- most stages read/write under `/home/ubuntu/bengkulu_shoreline`; change the `B`
  (base) constant at the top of each script to your own checkout path;
- Earth Engine access is centralised in `pipeline/ee_common.py`. It reads
  `GEE_PROJECT` and, optionally, `GEE_SA_EMAIL` + `GEE_SA_KEY` for a service account.
  Do not commit credentials.

See `USAGE.md` for the full walkthrough and `docs/PANDUAN_PENGGUNAAN.md` for the
Indonesian version.

## Numbers

| metric | value |
|---|---|
| transects | 1,147 (930 open coast + 217 river-mouth boxes) |
| shoreline points | 19,900 (9 years) |
| scenes | 1,593 Landsat 7/8/9 + Sentinel-2 |
| median LRR | −0.177 m/yr |
| eroding transects | 779 / 1,147 (67.9 %) |
| area change (sweep method) | abrasion 127.03 ha, accretion 52.09 ha, net −74.94 ha |
| K-Means zonation | k=4, silhouette 0.4768, 930 coastal transects |

`dataset/DATA_DICTIONARY.md` documents every column;
`docs/PIPELINE_TECHNICAL.md` documents acquisition and processing in detail.

## Known limitations

Tide phase is not corrected per scene; river-mouth transects mix fluvial and marine
processes; positional error is estimated at 11–18 m; predictive modelling was
rejected on validation (MAE 18.67 m vs 12.72 m baseline). No RTK GPS, drone or
bathymetric ground truth was available. Full list in `docs/PIPELINE_TECHNICAL.md`.

## Data volume

Heavy rasters (158 MB annual composites, 75 MB SRTM/SoilGrids raw, 69 MB ancillary,
47 MB full vector set) are not in this repository. `MANIFEST.csv` lists checksums for
every packaged file.

## Attribution

Landsat Collection 2 Level-2 (USGS), Sentinel-2 MSIL2A (ESA/Copernicus) via Google
Earth Engine; SRTM 30 m (NASA/USGS); SoilGrids 2.0 (ISRIC); wave reanalysis via
Open-Meteo Marine API (ERA5); OSM water polygons and administrative boundary;
basemap tiles by Esri and OpenStreetMap contributors.
