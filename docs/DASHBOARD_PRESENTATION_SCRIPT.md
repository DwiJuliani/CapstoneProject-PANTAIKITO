# Shoreline Dashboard — Presentation Script

**URL:** https://shoreline.aulrixz.store/
**Title:** Monitoring Kemunduran Garis Pantai Kota Bengkulu 2021–2026
**Scope:** 1,147 transects, 4 observations (2021, 2023, 2024, 2026), bbox 102.21903–102.35189 E / -3.98151..-3.75487 S

---

## 1. One-sentence framing (say this first)

> "Dashboard ini menjawab satu pertanyaan: **seberapa cepat garis pantai Kota Bengkulu mundur, di mana yang paling parah, dan seberapa jauh kita boleh percaya angka itu.** Semua angka di layar dihitung otomatis dari citra satelit — tidak ada yang diketik manual."

Then set the expectation honestly:

> "Yang perlu saya sampaikan di depan: model prediksinya **gagal** mengalahkan baseline. Itu hasil yang saya laporkan apa adanya, dan justru karena itu produk ini berhenti di tempat yang bisa dipertanggungjawabkan: pengukuran dan zonasi kerentanan."

Why this works: the strongest position in a demo is owning the negative result before anyone asks.

---

## 2. What each tab contains (know this cold)

| Tab | Content | Number to quote |
|---|---|---|
| 01 Peta | 1,147 transects on Esri imagery, colored by LRR; filter metric/direction/kecamatan; annual shorelines 1996–2026; profile strip north→south; click a transect for detail | 67.9% retreat |
| 02 Analisis | Rate summary, LRR histogram, per-period change, area change, scene inventory, waterline point counts | median −0.177 m/yr |
| 03 Per Kecamatan | Median rate per kecamatan, statistics table, zone composition; click a row to jump to the map | Teluk Segara −3.195 m/yr |
| 04 Kerentanan | K-Means 4 zones, silhouette search, estuary exclusion audit, external plausibility test, ML negative result, projection | silhouette 0.4768 |
| 05 Data Pendukung | ERA5 wave statistics, thesis 2019–2023 as a separate project | Hs 1.269–1.574 m |
| 06 Metode & Limitasi | 8-step pipeline, formulas, integrity checks, limitations, sources | 4,507 comparisons, 0 mismatches |

---

## 3. Demo walkthrough (≈7 minutes)

### Step 1 — Tab Peta (90 s)
Open the site on `#peta`. Do not touch anything yet; let them read the headline.

Say:
> "Layar ini menampilkan 1.147 transect berjarak 100 meter sepanjang pantai. Warna menunjukkan laju perubahan: merah mundur, biru maju. Headline-nya 68% transect mundur dalam lima tahun."

Then: change **Ukuran** to `Perubahan total 2021→2026`.
> "Kalau saya ganti ukurannya, warna dan skalanya ikut berubah, tapi datanya tetap transect yang sama. Ini bukan gambar statis."

Then: **Arah → Mundur**, and pick a kecamatan.
> "Filter kecamatan memakai nama kecamatan yang menempel di tiap transect, bukan kotak lintang. Jadi tidak ada transect tetangga yang ikut bocor."

Then: click one transect, let the drawer open.
> "Setiap titik bisa dibuka: nilai LRR, EPR, NSM, SCE, R², dan posisi per tahun. Ini yang membedakan dashboard dari peta tematik biasa — angka di balik setiap titik bisa diaudit."

Then: tick **Sembunyikan transect muara**.
> "Transect di kotak muara bisa saya sembunyikan, karena itu bukan garis pantai laut. Saya jelaskan alasannya di tab empat."

### Step 2 — Tab Analisis (90 s)
> "Median −0,177 meter per tahun. Saya sengaja memakai median, bukan rata-rata, karena rata-ratanya −0,041 — hampir nol. Kenapa? Karena segelintir transect di muara punya akresi ekstrem yang menyeret rata-rata. Histogram ini menunjukkan ekor kiri dan ekor kanan sama-sama panjang; nilai tipikal ada di sekitar nol."

