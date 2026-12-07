"""Add the source-data section that was missing from BAB 2.

Every value comes from this project's own files, verified by
gather_sources.py / wave_summary.csv / data.generated.ts. Nothing is invented:
if a figure is not backed by a file, it is not written here.
"""
import json
from pathlib import Path

p = Path("/home/ubuntu/bengkulu_shoreline/bab2_spec.json")
spec = json.loads(p.read_text())
blocks = spec["blocks"]

# ---------------------------------------------------------------- insert point
idx = None
for i, b in enumerate(blocks):
    if b.get("type") == "heading" and "Analisis Ketersediaan" in b.get("text", ""):
        idx = i
        break
if idx is None:
    raise SystemExit("bagian (c) tidak ditemukan")

new = [
    {"type": "paragraph", "style": "BodyID", "text":
     "Sumber data yang digunakan pada Capstone Project ini seluruhnya bersifat "
     "terbuka dan dapat diakses tanpa biaya. Pemilihan sumber terbuka dilakukan "
     "secara sengaja agar proses pengolahan dapat direproduksi oleh pihak lain "
     "dan agar sistem tidak bergantung pada kredensial berbayar yang berpotensi "
     "menghambat keberlangsungan penggunaan. Tabel berikut memuat rincian "
     "sumber data beserta perannya dalam proses pengolahan."},

    {"type": "table", "style": "Table Grid",
     "header": ["Sumber Data", "Jenis", "Rincian Teknis", "Peran dalam Pengolahan"],
     "rows": [
       ["Google Earth Engine Data Catalog \u2014 Landsat 5 TM, Landsat 7 ETM+, "
        "Landsat 8 OLI, Landsat 9 OLI-2",
        "Citra satelit optik",
        "Resolusi spasial 30 m; resolusi temporal 16 hari; seri time-series "
        "surface reflectance; tersedia sejak 1984",
        "Sumber utama ekstraksi posisi garis pantai pada seluruh tahun "
        "pengamatan (1996\u20132026)"],
       ["Google Earth Engine Data Catalog \u2014 Sentinel-2 MSI (Level-2A)",
        "Citra satelit optik",
        "Resolusi spasial 10 m pada kanal tampak; resolusi temporal 5 hari "
        "(kombinasi dua satelit); tersedia sejak 2015",
        "Menambah jumlah observasi bebas awan pada periode terkini dan "
        "memperkuat komposit tahunan 2021\u20132026"],
       ["Open-Meteo Marine API (berbasis reanalisis ERA5)",
        "Data lingkungan",
        "Tinggi gelombang laut signifikan; lima titik stasiun pada koordinat "
        "102,10 BT dengan lintang \u22123,66 s.d. \u22124,00 LS; total 43.125 jam "
        "pengamatan per stasiun; 60 bulan data bulanan",
        "Konteks lingkungan yang menjelaskan variasi temporal energi gelombang "
        "terhadap proses abrasi"],
       ["Batas administratif wilayah kajian",
        "Data vektor referensi",
        "Rentang koordinat 102,21903\u2013102,35189 BT dan \u22123,98151 s.d. "
        "\u22123,75487 LS",
        "Menetapkan cakupan wilayah analisis dan dasar penamaan segmen pantai"],
       ["Peta dasar citra satelit (Esri World Imagery)",
        "Citra latar",
        "Diakses melalui layanan ubin tanpa kunci akses berbayar",
        "Latar visual peta sehingga posisi garis pantai hasil ekstraksi dapat "
        "dibandingkan dengan kondisi permukaan yang tampak"]
     ]},

    {"type": "paragraph", "style": "BodyID", "text":
     "Terdapat satu keputusan penting berkaitan dengan sumber batas "
     "administratif. Penetapan cakupan wilayah tidak dilakukan dengan "
     "memotong data menggunakan poligon batas administrasi Kota Bengkulu, "
     "melainkan menggunakan kotak pembatas (bounding box) yang telah "
     "diverifikasi kesesuaiannya dengan cakupan data pada laporan pendahuluan. "
     "Keputusan ini diambil setelah ditemukan bahwa poligon batas administrasi "
     "yang tersedia secara publik dari beberapa sumber menghasilkan luas "
     "wilayah yang tidak konsisten dengan luas resmi Kota Bengkulu, sehingga "
     "penggunaan poligon tersebut berisiko memotong data secara tidak tepat. "
     "Pendekatan kotak pembatas dinilai lebih dapat dipertanggungjawabkan "
     "karena batasnya eksplisit dan dapat diverifikasi secara numerik."},

    {"type": "paragraph", "style": "BodyID", "text":
     "Konsekuensi dari pemilihan sumber data di atas perlu dinyatakan secara "
     "terbuka. Pertama, karena resolusi spasial citra yang digunakan adalah "
     "30 m untuk Landsat dan 10 m untuk Sentinel-2, posisi garis pantai yang "
     "diekstraksi memiliki ketidakpastian yang secara teoretis setara dengan "
     "ukuran piksel tersebut; oleh karena itu nilai laju perubahan disajikan "
     "sebagai aproksimasi, bukan sebagai nilai yang bersifat mutlak. Kedua, "
     "ketersediaan citra bebas awan pada wilayah pesisir barat Sumatera "
     "bervariasi antar tahun, sehingga jumlah observasi yang dapat digunakan "
     "pada setiap periode tidak seragam. Ketiga, karena analisis laju "
     "dibatasi pada rentang waktu dengan keluarga sensor yang seragam, "
     "periode pengamatan utama ditetapkan pada 2021\u20132026, sementara "
     "garis pantai pada tahun-tahun sebelumnya disajikan sebagai lapisan "
     "historis tanpa nilai laju."},

    {"type": "heading", "level": 4,
     "text": "d. Verifikasi Ketersediaan Data pada Rentang Pengamatan"},
    {"type": "paragraph", "style": "BodyID", "text":
     "Verifikasi ketersediaan data dilakukan dengan membentuk citra komposit "
     "tahunan untuk setiap tahun pengamatan. Pendekatan komposit dipilih "
     "karena citra tunggal pada wilayah kajian sering kali tidak bebas awan, "
     "sehingga penggunaan citra tunggal akan menghasilkan garis pantai yang "
     "tidak lengkap. Pembentukan komposit dilakukan dengan mengambil nilai "
     "median dari seluruh citra yang tersedia pada satu tahun, karena nilai "
     "median lebih tahan terhadap pencilan (outlier) dibandingkan nilai "
     "rerata. Hasil verifikasi menunjukkan bahwa komposit tahunan berhasil "
     "dibentuk untuk sembilan tahun pengamatan, yaitu 1996, 2001, 2006, 2010, "
     "2018, 2021, 2023, 2024, dan 2026."},
    {"type": "paragraph", "style": "BodyID", "text":
     "Jumlah titik garis pantai yang berhasil diekstraksi pada setiap tahun "
     "pengamatan tidak seragam, yaitu 1.094 titik pada 1996; 1.127 titik pada "
     "2001; 1.148 titik pada 2006; 1.191 titik pada 2010; 986 titik pada 2018; "
     "1.217 titik pada 2021; 1.170 titik pada 2023; 1.138 titik pada 2024; dan "
     "1.150 titik pada 2026. Ketidakseragaman ini merupakan konsekuensi "
     "langsung dari perbedaan tutupan awan antar tahun, dan bukan merupakan "
     "kesalahan pengolahan. Nilai tersebut dicatat sebagai bagian dari "
     "transparansi data dan dilaporkan bersama hasil analisis."}
]

blocks[idx + 1 : idx + 1] = new
p.write_text(json.dumps(spec, ensure_ascii=False, indent=2))
print(f"disisipkan {len(new)} blok pada indeks {idx + 1}")
print("total blok sekarang:", len(blocks))
