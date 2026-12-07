# Pipeline Teknis — Dari Citra Satelit ke Layar Dashboard

Dokumen ini menjelaskan rantai lengkap data dashboard `https://shoreline.aulrixz.store/`:
dari query Earth Engine sampai piksel yang dilihat pengunjung. Setiap tahap punya
skrip bernomor di `~/bengkulu_shoreline/`, sehingga bisa dijalankan ulang dan diaudit.

```
Earth Engine (scene)       -> step1_inventory.py        -> data/inventory_scenes.csv
Earth Engine (komposit)    -> step4_water_index.py      -> data/composites/<year>_composite.tif
Raster -> vektor           -> step6_rates.py            -> data/vectors/shorelines.gpkg + rates_100m.csv
Agregasi window 5 tahun    -> step23/24_dashboard_*     -> data/vector/kota5/*.csv|json
Analitik (ML, zona)        -> step33..44                -> data/ml/*.json
Build payload              -> build_dashboard_data.py   -> dashboard_final/data.json (777.596 B)
Render                     -> index.html + app-map.js + app-pages.js
```

---

## Tahap 0 — Prasyarat

- **Kredensial:** Earth Engine service account (bukan login interaktif). Karena
  service account, `getDownloadURL` dipakai bertahap, bukan `Export.image.toDrive`
  batch.
- **Sistem koordinat analisis:** `EPSG:32730` (UTM 30S) — satuan meter, sehingga
  semua laju keluar sebagai m/tahun tanpa konversi derajat.
- **Cakupan:** kotak koordinat `102.21903–102.35189 BT`, `−3.98151..−3.75487 LS`.
  Poligon administratif **tidak** dipakai karena empat sumber poligon saling
  berbeda (1.934–2.204 km²).

## Tahap 1 — Inventaris scene (`step1_inventory.py`)

Untuk setiap tahun, satu `ImageCollection` per sensor difilter `filterBounds(aoi)`
dan `filterDate('YYYY-01-01','YYYY+1-01-01')`:

- `LANDSAT/LT05/C02/T1_L2` (TM), `LANDSAT/LE07/C02/T1_L2` (ETM+)
- `LANDSAT/LC08/C02/T1_L2`, `LANDSAT/LC09/C02/T1_L2` (OLI)
- `COPERNICUS/S2_SR_HARMONIZED` (MSI)

Untuk Landsat dihitung `cloud_pct_aoi` per scene (persentase awan **di dalam AOI**,
bukan `CLOUD_COVER` global) lewat `reduceRegion` pada band `QA_PIXEL`; Sentinel-2
memakai atribut `CLOUDY_PIXEL_PERCENTAGE`. Output: `data/inventory_scenes.csv`
(78 baris scene-level, total **1.593 scene**). Angka inilah yang muncul di tab
Analisis; variasi titik per tahun berasal dari tutupan awan 40–60%, bukan kegagalan
proses.

## Tahap 2 — AOI dan garis acuan (`step2`, `step16`, `step20`)

`step2_aoi_reference.py` mengambil poligon air OpenStreetMap, menggabungkannya, lalu
memakai batasnya sebagai garis pantai acuan (mendekati mean high water). Fungsi
garis ini **hanya validasi dan penentu arah**, bukan sumber angka — angka selalu
dari citra.

`step20_clip_to_city.py` memotong AOI ke batas kota. Di sini muncul catatan yang
dilaporkan di dashboard: luas wilayah hasil klip tidak konsisten antar sumber,
sehingga dashboard memakai bbox dan menyatakannya terbuka.

## Tahap 3 — Transek tegak lurus (`step3_transects.py`)

1. Ambil segmen garis pantai utama (segmen terpanjang dari MultiLineString OSM).
2. Sampling tiap **100 m** sepanjang garis → titik origin.
3. Di setiap origin, hitung azimuth garis (dari titik sebelum/sesudahnya) lalu
   buat garis **tegak lurus** (shore-normal) dengan `HALF_LEN = 500 m` ke arah laut
   dan 200 m ke arah darat.
4. Simpan sebagai `data/vectors/transects_100m.gpkg` (layer `transects`, CRS 32730).

Variasi spasi yang dihasilkan skrip: **50 m** (rapat), **100 m** (dipakai dashboard
dan tabel fitur ML), **250 m** (tabel ringkas). Yang masuk dashboard: **1.147
transek** yang titik tengahnya berada di dalam extent kota.

Nama kecamatan ditempelkan per transek lewat overlay titik tengah dengan batas
kecamatan (`step26/27_segments*`), lalu dibekukan ke
`kotabengkulu_rates_5yr_segmented.csv`. Ini sebabnya filter kecamatan di peta
memakai field `kec` milik transek, bukan kotak lintang — tidak ada transek
tetangga yang ikut.

