# Penjelasan Fitur Dashboard — Versi Bahasa Sehari-hari

Dashboard punya enam halaman. Anggap saja seperti enam lembar laporan yang saling
terhubung: lembar pertama menunjukkan **di mana** masalahnya, lembar berikutnya
menjelaskan **seberapa besar**, **kecamatan mana**, **seberapa berbahaya**, **apa
pemicunya**, dan **bagaimana cara memperolehnya**.

---

## 01 Peta — "Di mana pantainya mundur?"

Ini halaman pembuka. Yang pertama terlihat adalah satu kalimat besar berisi kesimpulan:
sekitar dua pertiga pantai mundur, dengan kecepatan tipikal 18 sentimeter per tahun.

Di peta ada 1.147 titik kecil sepanjang pantai. Warnanya menunjukkan kondisi tiap titik:
merah tua berarti mundur cepat, biru berarti justru bertambah. Titik-titik ini bukan
gambar hiasan — kalau diklik, muncul keterangan lengkap titik itu: berapa meter bergeser,
berapa kecepatannya, dan posisinya tiap tahun.

**Kontrol di panel kiri, dan gunanya:**

- **Ukuran** — memilih mau dilihat apa. Bisa kecepatan rata-rata per tahun (pilihan
  paling aman untuk bicara tren), atau total pergeseran 2021→2026 (lebih mudah
  dibayangkan orang awam: "lima tahun mundur sekian meter"). Ada juga pergeseran per
  dua tahun, tapi ini lebih dipengaruhi musim, jadi jangan dipakai untuk menyimpulkan.
- **Arah** — menyaring hanya titik yang mundur, atau hanya yang maju. Berguna saat
  ditanya "yang maju di mana?".
- **Kecamatan** — menyaring satu kecamatan. Peta langsung menyorot wilayah itu saja.
- **Sembunyikan transect muara** — menyembunyikan titik-titik di mulut sungai. Titik ini
  sebenarnya mengukur gerakan alur sungai, bukan pantai, dan kalau ikut dihitung membuat
  angka rata-rata menyesatkan.
- **Garis pantai tahunan** — menampilkan garis pantai hasil deteksi satelit per tahun.
  Garis 1996–2018 digambar putus-putus dan diberi warna abu, karena hanya untuk melihat
  sejarah, bukan untuk dihitung.
- **Strip di bawah peta** — grafik memanjang dari utara ke selatan. Sekali lihat langsung
  kelihatan bagian mana yang merah menyala dan bagian mana yang biru. Ini yang paling
  sering membuat orang di ruangan langsung paham.

**Kalimat saat membuka:** "Setiap titik adalah satu lokasi ukur, jaraknya 100 meter.
Merah berarti pantai bergerak ke darat, biru berarti bertambah. Klik satu titik untuk
melihat riwayatnya."

## 02 Analisis — "Seberapa besar, dan apakah angkanya masuk akal?"

Halaman ini menjawab pertanyaan yang biasanya muncul setelah melihat peta: memangnya
berapa?

- **Ringkasan atas** — jumlah titik, angka tengah (median), jumlah yang mundur, dan
  sebaran nilai terendah–tertinggi.
- **Histogram** — sebaran kecepatan perubahan. Gunanya menunjukkan bahwa sebagian besar
  titik mengumpul di sekitar nol, dan hanya sedikit yang ekstrem. Ini menjelaskan kenapa
  rata-rata dan angka tengah bisa berbeda jauh.
- **Per periode** — perubahan pada 2021→2023, 2023→2024, dan 2024→2026. Tujuannya jujur:
  memperlihatkan bahwa selisih antar dua tahun bisa berlawanan arah, karena musim dan
  pasang surut. Arah jangka panjang tetap dibaca dari garis tren.
- **Luas** — berapa hektar yang hilang dan bertambah. Di sini juga ditampilkan bahwa
  tiga cara menghitung memberi angka berbeda, dan itu dinyatakan terbuka.
- **Jumlah gambar per tahun** — memperlihatkan bahwa tiap tahun jumlah citra bersih
  tidak sama (2.078 sampai 2.312 titik). Ini menjawab pertanyaan "kok jumlah titik
  tiap tahun berbeda?" — jawabannya cuaca, bukan proses yang gagal.
- **Pemeriksaan silang** — 4.507 pembandingan posisi dengan nol selisih. Gunanya
  meyakinkan bahwa angka di peta benar-benar berasal dari data yang sama.

## 03 Per Kecamatan — "Siapa yang paling parah?"

Enam kecamatan pesisir dibandingkan berdampingan: jumlah titik, angka tengah, luas
hilang, luas bertambah, dan persentase titik yang mundur.

