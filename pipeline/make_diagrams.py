"""Generate the BAB 2 design diagrams as standalone SVG files.

Each diagram is written as SVG (not mermaid) so it can be dropped straight into
a .docx or opened in a browser without any toolchain, and so the text stays
searchable and editable.

The content reflects this project as actually built: an academic/technical
dashboard over the 2021-2026 shoreline-change pipeline. No invented
stakeholders - the only users are the ones who exist.
"""
from pathlib import Path

OUT = Path("/home/ubuntu/bengkulu_shoreline/diagrams")
OUT.mkdir(exist_ok=True)

# Shared visual language: dark-on-light, readable in print.
CSS = """
  .box{fill:#ffffff;stroke:#334155;stroke-width:1.4;rx:6}
  .boxA{fill:#e0f2fe;stroke:#0369a1;stroke-width:1.5}
  .boxB{fill:#dcfce7;stroke:#15803d;stroke-width:1.5}
  .boxC{fill:#fee2e2;stroke:#b91c1c;stroke-width:1.5}
  .boxD{fill:#fef3c7;stroke:#a16207;stroke-width:1.5}
  .act{fill:#ffffff;stroke:#334155;stroke-width:1.4;rx:14}
  .start{fill:#15803d;stroke:#14532d;stroke-width:1.5}
  .end{fill:#b91c1c;stroke:#7f1d1d;stroke-width:1.5}
  .t{font:12px system-ui,sans-serif;fill:#0f172a}
  .tb{font:bold 12.5px system-ui,sans-serif;fill:#0f172a}
  .ts{font:10.5px system-ui,sans-serif;fill:#475569}
  .line{stroke:#334155;stroke-width:1.4;fill:none;marker-end:url(#arw)}
  .lineN{stroke:#334155;stroke-width:1.4;fill:none}
  .dash{stroke:#64748b;stroke-width:1.1;fill:none;stroke-dasharray:5 4}
  .lane{fill:#f8fafc;stroke:#cbd5e1;stroke-width:1}
"""

ARROW = """
  <defs>
    <marker id="arw" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6"
            markerHeight="6" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="#334155"/>
    </marker>
    <marker id="arwB" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6"
            markerHeight="6" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="#0369a1"/>
    </marker>
  </defs>
"""


