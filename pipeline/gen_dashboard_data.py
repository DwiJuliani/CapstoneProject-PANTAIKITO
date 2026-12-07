"""Generate the dashboard data module from THIS project's pipeline output.

Source of truth (all produced by the bengkulu_shoreline pipeline):
  data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv   rates per transect
  data/vector/kota5/segments.json                          per-kecamatan summary
  data/vector/kota5/area_change.json                       hectares 2021->2026
  data/vector/kota5/kotabengkulu_shorelines_5yr.gpkg       shorelines in window
  data/vector/kota/kotabengkulu_shorelines.gpkg            full 1996-2026 series
  data/ancillary/wave_summary.csv                          wave climate

The thesis analysis (2019-2023 rasters) is carried as clearly-labelled
SUPPLEMENTARY data only; it is a different project with a different method,
coverage and year range, and must not be compared directly.

Writes: nextapp/lib/data.generated.ts
"""
import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
K5 = ROOT / "data" / "vector" / "kota5"
KOTA = ROOT / "data" / "vector" / "kota"
THESIS = Path("/home/ubuntu/capstone/dashboard")
OUT = ROOT / "nextapp" / "lib" / "data.generated.ts"

# ---------------------------------------------------------------- core block -
segments = json.loads((K5 / "segments.json").read_text())
area = json.loads((K5 / "area_change.json").read_text())
rates = list(csv.DictReader(open(K5 / "kotabengkulu_rates_5yr_segmented.csv")))

