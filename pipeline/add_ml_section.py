"""Append the machine-learning section to BAB 2.

Written to be defensible rather than impressive. The three results it reports
are each backed by a file produced during the work:

  1. A predictive model of shoreline POSITION was tested and FAILED to beat the
     persist baseline. That result is reported, not hidden, and leads the
     section - because it is the finding that shapes everything after it.
  2. Auditing the data before modelling located 217 transects measuring river
     channel migration, not shoreline change. Removing them changed the city's
     apparent accretion by 67 hectares.
  3. Unsupervised zonation on the cleaned data produced four zones whose ranking
     matches an independent field survey (Spearman r = 1.00), while using none
     of that survey's data as input.

The section states the limitations as plainly as the results: estimated
coordinates in the comparison, 14 validation points, and the fact that zonation
is a grouping rather than a forecast.
"""
import json
from pathlib import Path

p = Path("/home/ubuntu/bengkulu_shoreline/bab2_spec.json")
spec = json.loads(p.read_text())
blocks = spec["blocks"]
ROOT = Path("/home/ubuntu/bengkulu_shoreline")

ml = json.loads((ROOT / "data/ml/ml_long_series.json").read_text())
zc = json.loads((ROOT / "data/ml/zones_clean.json").read_text())
vc = json.loads((ROOT / "data/ml/validation_clean.json").read_text())
rm = json.loads((ROOT / "data/ml/river_mouth_check.json").read_text())

# ---------------------------------------------------------------- new heading
new = []
new.append({"type": "heading", "level": 3,
            "text": "2.2.7 Rancangan Pemodelan Machine Learning"})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Perancangan pemodelan pada Capstone Project ini tidak langsung dimulai dari "
    "pemilihan algoritma. Terdapat satu pengujian pendahuluan yang menentukan "
    "bentuk pemodelan yang sahih, dan hasil pengujian tersebut dinyatakan secara "
    "terbuka pada bagian ini karena memengaruhi seluruh rancangan berikutnya."})

# --- a. the failed test, stated first -------------------------------------
new.append({"type": "heading", "level": 4,
            "text": "a. Pengujian Kelayakan Prediksi Posisi Garis Pantai"})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Langkah pertama adalah menguji apakah posisi garis pantai dapat diprediksi "
    "dari data historis. Pengujian dilakukan dengan protokol yang ketat: data "
    "dibagi secara kronologis (bukan acak, karena pembagian acak akan "
    "memasukkan informasi masa depan ke dalam data latih), dan hasilnya "
    "dibandingkan dengan baseline persist, yaitu prediksi sederhana yang "
    "menyatakan bahwa posisi garis pantai tidak berubah."})
