# Audit Kepatuhan BAB I–IV terhadap Panduan Laporan Capstone 2 v.2025

Sumber acuan: `Panduan-Laporan-Capstone-2-V.2025 (1).docx` (13.140 karakter, diekstrak langsung dari file).
Objek audit: 4 file di `/home/ubuntu/bengkulu_shoreline/`.
Metode: pembacaan struktur paragraf, tabel, caption, dan atribut OOXML (`word/styles.xml`, `word/theme/theme1.xml`, `sectPr`) — bukan pembacaan visual.

## 1. Terpenuhi

| Butir panduan | Bukti terukur |
|---|---|
| BAB I 1.1 Latar Belakang wajib memuat 4 hal | 4 sub-bab ada: masalah/penyebab, kesesuaian tema, validitas masalah, solusi yang ditawarkan |
| BAB I 1.2–1.5 | Rumusan, Batasan, Tujuan, Manfaat lengkap |
| Tabel BAB I bernomor & dirujuk | 4 tabel, caption Tabel 1.1–1.4 |
| BAB II 2.1 tiga kegiatan wajib | gathering, analysis, daftar kebutuhan — semua ada |
| BAB II 2.2 perancangan | arsitektur, alur sistem, user flow, information architecture, ERD, wireframe |
| BAB III 3.1 tahapan + gambar | Gambar 3.1 tahapan dan realisasi |
| BAB III 3.2 timeline | Tabel 3.1 memuat aktivitas, penanggung jawab, bobot, rentang minggu; Gambar 3.2 Gantt + kurva S |
| BAB III 3.4 enam jenis pengujian | unit, fungsional, kinerja, kompatibilitas, usability, keamanan — keenam sub-bab ada |
| BAB IV | kesimpulan + daftar pustaka 9 entri format APA |
| Format BAB I/III/IV | A4 21,0 × 29,7 cm; margin 3,0/2,5/2,5/2,5 cm; Times New Roman 12 pt; spasi 1,5 |

## 2. Tidak terpenuhi

### 2.1 BAB II menyimpang dari format wajib (paling terlihat saat digabung)
- Ukuran halaman: **Letter 21,59 × 27,94 cm**, bukan A4.
- Margin: **2,54 / 2,54 / 3,17 / 3,17 cm**, bukan 3,0 kiri dan 2,5 atas/bawah/kanan.
- Font: `docDefaults` memakai `minorHAnsi` → theme **Cambria 11 pt**, bukan Times New Roman 12 pt.
- Spasi: `w:line="276"` → **1,15**, bukan 1,5.

BAB I, III, IV sudah benar. Hanya BAB II yang menyimpang.

### 2.2 BAB II: 15 tabel, 0 caption, 0 rujukan
- `len(doc.tables)` = 15; paragraf berawalan `Tabel \d` = **0**.
- Tidak ada satu pun kalimat yang merujuk "Tabel 2.x" di dalam teks.
- Konsekuensi: DAFTAR TABEL tidak dapat dibangun untuk BAB II, dan tabel tidak dapat dilacak pembaca.

### 2.3 BAB III 3.4.5 dan 3.4.6 tanpa bukti tabular
Panduan: setiap pengujian disertai tabel atau grafik cara pengujian dan hasil.
- 3.4.1 unit → Tabel 3.9
- 3.4.2 fungsional → Tabel 3.10
- 3.4.3 kinerja → Tabel 3.11
- 3.4.4 kompatibilitas → Tabel 3.12
- 3.4.5 usability → **tidak ada tabel**
- 3.4.6 keamanan → **tidak ada tabel**

### 2.4 Duplikasi isi BAB II ke BAB III
| BAB II | BAB III | Isi identik |
|---|---|---|
| T12 | T7 | MAE 18,67 vs baseline 12,72; selisih −5,95 |
| T14 | T8 | 225/266/385/54 transect; median −5,532 / −0,334 / −0,027 / +5,643 |
| T15 | — | validasi Spearman 1,0 dan Pearson 0,772 — ini hasil, tempatnya BAB III 3.3 |

BAB II seharusnya berhenti di rancangan; angka hasil dipindah ke BAB III.

### 2.5 Inkonsistensi pemisah desimal
- BAB II: `17.46`, `24.2%`, `-5.532`, `0.772` (titik)
- BAB III: `18,67`, `24,2`, `-5,532`, `0,77` (koma)
- BAB I: campuran (`19.900` sebagai ribuan, `127,03` sebagai desimal)

Harus seragam: titik untuk ribuan, koma untuk desimal.

### 2.6 Daftar pustaka belum final
- Entri Zamdial dkk. masih placeholder: `[Judul artikel dilengkapi dari pengelola referensi kelompok]`.

### 2.7 Front matter belum ada sama sekali
Halaman judul, halaman pengesahan, kata pengantar, daftar isi, daftar tabel, daftar gambar, daftar istilah (opsional).

## 3. Catatan
Angka BAB I Tabel 1.2 sudah diverifikasi terhadap berkas sumber: `dist/shoreline_points.csv`, `data/vector/kota5/`, `data/ml/zones_clean.json`, `data/ancillary/wave_summary.csv` — semuanya ada.
Konsistensi transect: 1.147 total − 217 dalam kotak muara = 930, cocok dengan 225+266+385+54 pada T14/T8.