Gunanya untuk menentukan prioritas. Urutannya cukup tegas: empat kecamatan di utara
hampir seluruh pantainya mundur, sementara satu kecamatan di selatan justru punya titik
yang bertambah karena endapan sungai.

Satu baris bisa diklik, dan peta langsung terbuka dengan filter kecamatan itu aktif.
Ini bagian yang paling praktis untuk pengambil keputusan: bukan "pantai Bengkulu mundur",
tapi "pantai di kecamatan ini mundur, sekian hektar, prioritas pertama".

## 04 Kerentanan — "Mana yang paling berbahaya?"

Halaman ini bukan mengukur, tapi mengelompokkan. Tiga hal yang dipakai: seberapa cepat
mundur, seberapa besar rentang perubahannya, dan seberapa rapi polanya. Dari situ titik
dibagi menjadi empat kelompok:

- **Rentan tinggi** — mundur cepat dan pola konsisten, sekitar seperempat pantai.
- **Rentan sedang** — mundur, tapi tidak secepat kelompok pertama.
- **Rentan rendah** — perubahan kecil.
- **Stabil atau bertambah** — justru tumbuh.

Ada juga grafik kecil yang menunjukkan alasan memilih empat kelompok, bukan lima:
kelompok kelima hanya berisi segelintir titik, jadi tidak adil disebut satu kelas
tersendiri.

Bagian prediksi ditampilkan dengan sengaja: pita perkiraan sampai 2030, **dan** catatan
bahwa model prediksinya kalah dari perkiraan sederhana. Ini bukan kelemahan yang
disembunyikan, tapi alasan kenapa halaman ini berhenti di "peta kerentanan" dan tidak
mengklaim angka masa depan.

Terakhir ada uji pembanding dengan 14 lokasi penelitian lain. Hasilnya: urutan tingkat
kerentanannya sama persis, dan semua lokasi yang dinilai paling rentan oleh penelitian
tersebut masuk ke kelompok rentan di dashboard. Ini bukan uji akurasi, tapi bukti bahwa
hasilnya tidak asal.

## 05 Data Pendukung — "Apa yang membuat pantai bergerak?"

Dua hal:

- **Gelombang** — tinggi gelombang rata-rata di lima titik lepas pantai, dari data
  reanalisis cuaca, puluhan ribu jam pengamatan. Rata-rata 1,3–1,6 meter, puncak
  mendekati 4 meter. Gunanya memberi konteks: pantai Bengkulu menghadap gelombang yang
  tidak kecil.
- **Perbandingan dengan penelitian sebelumnya** — angka dari studi 2019–2023
  ditampilkan berdampingan, dengan catatan tegas bahwa itu pekerjaan terpisah dan
  tidak bisa dibandingkan langsung. Ini menjawab pertanyaan "kok beda dengan skripsi
  yang lama?" tanpa harus berdebat.

## 06 Metode & Limitasi — "Bagaimana caranya, dan apa batasnya?"

Halaman ini untuk yang bertanya "datanya dari mana?". Isinya delapan langkah pengolahan,
dari mengambil citra satelit sampai menghasilkan angka, ditulis singkat.

Yang lebih penting ada di bagian bawah: daftar batasan. Resolusi gambar 30 meter, hanya
empat tahun pengamatan, belum ada koreksi pasang surut, belum ada pengukuran lapangan.
Semua disebutkan. Halaman ini yang membuat dashboard bisa dipertanggungjawabkan: bukan
karena tidak punya kelemahan, tapi karena kelemahannya diketahui dan ditulis.

---

## Kalau waktunya cuma dua menit

Buka **Peta**, sebut satu kalimat kesimpulan, geser kursor ke strip merah-biru di bawah
peta, lalu klik satu titik dan tunjukkan riwayatnya. Setelah itu lompat ke
**Per Kecamatan**, sebut kecamatan paling parah dan luasnya. Selesai. Sisanya hanya
dibuka kalau ada pertanyaan.

## Tiga hal yang paling sering ditanya, jawaban singkatnya

**"Kenapa ada titik biru?"** — Di mulut sungai, sedimen yang dibawa sungai justru
menambah daratan. Itu nyata, bukan kesalahan.

**"Kenapa rata-ratanya hampir nol padahal banyak yang merah?"** — Karena beberapa titik
biru di muara bertambah sangat cepat. Untuk kondisi umum, pakai angka tengah, bukan
rata-rata.

**"Kenapa tidak ada ramalan 2030?"** — Sudah dicoba, hasilnya lebih buruk daripada
menganggap kondisi tahun depan sama dengan tahun ini. Kami pilih melaporkan itu
daripada menampilkan ramalan yang tidak bisa dipertanggungjawabkan.