Point at **Perubahan antar-observasi**:
> "Rata-rata per periode berayun −6,92, +7,13, −3,13 meter, sementara median hampir tidak bergerak. Artinya selisih dua tahun itu didominasi musim dan pasang surut. Arah jangka panjang harus dibaca dari LRR sepanjang window, bukan dari satu pasangan tahun. Ini kelemahan yang saya nyatakan, bukan saya sembunyikan."

Point at **Perubahan luas**:
> "Abrasi 127,03 hektar, akresi 52,09, netto −74,94 hektar. Tapi saya juga menampilkan dua hitung ulang dari berkas yang sama: −66,98 dan −35,78. Ketiganya saya taruh berdampingan karena total luasnya belum bisa direproduksi persis. Arah dan urutan kecamatan konsisten di ketiganya; angka absolutnya belum. Saya tidak memilih angka yang paling bagus."

### Step 3 — Tab Per Kecamatan (60 s)
> "Enam kecamatan menyentuh laut, diurutkan utara ke selatan. Empat yang utara hampir seluruhnya mundur: Ratu Agung 100%, Muara Bangka Hulu dan Ratu Samban 97,8%, Teluk Segara 93,4%."

> "Teluk Segara paling parah: median −3,195 meter per tahun, netto −27,56 hektar. Gading Cempaka kelihatan positif di rata-rata +1,706, tapi mediannya −0,015. Selisih itu tanda ada kelompok kecil akresi sangat tinggi — dan audit menunjukkan kelompok itu di muara sungai."

Then click a row.
> "Klik barisnya, langsung lompat ke peta dengan filter kecamatan itu aktif."

### Step 4 — Tab Kerentanan (120 s, this is the core)
> "Di sini saya harus jujur soal judul. Judul kami menyebut machine learning untuk prediksi. Saya uji dua pendekatan: empat observasi, lalu sembilan observasi 1996–2026. Hasilnya negatif di semua uji. MAE 18,67 meter melawan baseline persistensi 12,72 meter — model kalah 5,95 meter dari asumsi 'tahun depan sama dengan tahun ini'. Pada seri panjang 17,46 melawan 12,85."

> "Penyebabnya terukur, bukan dugaan: simpangan antar-tahun 11–18 meter, sementara tren yang diukur hanya sekitar 0,2 meter per tahun. Derau pengukuran lebih besar dari sinyalnya. Tidak ada algoritma yang bisa memperbaiki itu — itu batas resolusi sensor 30 meter."

> "Karena itu pemodelan saya arahkan ke hal yang datanya mendukung: pengelompokan tanpa pengawasan. K-Means dengan tiga fitur dari citra — LRR, SCE, R² — menghasilkan empat zona. Silhouette 0,4768. k=5 sebenarnya lebih tinggi 0,4908, tapi melahirkan kelompok berisi 0,6% anggota, jadi saya pilih yang seimbang."

> "Hasilnya: 24,2% transect masuk zona rentan tinggi dengan median −5,53 meter per tahun; 5,8% stabil atau akresi."

> "Saya tidak menyebut ini akurasi. Saya sebut uji kewajaran: 14 lokasi dari Zamdial et al. 2018 punya Indeks Kerentanan Pantai. Sepuluh dari sepuluh lokasi ber-IKP tinggi jatuh di zona rentan kami — peluang acaknya 52,8%. Korelasi peringkat Spearman 1,0. Dengan 14 lokasi, ini bukti arah, bukan presisi."

> "Satu temuan metodologis yang saya anggap paling penting: 217 transect di kotak muara ternyata berada 948 meter ke arah darat dari garis pantai laut, dan mengukur migrasi alur sungai, bukan pantai. Setelah dikeluarkan, rata-rata bergeser dari −0,041 ke −1,405 dan proporsi erosi naik dari 67,9% ke 73,9%. Sebagian besar 'akresi' yang tampak ternyata bukan pantai."

