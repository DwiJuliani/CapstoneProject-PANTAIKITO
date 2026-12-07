"""Realign dashboard stats to the coastal set, safely re-runnable.

The first attempt was not idempotent: it filtered periodChange.transects, and
running it twice filtered the already-filtered list, so the transect count came
out wrong. This version always starts from the untouched source files
(period_change.json for period data, kotabengkulu_rates_5yr_segmented.csv for
rates) and only writes the generated module at the end.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
RATES = ROOT / "data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv"
PERIODS = ROOT / "data/vector/kota5/period_change.json"
GEN = ROOT / "nextapp/lib/data.generated.ts"
BASE = Path("/tmp/nx5/lib/data.generated.ts")   # last known-good module
BOX = {"lat": (-3.9216, -3.8837), "lon": (102.2810, 102.3030)}
SPACING = 100.0

# ---- load base module (keeps shorelines, vulnerability, thesis, meta) -------
src = BASE if BASE.exists() else GEN
seq = src.read_text()
marker = "DashboardData = "
data = json.loads(seq[seq.index(marker) + len(marker):].strip().rstrip(";"))
print(f"basis        : {src}")

# ---- rates, straight from source -------------------------------------------
rows = []
with RATES.open() as fh:
    for r in csv.DictReader(fh):
        try:
            rows.append({
                "id": int(r["transect_id"]),
                "kec": (r["kecamatan"] or "").strip(),
                "lrr": float(r["LRR_m_yr"]),
                "nsm": float(r["NSM_m"]),
                "ys": {int(k): float(v) for k, v in json.loads(r["ys"]).items()},
            })
        except (ValueError, KeyError, json.JSONDecodeError):
            continue

coords = {t["id"]: (t["lat"], t["lon"]) for t in
          json.loads(PERIODS.read_text())["transects"]}
for r in rows:
    r["lat"], r["lon"] = coords.get(r["id"], (None, None))

def in_box(r):
    return (r["lat"] is not None
            and BOX["lat"][0] <= r["lat"] <= BOX["lat"][1]
            and BOX["lon"][0] <= r["lon"] <= BOX["lon"][1])

coast = [r for r in rows if not in_box(r)]
cid = {r["id"] for r in coast}
print(f"total {len(rows)} | muara {len(rows) - len(coast)} | pantai {len(coast)}")

# ---- summary ---------------------------------------------------------------
lrr = np.array([r["lrr"] for r in coast])
ab = sum(abs(r["nsm"]) for r in coast if r["nsm"] < 0) * SPACING / 10_000
ak = sum(abs(r["nsm"]) for r in coast if r["nsm"] > 0) * SPACING / 10_000
summary = dict(data.get("summary") or {})   # keep window/observations/sensor
summary.update({
    "nTransects": len(coast),
    "meanLrr": round(float(lrr.mean()), 3),
    "medianLrr": round(float(np.median(lrr)), 3),
    "erodingPct": round(100 * float((lrr < 0).mean()), 1),
    "erodingN": int((lrr < 0).sum()),
    "accretingN": int((lrr >= 0).sum()),
    "p10Lrr": round(float(np.percentile(lrr, 10)), 2),
    "p90Lrr": round(float(np.percentile(lrr, 90)), 2),
})
print("\nringkasan pantai:")
for k, v in summary.items():
    print(f"  {k:14s} {v}")

# ---- per kecamatan ---------------------------------------------------------
zof = data["vulnerability"]["zoneOf"]
by = defaultdict(list)
for r in coast:
    by[r["kec"]].append(r)

kec_stats = []
for kec, grp in by.items():
    v = np.array([r["lrr"] for r in grp])
    a = sum(abs(r["nsm"]) for r in grp if r["nsm"] < 0) * SPACING / 10_000
    k = sum(abs(r["nsm"]) for r in grp if r["nsm"] > 0) * SPACING / 10_000
    lats = [r["lat"] for r in grp if r["lat"] is not None]
    zones = defaultdict(int)
    for r in grp:
        z = zof.get(str(r["id"]))
        if z:
            zones[z["label"]] += 1
    kec_stats.append({
        "id": kec.lower().replace(" ", "-"),
        "label": kec,
        "nTransects": len(grp),
        "medianLrr": round(float(np.median(v)), 3),
        "meanLrr": round(float(v.mean()), 3),
        "erodingPct": round(100 * float((v < 0).mean()), 1),
        "p10Lrr": round(float(np.percentile(v, 10)), 2),
        "p90Lrr": round(float(np.percentile(v, 90)), 2),
        "abrasiHa": round(a, 2),
        "akresiHa": round(k, 2),
        "netHa": round(k - a, 2),
        "latMin": round(min(lats), 4) if lats else None,
        "latMax": round(max(lats), 4) if lats else None,
        "dominantZone": max(zones.items(), key=lambda kv: kv[1])[0] if zones else None,
    })
kec_stats.sort(key=lambda x: x["medianLrr"])
print("\nper kecamatan:")
for x in kec_stats:
    print(f"  {x['label']:22s} n={x['nTransects']:4d} med={x['medianLrr']:+7.3f} "
          f"erosi={x['erodingPct']:5.1f}% net={x['netHa']:+7.2f} "
          f"zona={x['dominantZone']}")

# ---- period change, from source -------------------------------------------
pc_src = json.loads(PERIODS.read_text())
kept = [t for t in pc_src["transects"] if t["id"] in cid]
id_kec = {r["id"]: r["kec"] for r in coast}
per_period = {}
for per in data["periods"]:
    agg = defaultdict(list)
    for t in pc_src["transects"]:
        if t["id"] not in cid:
            continue
        v = t["changes"].get(per)
        if v is not None:
            agg[id_kec.get(t["id"], "(tidak diketahui)")].append(v)
    per_period[per] = [
        {"kecamatan": kec, "n": len(a),
         "mean_m": round(float(np.mean(a)), 2),
         "median_m": round(float(np.median(a)), 2),
         "eroding_pct": round(100 * float(np.mean(np.array(a) < 0)), 1),
         "max_ero_m": round(float(np.min(a)), 1),
         "max_acc_m": round(float(np.max(a)), 1)}
        for kec, a in sorted(agg.items())
    ]
print(f"\nperiod change: {len(kept)} transect "
      f"(dari {len(pc_src['transects'])})")

# ---- write -----------------------------------------------------------------
data["summary"] = summary
data["kecamatan"] = kec_stats
data["areaChange"] = {
    "window": [2021, 2026],
    "spacing_m": SPACING,
    "method": ("selisih posisi garis pantai 2021 dan 2026 dikali jarak antar "
               "transect"),
    "total_abrasi_ha": round(ab, 2),
    "total_akresi_ha": round(ak, 2),
    "net_ha": round(ak - ab, 2),
    "note": ("Hanya transect pantai; transect kotak muara dikeluarkan karena "
             "merekam migrasi alur sungai."),
    "per_kecamatan": [
        {"kecamatan": x["label"], "abrasi_ha": x["abrasiHa"],
         "akresi_ha": x["akresiHa"], "net_ha": x["netHa"],
         "n_transects": x["nTransects"]}
        for x in kec_stats
    ],
}
data["periodChange"]["transects"] = kept
data["periodChange"]["per_period_kecamatan"] = per_period
# meta has a fixed shape; the exclusion note belongs with the vulnerability
# block, which already carries the counts.
data["vulnerability"]["statsNote"] = (
    f"Statistik berbasis {len(coast)} transect pantai. "
    f"{len(rows) - len(coast)} transect di kotak muara Gading Cempaka "
    "dikeluarkan karena merekam migrasi alur sungai, bukan perubahan garis pantai."
)

head = ("// GENERATED FILE - do not edit by hand.\n"
        "// Stats realigned to the cleaned coastal set by step45.\n")
out = head + 'import type { DashboardData } from "./types";\n\n'
out += "export const DATA: DashboardData = "
out += json.dumps(data, ensure_ascii=False, separators=(",", ":"))
out += ";\n"
GEN.write_text(out)

print(f"\nditulis: {GEN}  ({len(out) / 1024:.0f} KB)")
print(f"  nTransects     : {data['summary']['nTransects']}")
print(f"  periodChange   : {len(data['periodChange']['transects'])}")
print(f"  kecamatan      : {len(data['kecamatan'])}")
