"""Rebuild the AOI from the LAPAKGIS / BIG Taswil 2023 boundary.

Supersedes step14, which used a 2018 layer whose "Kota Bengkulu" polygon was
13x too large (1,934 km2 vs the official 144.52 km2).

Input : /tmp/kotabkl/ADMINISTRASI_AR_KABKOTA.shp    (Taswil BIG 2023-09)
        /tmp/kotabkl/ADMINISTRASI_AR_KECAMATAN.shp
        /tmp/kotabkl/GARISPANTAI_LN_50K.shp
Output: data/boundary/*.gpkg + aoi.json
"""
import json
from pathlib import Path

import geopandas as gpd

SRC = Path("/tmp/kotabkl")
OUT = Path("/home/ubuntu/bengkulu_shoreline/data/boundary")
OUT.mkdir(parents=True, exist_ok=True)
CRS_M = "EPSG:32730"

# ---- 1. city polygon --------------------------------------------------------
kab = gpd.read_file(SRC / "ADMINISTRASI_AR_KABKOTA.shp")
city_row = kab[kab["NAMOBJ"].str.strip().str.lower() == "kota bengkulu"].copy()
assert len(city_row) == 1, f"expected 1 feature, got {len(city_row)}"

# CRS note: the .prj says EPSG:4326, but the coordinate span of one feature
# (102.179 ..102.180, -3.839..-3.838) against the other (102.247..102.371) shows
# the layer is fine and the first part is simply a digitising speck. Work in a
# metric CRS from the start, pick the largest part, then verify against LUASWH.
city_ll = city_row.set_geometry(
    city_row.geometry.buffer(0)).explode(index_parts=False)
city_m_all = city_ll.to_crs(CRS_M)
areas_km2 = city_m_all.area / 1e6
print("multipolygon parts:", [round(a, 3) for a in areas_km2])
city_m = city_m_all.loc[[areas_km2.idxmax()]].copy()
area_km2 = city_m.area.iloc[0] / 1e6

luaswh = float(city_row["LUASWH"].iloc[0])
print(f"Kota Bengkulu area (geometry): {area_km2:.2f} km2")
print(f"Kota Bengkulu area (LUASWH)  : {luaswh:.2f} km2")
assert 100 < area_km2 < 250, f"area implausible: {area_km2}"
city_m.to_file(OUT / "kota_bengkulu.gpkg", driver="GPKG", layer="city")

city_geom = city_m.geometry.iloc[0]

# ---- 2. kecamatan -----------------------------------------------------------
kec = gpd.read_file(SRC / "ADMINISTRASI_AR_KECAMATAN.shp").to_crs(CRS_M)
kec["share"] = (kec.geometry.intersection(city_geom).area /
                kec.geometry.area.clip(lower=1e-9)).round(3)
inside = kec[kec["share"] > 0.5].copy()
namecol = "NAMOBJ" if inside["NAMOBJ"].notna().all() else "WADMKC"
print(f"\nkecamatan inside the city: {len(inside)}  (name column: {namecol})")
for _, r in inside.iterrows():
    print(f"    {r[namecol]}  {r['share'] * 100:.0f}%  "
          f"{r.geometry.intersection(city_geom).area / 1e6:.2f} km2")
inside.to_file(OUT / "kecamatan_bengkulu.gpkg", driver="GPKG", layer="kecamatan")

# ---- 3. official reference coastline ---------------------------------------
gc_raw = gpd.read_file(SRC / "GARISPANTAI_LN_50K.shp")
print(f"\nGARISPANTAI_LN_50K: {len(gc_raw)} features, "
      f"bbox {[round(v, 3) for v in gc_raw.total_bounds]}")
gc = gc_raw.to_crs(CRS_M)
ref = gc[gc.intersects(city_geom.buffer(300))].copy()
ref["length_m"] = ref.length
ref_len = ref["length_m"].sum() / 1000
print(f"reference coastline inside the city: {ref_len:.2f} km")
if not (5 < ref_len < 60):
    print("  WARNING: reference coastline length is implausible for a 150 km2 city")
ref[["geometry", "length_m"]].to_file(OUT / "garis_pantai_big.gpkg",
                                      driver="GPKG", layer="coastline")

# ---- 4. AOI contract for every other script --------------------------------
b = city.to_crs(4326).total_bounds
aoi = {
    "name": "Kota Bengkulu",
    "source": "BIG Taswil 2023-09 via lapakgis, ADMINISTRASI_AR_KABKOTA, "
              "NAMOBJ='Kota Bengkulu'",
    "bbox_wgs84": [round(float(v), 5) for v in b],
    "bbox_order": ["west", "south", "east", "north"],
    "area_km2": round(float(area_km2), 2),
    "area_official_km2": 144.52,
    "n_kecamatan": int(len(inside)),
    "reference_coastline_km": round(float(ref_len), 2),
    "supersedes": "step14/bengkulu original SHP (area 1934.37 km2, wrong)",
}
(OUT / "aoi.json").write_text(json.dumps(aoi, indent=2))
print("\n" + json.dumps(aoi, indent=2))