## Tahap 4 — Komposit indeks air (`step4_water_index.py`)

Satu komposit per tahun, rata-rata seluruh scene lolos mask:

| Sensor | Indeks | Band | Skala |
|---|---|---|---|
| Landsat 5 TM | NDWI | `SR_B2` (green), `SR_B4` (NIR) | ×0,0000275 − 0,2 |
| Landsat 7 ETM+ | NDWI | `SR_B2`, `SR_B4` | ×0,0000275 − 0,2 |
| Landsat 8/9 OLI | MNDWI | `SR_B3` (green), `SR_B6` (SWIR1) | ×0,0000275 − 0,2 |
| Sentinel-2 MSI | MNDWI | `B3` (green), `B11` (SWIR1) | ×0,0001 |

Masking: `QA_PIXEL` bit cloud/shadow untuk Landsat, `SCL` untuk Sentinel-2.
Komposit = `mean` indeks, plus `count` (jumlah observasi bersih per piksel) dan
`stdDev` (keragaman antar scene) — dua band terakhir dipakai untuk menilai
keandalan, bukan untuk klasifikasi.

Unduhan: `getDownloadURL` dengan `scale=30`, `crs=EPSG:32730`, dipotong ke **buffer
2 km** di sekitar transek agar tiap tile < 48 MB (batas API sinkron). Hasil:
`data/composites/<year>_composite.tif`.

Konsekuensi yang harus disebut di presentasi: **NDWI (1996–2018) dan MNDWI
(2021–2026) tidak digabung**. MNDWI menekan bias air-dangkal/turbid, sehingga
waterline kedua keluarga indeks bergeser sistematis; kalau digabung, laju yang
keluar mengikuti panjang interval, bukan proses fisik.

## Tahap 5 — Ekstraksi garis pantai (`step6_rates.py`)

Per tahun, per transek, 1.147 × 9 tahun:

1. **Ambang Otsu** dihitung per citra dari histogram indeks (kelas air = sisi nilai
   tinggi). Tidak ada ambang manual.
2. Transek diproyeksikan ke CRS raster, lalu disampel tiap `step` piksel dari ujung
   laut ke darat → profil 1D nilai indeks.
3. Cari **transisi pertama air → darat** saat berjalan ke darat
   (`water[i-1] and not water[i]`). Ini mengunci garis pantai terluar, bukan garis
   pantai berikutnya di belakang lagoon.
4. **Sub-piksel:** interpolasi linear pada penyeberangan ambang
   `frac = (thr − v0) / (v1 − v0)`, posisi `= dist[idx−1] + frac × step`, lalu
   dikonversi ke meter dengan `m_per_deg_y`.
5. Kalau tidak ada penyeberangan, piksel nodata, atau `idx < 2` → transek ditandai
   kosong untuk tahun itu (tidak diinterpolasi diam-diam).

Output: `dist/shoreline_points.csv` — **19.900 titik** (`year, transect_id, dist_m,
lon, lat`), satu titik per transek per tahun. Ini bahan grafik titik garis pantai
dan pemeriksaan integritas: **4.507 perbandingan posisi, 0 selisih > 0,2 m** antara
posisi titik dan posisi profil.

## Tahap 6 — Laju perubahan (`step6`, `step23`, `step24`)

Untuk setiap transek, empat observasi window `[2021, 2023, 2024, 2026]`:

```
LRR  = slope OLS(posisi ~ tahun)                  [m/tahun]
R²   = 1 − SS_res / SS_tot                        [-]
SE   = sqrt(SS_res/(n−2) / Σ(t−t̄)²)               [m/tahun]
NSM  = y_akhir − y_awal                           [m]
EPR  = NSM / Δtahun                               [m/tahun]
SCE  = max(y) − min(y)                            [m]
```

`n < 3` → transek tidak diberi laju (bukan diisi nol). Transek `1616` hanya punya
tiga posisi (2023, 2024, 2026) sehingga `y2021` kosong tetapi laju tetap dihitung
dari tiga titik.

Klasifikasi arah memakai tanda LRR: **779 mundur (67,9%)**, **368 maju**.
Ringkasan: median **−0,177 m/th**, mean **−0,041 m/th**, P10 −5,78, P90 +5,41.
Selisih median vs mean berasal dari ekor akresi ekstrem di muara.

`ch` per periode (`2021-2023`, `2023-2024`, `2024-2026`, `2021-2026`) dihitung
sebagai selisih posisi, bukan selisih laju.

## Tahap 7 — Luas perubahan (`step30`, `step31`)

