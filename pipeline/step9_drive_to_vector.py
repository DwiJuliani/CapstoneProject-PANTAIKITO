"""STAGE 9 - vector products from the Drive class rasters.

The Drive folder holds five 3-band uint8 GeoTIFFs (data2019..data2023.tif,
EPSG:4326, 30 m). They are land/water class maps rendered with a colour ramp,
not raw reflectance. This script turns them into the three vector products a
GIS workflow actually needs:

  1. vector/<year>_shoreline_drive.gpkg   - the water/land boundary, USED BY NO
                                            OTHER STAGE, kept as an independent
                                            second opinion on shoreline position
  2. vector/<year>_water_drive.gpkg       - the water polygons themselves
  3. vector/change_<y0>_<y1>_drive.gpkg   - per-cell erosion / accretion strips

Method for the shoreline: the rasters carry a colour ramp rather than a hard
two-value mask, so the water class is identified by the blue-dominant pixels
and the boundary is taken as the 0.5 contour between water and land. Because
the source pixel is 30 m, the boundary is blocky - it is simplified to 10 m
and the original vertex count is reported so the error is on the record.
"""
import json
from pathlib import Path

import numpy as np
import geopandas as gpd
import rasterio
import rasterio.features
from shapely.geometry import shape, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent
SRC = Path("/tmp/gdrive_tif")            # where the Drive rasters were pulled
OUTV = ROOT / "data" / "vector"
OUTV.mkdir(parents=True, exist_ok=True)

YEARS = ["2019", "2020", "2021", "2022", "2023"]


def water_mask(tif: Path) -> tuple[np.ndarray, dict]:
    """Return a boolean water mask and the raster profile."""
    with rasterio.open(tif) as s:
        r = s.read(1).astype(int)
        g = s.read(2).astype(int)
        b = s.read(3).astype(int)
        prof = s.profile
        tr = s.transform
        crs = s.crs
    # The layouts label the classes Air (blue) and Daratan (green). In these
    # rasters the water side is the blue-dominant, darker region.
    water = (b > r) & (b >= g)
    prof.update(dtype="uint8", count=1, nodata=0, compress="lzw")
    return water.astype(np.uint8), {"profile": prof, "transform": tr, "crs": crs}


def polygons_from(mask: np.ndarray, meta: dict) -> gpd.GeoDataFrame:
    feats = list(rasterio.features.shapes(mask, mask=mask == 1,
                                          transform=meta["transform"]))
    geoms = [shape(f[0]) for f in feats]
    if not geoms:
        return gpd.GeoDataFrame(geometry=[], crs=meta["crs"])
    return gpd.GeoDataFrame(geometry=geoms, crs=meta["crs"])


def main():
    summary = {}
    for y in YEARS:
        tif = SRC / f"data{y}.tif"
        if not tif.exists():
            print(f"{y}: missing {tif}")
            continue
        mask, meta = water_mask(tif)
        frac = mask.mean() * 100
        poly = polygons_from(mask, meta)
        poly["year"] = int(y)
        poly["class"] = "air"

        # keep only polygons above one source pixel so slivers do not bloat the
        # file; 30 m pixel -> 900 m2
        poly["area_m2"] = poly.to_crs(32730).area
        poly = poly[poly["area_m2"] > 900].copy()

        dest_poly = OUTV / f"{y}_water_drive.gpkg"
        poly.to_file(dest_poly, driver="GPKG", layer="water")
        print(f"{y}: water {frac:5.1f}%  polygons {len(poly):4d}  -> {dest_poly.name}")

        # shoreline = boundary of the merged water body, simplified to 10 m
        merged = unary_union(list(poly.geometry))
        line = merged.boundary
        line_m = gpd.GeoDataFrame(geometry=[line], crs=meta["crs"]).to_crs(32730)
        n_raw = len(gpd.GeoSeries([line_m.geometry.iloc[0]]).explode().iloc[0]
                    .coords)
        simp = line_m.copy()
        simp["geometry"] = line_m.simplify(10.0)
        simp["year"] = int(y)
        dest_line = OUTV / f"{y}_shoreline_drive.gpkg"
        simp.to_file(dest_line, driver="GPKG", layer="shoreline")
        summary[y] = {"water_pct": round(float(frac), 2),
                      "polygons": int(len(poly)),
                      "vertices_raw": int(n_raw)}

        # keep a universal-format copy too, so it opens anywhere
        simp.to_crs(4326).to_file(OUTV / f"{y}_shoreline_drive.geojson",
                                  driver="GeoJSON")

    # ---- change strips between the first and last year ---------------------
    if all(y in summary for y in (YEARS[0], YEARS[-1])):
        a = gpd.read_file(OUTV / f"{YEARS[0]}_water_drive.gpkg")
        b = gpd.read_file(OUTV / f"{YEARS[-1]}_water_drive.gpkg")
        wa = unary_union(list(a.geometry))
        wb = unary_union(list(b.geometry))
        gained = wb.difference(wa)          # water where it was land -> erosion
        lost = wa.difference(wb)            # land where it was water -> accretion
        rows = []
        for cls, geom in (("abrasi", gained), ("akresi", lost)):
            parts = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
            for p in parts:
                if p.area < 1e-7:
                    continue
                rows.append({"kelas": cls, "geometry": p})
        if rows:
            ch = gpd.GeoDataFrame(rows, crs=a.crs)
            ch["area_m2"] = ch.to_crs(32730).area
            ch["area_ha"] = (ch["area_m2"] / 1e4).round(4)
            ch = ch[ch["area_ha"] > 0.01]
            ch.to_file(OUTV / f"change_{YEARS[0]}_{YEARS[-1]}_drive.gpkg",
                       driver="GPKG", layer="change")
            ch.to_crs(4326).to_file(
                OUTV / f"change_{YEARS[0]}_{YEARS[-1]}_drive.geojson",
                driver="GeoJSON")
            print(f"\nchange {YEARS[0]}->{YEARS[-1]}: "
                  f"abrasi {ch[ch.kelas=='abrasi'].area_ha.sum():.1f} ha, "
                  f"akresi {ch[ch.kelas=='akresi'].area_ha.sum():.1f} ha")

    (OUTV / "vector_summary.json").write_text(json.dumps(summary, indent=2))
    print("\nwrote", OUTV / "vector_summary.json")


if __name__ == "__main__":
    main()
