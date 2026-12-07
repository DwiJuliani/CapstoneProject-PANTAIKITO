# Pantaikito — Dashboard Kemunduran Garis Pantai Kota Bengkulu

Kode sumber, dataset, dan pipeline pengolahan data untuk dashboard pemantauan garis
pantai yang dipublikasikan di **https://pantaikito.site/** (mirror:
`https://shoreline.aulrixz.store/`).

Dashboard ini menampilkan pergerakan garis pantai Kota Bengkulu antara 2021 dan 2026:
komposit indeks air dari Landsat 7/8/9 dan Sentinel-2, ekstraksi garis pantai sub-piksel
pada 1.147 transek tegak lurus pantai, laju perubahan setara DSAS (LRR / EPR / NSM / SCE),
perubahan luas per kecamatan, zonasi kerentanan K-Means, konteks gelombang dari
Open-Meteo, serta lapisan tanah WRB dan terrain SRTM yang dirender di peta Leaflet.

## Struktur repository

| folder / file | isi |
|---|---|
| `site/` | build produksi yang disajikan domain: `index.html`, `app-pages.js`, `app-map.js`, `terrain.js`, `terrain-map.js`, `sources.js`, `style.css`, `data.json`, `data.js`, `vendor/`, `terrain/elev.png` |
| `dataset/` | 12 hasil analisis (CSV/JSON) + data dictionary + catatan pipeline |
| `pipeline/` | seluruh tahap Python yang menghasilkan dataset (`step1` … `step45`, builder, verifier) |
| `data_vectors/` | produk vektor: transek, titik garis pantai, garis per tahun, segmen kecamatan |
| `data_ml/` | tabel fitur ML dan keluaran model |
| `data_boundary/` | masukan batas AOI dan administrasi |
| `data_reference/` | masukan garis pantai referensi / validasi |
| `docs/` | catatan teknis pipeline, data dictionary, catatan fitur, audit |
| `admin/` | panel admin Flask opsional untuk mengunggah tahun pengamatan baru |

## Mulai cepat

Menjalankan dashboard yang sudah jadi di komputer sendiri — tidak perlu mengolah data:

```bash
git clone https://github.com/DwiJuliani/CapstoneProject-PANTAIKITO.git
cd pantaikito/site
python3 -m http.server 8080
# buka http://localhost:8080/
```

Situs ini sepenuhnya statis: `index.html` memuat `data.js`, `sources.js`, `terrain.js`
dan folder `vendor/` dari direktori yang sama. Tidak ada proses build, tidak ada kode
sisi server.

Membangun ulang data dashboard dari dataset:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

python3 pipeline/build_dashboard_data.py   # menulis site/data.json + site/data.js
python3 pipeline/build_sources.py          # menulis site/sources.js
python3 pipeline/build_terrain_layers.py   # menulis site/terrain.js (butuh data/terrain/raw)
```

## Pipeline lengkap

Tahap pengambilan data memerlukan project Google Earth Engine. Autentikasi sekali
dengan `earthengine authenticate`, ekspor id project, lalu jalankan tahap berurutan:

```bash
export GEE_PROJECT=id-project-kamu
python3 pipeline/step1_inventory.py        # inventaris scene per tahun
python3 pipeline/step4_water_index.py      # komposit MNDWI/NDWI tahunan (30 m, UTM 30S)
python3 pipeline/step6_rates.py            # garis pantai sub-piksel + laju DSAS
python3 pipeline/build_dashboard_data.py   # data untuk dashboard
```

Dua catatan operasional, karena skrip ditulis untuk mesin penulis:

- sebagian besar tahap membaca/menulis di bawah `/home/ubuntu/bengkulu_shoreline`;
  ubah konstanta `B` (base) di bagian atas tiap skrip sesuai lokasi checkout kamu;
- akses Earth Engine dipusatkan di `pipeline/ee_common.py`. Modul ini membaca
  `GEE_PROJECT` dan, bila ada, `GEE_SA_EMAIL` + `GEE_SA_KEY` untuk service account.
  Jangan pernah meng-commit kredensial.

Panduan langkah demi langkah ada di `USAGE.md` (Inggris) dan
`docs/PANDUAN_PENGGUNAAN.md` (Indonesia).

## Angka kunci

| metrik | nilai |
|---|---|
| transek | 1.147 (930 pantai terbuka + 217 kotak muara) |
| titik garis pantai | 19.900 (9 tahun) |
| scene | 1.593 Landsat 7/8/9 + Sentinel-2 |
| median LRR | −0,177 m/tahun |
| transek tererosi | 779 / 1.147 (67,9 %) |
| perubahan luas (metode sapuan) | abrasi 127,03 ha, akresi 52,09 ha, net −74,94 ha |
| zonasi K-Means | k=4, silhouette 0,4768, 930 transek pesisir |

`dataset/DATA_DICTIONARY.md` mendokumentasikan setiap kolom;
`docs/PIPELINE_TECHNICAL.md` menjelaskan akuisisi dan pengolahan secara rinci.

## Batasan yang diketahui

Fase pasut belum dikoreksi per scene; transek muara mencampur proses sungai dan laut;
galat posisi diperkirakan 11–18 m; model prediksi ditolak saat validasi
(MAE 18,67 m vs baseline 12,72 m). Tidak tersedia ground truth RTK GPS, drone, maupun
batimetri. Daftar lengkap ada di `docs/PIPELINE_TECHNICAL.md`.

## Volume data

Raster berat (komposit tahunan 158 MB, mentah SRTM/SoilGrids 75 MB, ancilary 69 MB,
set vektor penuh 47 MB) tidak disertakan dalam repository ini. `MANIFEST.csv`
mencantumkan checksum untuk setiap file yang dipaketkan.

## Atribusi

Landsat Collection 2 Level-2 (USGS), Sentinel-2 MSIL2A (ESA/Copernicus) melalui Google
Earth Engine; SRTM 30 m (NASA/USGS); SoilGrids 2.0 (ISRIC); reanalisis gelombang
melalui Open-Meteo Marine API (ERA5); poligon air dan batas administrasi OpenStreetMap;
tile basemap oleh Esri dan kontributor OpenStreetMap.
