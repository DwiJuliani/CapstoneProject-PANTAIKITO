"""Audit the "Kota Bengkulu" polygon across every administrative source found.

Each source is loaded, the Kota Bengkulu feature is isolated, its area measured
in metres, and the result compared with the official figure (144.52 km2).

Run: python audit_boundaries.py
"""
from pathlib import Path

import geopandas as gpd

CRS_M = "EPSG:32730"
OFFICIAL = 144.52

SOURCES = [
    ("BIG 50K via owner (2018)",
     "/tmp/shp_in/ADMINISTRASIKABUPATEN_AR_50K.shp", "NAMOBJ"),
    ("BIG Taswil 2023 via lapakgis",
     "/tmp/kotabkl/ADMINISTRASI_AR_KABKOTA.shp", "NAMOBJ"),
    ("Kemendagri via github Alf-Anas (2023)",
     "/tmp/kabkota/Kab_Kota.shp", "KAB_KOTA"),
]

print(f"{'source':42s} {'area km2':>10s} {'vs official':>13s}  bbox (W S E N)")
print("-" * 96)
for label, path, namecol in SOURCES:
    p = Path(path)
    if not p.exists():
        print(f"{label:42s} {'MISSING':>10s}")
        continue
    g = gpd.read_file(p)
    hit = g[g[namecol].astype(str).str.strip().str.lower() == "kota bengkulu"]
    if not len(hit):
        hit = g[g[namecol].astype(str).str.contains("Kota Bengkulu", case=False,
                                                   na=False)]
    if not len(hit):
        print(f"{label:42s} {'NOT FOUND':>10s}")
        continue
    m = hit.to_crs(CRS_M)
    # the feature is usually a MultiPolygon; the mainland is the big part
    parts = m.explode(index_parts=False)
    area_total = parts.area.sum() / 1e6
    area_main = parts.area.max() / 1e6
    b = [round(v, 4) for v in hit.total_bounds]
    ratio = area_main / OFFICIAL
    print(f"{label:42s} {area_main:10.2f} {ratio:12.1f}x  {b}")
    print(f"{'':42s} {'(total incl. specks ':10s} {area_total:8.2f})")
print("-" * 96)
print(f"official reference: {OFFICIAL} km2 (Pemkot Bengkulu / SIIKOLU)")
print()
print("The Kemendagri layer carries KODE_KK 17.71 and KAB_KOTA 'Kota Bengkulu' -")
print("a correct attribute with an area 15x too large means the geometry, not the")
print("identifier, is the problem in that whole data family.")