Luas disapu per transek: `|Δd| × 100 m` (spasi transek), dijumlahkan menurut tanda
per kecamatan dan total. Hasil: abrasi **127,03 ha**, akresi **52,09 ha**, netto
**−74,94 ha**.

Tiga cara hitung dari berkas yang sama menghasilkan angka berbeda
(netto −74,94 / −66,98 / −35,78 ha); lima dari enam kecamatan cocok persis, selisih
terpusat di Gading Cempaka. Dashboard menampilkan ketiganya dan menyatakan total
luas belum reproducible — ini keputusan integritas, bukan bug yang disembunyikan.

## Tahap 8 — Prediksi dan zonasi (`step33`–`step44`)

**ML satu langkah (`step33`, `step34`).** Fitur LRR/SCE/R²/SE/tahun-ke-tahun,
target posisi tahun berikutnya. Diuji dua rezim: 4 observasi dan seri panjang
9 observasi. Hasil **kalah di semua uji** terhadap baseline persistensi:

- 4 obs: MAE uji 18,67 m vs baseline 12,72 m (RMSE 34,22; bias −2,96; latih 16,00).
- 9 obs: 17,46 vs 12,85; era A 32,38 vs 30,97; era B 18,66 vs 11,70.

Sebabnya terukur: simpangan antar-tahun 11–18 m, tren hanya ~0,2 m/th; derau
melebihi sinyal, ditambah batas piksel 30 m. Karena itu dashboard **tidak** memuat
prediksi, dan halaman kerentanan tetap bisa dibaca sebagai *risk assessment*.

**Zonasi (`step36`, `step39`, `step42`, `step43`).**

1. Ambang coastal: transek muara dikeluarkan bila berjarak ±**948 m** ke darat dari
   garis pantai laut → **217 transek** keluar, sisa **930**.
2. Fitur: LRR, SCE, R² (distandardisasi). K-Means **k=4**, `random_state` tetap,
   silhouette **0,4768**. k=5 memberi 0,4908 tetapi satu cluster hanya 0,6%
   anggota → ditolak karena tidak seimbang.
3. Label: rentan tinggi 225 (24,2%), sedang 266 (28,6%), rendah 385 (41,4%),
   stabil/akresi 54 (5,8%).
4. Validasi eksternal: 14 lokasi Zamdial et al. (2018), Spearman 1,000,
   Pearson 0,772, 10/10 IKP tinggi masuk zona rentan (peluang acak 52,8%).

Efek filter muara yang wajib disebut: setelah 217 transek keluar, mean berubah
−0,041 → **−1,405 m/th** dan proporsi erosi 67,9% → **73,9%**.

## Tahap 9 — Data pendukung (`step8_ancillary.py`)

- Gelombang: `https://marine-api.open-meteo.com/v1/marine` (reanalisis ERA5),
  variabel `wave_height, wave_period, wave_direction, wind_wave_height,
  swell_wave_height`, hourly 1940–sekarang, **tanpa API key**. Titik sampel 20 km
  lepas pantai (di luar surf zone), 5 stasiun.
- Hujan: Open-Meteo Archive (ERA5-Land), hourly.
- Output: `data/ancillary/waves_<stasiun>.csv` + `wave_summary.csv`
  (5 baris, **43.125 jam/stasiun**), dipakai sebagai konteks — bukan masukan LRR.

## Tahap 10 — Build payload (`build_dashboard_data.py`)

Skrip ini membaca CSV/JSON di atas dan menulis dua berkas identik isinya:
`dashboard_final/data.json` dan `dashboard_final/data.js` (`window.DASHBOARD_DATA = …`,
supaya bisa dibuka dari `file://`). Ukuran **777.596 B**.

Struktur payload:

- `meta` — judul, window, CRS, sensor, bbox, `areaRecheck`, `integrity`
- `summary` — n, mean, median, eroding, P10, P90
- `kecamatan[]` — 6 kecamatan + agregat luas
- `periods[]` — tiga pasangan tahun berurutan
- `area` — abrasi/akresi/netto + per kecamatan + tiga metode hitung
- `years`, `pointsPerYear`, `inventory` — ketersediaan data per tahun
- `waves[]` — 5 stasiun
- `vulnerability` — zona, centroid, silhouette, `k_search`, validasi, proyeksi
- `ml` — hasil 4 obs dan 9 obs
- `thesis` — angka skripsi 2019–2023 (proyek terpisah)
- `shorelines` — polyline per tahun (layer garis di peta)
- `transects[]` — 1.147 objek: `id, kec, lat, lon, lrr, epr, nsm, sce, r2, se,
  ys{4 tahun}, ch{4 periode}, zone, coastal`

Tidak ada perhitungan statistik di browser. Yang dihitung di klien hanya hal
presentasional: radius marker, warna kelas, tinggi bar, skala sumbu.