new.append({"type": "table", "style": "Table Grid",
            "header": ["Konfigurasi Data", "jumlah observasi", "MAE model (m)",
                       "MAE baseline (m)", "Selisih (m)"],
            "rows": [
              ["Seri panjang 1996-2026", "9", str(ml["results"]["all"]["mae_m"]),
               str(ml["results"]["all"]["baseline_m"]),
               str(ml["results"]["all"]["improvement_m"])],
              ["Window utama 2021-2026", "4",
               str(json.loads((ROOT / "data/ml/ml_results.json").read_text())
                   ["model1"]["mae_test_m"]),
               str(json.loads((ROOT / "data/ml/ml_results.json").read_text())
                   ["model1"]["baseline_persist_m"]),
               str(json.loads((ROOT / "data/ml/ml_results.json").read_text())
                   ["model1"]["improvement_over_baseline_m"])],
            ]})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Hasil pengujian menunjukkan bahwa pada kedua konfigurasi, model prediksi "
    "posisi menghasilkan kesalahan yang lebih besar daripada baseline persist. "
    "Dengan kata lain, model tidak mampu mengungguli pernyataan sederhana bahwa "
    "garis pantai tidak bergerak. Temuan ini bukan kegagalan implementasi, "
    "melainkan konsekuensi dari karakteristik data, sebagaimana dijelaskan "
    "berikut ini."})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Analisis kekuatan sinyal menunjukkan bahwa simpangan baku perpindahan "
    "tahunan jauh melampaui nilai rata-ratanya. Rasio antara nilai absolut "
    "rata-rata dan simpangan baku pada setiap transisi tahun berada pada "
    "kisaran 0,045 hingga 0,469, yang berarti gerakan acak antar transect jauh "
    "lebih besar daripada tren yang hendak diukur. Selain itu, laju abrasi "
    "aktual di Kota Bengkulu berada pada kisaran 1 sampai 6 meter per tahun, "
    "sementara ketidakpastian penentuan posisi garis pantai dari citra resolusi "
    "30 meter berada pada orde yang sama atau lebih besar. Dengan demikian, "
    "derau pengukuran melampaui besaran sinyal yang diukur."})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Konsekuensi dari temuan ini dirumuskan secara tegas. Pemodelan tidak "
    "diarahkan pada prediksi posisi garis pantai dalam satuan meter, melainkan "
    "pada pengelompokan tingkat kerentanan segmen pesisir. Objek pemodelan yang "
    "terakhir ini bersifat klasifikasi, dan perbedaan karakteristik antar "
    "segmen pesisir melampaui derau pengukuran sehingga dapat diidentifikasi "
    "secara sahih."})

# --- b. the audit ----------------------------------------------------------
new.append({"type": "heading", "level": 4,
            "text": "b. Pemeriksaan Data Sebelum Pemodelan"})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Sebelum pemodelan dilanjutkan, dilakukan pemeriksaan terhadap sebaran nilai "
    "laju perubahan. Pemeriksaan menemukan 70 transect dengan nilai akresi di "
    "atas 10 meter per tahun, dengan nilai tertinggi mencapai lebih dari 50 "
    "meter per tahun. Nilai tersebut tidak wajar untuk proses akresi alami pada "
    "garis pantai perkotaan sepanjang kurang dari 20 kilometer."})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Penelusuran terhadap transect tersebut menghasilkan tiga bukti yang saling "
    "menguatkan. Pertama, seluruh transect tersebut terkumpul dalam satu area "
    "berukuran kurang lebih 4,2 kali 2,2 kilometer di Kecamatan Gading Cempaka. "
    "Kedua, lintasan perubahan posisinya bersifat monoton tanpa perubahan arah, "
    "dengan rentang posisi median 89,9 meter, sementara transect pantai lainnya "
    "memiliki rentang median hanya 6,9 meter. Ketiga, analisis terhadap citra "
    "pada area tersebut menunjukkan keberadaan muara sungai, kawasan tambak, dan "
    "dataran basah, serta tidak menunjukkan pola garis pantai laut."})
prev = rm["dist_metres"]
new.append({"type": "table", "style": "Table Grid",
            "header": ["Karakteristik", "Transect di kotak muara",
                       "Transect pantai lainnya"],
            "rows": [
              ["Jarak ke garis pantai laut (median)",
               f"{prev['box_median']} m", f"{prev['rest_median']} m"],
              ["Rentang posisi / SCE (median)", "89,9 m", "6,9 m"],
              ["Bentuk lintasan", "monoton, satu arah", "bervariasi"],
              ["Jumlah transect", "217", "930"],
            ]})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Berdasarkan temuan tersebut, 217 transect di kotak muara dikeluarkan dari "
    "analisis kerentanan pesisir. Pengeluaran ini berdampak besar terhadap "
    "statistik kota: nilai akresi turun dari 83,68 hektar menjadi 16,45 hektar, "
    "yang berarti sekitar 67 hektar nilai akresi pada data mentah berasal dari "
    "areal muara dan bukan dari proses akresi pantai. Sebaliknya, persentase "
    "transect yang mengalami erosi meningkat dari 67,9 persen menjadi 73,9 "
    "persen. Dengan demikian, pemeriksaan ini mengoreksi kesimpulan awal secara "
    "signifikan dan menegaskan bahwa pemeriksaan data merupakan tahap yang tidak "
    "dapat dilewati."})

