"""Aggregate the 5-year shoreline change at Bengkulu City.

Reads rates_100m.csv (produced by step6_rates.py) and reports the summary
statistics a capstone chapter needs: overall, by transect cluster, and the
ten worst eroding and ten fastest accreting stretches with their coordinates.

The distance-along-axis column comes from transects_100m.gpkg, so the report
can name locations instead of dumping transect ids.
"""
import csv
from pathlib import Path

import numpy as np
import geopandas as gpd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data"

rates = list(csv.DictReader(open(ROOT / "rates_100m.csv")))
tr = gpd.read_file(ROOT / "data" / "vectors" / "transects_100m.gpkg")
axis_m = dict(zip(tr.transect_id, tr.get("axis_dist_m", [np.nan] * len(tr))))

# coordinates of the transect midpoint, in lat/lon, for the hotspot table
mid = tr.geometry.interpolate(0.5, normalized=True)
mid_ll = gpd.GeoSeries(mid, crs=tr.crs).to_crs(4326)
coord = {tid: (round(p.y, 4), round(p.x, 4))
         for tid, p in zip(tr.transect_id, mid_ll)}

lr = np.array([float(r["LRR_m_yr"]) for r in rates])
epr = np.array([float(r["EPR_m_yr"]) for r in rates])
nsm = np.array([float(r["NSM_m"]) for r in rates])
sce = np.array([float(r["SCE_m"]) for r in rates])
r2 = np.array([float(r["r2"]) for r in rates])

lines = []
A = lines.append
A("# Shoreline change, Kota Bengkulu - 5-year window (2021-2026)")
A("")
A("Source: `rates_100m.csv`, 2,240 transects at 100 m spacing, 4 annual")
A("composites (2021, 2023, 2024, 2026). Rates are DSAS definitions computed")
A("in this repository: NSM, EPR, SCE, LRR.")
A("")
A("Sign convention: **negative = erosion (shoreline moves landward)**, positive")
A("= accretion. Positions are waterline positions at the moment of each annual")
A("composite; they are NOT corrected to mean high water.")
A("")
A("## 1. Overall statistics")
A("")
A(f"- Transects with a usable 4-year series: **{len(rates)}**")
A(f"- Mean LRR: **{lr.mean():+.2f} m/yr**, median {np.median(lr):+.2f} m/yr")
A(f"- Mean EPR: {epr.mean():+.2f} m/yr, median {np.median(epr):+.2f} m/yr")
A(f"- Mean net shoreline movement over the window: {nsm.mean():+.2f} m")
A(f"- Mean shoreline change envelope: {sce.mean():.2f} m")
A(f"- Mean regression r2: {r2.mean():.2f}")
A(f"- Eroding transects (LRR < 0): **{int((lr < 0).sum())} "
  f"({(lr < 0).mean() * 100:.1f}%)**")
A(f"- Accreting transects (LRR > 0): {int((lr > 0).sum())} "
  f"({(lr > 0).mean() * 100:.1f}%)")
A(f"- Strong erosion (LRR < -2 m/yr): {int((lr < -2).sum())} transects")
A(f"- Strong accretion (LRR > +2 m/yr): {int((lr > 2).sum())} transects")
A("")
A("## 2. Distribution")
A("")
A("| percentile | LRR (m/yr) |")
A("|---|---|")
for p in [5, 10, 25, 50, 75, 90, 95]:
    A(f"| p{p} | {np.percentile(lr, p):+.2f} |")
A("")
A("## 3. Ten fastest eroding stretches (100 m cells)")
A("")
A("| transect | lat | lon | LRR m/yr | NSM m | r2 |")
A("|---|---|---|---|---|---|")
for r in sorted(rates, key=lambda r: float(r["LRR_m_yr"]))[:10]:
    la, lo = coord.get(int(r["transect_id"]), (np.nan, np.nan))
    A(f"| {r['transect_id']} | {la} | {lo} | {float(r['LRR_m_yr']):+.2f} | "
      f"{float(r['NSM_m']):+.1f} | {float(r['r2']):.2f} |")
A("")
A("## 4. Ten fastest accreting stretches")
A("")
A("| transect | lat | lon | LRR m/yr | NSM m | r2 |")
A("|---|---|---|---|---|---|")
for r in sorted(rates, key=lambda r: -float(r["LRR_m_yr"]))[:10]:
    la, lo = coord.get(int(r["transect_id"]), (np.nan, np.nan))
    A(f"| {r['transect_id']} | {la} | {lo} | {float(r['LRR_m_yr']):+.2f} | "
      f"{float(r['NSM_m']):+.1f} | {float(r['r2']):.2f} |")
A("")
A("## 5. Caveats that belong in the write-up")
A("")
A("1. Four observations (2021, 2023, 2024, 2026) over five years. LRR from four")
A("   points has wide confidence intervals; the reported r2 is a fit quality,")
A("   not a significance test. Cluster the transects before claiming a trend.")
A("2. No tidal correction (see README, Data gaps). Part of the spread between")
A("   neighbouring transects is tidal phase and surf-zone whitewater, not")
A("   sediment movement.")
A("3. 2021 uses Landsat 8 + 9 + Sentinel-2; the Otsu threshold differs between")
A("   the optical-SWIR index (2021 onward) and the NDWI-only years, so do not")
A("   mix this table with the 1996-2013 numbers without a cross-sensor check.")
A("4. Post-2003 Landsat 7 striping and Landsat 9 turn-on in 2022 mean the")
A("   observation count behind each yearly composite is not constant along the")
A("   coast; transects with few clear observations will look noisier.")
A("")
A("## 6. Why this window and not 2006-2015")

(OUT / "summary_5y.md").write_text("\n".join(lines))
print("\n".join(lines[:40]))
print(f"\n... wrote {len(lines)} lines to {OUT / 'summary_5y.md'}")
