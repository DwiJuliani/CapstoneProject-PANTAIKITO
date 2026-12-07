# Data Dashboard Garis Pantai Kota Bengkulu

Paket data ini adalah **seluruh masukan** yang dipakai dashboard
`https://shoreline.aulrixz.store/`. Dashboard tidak menyimpan angka sendiri:
semua nilai dibangkitkan oleh `build_dashboard_data.py` dari berkas di bawah ini.

Window analisis: **2021–2026**, observasi 2021, 2023, 2024, 2026.
Sistem koordinat: **WGS 84 / EPSG:4326**. Jarak transek: **100 m**.
Cakupan: 102.21903–102.35189 BT, −3.98151..−3.75487 LS.

---

## 1. `01_transects_1147.csv` — tabel utama (1.147 baris)

Satu baris = satu transek yang dipakai di peta, tab Analisis, tab Kecamatan, dan tab Kerentanan.

| Kolom | Arti | Satuan |
|---|---|---|
| `id` | ID transek (kunci ke peta dan GeoPackage) | — |
| `kec` | Nama kecamatan pesisir pemilik transek | — |
| `lat`, `lon` | Titik tengah transek | derajat |
| `lrr` | Laju perubahan (regresi linear posisi terhadap waktu) | m/tahun |
| `epr` | End Point Rate | m/tahun |
| `nsm` | Net Shoreline Movement (posisi akhir − awal) | m |
| `sce` | Shoreline Change Envelope (maks − min) | m |
| `r2` | Koefisien determinasi regresi (kualitas kecocokan, **bukan** signifikansi) | — |
| `se` | Galat baku kemiringan LRR | m/tahun |
| `zone` | Hasil K-Means: `Rentan tinggi` / `Rentan sedang` / `Rentan rendah` / `Stabil / akresi` | — |
| `coastal` | `True` = transek pantai, `False` = transek kotak muara (dikeluarkan dari zonasi) | boolean |
| `y2021`, `y2023`, `y2024`, `y2026` | Posisi garis pantai pada empat observasi window utama, relatif terhadap titik awal transek (negatif = ke arah darat) | m |

Catatan: tabel ini hanya memuat empat observasi window 2021–2026. Transek `1616`
(Gading Cempaka) hanya punya tiga posisi (2023, 2024, 2026) sehingga `y2021` kosong.
Posisi tahun 1996, 2001, 2006, 2010, dan 2018 **tidak ada di tabel ini** — semuanya
ada di `02_shoreline_points_1996_2026.csv` sebagai `dist_m` per transek. Tahun
1996–2018 memakai NDWI (Landsat 5/7), 2021–2026 memakai MNDWI (Landsat 8/9 dan
Sentinel-2); keduanya **tidak digabung** dalam satu deret laju.

## 2. `02_shoreline_points_1996_2026.csv` — 19.900 titik (5 kolom)

`year, transect_id, dist_m, lon, lat` — posisi waterline hasil pencarian sub-piksel
untuk setiap transek pada setiap tahun. Ini bahan mentah grafik "Titik garis pantai"
dan sumber pemeriksaan integritas 4.507 perbandingan.

## 3. `03_rates_100m_all_years.csv` — 2.240 baris

Tabel laju versi transek 100 m (seluruh tahun, bukan hanya window 5 tahun).
Kolom sama dengan tabel laju pipeline. Dipakai sebagai pembanding, bukan sumber
angka dashboard 5 tahunan.

## 4. `04_area_change_per_kecamatan.csv` — 6 kecamatan + TOTAL

`kecamatan, n_transects, abrasi_ha, akresi_ha, net_ha`.
Metode: luas sapuan per transek = |d2026 − d2021| × 100 m, dijumlahkan menurut tanda.
Nilai TOTAL: abrasi **127,03 ha**, akresi **52,09 ha**, netto **−74,94 ha**.

Dua hitung ulang dari berkas laju yang sama menghasilkan netto **−66,98 ha**
(selisih posisi 2026−2021) dan **−35,78 ha** (kolom NSM). Ketiganya ditampilkan
di dashboard; total luas belum dapat direproduksi persis.