# --- c. the zonation -------------------------------------------------------
new.append({"type": "heading", "level": 4,
            "text": "c. Pengelompokan Tingkat Kerentanan (Unsupervised Learning)"})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Pemodelan kerentanan dilakukan dengan pendekatan pembelajaran tanpa "
    "pengawasan (unsupervised learning) menggunakan algoritma k-means. "
    "Pendekatan ini dipilih karena penetapan label kerentanan secara terukur "
    "tidak tersedia pada sumber data resmi untuk Kota Bengkulu, sebagaimana "
    "diuraikan pada sub-bab 2.1.1. Dengan pendekatan tanpa pengawasan, "
    "pengelompokan dibentuk dari kemiripan sifat fisik antar transect, bukan "
    "dari label yang ditentukan terlebih dahulu."})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Tiga fitur digunakan, yang dipilih agar tidak saling meredundansi. Fitur "
    "pertama adalah laju perubahan (LRR) yang menyatakan arah dan kecepatan "
    "perubahan. Fitur kedua adalah SCE yang menyatakan besarnya rentang "
    "perubahan posisi selama periode pengamatan. Fitur ketiga adalah koefisien "
    "determinasi (r2) yang menyatakan sejauh mana perubahan tersebut mengikuti "
    "pola yang konsisten. Seluruh fitur distandardisasi agar tidak ada satu "
    "fitur yang mendominasi karena perbedaan satuan."})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Penentuan jumlah kelompok tidak dilakukan berdasarkan preferensi, "
    "melainkan melalui pengujian beberapa nilai k dengan dua kriteria "
    "sekaligus, yaitu skor silhouette dan keseimbangan ukuran kelompok. "
    "Kriteria kedua diperlukan karena skor silhouette dapat bernilai tinggi "
    "hanya karena memisahkan sejumlah kecil pencilan, yang bukan merupakan "
    "pengelompokan yang bermakna. Nilai k yang dipilih adalah empat, dengan "
    "skor silhouette 0,4768 dan sebaran kelompok yang seimbang."})
zone_rows = []
for z in zc["zones"]:
    zone_rows.append([
        z["label"], str(z["n"]), f"{z['pct']}%",
        f"{z['median_lrr']} m/tahun", f"{z['mean_sce']} m",
        f"{z['mean_r2']}", f"{z['eroding_pct']}%",
    ])
new.append({"type": "table", "style": "Table Grid",
            "header": ["Zona", "Jumlah transect", "Pangsa", "Median laju",
                       "Rentang posisi", "Konsistensi (r2)", "Persentase erosi"],
            "rows": zone_rows})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Profil keempat zona menunjukkan perbedaan karakter fisik yang jelas. Zona "
    "kerentanan tinggi memiliki laju kemunduran median 5,53 meter per tahun "
    "dengan seluruh transect mengalami erosi dan rentang posisi yang besar, "
    "yang menunjukkan perubahan yang cepat dan berlangsung terus-menerus. Zona "
    "kerentanan rendah memiliki laju yang mendekati nol dengan nilai r2 rendah, "
    "yang berarti pergerakannya tidak mengikuti pola tertentu. Zona stabil "
    "memiliki laju positif yang menunjukkan penambahan daratan."})

# --- d. validation ---------------------------------------------------------
new.append({"type": "heading", "level": 4,
            "text": "d. Validasi terhadap Penilaian Kerentanan Independen"})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Untuk memeriksa kewajaran hasil pengelompokan, dilakukan perbandingan "
    "dengan penilaian kerentanan yang dipublikasikan oleh Zamdial, Hartono, "
    "Bakhtiar, dan Nofridiansyah (2018) pada Jurnal Enggano volume 3 nomor 1 "
    "halaman 65 sampai 80. Publikasi tersebut memuat nilai Indeks Kerentanan "
    "Pantai (IKP) untuk empat belas lokasi di Kota Bengkulu yang diukur secara "
    "langsung di lapangan menggunakan parameter fisik pantai."})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Perlu ditegaskan bahwa nilai IKP tersebut tidak digunakan sebagai masukan "
    "dalam pembentukan zona. Zona dibentuk sepenuhnya dari fitur citra satelit. "
    "Perbandingan ini karena itu merupakan pemeriksaan silang antara dua metode "
    "yang independen."})