def svg(w, h, body, title):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"
     viewBox="0 0 {w} {h}" font-family="system-ui,sans-serif">
  <title>{title}</title>
  <style>{CSS}</style>
  {ARROW}
  <rect width="{w}" height="{h}" fill="#ffffff"/>
{body}
</svg>
"""


def box(x, y, w, h, text, cls="box", lines=None, anchor="middle"):
    """Rectangle with centred text; `lines` overrides wrapping."""
    cx = x + w / 2
    if lines is None:
        lines = text.split("\n")
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" class="{cls}"/>']
    lh = 15
    start = y + h / 2 - (len(lines) - 1) * lh / 2 + 4
    for i, ln in enumerate(lines):
        weight = "tb" if i == 0 and len(lines) > 1 else "t"
        out.append(
            f'<text x="{cx}" y="{start + i * lh}" text-anchor="middle" '
            f'class="{weight}">{ln}</text>'
        )
    return "\n".join(out)


def arrow(x1, y1, x2, y2, label="", cls="line", lx=None, ly=None):
    out = [f'<path d="M{x1},{y1} L{x2},{y2}" class="{cls}"/>']
    if label:
        mx, my = lx if lx else (x1 + x2) / 2, ly if ly else (y1 + y2) / 2
        out.append(
            f'<text x="{mx}" y="{my - 4}" text-anchor="middle" class="ts">{label}</text>'
        )
    return "\n".join(out)


# ---------------------------------------------------------------- 1. USE CASE
body = []
body.append('<text x="30" y="34" class="tb" font-size="15">Use Case Diagram '
            "&#8212; Dashboard GIS Perubahan Garis Pantai Kota Bengkulu</text>")
# system boundary
body.append('<rect x="330" y="70" width="520" height="560" rx="10" '
            'fill="#f8fafc" stroke="#94a3b8" stroke-width="1.6" stroke-dasharray="8 5"/>')
body.append('<text x="590" y="94" text-anchor="middle" class="tb">Sistem Dashboard GIS</text>')

# actors
body.append(box(60, 150, 180, 62, "Akademisi /\nPeneliti", "boxA"))
body.append(box(60, 300, 180, 62, "Dosen Pembimbing /\nPenguji", "boxA"))
body.append(box(60, 450, 180, 62, "Pengelola Data\n(Operator Pipeline)", "boxA"))
body.append(box(940, 150, 180, 62, "Google Earth\nEngine (API)", "boxD"))
body.append(box(940, 300, 180, 62, "Open-Meteo\nMarine API", "boxD"))
body.append(box(940, 450, 180, 62, "Penyedia Basemap\n(Esri)", "boxD"))

# use cases
uc = [
    (370, 120, "Melihat sebaran abrasi/akresi\nper periode", "boxB"),
    (370, 190, "Menyaring data per kecamatan", "boxB"),
    (370, 260, "Menelusuri nilai per transect", "boxB"),
    (370, 330, "Mengunduh data vektor\n(GeoJSON / GeoPackage)", "boxB"),
    (370, 400, "Membaca statistik agregat\nper kecamatan", "boxB"),
    (370, 470, "Membaca metode dan keterbatasan", "boxB"),
    (700, 200, "Mengambil citra satelit\nmulti-waktu", "boxD"),
    (700, 320, "Mengambil data gelombang\nlaut", "boxD"),
    (700, 440, "Menyajikan peta dasar", "boxD"),
]
for x, y, t, c in uc:
    body.append(box(x, y, 240, 58, t, c))

# actor -> use case
for y in (150, 200, 260):
    body.append(arrow(240, 181, 370, 149 if y == 150 else 219 if y == 200 else 289))
body.append(arrow(240, 181, 370, 349, "", "line"))
body.append(arrow(240, 331, 370, 429, "", "line"))
body.append(arrow(240, 331, 370, 499, "", "line"))
body.append(arrow(240, 481, 370, 289, "", "line"))

# system -> external APIs
for y1, y2 in ((149, 181), (289, 331), (429, 481)):
    body.append(arrow(610, y1, 940, y2, "", "line"))

Path(OUT / "01_use_case.svg").write_text(
    svg(1180, 680, "\n".join(body), "Use Case Diagram"), encoding="utf-8")

# --------------------------------------------------------- 2. ACTIVITY (user)
body = []
body.append('<text x="30" y="34" class="tb" font-size="15">Activity Diagram '
            "&#8212; Alur Akademisi Menelusuri Perubahan Garis Pantai</text>")
steps = [
    ("Buka dashboard", "act"),
    ("Pilih periode transisi\n(2021-2023 / 2023-2024 / 2024-2026)", "act"),
    ("Pilih kecamatan\n(atau Semua Kecamatan)", "act"),
    ("Pilih arah perubahan\n(Semua / Abrasi / Akresi)", "act"),
    ("Peta menggambar ulang\nsegmen berwarna sesuai kelas", "act"),
    ("Ambang nilai\nsignifikan?", "dec"),
    ("Baca legenda + tabel\nringkasan periode", "act"),
    ("Arahkan kursor\nke titik pantai", "act"),
    ("Baca nilai pergeseran (m)\ndan nama kecamatan", "act"),
    ("Buka tab Per Kecamatan\nuntuk agregat", "act"),
    ("Unduh data vektor\nuntuk analisis lanjut", "act"),
]
x = 300
y = 70
for i, (t, kind) in enumerate(steps):
    if kind == "dec":
        body.append(f'<polygon points="{x + 105},{y} {x + 210},{y + 45} '
                    f'{x + 105},{y + 90} {x},{y + 45}" class="boxD"/>')
        body.append(f'<text x="{x + 105}" y="{y + 48}" text-anchor="middle" '
                    f'class="t">{t.replace(chr(10), " ")}</text>')
        body.append(arrow(x + 210, y + 45, x + 300, y + 45, "ya"))
        body.append(arrow(x + 105, y + 90, x + 105, y + 130, "tidak"))
        body.append(box(x, y + 130, 210, 52, "Tampilkan semua kelas\nwarna", "boxC"))
        body.append(arrow(x + 105, y + 182, x + 105, y + 215))
        body.append(arrow(x + 300, y + 45, x + 300, y + 45 + 170, "", "line"))
        y += 215
    else:
        body.append(box(x, y, 210, 52, t, "act"))
        if i < len(steps) - 1:
            body.append(arrow(x + 105, y + 52, x + 105, y + 70, "", "lineN"))
        y += 70

body.insert(1, '<circle cx="405" cy="60" r="11" class="start"/>')
body.append(f'<circle cx="405" cy="{y + 10}" r="13" fill="none" '
            f'stroke="#b91c1c" stroke-width="2.4"/>')
body.append(f'<circle cx="405" cy="{y + 10}" r="7.5" class="end"/>')
Path(OUT / "02_activity.svg").write_text(
    svg(700, y + 90, "\n".join(body), "Activity Diagram"), encoding="utf-8")

# ----------------------------------------------------- 3. SEQUENCE (pipeline)
body = []
body.append('<text x="30" y="34" class="tb" font-size="15">Sequence Diagram '
            "&#8212; Pipeline Ekstraksi Garis Pantai</text>")
lanes = [
    ("Operator", 120),
    ("Script\nPipeline", 300),
    ("Google Earth\nEngine", 480),
    ("Raster\nLokal", 660),
    ("Analisis\nTransect", 840),
    ("Data\nDashboard", 1020),
]
for name, x in lanes:
    body.append(box(x, 70, 150, 56, name, "boxA"))
    body.append(f'<path d="M{x + 75},126 L{x + 75},560" class="dash"/>')


def msg(i, x1, x2, text, y):
    cls = "line" if x2 > x1 else "line"
    body.append(f'<path d="M{x1},{y} L{x2},{y}" class="{cls}"/>')
    mx = (x1 + x2) / 2
    body.append(f'<text x="{mx}" y="{y - 6}" text-anchor="middle" class="ts">{text}</text>')


msg(0, 195, 375, "jalankan inventaris scene", 170)
msg(1, 375, 555, "query Landsat 8/9 + Sentinel-2", 205)
msg(2, 555, 375, "daftar scene + tutupan awan", 240)
msg(3, 375, 375, "", 265)
body.append(f'<rect x="345" y="258" width="60" height="16" fill="#fef3c7" stroke="#a16207"/>')
body.append('<text x="375" y="270" text-anchor="middle" class="ts">saring</text>')
msg(4, 375, 555, "komposit per tahun (median)", 300)
msg(5, 555, 735, "simpan GeoTIFF", 335)
msg(6, 375, 555, "hitung indeks air (MNDWI/NDWI)", 370)
msg(7, 555, 735, "tulis raster indeks", 405)
msg(8, 735, 915, "baca raster, ambang Otsu", 440)
msg(9, 915, 915, "", 460)
body.append('<rect x="880" y="455" width="70" height="16" fill="#dcfce7" stroke="#15803d"/>')
body.append('<text x="915" y="467" text-anchor="middle" class="ts">transect</text>')
msg(10, 915, 1095, "LRR / EPR / NSM / SCE per transect", 495)
msg(11, 1095, 915, "tulis tabel + geometri", 530)
Path(OUT / "03_sequence.svg").write_text(
    svg(1180, 610, "\n".join(body), "Sequence Diagram"), encoding="utf-8")

# ------------------------------------------------------------ 4. USER FLOW
body = []
body.append('<text x="30" y="34" class="tb" font-size="15">User Flow '
            "&#8212; Akademisi</text>")
body.append('<text x="30" y="58" class="ts">Tiga jalur utama dari halaman '
            "masuk; setiap kotak adalah tujuan yang bisa dicapai tanpa langkah "
            "tersembunyi.</text>")
body.append(box(40, 100, 200, 62, "Halaman Masuk\n(Tab Peta)", "boxA"))

branches = [
    (270, 100, "Eksplorasi Spasial", "boxB", [
        "Pilih periode", "Pilih kecamatan", "Pilih arah perubahan",
        "Baca legenda + jumlah", "Hover titik = nilai m",
    ]),
    (620, 100, "Analisis Kuantitatif", "boxB", [
        "Tab Analisis", "Grafik LRR per kecamatan",
        "Grafik luas per kecamatan", "Sebaran laju",
    ]),
    (970, 100, "Pelaporan / Ekspor", "boxB", [
        "Tab Per Kecamatan", "Baca tabel agregat",
        "Tab Metode & Limitasi", "Unduh vektor",
    ]),
]
for x, y, title, cls, children in branches:
    body.append(box(x, y, 240, 52, title, cls))
    body.append(arrow(240 if x == 270 else (510 if x == 620 else 860),
                      y + 26, x, y + 26, "", "line") if x == 270 else "")
    if x != 270:
        body.append(arrow(x - 110, y + 26, x, y + 26, "", "line"))
    yy = y + 72
    for c in children:
        body.append(box(x, yy, 240, 40, c, "box"))
        if yy > y + 72:
            body.append(arrow(x + 120, yy - 10, x + 120, yy, "", "lineN"))
        yy += 52
body.append(arrow(240, 126, 270, 126, "", "line"))
body.append(arrow(510, 126, 620, 126, "", "line"))
body.append(arrow(860, 126, 970, 126, "", "line"))
Path(OUT / "04_user_flow.svg").write_text(
    svg(1250, 420, "\n".join(body), "User Flow"), encoding="utf-8")

# ------------------------------------------------ 5. INFORMATION ARCHITECTURE
body = []
body.append('<text x="30" y="34" class="tb" font-size="15">Information '
            "Architecture &#8212; Struktur Dashboard</text>")
body.append(box(430, 70, 240, 54, "Dashboard GIS\nPerubahan Garis Pantai", "boxA"))

tabs = [
    (40, "Peta", ["Filter periode", "Filter kecamatan", "Filter arah perubahan",
                  "Peta + legenda 8 kelas", "Tabel ringkas periode"]),
    (270, "Analisis\n2021-2026", ["KPI (4 kartu)", "LRR per kecamatan",
                                   "Luas per kecamatan", "Sebaran laju"]),
    (500, "Per\nKecamatan", ["Tabel 6 kecamatan", "Baris total",
                              "Kolom: n, LRR, erosi %, luas, net"]),
    (730, "Metode &\nLimitasi", ["7 langkah metode", "Daftar keterbatasan",
                                  "Sitasi sumber data"]),
    (960, "Data Tambahan\n(Skripsi)", ["Analisis 2019-2023", "Model skor",
                                        "Ditandai sebagai proyek terpisah"]),
]
for x, title, children in tabs:
    body.append(box(x, 160, 210, 54, title, "boxB"))
    body.append(arrow(550, 124, x + 105, 160, "", "line"))
    yy = 232
    for c in children:
        body.append(box(x, yy, 210, 40, c, "box"))
        yy += 48
Path(OUT / "05_information_architecture.svg").write_text(
    svg(1200, 500, "\n".join(body), "Information Architecture"), encoding="utf-8")

# ------------------------------------------------------- 6. ERD (data model)
body = []
body.append('<text x="30" y="34" class="tb" font-size="15">Entity '
            "Relationship Diagram &#8212; Model Data Hasil</text>")
body.append('<text x="30" y="58" class="ts">Turunan dari skema GeoPackage + '
            "JSON dashboard yang benar-benar dihasilkan pipeline.</text>")


def table(x, y, w, name, fields, cls="boxA"):
    h = 26 + len(fields) * 18
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" class="{cls}"/>']
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="24" rx="5" fill="#0369a1"/>')
    out.append(f'<text x="{x + 8}" y="{y + 17}" class="tb" fill="#ffffff">{name}</text>')
    for i, (f, k) in enumerate(fields):
        yy = y + 42 + i * 18
        deco = "text-decoration:underline" if k == "PK" else ""
        out.append(f'<text x="{x + 8}" y="{yy}" class="ts" style="{deco}">{f}</text>')
        if k:
            out.append(f'<text x="{x + w - 8}" y="{yy}" text-anchor="end" '
                       f'class="ts">{k}</text>')
    return "\n".join(out), h


a, _ = table(60, 100, 250, "TRANSECT", [
    ("transect_id", "PK"), ("kecamatan_id", "FK"), ("latitude", ""),
    ("longitude", ""), ("spacing_m", ""), ("geometry (Point)", ""),
], "boxA")

b, _ = table(60, 330, 250, "RATE", [
    ("rate_id", "PK"), ("transect_id", "FK"), ("period", "FK"),
    ("lrr_m_per_yr", ""), ("epr_m_per_yr", ""), ("nsm_m", ""),
    ("sce_m", ""), ("r_squared", ""),
], "boxB")

c, _ = table(470, 100, 250, "PERIOD", [
    ("period_id", "PK"), ("start_year", ""), ("end_year", ""),
    ("n_observations", ""), ("sensor_family", ""),
], "boxC")

d, _ = table(470, 300, 250, "KECAMATAN", [
    ("kecamatan_id", "PK"), ("nama", ""), ("n_transects", ""),
    ("median_lrr", ""), ("eroding_pct", ""), ("abrasi_ha", ""),
    ("akresi_ha", ""), ("net_ha", ""),
], "boxA")

e, _ = table(470, 520, 250, "SHORELINE", [
    ("shoreline_id", "PK"), ("year", ""), ("style", ""),
    ("n_points", ""), ("geometry (LineString)", ""),
], "boxD")

f, _ = table(880, 100, 270, "OBSERVATION", [
    ("obs_id", "PK"), ("transect_id", "FK"), ("year", ""),
    ("shoreline_pos_m", ""), ("water_index", ""), ("threshold", ""),
    ("cloud_pct", ""),
], "boxB")

g, _ = table(880, 330, 270, "WAVE_MONTHLY", [
    ("wave_id", "PK"), ("station_id", ""), ("year_month", ""),
    ("wave_height_m", ""), ("source", ""),
], "boxD")

# relationships
body.append(a); body.append(b); body.append(c); body.append(d)
body.append(e); body.append(f); body.append(g)

rels = [
    (310, 200, 470, 200, "1 : N", "kecamatan memiliki banyak transect"),
    (185, 240, 185, 330, "1 : N", ""),
    (470, 350, 310, 350, "1 : N", ""),
    (470, 220, 460, 220, "N : 1", ""),
    (595, 520, 595, 500, "1 : N", ""),
    (880, 150, 720, 150, "1 : N", ""),
]
for x1, y1, x2, y2, lab, _note in rels:
    body.append(f'<path d="M{x1},{y1} L{x2},{y2}" class="lineN"/>')
    body.append(f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 - 5}" '
                f'text-anchor="middle" class="ts">{lab}</text>')

Path(OUT / "06_erd.svg").write_text(
    svg(1200, 700, "\n".join(body), "Entity Relationship Diagram"), encoding="utf-8")

print("SVG dibuat:")
for f in sorted(OUT.glob("*.svg")):
    print(f"  {f.name}  {f.stat().st_size / 1024:.1f} KB")