## Tahap 11 — Render di browser

**Pemuatan.** `index.html` memuat `vendor/leaflet.js`, `vendor/chart.umd.js`,
`data.js?v=4`, `app-map.js?v=4`, `app-pages.js?v=4`. `?v=4` adalah cache-buster;
kalau data diubah tanpa menaikkan versi, pengunjung bisa melihat payload lama.

**Peta (`app-map.js`).**

- `L.map(..., {preferCanvas: true})` + `L.canvas({padding: 0.4})` → 1.147 marker
  digambar di satu canvas, bukan 1.147 elemen SVG. Ini yang menjaga tab peta tetap
  responsif di ponsel.
- Basemap Esri World Imagery + layer batas, alternatif OpenStreetMap.
- Garis pantai per tahun: `L.polyline` dari `data.shorelines`, warna per tahun;
  layer histori 1996–2018 dirender abu-abu (visual saja).
- Transek: `L.circleMarker` di `lat/lon`, radius dan warna fungsi metrik terpilih
  (LRR / NSM / EPR / SCE), plus ring putih untuk transek terpilih.
- Drawer detail: profil transek digambar sebagai SVG inline (polyline posisi per
  tahun + garis regresi putus-putus), bukan chart library — supaya ringan.
- Filter: metrik, kecamatan, tahun, sembunyikan muara; semuanya memfilter array
  `transects` di memori, tanpa request ulang.

**Halaman (`app-pages.js`).** Enam tab hash (`#peta`, `#analisis`, `#kecamatan`,
`#kerentanan`, `#pendukung`, `#metode`). Setiap tab adalah fungsi render yang
membangun DOM dari objek data; Chart.js dipakai untuk histogram, tren per periode,
dan bar kecamatan. Sparkline ringkasan digambar manual di `<canvas>` dengan
`devicePixelRatio` agar tidak blur di layar Retina.

**Routing & state.** Tab disimpan di `location.hash`, jadi tautan langsung
`https://shoreline.aulrixz.store/#kerentanan` bisa dibuka saat presentasi.

## Tahap 12 — Jalur tulis (admin)

`admin/app.py` (Flask, origin `capstone-admin:8088`) menyediakan:

- `POST /admin/api/year` — unggah GeoJSON garis pantai tahun baru (EPSG:4326).
  Server memotong garis dengan setiap transek (rumus sama dengan `step6_rates.py`),
  menghitung ulang `ys`, LRR, EPR, NSM, SCE, R², lalu menulis ulang `data.json` +
  `data.js` **secara atomik**.
- `POST /admin/api/transect` — koreksi manual satu transek.
- `GET /admin/api/backups`, restore — setiap tulis membuat backup
  `backups/<epoch>/data.json` lebih dulu, dan setiap aksi masuk audit log.

Konsekuensi operasional: setelah admin dipakai, **jangan** menjalankan
`build_dashboard_data.py` tanpa backup — skrip itu menimpa `data.js` dari CSV lama
dan akan menghapus tahun hasil unggahan.

## Tahap 13 — Penyajian

Nginx menyajikan direktori statis `dashboard_final/` di port 8088, diekspos lewat
Cloudflare Tunnel (`3d9266ea-…`) ke `https://shoreline.aulrixz.store/`. Tidak ada
API runtime: seluruh beban ada di payload 777 KB yang di-cache browser.

---

## Titik rawan saat demo

1. **Cache.** Kalau angka terlihat lama, buka `?cb=<timestamp>` atau hard reload.
2. **Basemap.** Esri imagery butuh internet; kalau mati, peta jadi abu-abu.
   Siapkan tangkapan layar offline untuk tiap tab.
3. **Payload 777 KB.** Di jaringan lambat, tab pertama butuh 1–3 detik; jangan
   klik enam tab beruntun sebelum peta selesai render.
4. **Jangan buka `/admin`** saat layar diproyeksikan.
5. **Angka yang sering salah kutip:** mean −0,041 bukan "rata-rata mundur 4 cm";
   netto luas −74,94 ha bukan angka final yang reproducible; 0,4768 silhouette
   bukan akurasi.

## Verifikasi mandiri (jalankan sendiri)

```bash
cd ~/bengkulu_shoreline
python3 -c "import json;d=json.load(open('dashboard_final/data.json'));\
print(len(d['transects']), d['summary']); print(d['area']['net_ha'])"

python3 -c "import csv;r=list(csv.DictReader(open('data/vector/kota5/\
kotabengkulu_rates_5yr_segmented.csv')));print(len(r), r[0]['LRR_m_yr'])"

# konsistensi 4.507 perbandingan
python3 verify_aligned.py
```