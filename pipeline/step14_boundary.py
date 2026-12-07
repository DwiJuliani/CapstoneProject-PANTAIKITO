"""Redo the AOI using the official BIG administrative boundary.

Input : /tmp/shp_in/ADMINISTRASIKABUPATEN_AR_50K.shp   (BIG / BAKOSURTANAL 50K)
        /tmp/shp_in/GARISRPANTAI_LN_50K.shp           (official reference coastline)
        /tmp/shp_in/ADMINISTRASIKECAMATAN_AR_50K.shp  (kecamatan, for the summary)

Output: data/boundary/kota_bengkulu.gpkg        official city polygon
        data/boundary/kecamatan_bengkulu.gpkg   the 9-10 kecamatan inside it
        data/boundary/garis_pantai_big.gpkg     official coastline clipped to the city
        data/boundary/aoi.json                  the bbox the dashboard uses

The city polygon replaces the OSM-derived bbox used in the first pass: the OSM
line ran 262 km along the whole west coast, far beyond the 26 km that is
actually Kota Bengkulu.
"""
import json
from pathlib import Path

import geopandas as gpd

SRC = Path("/tmp/shp_in")
ROOT = Path("/home/ubuntu/bengkulu_shoreline")
OUT = ROOT / "data" / "boundary"
OUT.mkdir(parents=True, exist_ok=True)

CRS_M = "EPSG:32730"

# ---- 1. the city ------------------------------------------------------------
kab = gpd.read_file(SRC / "ADMINISTRASIKABUPATEN_AR_50K.shp")
print("kabupaten/kota in the file:")
for n in kab["NAMOBJ"]:
    print("   ", n)

city = kab[kab["NAMOBJ"].str.strip().str.lower() == "kota bengkulu"]
assert len(city) == 1, f"expected 1 Kota Bengkulu polygon, got {len(city)}"
city = city.to_crs(CRS_M)
print("\ncity area (km2):", round(city.area.iloc[0] / 1e6, 2))
print("city bbox (deg):", [round(v, 4) for v in
                           city.to_crs(4326).total_bounds])
city.to_file(OUT / "kota_bengkulu.gpkg", driver="GPKG", layer="city")

# ---- 2. kecamatan inside the city ------------------------------------------
kec = gpd.read_file(SRC / "ADMINISTRASIKECAMATAN_AR_50K.shp").to_crs(CRS_M)
city_geom = city.geometry.iloc[0]
kec_ll = gpd.read_file(SRC / "ADMINISTRASIKECAMATAN_AR_50K.shp")
cand = kec[kec.intersects(city_geom)].copy()
# keep those that genuinely overlap the city, not just touch it
cand["share"] = (cand.geometry.intersection(city_geom).area /
                 cand.geometry.area).round(3)
inside = cand[cand["share"] > 0.5].copy()
cols = [c for c in ("WADMKC", "WADMKK", "NAMOBJ", "share") if c in inside.columns]
print(f"\nkecamatan mostly inside the city: {len(inside)}")
if "WADMKC" in inside.columns:
    for _, r in inside.iterrows():
        print(f"    {r['WADMKC']}  ({r['share'] * 100:.0f}% inside)")
inside[cols + ["geometry"]].to_file(OUT / "kecamatan_bengkulu.gpkg",
                                    driver="GPKG", layer="kecamatan")

# ---- 3. official reference coastline ---------------------------------------
gc = gpd.read_file(SRC / "GARISRPANTAI_LN_50K.shp").to_crs(CRS_M)
buf = city_geom.buffer(500)          # tolerate the boundary running offshore
ref = gc[gc.intersects(buf)].copy()
print(f"\nBIG coastline segments inside the city: {len(ref)}")
if len(ref):
    ref["length_m"] = ref.length
    print(f"    total length: {ref['length_m'].sum() / 1000:.2f} km")
    print(f"    columns: {[c for c in ref.columns if c != 'geometry'][:8]}")
    ref[["geometry", "length_m"]].to_file(OUT / "garis_pantai_big.gpkg",
                                          driver="GPKG", layer="coastline")

# ---- 4. the AOI the dashboard and the analysis must use --------------------
b = city.to_crs(4326).total_bounds
aoi = {"name": "Kota Bengkulu",
       "source": "BIG ADMINISTRASIKABUPATEN_AR_50K, NAMOBJ='Kota Bengkulu'",
       "bbox_wgs84": [round(float(v), 5) for v in b],
       "bbox_order": ["west", "south", "east", "north"],
       "area_km2": round(float(city.area.iloc[0] / 1e6), 2),
       "reference_coastline_km": round(float(ref.length.sum() / 1000), 2)
       if len(ref) else None}
(OUT / "aoi.json").write_text(json.dumps(aoi, indent=2))
print("\nAOI written:", json.dumps(aoi, indent=2))
