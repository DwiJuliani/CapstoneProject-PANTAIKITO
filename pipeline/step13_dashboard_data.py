"""Build a self-contained Leaflet dashboard.

Everything is inlined into one index.html: the shoreline points, the rates, the
transects. No server, no API, no CORS - open the file and it runs. That matters
for a capstone hand-off: the file keeps working after this machine goes away.

Data sources (read at build time, nothing typed by hand):
  dist/rates_full.json          rates_100m.csv with the per-year series parsed
  data/vectors/shorelines.gpkg  extracted shoreline points, all years
  data/vectors/transects_100m.gpkg
"""
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parent
DASH = ROOT / "dashboard"
DASH.mkdir(exist_ok=True)

# ---------------------------------------------------------------- load data --
rates = pd.read_json(ROOT / "dist" / "rates_full.json")
sl = gpd.read_file(ROOT / "data" / "vectors" / "shorelines.gpkg").to_crs(4326)
tr = gpd.read_file(ROOT / "data" / "vectors" / "transects_100m.gpkg")

# rate points, keyed by transect
mid = tr.geometry.interpolate(0.5, normalized=True)
rate_pts = pd.DataFrame({
    "tid": tr["transect_id"].astype(int),
    "lon": mid.x.round(6), "lat": mid.y.round(6),
})
rates["transect_id"] = rates["transect_id"].astype(int)
m = rates.merge(rate_pts, left_on="transect_id", right_on="tid", how="left")
m["lon"] = m["lon"].round(6)
m["lat"] = m["lat"].round(6)

# shoreline lines: connect consecutive transects per year, grouped by year
lines = {}
for y, g in sl.groupby("year"):
    g = g.sort_values("transect_id")
    lines[int(y)] = [[round(p.y, 6), round(p.x, 6)] for p in g.geometry]

# transect segments (for the vector layer, sampled every 4th to keep size sane)
tsegs = []
for tid, geom in zip(tr["transect_id"], tr.geometry):
    if int(tid) % 4:
        continue
    pts = [geom.interpolate(i / 4, normalized=True) for i in range(5)]
    tsegs.append({"id": int(tid),
                  "c": [[round(p.y, 6), round(p.x, 6)] for p in pts]})

# summary numbers, computed here - never hardcoded
lr = m["LRR_m_yr"].astype(float)
summary = {
    "n": int(len(m)),
    "mean_lrr": round(float(lr.mean()), 2),
    "median_lrr": round(float(lr.median()), 2),
    "eroding_pct": round(float((lr < 0).mean() * 100), 1),
    "years": sorted(lines.keys()),
}

payload = {
    "lines": lines,
    "rates": m[["transect_id", "lon", "lat", "LRR_m_yr", "EPR_m_yr", "NSM_m",
                "SCE_m", "r2", "n_years", "year_first", "year_last", "ys"]]
    .to_dict(orient="records"),
    "transects": tsegs,
    "summary": summary,
}
(DASH / "data.json").write_text(json.dumps(payload, separators=(",", ":")))
print("data.json", (DASH / "data.json").stat().st_size / 1e6, "MB",
      "| transects", summary["n"], "| years", summary["years"])
print("mean LRR", summary["mean_lrr"], "eroding", summary["eroding_pct"], "%")
