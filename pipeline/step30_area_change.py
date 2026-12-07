"""Compute area change (hectares) per kecamatan from our own shorelines.

The project reports rates in m/yr (natural for the transect method). Area in
hectares answers a different question - how much land was actually lost or
gained - and is computed here from the same shorelines, not imported from the
thesis.

Method: for each transect, the shoreline moved from d0 (2021) to d1 (2026).
The swept area of that transect is |d1 - d0| * spacing. Summing the signed
sweeps per kecamatan gives net area change; splitting by sign gives abrasi and
akresi separately.

Output: data/vector/kota5/area_change.json
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
K5 = ROOT / "data" / "vector" / "kota5"
SPACING = 100.0          # transect spacing in metres

WINDOW = [2021, 2023, 2024, 2026]
FIRST, LAST = 2021, 2026

# ---- per-transect positions per year ---------------------------------------
sl = list(csv.DictReader(open(K5 / "kotabengkulu_rates_5yr_segmented.csv")))
seg_of = {int(r["transect_id"]): r.get("kecamatan", "") for r in sl}

import geopandas as gpd
g = gpd.read_file(K5 / "kotabengkulu_shorelines_5yr.gpkg")
pos = defaultdict(dict)          # tid -> {year: dist_m}
for tid, y, d in zip(g["transect_id"], g["year"], g["dist_m"]):
    pos[int(tid)][int(y)] = float(d)

# ---- swept area -------------------------------------------------------------
area = defaultdict(lambda: {"abrasi_m2": 0.0, "akresi_m2": 0.0, "n": 0})
skipped = 0
for tid, series in pos.items():
    if FIRST not in series or LAST not in series:
        skipped += 1
        continue
    delta = series[LAST] - series[FIRST]      # +ve = seaward = akresi
    swept = abs(delta) * SPACING
    kec = seg_of.get(tid, "(tidak diketahui)")
    area[kec]["n"] += 1
    if delta < 0:
        area[kec]["abrasi_m2"] += swept
    else:
        area[kec]["akresi_m2"] += swept

rows = []
for kec, v in sorted(area.items()):
    ab, ak = v["abrasi_m2"] / 1e4, v["akresi_m2"] / 1e4     # hectares
    rows.append({
        "kecamatan": kec,
        "n_transects": v["n"],
        "abrasi_ha": round(ab, 2),
        "akresi_ha": round(ak, 2),
        "net_ha": round(ak - ab, 2),
    })

tot_ab = round(sum(r["abrasi_ha"] for r in rows), 2)
tot_ak = round(sum(r["akresi_ha"] for r in rows), 2)

print(f"{'kecamatan':22s} {'n':>5s} {'abrasi ha':>10s} {'akresi ha':>10s} {'net ha':>9s}")
print("-" * 62)
for r in rows:
    print(f"{r['kecamatan']:22s} {r['n_transects']:5d} {r['abrasi_ha']:10.2f} "
          f"{r['akresi_ha']:10.2f} {r['net_ha']:9.2f}")
print("-" * 62)
print(f"{'TOTAL':22s} {sum(r['n_transects'] for r in rows):5d} "
      f"{tot_ab:10.2f} {tot_ak:10.2f} {tot_ak - tot_ab:9.2f}")
print(f"\ntransect dilewati (garis pantai tidak lengkap): {skipped}")

payload = {
    "window": [FIRST, LAST],
    "spacing_m": SPACING,
    "method": ("luas sapuan per transect = |d_2026 - d_2021| x 100 m; "
               "dijumlahkan per kecamatan, dipisah menurut tanda (mundur = abrasi, "
               "maju = akresi)"),
    "total_abrasi_ha": tot_ab,
    "total_akresi_ha": tot_ak,
    "net_ha": round(tot_ak - tot_ab, 2),
    "per_kecamatan": rows,
    "note": ("Angka ini berbeda dari analisis raster 2019-2023 milik skripsi: "
             "rentang tahun, metode, dan cakupan wilayahnya tidak sama. "
             "Keduanya tidak boleh dibandingkan langsung."),
}
(K5 / "area_change.json").write_text(json.dumps(payload, indent=2,
                                                ensure_ascii=False))
print("\nwrote", K5 / "area_change.json")
