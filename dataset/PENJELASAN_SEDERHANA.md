# Penjelasan Sederhana — Cara Kerja Dashboard Garis Pantai

Versi ini untuk audiens yang tidak perlu tahu nama band satelit atau rumus regresi.
Kalau ada yang bertanya "ini datanya dari mana dan bagaimana caranya bisa tahu pantai mundur?",
jawabannya ada di bawah.

---

## Intinya dalam satu paragraf

Kami mengambil foto satelit Kota Bengkulu dari beberapa tahun, memisahkan mana yang air
dan mana yang darat di setiap foto, lalu mengukur jarak antara garis pantai tahun lama
dan tahun baru di 1.147 titik yang tersebar sepanjang pantai. Dari situ kami tahu titik
mana yang mundur, seberapa cepat, dan kecamatan mana yang paling parah.

## Enam langkah, dijelaskan seperti memasak

**1. Mengumpulkan foto.** Satelit mengambil gambar Bumi setiap beberapa hari. Kami ambil
semua gambar Kota Bengkulu tahun 2021, 2023, 2024, dan 2026 dari satelit Landsat dan
Sentinel-2. Totalnya 1.593 gambar.

**2. Menyaring foto yang bersih.** Bengkulu sering berawan. Kalau satu tahun punya 20 gambar,
mungkin hanya 5 yang benar-benar bersih. Gambar berawan dibuang, sisanya digabung menjadi
satu gambar rata-rata per tahun. Karena itu jumlah data tiap tahun tidak sama — bukan
karena prosesnya gagal, tapi karena cuaca.

**3. Memisahkan air dan darat.** Komputer diberi "resep" matematika yang membuat air
terlihat sangat berbeda dari darat pada gambar. Hasilnya gambar hitam-putih: putih untuk
air, hitam untuk darat. Batas antara keduanya itulah garis pantai.

**4. Menarik garis pantai.** Komputer menyusuri gambar sampai menemukan titik di mana
warna air berubah jadi darat, lalu menandainya. Karena gambar satelit terdiri dari kotak
30×30 meter, komputer menghitung titik tengah peralihan itu — bukan menebak ke kotak
terdekat. Hasil akhirnya 19.900 titik garis pantai dari semua tahun.

**5. Mengukur.** Kami pasang 1.147 garis ukur tegak lurus ke pantai, seperti sisir yang
diletakkan menghadap laut, dengan jarak 100 meter antar gigi sisir. Di setiap garis,
kami lihat posisi garis pantai dari tahun ke tahun, lalu hitung berapa meter dia bergeser
per tahun. Itulah angka "mundur 0,18 meter per tahun" yang muncul di dashboard.

**6. Merangkum.** Dari 1.147 angka tadi, kami buat ringkasan: berapa yang mundur, berapa
yang maju, kecamatan mana yang paling cepat, dan berapa hektar yang hilang.

## Arti angka yang muncul di layar

- **1.147 transek** — jumlah titik ukur sepanjang pantai, jaraknya 100 meter satu sama lain.
- **68% mundur** — dari 1.147 titik, 779 titik garis pantainya bergerak ke arah darat.
- **Median −0,177 m/tahun** — titik yang "tipikal" mundur sekitar 18 cm per tahun.
- **Rata-rata −0,041** — hampir nol, karena beberapa titik di muara sungai justru bertambah
  sangat cepat dan menyeret angka rata-rata. Untuk bicara kondisi umum, pakai median.
- **−74,94 hektar** — selisih luas daratan yang hilang dan yang bertambah.
- **Zona rentan tinggi 24,2%** — sekitar seperempat pantai yang paling berbahaya untuk
  dibangun atau dihuni.

## Kenapa dashboard tidak menampilkan ramalan

Kami sudah mencoba membuat model yang memprediksi posisi pantai tahun depan. Hasilnya
justru **lebih buruk** daripada cara sederhana "anggap saja tahun depan sama seperti tahun
ini" (18,67 meter vs 12,72 meter kesalahan rata-rata). Alasannya wajar: perubahan pantai
antar tahun bisa 11–18 meter karena musim dan gelombang, sedangkan tren jangka panjangnya
hanya 0,2 meter per tahun. Derau cuacanya jauh lebih besar daripada sinyalnya.

Jadi kami berhenti di tempat yang bisa dipertanggungjawabkan: mengukur dan memetakan
kerentanan, bukan meramal. Ini kami tulis terbuka di dashboard, bukan disembunyikan.

## Kenapa luasnya ada tiga angka

Tiga cara menjumlahkan dari data yang sama menghasilkan 74,94 / 66,98 / 35,78 hektar.
Lima dari enam kecamatan cocok persis; selisihnya menumpuk di satu kecamatan yang muaranya
berbelit. Kami tampilkan ketiganya dan bilang terus terang bahwa angka total luas belum
bisa dipastikan. Yang sudah pasti dan bisa dipakai: arah perubahan dan peringkat kecamatan.

## Kenapa bukan bentuk wilayah resmi di peta

Kami mencoba memakai batas wilayah Kota Bengkulu, tetapi empat sumber memberi luas yang
berbeda-beda (1.934 sampai 2.204 km²). Daripada memilih salah satu dan terlihat rapi
padahal keliru, kami pakai kotak koordinat dan menyebutkannya.

## Bagaimana data sampai ke layar

Semua perhitungan berat dilakukan sekali di server, bukan di HP pengunjung. Hasilnya
disimpan sebagai satu berkas ringkasan berisi 1.147 titik beserta angkanya. Saat dashboard
dibuka, browser hanya mengambil berkas itu lalu menggambar peta, grafik, dan warna.
Karena itu dashboard tetap ringan dan bisa dibuka di ponsel, dan karena tidak ada
perhitungan saat dibuka, semua orang melihat angka yang persis sama.

## Kalimat siap pakai saat presentasi

> "Dashboard ini menjawab satu pertanyaan: seberapa cepat pantai Bengkulu mundur dan di
> mana yang paling parah. Caranya dengan membandingkan garis pantai dari foto satelit
> tahun 2021 sampai 2026 di 1.147 titik. Hasilnya, sekitar dua pertiga pantai mundur,
> dengan kecepatan tipikal 18 sentimeter per tahun, dan seperempat pantai masuk kategori
> paling rentan. Kami juga mencoba membuat model prediksi, tapi hasilnya kalah dari
> perkiraan sederhana, jadi kami laporkan apa adanya dan fokus pada pengukuran."

## Kalau ditanya "ini akurat?"

> "Kami tidak punya pengukuran lapangan sebagai pembanding, jadi kami tidak mengklaim
> angka akurasi. Yang bisa kami tunjukkan: hasil kami konsisten di 4.507 pemeriksaan
> silang, dan saat dibandingkan dengan 14 lokasi penelitian orang lain, urutan tingkat
> kerentanannya sama persis. Untuk skala 30 meter per piksel, itu batas yang jujur."

## Tiga hal yang jangan diklaim

1. Jangan bilang "akurat 100%" atau memberi angka akurasi apa pun.
2. Jangan bilang dashboard meramalkan kondisi 2030.
3. Jangan bilang luas −74,94 hektar itu angka final tanpa catatan.