## 5. `05_summary_periods_waves.json`

Berisi `summary` (n, mean, median, eroding, P10, P90), `periods` (tiga pasangan
tahun berurutan), `waves` (lima stasiun), dan `meta` (judul, window, CRS, sensor,
bbox, `areaRecheck`, `integrity`).

## 6. `06_inventory_scenes.csv` — 78 baris scene

`year, sensor, n_scenes, mean_cloud_pct, min_cloud, scene_id`.
Total **1.593 scene**: Landsat 7/8/9 dan Sentinel-2, 2021–2026.
Variasi jumlah titik per tahun disebabkan tutupan awan 40–60%, bukan kegagalan proses.

## 7. `07_wave_summary.csv` — 5 stasiun

`station, n_hours, hs_mean, hs_p50, hs_p90, hs_p99, hs_max`.
Sumber: Open-Meteo Marine API (reanalisis ERA5), **43.125 jam per stasiun**.
Hs rata-rata 1,269 m (utara) sampai 1,574 m (selatan), maksimum 3,94 m.
Dipakai sebagai konteks penafsiran, **bukan** masukan perhitungan LRR.

## 8. `08_ml_results.json` — model prediksi, hasil negatif

Satu langkah ke depan, 4 observasi: MAE uji **18,67 m** vs baseline persistensi
**12,72 m** (selisih −5,95 m); RMSE 34,22 m; bias −2,96 m; MAE latih 16,00 m.

## 9. `09_ml_long_series.json` — seri panjang 9 observasi

Juga negatif: seluruh seri MAE 17,46 vs baseline 12,85; era A 1996–2018 32,38 vs 30,97;
era B 2021–2026 18,66 vs 11,70. Lebih banyak observasi tidak menolong.

## 10. `10_vulnerability_zones.json` — K-Means

930 transek pantai, 3 fitur (LRR, SCE, R²), k=4, silhouette **0,4768**.
Zona: rentan tinggi 225 (24,2%), rentan sedang 266 (28,6%),
rentan rendah 385 (41,4%), stabil/akresi 54 (5,8%).
217 transek muara dikeluarkan karena berada ±948 m ke arah darat dari garis pantai laut
dan mengukur migrasi alur sungai.

## 11. `11_validation_14_locations.json` — uji kewajaran eksternal

14 lokasi Zamdial et al. (2018), Jurnal Enggano 3(1): 65–80 (Indeks Kerentanan Pantai).
Spearman **1,000**, Pearson **0,772**, 10 dari 10 lokasi IKP tinggi jatuh di zona rentan
(peluang acak 52,8%). Ini pemeriksaan kewajaran, **bukan** akurasi model.

## 12. `12_thesis_2019_2023.json` — proyek terpisah

Analisis skripsi 2019–2023: abrasi 88,75 ha, akresi 105,69 ha, netto +16,94 ha.
Sumber 5 GeoTIFF siap pakai dengan klasifikasi biner per piksel.
**Tidak boleh dibandingkan langsung** dengan angka dashboard (satuan dan metode berbeda).

---

## Yang TIDAK dipakai sebagai sumber angka

- Lima GeoTIFF 2019–2023 milik skripsi: hanya acuan pembanding (lihat `12_`).
- Garis pantai historis 1996–2018: lapisan visual di peta, tidak masuk deret laju
  karena perbedaan keluarga indeks (NDWI vs MNDWI).
- Poligon administratif Kota Bengkulu: tidak dipakai; cakupan memakai kotak
  koordinat karena empat sumber poligon saling berbeda (1.934–2.204 km²).

## Cara membangun ulang

```
cd ~/bengkulu_shoreline
python3 build_dashboard_data.py     # menulis dashboard_final/data.json + data.js
```

**Peringatan:** skrip ini menimpa `data.js`. Jika tahun baru pernah diunggah lewat
panel admin, sumber kebenaran adalah `dashboard_final/data.json` dan skrip ini
jangan dijalankan tanpa backup.