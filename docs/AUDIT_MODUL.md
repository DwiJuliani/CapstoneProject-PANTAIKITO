# Module Audit — Modul Pengembangan Dashboard GIS Bengkulu

Source document: `Modul_Pengembangan_Dashboard_GIS_Pemantauan_Garis_Pantai_Bengkulu.pdf`
(18 pages, 878 extracted lines, 8 chapters + 3 appendices)

Audit basis: live project files in `/home/ubuntu/bengkulu_shoreline/`
(`dashboard_final/`, `data/`, `DATA_DASHBOARD_SHORELINE/`, `step42_zones_clean.py`).

## 1. Claims verified against project data

| Claim in module | Source of truth | Result |
|---|---|---|
| 1,147 transects analysed | `data.json` summary.n = 1147 | match |
| 217 estuary-box transects excluded | 1147 - 930 | match |
| K-Means fitted on 930 coastal transects | `step42_zones_clean.py` coast rows | match |
| Features LRR, SCE, R2 | `keys = ["lrr","sce","r2"]` | match |
| k=4 chosen, k=5 produces a sliver cluster | `step42_zones_clean.py` min share 5% guard, k=5 min 0.6% | match |
| Net area -74.94 ha (`area_change.json`) | `data.json` | match |
| Net area -66.98 ha from position difference | `data.json` | match |
| Net area -35.78 ha from NSM column | `data.json` | match |
| 20 abrasion hotspots, 58.01 ha | `terrain.js` hotspot records | match |
| 5 accretion hotspots, 10.95 ha | `terrain.js` hotspot records | match |
| AB01 = 12.80 ha, Teluk Segara (largest) | `terrain.js` | match |
| Hotspot threshold 1.5 m contiguous runs | `build_terrain_layers.py:226` | match |
| Mean land elevation 5.93 m | `data.json` terrain | match |
| 27.2% of transects below 5 m | `data.json` terrain | match |
| Soil dominant-class confidence 21.5% | `data.json` terrain | match |
| Forecast MAE 18.67 m vs persistence 12.72 m | project report | match |
| Seven tabs (Peta, Analisis, Per Kecamatan, Kerentanan, Data Pendukung, Sumber Data, Metode & Limitasi) | `index.html` data-tab | match |
| Three periods + total, six coastal districts | `data.json` periods/kecamatan | match |
| File layout (index.html, app-map.js, app-pages.js, terrain-map.js, data.js, terrain.js, sources.js, terrain/elev.png) | `dashboard_final/` | match |

## 2. Defects found

### D1 — Literal `<br/>` rendered inside figures (pages 5 and 9)

The architecture diagram (Gambar 2.1) and the data-flow diagram (Gambar 4.1) print the raw
HTML tag as visible text, e.g.:

- `Pengolahan data<br/>GEE + Python`
- `Penyimpanan statis<br/>GeoJSON / JSON`
- `Penyajian web<br/>Leaflet + Chart.js`
- `Citra satelit<br/>Landsat / Sentinel`, `JSON / GeoJSON<br/>Dashboard`

Cause: the figure labels were authored as HTML strings and exported without parsing the
line-break tag. Fix: strip `<br/>` at export time and render two centred lines per box.

### D2 — Unsupported scene counts (page 9, section 4.1)

Module states: "361, 412, 407, dan 337 scene untuk 2021, 2023, 2024, dan 2026".

Project inventory (`data/inventory_scenes.csv`, years 2021-2026):

| Year | Module | Inventory |
|---|---|---|
| 2021 | 361 | 271 |
| 2023 | 412 | 285 |
| 2024 | 407 | 261 |
| 2026 | 337 | 213 |
| Total (2021-2026, 6 years) | n/a | 1,593 |

The four module numbers appear nowhere in `inventory_scenes.csv`, `data.json`,
`.bab*.json`, or BAB I-IV DOCX. Total 2021-2026 inventory is 1,593 scenes across
78 sensor-year rows, so the 1,517 figure implied by the module cannot be reconciled.
Fix: replace with 271 / 285 / 261 / 213, or state the exact query that produced the
other values and label it as candidate scenes before AOI filtering.

### D3 — Factually wrong sensor justification (page 9, section 4.3)

Module states: "Landsat 5/7 tidak menyediakan kanal SWIR1 yang sesuai untuk MNDWI".

Landsat 5 TM band 5 and Landsat 7 ETM+ band 5 are both SWIR1 (1.55-1.75 um), so MNDWI is
computable on both. The real reason to use NDWI for the 1996-2018 comparison must be
stated from the project method (e.g. collection choice, band scaling, or historical
composite procedure), not attributed to a missing band.

### D4 — Minor: table of contents has no page numbers

Already disclosed in the document itself as "nomor halaman dapat berubah". Not an error,
but a typesetting gap if the module is submitted formally.

## 3. Numbers not verifiable from the repository