Then point to **Proyeksi**:
> "Proyeksi linear saya tampilkan pitanya, ±37,3 meter untuk 2030. Tapi total luasnya saya tolak: penjumlahannya menghasilkan +18,02 hektar, bertambah lahan, padahal rekam ukur 2021–2026 mundur 74,94 hektar. Proyeksi yang tandanya bertentangan dengan data terukur bukan prakiraan, itu kesalahan."

### Step 5 — Tab Data Pendukung (40 s)
> "Lima stasiun gelombang, 43.125 jam per stasiun dari reanalisis ERA5 tanpa API key. Hs rata-rata naik ke selatan dari 1,269 ke 1,574 meter, maksimum 3,94 meter. Ini konteks penafsiran, bukan masukan perhitungan LRR."

> "Dan ini analisis skripsi 2019–2023: 88,75 hektar abrasi, 105,69 akresi, netto +16,94. Saya taruh terpisah dan saya beri label proyek berbeda, karena satuannya hektar dari klasifikasi biner per piksel, sementara capstone ini meter per tahun dari transect. Dua angka ini tidak boleh dibandingkan langsung."

### Step 6 — Tab Metode (40 s)
> "Delapan tahap pipeline. Rumusnya MNDWI untuk Landsat 8/9 dan Sentinel-2, NDWI untuk Landsat 5/7 — dua keluarga indeks ini menempatkan waterline di posisi berbeda, itu sebabnya histori 1996–2018 hanya jadi lapisan visual dan tidak digabung ke deret laju."

> "Pemeriksaan integritas: 4.507 perbandingan posisi antara berkas laju dan berkas titik, nol selisih di atas 0,2 meter. Nol transect tanpa koordinat. 19.900 titik waterline dari sembilan tahun."

> "Limitasi saya taruh di halaman, bukan di slide terpisah: belum dikoreksi pasang surut, empat observasi, tidak ada validasi lapangan, resolusi 30 meter, prediksi tidak tersedia, uji usability belum dilakukan, dan cakupan memakai kotak studi bukan poligon administratif."

**Closing:**
> "Jadi kesimpulannya tiga: pantai mundur tapi tidak merata, yang paling parah di empat kecamatan utara dengan Teluk Segara di atasnya, dan yang paling penting — kami bisa menunjukkan batas metode kami sendiri dengan angka. Dashboard ini bukan alat yang menjanjikan prediksi; ini alat yang membuat pengukuran bisa diperiksa."

---

## 4. Numbers to memorize

| Item | Value |
|---|---|
| Transects / observations | 1,147 / 2021, 2023, 2024, 2026 |
| Median / mean LRR | −0.177 / −0.041 m/yr |
| Retreating | 779 of 1,147 = 67.9% |
| P10 / P90 | −5.78 / +5.41 m/yr |
| Area 2021→2026 | −127.03 abrasion, +52.09 accretion, net −74.94 ha |
| Worst kecamatan | Teluk Segara, median −3.195, net −27.56 ha |
| Fully retreating | Ratu Agung 100% |
| Coastal transects after estuary exclusion | 930 (217 excluded, 948 m inland) |
| Zones (high/medium/low/stable) | 24.2% / 28.6% / 41.4% / 5.8% |
| Silhouette (k=4) | 0.4768 |
| Plausibility test | Spearman 1.0, Pearson 0.772, 10/10 high-IKP in vulnerable zone |
| ML MAE vs baseline | 18.67 vs 12.72 m (−5.95) |
| Waves | 5 stations, 43,125 h, Hs 1.269–1.574 m, max 3.94 m |
| Integrity | 4,507 comparisons, 0 mismatch, 19,900 points |

Never say: "akurasi 100%", "prediksi 2030", "luas netto pasti −74,94", "setara skripsi".