lrr = [float(r["LRR_m_yr"]) for r in rates]
n = len(lrr)
summary = {
    "window": [2021, 2026],
    "observations": [2021, 2023, 2024, 2026],
    "nTransects": n,
    "meanLrr": round(sum(lrr) / n, 3),
    "medianLrr": round(sorted(lrr)[n // 2], 3),
    "erodingPct": round(sum(1 for v in lrr if v < 0) / n * 100, 1),
    "erodingN": sum(1 for v in lrr if v < 0),
    "accretingN": sum(1 for v in lrr if v > 0),
    "p10Lrr": round(sorted(lrr)[int(n * 0.1)], 2),
    "p90Lrr": round(sorted(lrr)[int(n * 0.9)], 2),
    "sensor": "Landsat 8/9 + Sentinel-2, MNDWI - identik sepanjang window",
    "method": ("komposit tahunan MNDWI -> Otsu -> transect tegak lurus 100 m "
               "-> posisi sub-piksel -> LRR"),
    "caveats": [
        "4 observasi dalam 5 tahun: r2 adalah kualitas fit, bukan uji signifikansi",
        "posisi waterline belum dikoreksi pasang surut",
        "tidak ada validasi lapangan",
        f"{area['note']}",
    ],
}

# per-kecamatan: join the rate summary with the area change
by_kec = {r["kecamatan"]: r for r in area["per_kecamatan"]}
kec_rows = []
for g in segments["segments"]:
    a = by_kec.get(g["kecamatan"], {})
    kec_rows.append({
        "id": g["kecamatan"].lower().replace(" ", "-"),
        "label": g["kecamatan"],
        "nTransects": g["n_transects"],
        "medianLrr": g["median_lrr"],
        "meanLrr": g["mean_lrr"],
        "erodingPct": g["eroding_pct"],
        "p10Lrr": g["p10_lrr"],
        "p90Lrr": g["p90_lrr"],
        "latMin": g["lat_min"],
        "latMax": g["lat_max"],
        "abrasiHa": a.get("abrasi_ha", 0),
        "akresiHa": a.get("akresi_ha", 0),
        "netHa": a.get("net_ha", 0),
    })

# --------------------------------------------------------------- shorelines --
def lines_from(gdf_path: Path, years: list[int] | None = None):
    g = gpd.read_file(gdf_path).to_crs(4326)
    out = {}
    for y, sub in g.groupby("year"):
        y = int(y)
        if years and y not in years:
            continue
        sub = sub.sort_values("transect_id")
        out[y] = [[round(p.y, 5), round(p.x, 5)] for p in sub.geometry]
    return out


win_lines = lines_from(K5 / "kotabengkulu_shorelines_5yr.gpkg")
hist_lines = lines_from(KOTA / "kotabengkulu_shorelines.gpkg",
                        years=[1996, 2001, 2006, 2010, 2013, 2018])

shorelines = [
    {"year": y, "line": pts, "style": "observed"} for y, pts in sorted(win_lines.items())
] + [
    {"year": y, "line": pts, "style": "historical"} for y, pts in sorted(hist_lines.items())
]

# ------------------------------------------------------------------- waves ---
waves = json.loads((K5 / ".." / "kota5" / "segments.json").read_text())  # placeholder
wave_rows = list(csv.DictReader(open(ROOT / "data" / "ancillary" / "wave_summary.csv")))
hs_mean = sum(float(r["hs_mean"]) for r in wave_rows) / len(wave_rows)
waves = {
    "nMonths": 60,
    "nStations": len(wave_rows),
    "meanM": round(hs_mean, 3),
    "p90M": round(max(float(r["hs_p90"]) for r in wave_rows), 3),
    "maxM": round(max(float(r["hs_max"]) for r in wave_rows), 3),
}

# ------------------------------------------------- thesis block (supplementary)
def load_const(path: Path, name: str):
    t = path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(rf"const\s+{name}\s*=\s*(.+?);\s*(?:\nconst|\Z)", t, re.S)
    return json.loads(m.group(1)) if m else None


A = load_const(THESIS / "data.js", "ANALYSIS")
thesis = None
if A:
    s = A["summary"]
    thesis = {
        "label": "Analisis skripsi 2019-2023 (data tambahan)",
        "note": ("Proyek terpisah: sumber 5 GeoTIFF siap pakai, metode klasifikasi "
                 "biner per piksel, cakupan dan rentang tahun berbeda. "
                 "Jangan dibandingkan langsung dengan angka di atas."),
        "abrasiHa": s["total_abrasi_ha"],
        "akresiHa": s["total_akresi_ha"],
        "netHa": s["net_ha"],
        "perYearHa": s["avg_per_year_ha"],
        "trend": [
            {"period": t["pair"], "abrasiHa": t["abrasi_ha"],
             "akresiHa": t["akresi_ha"], "netHa": t["net_ha"]}
            for t in A["trend"]
        ],
        "segments": [
            {"label": k,
             "abrasiHa": v["abrasi_ha"],
             "akresiHa": v["akresi_ha"],
             "netHa": round(v["akresi_ha"] - v["abrasi_ha"], 2)}
            for k, v in A["zone_cum"]["2019-2023"].items()
        ],
        "modelScores": [
            {"model": "Linear Regression", "maeAbrasi": 24.1, "maeAkresi": 15.2},
            {"model": "Random Forest", "maeAbrasi": 21.2, "maeAkresi": 29.2},
            {"model": "Gradient Boosting", "maeAbrasi": 21.5, "maeAkresi": 35.0},
        ],
    }

payload = {
    "periods": [f"{a}-{b}" for a, b in zip(summary["observations"][:-1],
                                           summary["observations"][1:])],
    "years": sorted({*win_lines, *hist_lines}),
    "lengthChange": [],            # kept for type compatibility
    "summary": summary,
    "kecamatan": kec_rows,
    "areaChange": area,
    "shorelines": shorelines,
    "waves": waves,
    "thesis": thesis,
    "bounds": [[-3.9821, 102.2190], [-3.7389, 102.3715]],
    "meta": {
        "title": "Monitoring Perubahan Garis Pantai — Kota Bengkulu",
        "subtitle": "Landsat 8/9 + Sentinel-2, transect tegak lurus, 2021–2026",
        "crs": "WGS 84 / EPSG:4326",
        "dataRange": "2021–2026 (histori 1996–2018 sebagai lapisan)",
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    },
}

ts = (
    "// GENERATED FILE - do not edit by hand.\n"
    "// Produced by bengkulu_shoreline/gen_dashboard_data.py from this project's\n"
    "// own pipeline output. Re-run the generator to refresh.\n"
    'import type { DashboardData } from "./types";\n\n'
    "export const DATA: DashboardData = "
    + json.dumps(payload, indent=2)
    + ";\n"
)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(ts, encoding="utf-8")

print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")
print(f"  window        : {summary['window']}  obs {summary['observations']}")
print(f"  transects     : {n}")
print(f"  median LRR    : {summary['medianLrr']} m/yr")
print(f"  eroding       : {summary['erodingPct']}%")
print(f"  area net      : {area['net_ha']} ha  "
      f"(abrasi {area['total_abrasi_ha']}, akresi {area['total_akresi_ha']})")
print(f"  kecamatan     : {len(kec_rows)}")
print(f"  shorelines    : {len(shorelines)} "
      f"({len(win_lines)} window + {len(hist_lines)} historical)")
print(f"  waves         : {waves['meanM']} m mean, {waves['maxM']} m max")
print(f"  thesis block  : {'ada' if thesis else 'TIDAK ADA'}")
