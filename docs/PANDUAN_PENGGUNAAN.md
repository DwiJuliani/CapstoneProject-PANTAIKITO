# Panduan Penggunaan — Pantaikito

Panduan singkat berbahasa Indonesia untuk menjalankan dan memakai repository ini.
Versi teknis lengkap (Inggris) ada di `USAGE.md`.

## Isi repository

| folder | isi |
|---|---|
| `site/` | website siap pakai (yang tampil di pantaikito.site) |
| `dataset/` | 12 hasil analisis (CSV/JSON) + data dictionary |
| `pipeline/` | seluruh skrip Python pengolah data (step1 … step45) |
| `data_vectors/` | vektor: transect, titik garis pantai, garis per tahun |
| `data_ml/` | tabel fitur dan hasil model ML |
| `data_boundary/` | batas AOI dan administrasi |
| `data_reference/` | data referensi dan validasi |
| `docs/` | catatan teknis, data dictionary, audit |
| `admin/` | panel admin Flask opsional (upload tahun pengamatan baru) |

## 1. Melihat website di komputer sendiri

Butuh Python 3 saja (untuk server statis bawaan).

```bash
git clone https://github.com/DwiJuliani/CapstoneProject-PANTAIKITO.git
cd pantaikito/site
python3 -m http.server 8080
```

Buka `http://localhost:8080/` di browser.

Jangan buka `index.html` dengan klik dua kali (protokol `file://`) — peta akan kosong
karena browser memblokir pembacaan `data.json`.

Tab yang tersedia: Peta, Analisis, Per Kecamatan, Kerentanan, Data Pendukung,
Sumber Data, Metode & Limitasi.

Di tab Peta: pilih ukuran (LRR / EPR / NSM / SCE), filter arah (mundur/maju),
filter kecamatan, sembunyikan transect muara, dan tampilkan garis pantai per tahun.
Klik satu transect untuk melihat detailnya.

## 2. Menaruh website di server

Website ini murni HTML/JS, tidak butuh database.

```bash
rsync -av --delete site/ user@server:/var/www/pantaikito/site/
```

Contoh konfigurasi nginx:

```nginx
server {
    listen 80;
    server_name domain-kamu.com;
    root /var/www/pantaikito/site;
    index index.html;
    location / { try_files $uri $uri/ =404; }
}
```

Untuk GitHub Pages: aktifkan Pages pada branch `gh-pages`, atau arahkan ke folder
`/site` di branch `main`.

## 3. Membangun ulang data dashboard

Dilakukan kalau ada perubahan di `dataset/`, `data_vectors/`, atau `data_ml/`.

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt

python3 pipeline/build_dashboard_data.py   # menghasilkan site/data.json + data.js
python3 pipeline/build_sources.py          # menghasilkan site/sources.js
python3 pipeline/build_terrain_layers.py   # menghasilkan site/terrain.js
```

Skrip ini mencetak blok verifikasi: nilai hasil hitung dibandingkan dengan angka yang
dikutip di BAB III, jadi kalau ada selisih langsung terlihat.

Catatan: sebagian skrip memakai path tetap `/home/ubuntu/bengkulu_shoreline`.
Ubah konstanta `B` di bagian atas skrip, atau taruh folder proyek di path tersebut.
Cek semua kemunculannya dengan `grep -rn "/home/ubuntu/" pipeline/`.

## 4. Menjalankan pipeline pengambilan data (Google Earth Engine)

Hanya perlu kalau ingin mengolah ulang citra satelit dari nol.

Prasyarat:

- akun Google dengan akses Earth Engine;
- paket `earthengine-api` (sudah ada di `requirements.txt`);
- project id Google Cloud dengan Earth Engine API aktif.

Autentikasi sekali saja:

```bash
earthengine authenticate
export GEE_PROJECT=project-id-kamu
```

Untuk jalan otomatis (tanpa browser) bisa pakai service account:

```bash
export GEE_SA_EMAIL=nama@project.iam.gserviceaccount.com
export GEE_SA_KEY=/path/ke/key.json
```

File key jangan pernah di-commit ke repository.

Urutan tahap:

| tahap | skrip | hasil |
|---|---|---|
| 1 | `step1_inventory.py` | inventaris scene per tahun |
| 2 | `step4_water_index.py` | komposit MNDWI/NDWI tahunan, 30 m |
| 3 | `step6_rates.py` | garis pantai sub-piksel + laju DSAS |
| 4 | `step8_ancillary.py` | terrain, tanah, gelombang |
| 5 | `step10`–`step45` | vektor, segmen kecamatan, luas, zonasi ML |
| 6 | `build_dashboard_data.py` | data untuk dashboard |

## 5. Panel admin (opsional)

```bash
pip install flask
python3 admin/app.py
```

Saat pertama dijalankan, dua file dibuat di home directory dengan mode `600`:

- `~/.bengkulu-admin-secret` — secret sesi Flask
- `~/.bengkulu-admin-pass` — password admin

Lihat password dengan `cat ~/.bengkulu-admin-pass`. Tidak ada kredensial yang
disimpan di repository. Hapus kedua file untuk membuat password baru.

## 6. Kalau ada masalah

| gejala | penyebab | solusi |
|---|---|---|
| peta kosong | dibuka lewat `file://` | jalankan lewat `http.server` |
| `data is not defined` | `data.js` tidak ada | jalankan `build_dashboard_data.py` |
| `EEException: no project found` | `GEE_PROJECT` belum di-set | `export GEE_PROJECT=...` |
| `FileNotFoundError /home/ubuntu/...` | path tetap di skrip | ubah konstanta `B` |
| layer terrain tidak muncul | `terrain/elev.png` hilang | jalankan `build_terrain_layers.py` |
| `ModuleNotFoundError: ee_common` | dijalankan dari folder lain | jalankan dari `pipeline/` |

## 7. Batasan data

Pasut belum dikoreksi per scene; transect muara mencampur proses sungai dan laut;
galat posisi 11–18 m; model prediksi ditolak saat validasi (MAE 18,67 m vs baseline
12,72 m); belum ada data lapangan RTK GPS, drone, atau batimetri.
Rincian ada di `docs/PIPELINE_TECHNICAL.md`.