- Playwright 1.63.0 / Chromium 153, 20/20 pass, 469 ms ready, 29 ms tab switch,
  36 ms filter change, 13.5 MB JS heap. No stored test artefact reproduces these;
  treat them as report-only claims unless the test log is archived.

## 4. Applied in the rebuilt document (rev1)

Output: `Modul_Pengembangan_Dashboard_GIS_Pemantauan_Garis_Pantai_Bengkulu_rev1.pdf`
(16 pages, A4) plus the editable `.docx`. Built with `/tmp/build_modul.py`.

- D1 fixed: figure labels are real text blocks in shaded table cells, two lines per box,
  arrows between boxes. Verified zero `<br/>` and zero HTML tags in the rendered text layer
  across all 16 pages.
- D2 fixed: section 4.1 now reports the inventory that matches `data/inventory_scenes.csv`
  (271 / 281 / 285 / 261 / 282 / 213 = 1,593 scenes for 2021-2026), with the yearly detail
  moved to a note under the table so the row stays compact.
- D3 fixed: the note now states that Landsat 5 TM and Landsat 7 ETM+ both carry SWIR1
  (1.55-1.75 um) and that the NDWI choice for the historical branch is not documented as a
  band limitation in the report.
- D4 fixed: table of contents uses dot leaders with page numbers measured from the final
  render (verified 4/5/7/9/11/12/13/15/16 against the actual chapter start pages).
- Typography: Arial/Liberation Sans throughout, teal heading system, running header,
  page numbers suppressed on the cover, tables kept unsplit across pages.

## 5. Applied in rev2 (layout polish)

Output: `Modul_Pengembangan_Dashboard_GIS_Pemantauan_Garis_Pantai_Bengkulu_rev2.pdf`
(14 pages, A4) plus the editable `.docx`. Rebuilt with the same
`/tmp/build_modul.py` generator; content, wording and numbers are unchanged
from rev1 except the two items marked below.

Layout changes:

- Cover rebuilt on a grid: teal full-bleed top rule, stacked title hierarchy
  (30/18/18 pt), centred short rule, a three-cell metadata strip
  (Dokumen / Versi / Tanggal) with hairline top and bottom borders, author rows
  aligned on two fixed tab stops (names at 4.3 cm, NIM at 9.9 cm), institution
  block anchored near the bottom. No page number on the cover.
- Running header simplified to one line (document title left, subject right)
  with a hairline rule; footer now carries the project line left and the page
  number right, both aligned to the margin. The default centre/right tab stops
  inherited from the Header/Footer styles were cleared, which is why the page
  number previously sat in the middle of the footer.
- Chapter openers keep the teal badge, 20 pt title and rule, but chapters now
  flow continuously instead of each starting a new page. This removes the four
  near-empty pages in rev1 (13%, 19%, 29%, 38% fill) and keeps every text page
  at 63-94% fill; measured with `pdftotext -bbox`, not by eye.
- Front matter separated: cover (p1), Kata Pengantar (p2), Daftar Isi (p3),
  body from p4, Lampiran on its own page (p14).
- Kata Pengantar signature block moved to a right-aligned block near the foot of
  the page (date + "Tim Pengembang"), consistent with Indonesian report
  convention.
- Daftar Isi restyled: chapter label column at a fixed tab stop, dot leaders,
  right-aligned measured page numbers, a four-cell statistics strip
  (BAB / HALAMAN / TABEL / GAMBAR) and a short "Keterangan" note. Duplicate
  eyebrow removed. All nine page references verified against the render
  (4/5/6/8/9/11/12/13/14).
- Table of contents numbers are generated from the render itself
  (`/tmp/measure_pages.py` -> `/tmp/modul_pages.json`, two-pass stabilisation),
  so they cannot drift from the layout.
- Tables: fixed layout, `cantSplit` rows, repeating header row, zebra rows,
  9 pt body, teal header band. Callouts ("Catatan ...") render as a
  left-ruled box instead of plain paragraphs.
- Appendices A/B/C are now the same heading level; previously A looked like a
  chapter and B/C looked like subsections of it.
- Content fix (small): the callout that read "Catatan Tabel 4.1" now reads
  "Catatan inventaris citra", because no table in the document carries a
  "Tabel 4.1" label and the reference pointed at nothing.
- Typography: body 9.8 pt, line spacing 1.12, 5 pt after paragraphs, Arial /
  Liberation Sans; Courier New for code and directory trees.

Verification performed on rev2:

- `pdftotext -layout`: 0 `<br/>` occurrences, 0 HTML tags.
- Key figures present: 1.147 / 217 / 930 / 58,01 / 10,95 / 12,80 / 5,93 / 1.593.
- Page fill measured with `pdftotext -bbox`: no page below 56% except the
  intentionally airy front matter; no empty pages.
- TOC page numbers compared programmatically against the page each chapter
  badge actually appears on: all nine match.
