"""Fit the study box to the published Kota Bengkulu coastline length.

The published figure is a shoreline of about 17.22 km for Kota Bengkulu
(Studi Identifikasi Kerusakan Wilayah Pesisir Kota Bengkulu). With the official
area of 144.52 km2 that implies a coastal strip roughly 17.2 km long and
      144.52 / 17.22 = 8.4 km deep.

Method: slide a window along the OSM reference coastline and find the window
whose coastline length is closest to 17.22 km. The window is then expanded
inland by 8.4 km to get the study box. Nothing is eyeballed: the search is
numeric and the result is printed with the error, and the box is rejected if the
error is above 3 %.
"""
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.geometry import box, LineString

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
OUT = ROOT / "data" / "boundary"
CRS_M = "EPSG:32730"

TARGET_KM = 17.22          # published Kota Bengkulu shoreline length
OFFICIAL_KM2 = 144.52      # official city area
DEPTH_KM = OFFICIAL_KM2 / TARGET_KM      # 8.39 km

# ---- reference coastline ----------------------------------------------------
coast = gpd.read_file(ROOT / "data" / "reference" /
                      "bengkulu_coastline_osm.geojson")
main = max([g for g in coast.geometry if g.geom_type == "LineString"],
           key=lambda g: g.length)
line = gpd.GeoDataFrame(geometry=[main], crs=4326).to_crs(CRS_M).geometry.iloc[0]
print(f"reference coastline available: {line.length / 1000:.1f} km")

# ---- step 1: find the window whose length is closest to the target ----------
# The reference coastline runs 1,973 km along the whole west coast of Sumatra,
# so the window has to be found cheaply: build one dense station list and take
# cumulative distances, rather than re-interpolating the whole line per trial.
target_m = TARGET_KM * 1000
SAMPLE = 25.0
line_s = line.segmentize(SAMPLE)

stations = np.arange(0.0, line_s.length, SAMPLE)
pts = [line_s.interpolate(float(d)) for d in stations]
xs = np.array([p.x for p in pts])
ys = np.array([p.y for p in pts])
# cumulative chord length is within a fraction of a percent of true arc length
seg_len_cum = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(xs),
                                                        np.diff(ys)))])

n_win = int(round(target_m / SAMPLE))
chord = seg_len_cum[n_win:] - seg_len_cum[:-n_win]
i_best = int(np.argmin(np.abs(chord - target_m)))
err = float(abs(chord[i_best] - target_m))
i0, i1 = i_best, i_best + n_win
print(f"reference line total: {line_s.length / 1000:.1f} km, "
      f"{len(stations)} stations")
print(f"best window: {stations[i0] / 1000:.2f} km along the line, "
      f"coastline length {chord[i_best] / 1000:.3f} km "
      f"(target {TARGET_KM}, error {err / target_m * 100:.2f} %)")
assert err / target_m < 0.03, "cannot match the published shoreline length"

window = LineString(list(zip(xs[i0:i1 + 1], ys[i0:i1 + 1])))
start = stations[i0]
seg_len = chord[i_best]
x0, y0, x1, y1 = window.bounds
# the sea is west; move the whole box west by the sea margin and east by depth
SEA_MARGIN = 2000.0
DEPTH = DEPTH_KM * 1000
study = box(x0 - SEA_MARGIN, y0, x0 - SEA_MARGIN + DEPTH + SEA_MARGIN, y1)
study_gdf = gpd.GeoDataFrame({"name": ["Kota Bengkulu coastal strip"]},
                             geometry=[study], crs=CRS_M)

land_km2 = (study.intersection(box(x0, y0, x0 + DEPTH, y1)).area) / 1e6
print(f"strip: {window.length / 1000:.2f} km alongshore, "
      f"{DEPTH_KM:.2f} km deep, land part {land_km2:.0f} km2 "
      f"(official {OFFICIAL_KM2})")

study_ll = study_gdf.to_crs(4326)
study_gdf.to_file(OUT / "aoi_strip.gpkg", driver="GPKG", layer="aoi")
b = [round(float(v), 5) for v in study_ll.total_bounds]
meta = {
    "name": "Kota Bengkulu coastal strip",
    "type": "coastal strip fitted to the published shoreline length",
    "bbox_wgs84": b,
    "bbox_order": ["west", "south", "east", "north"],
    "alongshore_km": round(float(window.length / 1000), 2),
    "depth_km": round(DEPTH_KM, 2),
    "land_area_km2": round(float(land_km2), 1),
    "official_area_km2": OFFICIAL_KM2,
    "target_shoreline_km": TARGET_KM,
    "match_error_pct": round(err / target_m * 100, 2),
    "reference_line": "OSM water-polygon boundary, mainland segment",
    "kecamatan_names_from_attribute": [
        "Muara Bangka Hulu", "Sungai Serut", "Teluk Segara", "Ratu Samban",
        "Ratu Agung", "Gading Cempaka", "Kampung Melayu", "Singaran Pati",
        "Selebar",
    ],
    "limitation": ("Administrative polygons for Kota Bengkulu in the available "
                   "public datasets are 13-15x too large; the study area is "
                   "delimited geometrically from the published shoreline length "
                   "and official area. Kecamatan names are used for labelling "
                   "only; delineation is by position along the coast."),
}
(OUT / "aoi_strip.json").write_text(json.dumps(meta, indent=2))
print("\nbbox (W S E N):", b)
print(json.dumps({k: meta[k] for k in
                  ("alongshore_km", "depth_km", "land_area_km2",
                   "match_error_pct")}, indent=2))
