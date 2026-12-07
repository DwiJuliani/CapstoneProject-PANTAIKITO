# Usage guide

Two independent ways to use this repository:

1. **View the dashboard** — serve `site/` as static files. Nothing else needed.
2. **Reproduce the analysis** — run the Earth Engine pipeline, then rebuild the payload.

---

## 1. View the dashboard locally

Requirements: Python 3.8+ (only for the built-in HTTP server), a modern browser.

```bash
git clone https://github.com/DwiJuliani/CapstoneProject-PANTAIKITO.git
cd pantaikito/site
python3 -m http.server 8080
```

Open `http://localhost:8080/`. Do not open `index.html` via `file://` — the browser
will block the `fetch` of `data.json` and the map tiles will not resolve.

Tabs, in order: **Peta**, **Analisis**, **Per Kecamatan**, **Kerentanan**,
**Data Pendukung**, **Sumber Data**, **Metode & Limitasi**.

On the map: pick a metric (LRR / EPR / NSM / SCE), filter by direction
(all / retreat / advance) or by kecamatan, toggle river-mouth transects, and
overlay per-year shoreline lines. Click a transect to open its detail drawer.

## 2. Deploy as a static site

The dashboard is plain HTML/JS. Any static host works (nginx, GitHub Pages,
Cloudflare Pages, S3).

nginx example:

```nginx
server {
    listen 80;
    server_name pantaikito.example;
    root /var/www/pantaikito/site;
    index index.html;
    location / { try_files $uri $uri/ =404; }
}
```

Deploy by copying `site/` to the document root:

```bash
rsync -av --delete site/ user@host:/var/www/pantaikito/site/
```

### GitHub Pages

Push the `site/` contents to the `gh-pages` branch, or point Pages at `/site`:

```bash
git subtree push --prefix site origin gh-pages
```

Then enable Pages for that branch in repository settings.

## 3. Rebuild the dashboard payload from the dataset

Use this after editing anything in `dataset/`, `data_vectors/` or `data_ml/`.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

Then, from the repository root:

```bash
python3 pipeline/build_dashboard_data.py    # -> site/data.json, site/data.js
python3 pipeline/build_sources.py           # -> site/sources.js
python3 pipeline/build_terrain_layers.py    # -> site/terrain.js
```

`build_dashboard_data.py` prints a verification block that compares every measured
value against the number quoted in the thesis, so any drift is visible immediately.

### Path assumption

The scripts were written against the author's working directory. Most of them use:

```python
B = Path("/home/ubuntu/bengkulu_shoreline")
```

Either place the checkout at that path, or edit the base constant at the top of the
script you are running. `grep -rn "/home/ubuntu/" pipeline/` lists all occurrences.

## 4. Run the acquisition pipeline (Google Earth Engine)

Only needed to regenerate the dataset from satellite imagery. This requires:

- a Google account with Earth Engine access (free for research/education);
- the `earthengine-api` package (`pip install -r requirements.txt`);
- a GEE **cloud project** id with the Earth Engine API enabled.

Authenticate once:

```bash
earthengine authenticate          # opens a browser, stores credentials locally
export GEE_PROJECT=your-gee-project-id
```

`pipeline/ee_common.py` reads `GEE_PROJECT`. For unattended runs you can instead
export a service account:

```bash
export GEE_SA_EMAIL=name@project.iam.gserviceaccount.com
export GEE_SA_KEY=/path/to/key.json
```

Never commit that key file.

Stage order:

| stage | script | output |
|---|---|---|
| 1 | `step1_inventory.py` | scene inventory per year, cloud statistics |
| 2 | `step4_water_index.py` | annual MNDWI/NDWI composites, 30 m, EPSG:32730 |
| 3 | `step6_rates.py` | sub-pixel waterline, DSAS rates (LRR/EPR/NSM/SCE) |
| 4 | `step8_ancillary.py` | terrain, soil, wave context |
| 5 | `step10`–`step45` | vectors, kecamatan segments, area sweep, ML zonation |
| 6 | `build_dashboard_data.py` | dashboard payload |

Method summary: annual composites are cloud-masked with `QA_PIXEL` (Landsat) and
`QA60` (Sentinel-2); water/land is separated per transect profile with Otsu
thresholding; the waterline is located at sub-pixel precision. Rates use the four
main observations 2021, 2023, 2024, 2026. The 1996–2018 lines are NDWI-based and are
rendered as visual context only, never merged into the rate series.

## 5. Admin panel (optional)

`admin/app.py` is a small Flask app that serves the static site and adds a
password-protected page for uploading a new observation year.

```bash
pip install flask
python3 admin/app.py
```

On first start it generates two files in the home directory, both mode `600`:

- `~/.bengkulu-admin-secret` — Flask session secret
- `~/.bengkulu-admin-pass` — admin password

Read the password with `cat ~/.bengkulu-admin-pass`. No credential is stored in the
repository; delete both files to rotate them.

## 6. Troubleshooting

| symptom | cause | fix |
|---|---|---|
| map is blank, no tiles | opened via `file://` | serve over HTTP |
| `data is not defined` in console | `data.js` missing | run `build_dashboard_data.py` |
| `EEException: no project found` | `GEE_PROJECT` unset | `export GEE_PROJECT=...` |
| `FileNotFoundError` on `/home/ubuntu/...` | hardcoded base path | edit `B` at the top of the script |
| terrain layer missing | `terrain/elev.png` absent | run `build_terrain_layers.py` |
| `ModuleNotFoundError: ee_common` | running from another directory | run from `pipeline/` or add it to `PYTHONPATH` |

## 7. Data dictionary

`dataset/DATA_DICTIONARY.md` — every column of every CSV.
`docs/PIPELINE_TECHNICAL.md` — acquisition, masking, thresholds, validation.
`MANIFEST.csv` — file inventory with sizes and checksums.
