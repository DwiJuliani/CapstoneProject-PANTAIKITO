"""Regenerate data_history.js with the corrected 5-year numbers.

Fixes the bug in step23: the rate table had been filtered on `year_first >= 2021`
which matched only 30 transects, because LRR in that file is computed from the
9-point 1996-2026 series. The rates here come from a dedicated re-run of
step6_rates.py over 2021/2023/2024/2026 only, clipped to the thesis extent.

Inputs : rates_100m.csv (re-run for the 4 window years)
         data/vectors/shorelines.gpkg (same re-run)
         data/ancillary/waves_*.json
Output : ~/capstone/dashboard/data_history.js
         data/vector/kota5/*.gpkg / .csv
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyproj
from shapely.geometry import box

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
OUT5 = ROOT / "data" / "vector" / "kota5"
OUT5.mkdir(parents=True, exist_ok=True)
DASH = Path("/home/ubuntu/capstone/dashboard")
CRS = "EPSG:32730"

WINDOW = [2021, 2023, 2024, 2026]
TIF_BOUNDS = (102.21903, -3.98151, 102.35189, -3.75487)

# ---- extent (identical to the thesis raster) --------------------------------
t = pyproj.Transformer.from_crs(4326, CRS, always_xy=True)
x1, y1 = t.transform(TIF_BOUNDS[0], TIF_BOUNDS[1])
x2, y2 = t.transform(TIF_BOUNDS[2], TIF_BOUNDS[3])
extent = box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)).buffer(150)

# ---- transects inside ------------------------------------------------------
tr = gpd.read_file(ROOT / "data" / "vectors" / "transects_100m.gpkg").to_crs(CRS)
mid = tr.geometry.interpolate(0.5, normalized=True)
pts = gpd.GeoDataFrame({"transect_id": tr["transect_id"]}, geometry=mid, crs=CRS)
keep = set(pts[pts.within(extent)]["transect_id"].astype(int))
print(f"transects inside the extent: {len(keep)} of {len(tr)}")

# ---- rates ------------------------------------------------------------------
rates_all = pd.read_csv(ROOT / "rates_100m.csv")
rates = rates_all[rates_all["transect_id"].isin(keep)].copy()
lr = rates["LRR_m_yr"].astype(float)
print(f"rate rows: {len(rates)}")
print(f"  mean LRR {lr.mean():+.3f}  median {lr.median():+.3f}  "
      f"eroding {(lr < 0).mean() * 100:.1f} %")

# ---- shoreline lines, window only ------------------------------------------
sl_all = gpd.read_file(ROOT / "data" / "vectors" / "shorelines.gpkg").to_crs(CRS)
sl = sl_all[sl_all["transect_id"].isin(keep) & sl_all["year"].isin(WINDOW)]
sl_ll = sl.to_crs(4326)
lines = {}
for y, g in sl_ll.groupby("year"):
    g = g.sort_values("transect_id")
    lines[int(y)] = [[round(p.y, 5), round(p.x, 5)] for p in g.geometry]
print("shoreline lines:", {k: len(v) for k, v in sorted(lines.items())})

# ---- per-period change ------------------------------------------------------
by_year = defaultdict(list)
for y, g in sl.groupby("year"):
    by_year[int(y)] = list(g["dist_m"].astype(float))
trend = []
ys = sorted(by_year)
for i in range(1, len(ys)):
    y0, y1 = ys[i - 1], ys[i]
    a, b = by_year[y0], by_year[y1]
    n = min(len(a), len(b))
    d = [b[j] - a[j] for j in range(n)]
    trend.append({"pair": f"{y0}-{y1}",
                  "mean_change_m": round(sum(d) / len(d), 2),
                  "per_year_m": round(sum(d) / len(d) / (y1 - y0), 2),
                  "span_years": y1 - y0, "n": n})
print("\nper-period change:")
for x in trend:
    print(f"  {x['pair']:10s} {x['mean_change_m']:+7.2f} m "
          f"= {x['per_year_m']:+6.2f} m/yr (n={x['n']})")

# ---- waves ------------------------------------------------------------------
wave_files = sorted((ROOT / "data" / "ancillary").glob("waves_*.json"))
monthly = defaultdict(list)
for f in wave_files:
    d = json.loads(f.read_text())
    for ts, v in zip(d["hourly"]["time"], d["hourly"]["wave_height"]):
        if v is not None and 2021 <= int(ts[:4]) <= 2026:
            monthly[ts[:7]].append(v)
waves = {k: round(sum(v) / len(v), 3) for k, v in sorted(monthly.items())}
allv = sorted(v for m in monthly.values() for v in m)
wave_stats = {"n_months": len(waves), "n_stations": len(wave_files),
              "mean_m": round(sum(allv) / len(allv), 3),
              "p90_m": round(allv[int(len(allv) * 0.9)], 3),
              "max_m": round(allv[-1], 3),
              "source": "Open-Meteo Marine API (ERA5), 5 stasiun lepas Bengkulu"}
print("\nwaves:", wave_stats)

# ---- summary ----------------------------------------------------------------
summary = {
    "window": WINDOW,
    "n_transects": int(len(rates)),
    "n_observations": len(WINDOW),
    "mean_lrr": round(float(lr.mean()), 3),
    "median_lrr": round(float(lr.median()), 3),
    "eroding_pct": round(float((lr < 0).mean() * 100), 1),
    "eroding_n": int((lr < 0).sum()),
    "accreting_n": int((lr > 0).sum()),
    "p10_lrr": round(float(lr.quantile(0.1)), 2),
    "p90_lrr": round(float(lr.quantile(0.9)), 2),
    "extent": "extent data tesis (102.21903-102.35189 E, -3.98151..-3.75487 S)",
    "sensor": "Landsat 8/9 + Sentinel-2, MNDWI - identik sepanjang window",
    "method": ("komposit tahunan MNDWI -> Otsu -> transect tegak lurus 100 m "
               "-> posisi sub-piksel -> LRR"),
    "caveats": [
        "4 observasi dalam 5 tahun: r2 adalah kualitas fit, bukan uji signifikansi",
        "posisi waterline belum dikoreksi pasang surut",
        "tidak ada validasi lapangan",
        "tidak boleh dicampur dengan seri 1996-2018 (beda sensor/indeks)",
    ],
}
print("\nsummary:", json.dumps(summary, indent=2, ensure_ascii=False))

# ---- write ------------------------------------------------------------------
payload = {"lines": lines, "trend": trend, "summary": summary,
           "waves_monthly": waves, "waves_stats": wave_stats}
out = DASH / "data_history.js"
out.write_text(
    "// generated by bengkulu_shoreline/step24_dashboard_data.py\n"
    "// window 2021-2026, Kota Bengkulu extent, single instrument family\n"
    "const HISTORY = " + json.dumps(payload, separators=(",", ":")) + ";\n")
print(f"\nwrote {out} ({out.stat().st_size / 1024:.0f} KB)")

sl.to_file(OUT5 / "kotabengkulu_shorelines_5yr.gpkg", driver="GPKG",
           layer="shorelines")
tr[tr["transect_id"].isin(keep)].to_file(
    OUT5 / "kotabengkulu_transects_5yr.gpkg", driver="GPKG", layer="transects")
rates.to_csv(OUT5 / "kotabengkulu_rates_5yr.csv", index=False)
(OUT5 / "kotabengkulu_summary_5yr.json").write_text(
    json.dumps(summary, indent=2, ensure_ascii=False))
print("wrote 5-year products to", OUT5)
for f in sorted(OUT5.iterdir()):
    print(f"  {f.name:40s} {f.stat().st_size / 1024:8.1f} KB")
