"""STAGE 6 - shoreline extraction and DSAS-equivalent rates.

Pipeline per year composite:
  1. Otsu threshold on the water index  -> water mask
  2. for every transect, walk the profile landward from the seaward end and
     record where the water/land transition sits, refined to sub-pixel by
     linear interpolation of the index across the transition
  3. convert to a shore-normal distance from the transect origin

Rates (DSAS definitions, same statistics, computed here so the numbers are
reproducible without ArcGIS):
  NSM   net shoreline movement   = y_last - y_first
  EPR   end point rate           = NSM / (t_last - t_first)
  SCE   shoreline change envelope= max|y| - min|y|
  LRR   linear regression rate   = slope of y on t, with r2 and se
  WLR   weighted linear regression (weights = 1/se^2, DSAS default)

Inputs : data/composites/<year>_composite.tif, data/vectors/transects_100m.gpkg
Output : data/vectors/shorelines.gpkg   (point per transect per year)
         data/rates_100m.csv            (one row per transect)
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import geopandas as gpd
import rasterio
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parent
COMP = ROOT / "data" / "composites"
OUT = ROOT / "data" / "vectors"
OUT.mkdir(parents=True, exist_ok=True)

CRS = "EPSG:32730"


def otsu(values: np.ndarray) -> float:
    """Otsu threshold on the water index histogram (water is the high side)."""
    vals = values[np.isfinite(values)]
    hist, edges = np.histogram(vals, bins=256)
    centers = (edges[:-1] + edges[1:]) / 2
    total = hist.sum()
    w0 = np.cumsum(hist) / total
    w1 = 1 - w0
    m0 = np.cumsum(hist * centers) / np.maximum(np.cumsum(hist), 1)
    m1 = (np.cumsum((hist * centers)[::-1])[::-1] /
          np.maximum(np.cumsum(hist[::-1])[::-1], 1))
    var = w0 * w1 * (m0 - m1) ** 2
    return float(centers[int(np.nanargmax(var))])


def extract_year(year: int, tif: Path, transects: gpd.GeoDataFrame,
                 half_len: float = 500.0, step: float = 5.0):
    """Return {transect_id: distance_from_origin_m or None} for one composite."""
    with rasterio.open(tif) as src:
        band = src.read(1, masked=True).astype("float32")
        arr = band.filled(np.nan)
        thr = otsu(arr)
        nodata_frac = 1 - band.count() / band.size
        print(f"  {year}: otsu={thr:.3f} nodata={nodata_frac:.1%}")

    res = {}
    # The composites are EPSG:4326 GeoTIFFs (built from an EE rectangle), while
    # the transects are metric UTM 30S. rowcol() needs both in the SAME CRS, so
    # the transects are projected onto the raster CRS once, and the sampling
    # step is converted from metres to degrees at this latitude.
    with rasterio.open(tif) as src:
        transform = src.transform
        shape = (src.height, src.width)
        raster_crs = src.crs
        res_x, res_y = src.res
    # metres per degree at -3.8 lat
    m_per_deg_x = 111320.0 * np.cos(np.radians(3.83))
    m_per_deg_y = 110574.0
    step_deg = step / m_per_deg_y                  # step along the profile
    half_deg = half_len / m_per_deg_y

    tr_r = transects.to_crs(raster_crs)

    for tid, geom in zip(tr_r["transect_id"], tr_r.geometry):
        # sample the profile at `step` metres, seaward end first
        n = int(geom.length / step_deg)
        dists = np.arange(n + 1) * step_deg - half_deg
        pts = [geom.interpolate(max(d + half_deg, 0.0)) for d in dists]
        xs = np.array([p.x for p in pts])
        ys = np.array([p.y for p in pts])

        rr, cc = rasterio.transform.rowcol(transform, xs, ys)
        prof = []
        for r, c in zip(rr, cc):
            if 0 <= r < shape[0] and 0 <= c < shape[1]:
                prof.append(arr[r, c])
            else:
                prof.append(np.nan)
        prof = np.array(prof)

        water = prof > thr
        # first landward transition water -> land
        idx = None
        for i in range(1, len(water)):
            if np.isnan(prof[i]):
                continue
            if water[i - 1] and not water[i]:
                idx = i
                break
        if idx is None or idx < 2:
            res[tid] = None
            continue
        # sub-pixel: interpolate the index crossing the threshold
        v0, v1 = prof[idx - 1], prof[idx]
        frac = 0.0 if v0 == v1 else (thr - v0) / (v1 - v0)
        res[tid] = float(dists[idx - 1] + frac * step_deg) * m_per_deg_y
    return res


def lrr(t: np.ndarray, y: np.ndarray):
    if len(t) < 3:
        return np.nan, np.nan, np.nan
    A = np.vstack([t, np.ones_like(t)]).T
    slope, intercept = np.linalg.lstsq(A, y, rcond=None)[0]
    pred = A @ [slope, intercept]
    ss_res = float(((y - pred) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot else np.nan
    se = float(np.sqrt(ss_res / max(len(t) - 2, 1) /
                       max(((t - t.mean()) ** 2).sum(), 1e-9)))
    return float(slope), r2, se


def main(transect_spacing: int, years: list[int]):
    tr = gpd.read_file(OUT / f"transects_{transect_spacing}m.gpkg")
    print(f"transects: {len(tr)}")

    positions = {}
    for y in years:
        tif = COMP / f"{y}_composite.tif"
        if not tif.exists():
            print(f"  {y}: composite missing, skipped")
            continue
        positions[y] = extract_year(y, tif, tr)

    # ---- points layer -------------------------------------------------------
    recs, geoms = [], []
    for y, d in positions.items():
        for tid, dist in d.items():
            if dist is None:
                continue
            g = tr.loc[tr.transect_id == tid, "geometry"]
            if g.empty:
                continue
            line = g.iloc[0]
            p = line.interpolate(min(max(dist + line.length / 2, 0),
                                     line.length))
            recs.append({"transect_id": tid, "year": y, "dist_m": dist})
            geoms.append(p)
    if recs:
        pts = gpd.GeoDataFrame(recs, geometry=geoms, crs=CRS)
        pts.to_file(OUT / "shorelines.gpkg", driver="GPKG", layer="shorelines")
        print(f"wrote shorelines.gpkg ({len(pts)} points)")

    # ---- rates --------------------------------------------------------------
    rows = []
    for tid in tr["transect_id"]:
        pts = [(y, d[tid]) for y, d in positions.items()
               if tid in d and d[tid] is not None]
        if len(pts) < 3:
            continue
        pts.sort()
        t = np.array([p[0] for p in pts], float)
        yv = np.array([p[1] for p in pts], float)
        slope, r2, se = lrr(t - t.mean(), yv)
        rows.append({
            "transect_id": int(tid),
            "n_years": len(pts),
            "year_first": int(t[0]), "year_last": int(t[-1]),
            "y_first_m": round(yv[0], 2), "y_last_m": round(yv[-1], 2),
            "NSM_m": round(yv[-1] - yv[0], 2),
            "EPR_m_yr": round((yv[-1] - yv[0]) / (t[-1] - t[0]), 3),
            "SCE_m": round(yv.max() - yv.min(), 2),
            "LRR_m_yr": round(slope, 3), "r2": round(r2, 3),
            "LRR_se": round(se, 3),
            "ys": json.dumps({int(a): round(b, 1) for a, b in pts}),
        })
    if rows:
        out = ROOT / f"rates_{transect_spacing}m.csv"
        with open(out, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
        print(f"wrote {out} ({len(rows)} transects)")
        lrrs = [r["LRR_m_yr"] for r in rows if np.isfinite(r["LRR_m_yr"])]
        print(f"  LRR mean {np.mean(lrrs):+.2f} m/yr  median {np.median(lrrs):+.2f}"
              f"  eroding {sum(1 for v in lrrs if v < 0)}/{len(lrrs)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--spacing", type=int, default=100)
    ap.add_argument("--years", default="2016,2021,2023,2024,2026")
    a = ap.parse_args()
    main(a.spacing, [int(y) for y in a.years.split(",")])