---

## 5. Expected questions and answers

**"Rata-rata hampir nol tapi 68% mundur — mana yang benar?"**
Keduanya benar dan mengukur hal berbeda. Median menggambarkan transect tipikal; rata-rata ditarik segelintir transect muara dengan akresi puluhan meter. Untuk kebijakan, pakai median dan zona.

**"Kenapa tidak ada prediksi? Judulnya machine learning."**
Karena model kalah dari baseline di semua uji, termasuk setelah observasi ditambah. Melaporkan model yang kalah sebagai Prediksi adalah klaim palsu. ML di sini dipakai untuk pengelompokan kerentanan, dan itu punya metrik sendiri (silhouette + uji kewajaran).

**"Berapa akurasinya?"**
Tidak ada ground truth posisi garis pantai, jadi tidak ada angka akurasi. Yang ada: konsistensi internal (4.507 perbandingan, 0 selisih), dan uji kewajaran eksternal pada 14 lokasi (Spearman 1,0). Itu pemeriksaan kewajaran, bukan akurasi.

**"Kenapa luas netto ada tiga angka?"**
Karena dari berkas laju yang sama, tiga cara hitung menghasilkan −74,94 (berkas area), −66,98 (selisih posisi 2026−2021), dan −35,78 (kolom NSM). Lima dari enam kecamatan cocok persis; perbedaan ada di Gading Cempaka dan jumlah transect. Saya tampilkan ketiganya, tidak memilih yang paling enak dilihat.

**"Kenapa window-nya 2021–2026, bukan 1996?"**
Landsat 5/7 memakai NDWI, Landsat 8/9 dan Sentinel-2 memakai MNDWI. Dua keluarga indeks menempatkan waterline di posisi sistematis berbeda, sehingga penggabungan menghasilkan lonjakan ±20 meter yang mengikuti panjang interval, bukan waktu. Histori tetap ada sebagai lapisan visual.

**"Kenapa tidak pakai poligon administratif?"**
Empat sumber poligon Kota Bengkulu memberi luas 1.934–2.204 km², sementara angka 144,52 km² yang sering dikutip merujuk hal lain. Daripada memilih poligon yang salah, cakupan dinyatakan sebagai kotak koordinat yang bisa diverifikasi.

**"Datanya bisa diperbarui?"**
Bisa. Ada panel admin untuk mengunggah GeoJSON garis pantai tahun baru; sistem menghitung ulang ys, LRR, EPR, NSM, SCE, R², dan menyimpan backup sebelum menulis. Setiap penulisan tercatat di audit log.

**"Untuk siapa dashboard ini?"**
Untuk akademisi/peneliti sebagai alat analisis, dan pengelola data pesisir sebagai dasar prioritas. Bukan sistem peringatan dini — tidak ada pembaruan harian.

---

## 6. Short versions

**3 minutes:** headline 68% → median −0.177 → Teluk Segara −3.195 → kerentanan 24,2% rentan tinggi → "prediksi gagal, dan itu saya laporkan" → satu limitasi (pasang surut).

**10 minutes:** the 7-minute walkthrough plus the questions "kenapa rata-rata nol" and "kenapa luas ada tiga angka" — those two show the most depth per second.

---

## 7. Pre-presentation checklist

1. Open `https://shoreline.aulrixz.store/?cb=<timestamp>` — the cache-buster avoids a stale stylesheet.
2. Confirm the basemap is Esri World Imagery (real coastline visible), not a grey field.
3. Test `#peta` filters once: metric select, direction, kecamatan, hide-estuary.
4. Have the offline copy ready: `~/bengkulu_shoreline/dashboard_final/` served locally, plus `~/Dashboard_Kemunduran_Pantai_Bengkulu.zip`.
5. Do not open `/admin` during the demo; if asked, describe it, don't log in.
6. Never quote a number from memory that is not in section 4.