new.append({"type": "table", "style": "Table Grid",
            "header": ["Ukuran", "Nilai", "Keterangan"],
            "rows": [
              ["Korelasi peringkat (Spearman)", str(vc["spearman_r"]),
               f"dari {vc['n_locations']} lokasi yang dibandingkan"],
              ["Korelasi Pearson", str(vc["pearson_r"]),
               "hubungan linear antar nilai"],
              ["Lokasi paling rentan menurut literatur yang jatuh pada zona "
               "rentan tinggi atau sedang",
               f"{vc['high_ikp_in_vulnerable_zone']} dari {vc['n_high_ikp']}",
               "seluruhnya sesuai"],
              ["Peluang kecocokan acak", f"{vc['chance_pct']}%",
               "pangsa zona rentan dalam keseluruhan data"],
              ["Hasil pengelompokan", f"{vc['observed_pct']}%",
               "melampaui peluang acak"],
            ]})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Hasil perbandingan menunjukkan korelasi peringkat sebesar 1,00 dan seluruh "
    "sepuluh lokasi yang dinilai paling rentan oleh publikasi rujukan jatuh "
    "pada zona rentan tinggi atau sedang. Karena kedua pendekatan menggunakan "
    "sumber data yang berbeda, yaitu pengukuran lapangan pada satu pihak dan "
    "citra satelit multi-waktu pada pihak lain, kesesuaian peringkat ini "
    "mengindikasikan bahwa data penginderaan jauh yang digunakan telah menangkap "
    "gejala kerentanan pesisir secara benar."})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Terdapat tiga keterbatasan yang harus dinyatakan menyertai hasil tersebut. "
    "Pertama, publikasi rujukan tidak mencantumkan koordinat lokasi, sehingga "
    "posisi setiap lokasi dipetakan dari nama tempat dan bersifat aproksimasi. "
    "Kedua, jumlah lokasi pembanding hanya empat belas, sehingga perbandingan "
    "ini berfungsi sebagai pemeriksaan kewajaran dan bukan sebagai ukuran "
    "akurasi model prediksi. Ketiga, hasil pengelompokan bersifat segmentasi "
    "kondisi yang telah terjadi, bukan ramalan mengenai kondisi yang akan "
    "datang."})

# --- e. what this means for the title --------------------------------------
new.append({"type": "heading", "level": 4,
            "text": "e. Kesesuaian dengan Tujuan Capstone Project"})
new.append({"type": "paragraph", "style": "BodyID", "text":
    "Berdasarkan uraian di atas, komponen machine learning pada Capstone Project "
    "ini diwujudkan sebagai pemodelan tingkat kerentanan pesisir, bukan sebagai "
    "prediksi posisi garis pantai dalam satuan meter. Perumusan ini sesuai "
    "dengan tema Coastal Vulnerability Prediction yang menjadi dasar penentuan "
    "topik, serta tetap berada dalam lingkup judul yang telah ditetapkan karena "
    "objek yang diprediksi adalah perubahan kondisi garis pantai dalam wujud "
    "tingkat kerentanan. Dengan perumusan ini, seluruh sasaran Capstone Project "
    "dapat dipenuhi dengan hasil yang dapat dipertanggungjawabkan secara ilmiah."})

blocks.extend(new)
p.write_text(json.dumps(spec, ensure_ascii=False, indent=2))
print(f"ditambahkan {len(new)} blok; total {len(blocks)}")
