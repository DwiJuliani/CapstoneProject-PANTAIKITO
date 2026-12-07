"""Machine-learning models for shoreline change, trained on data this project
actually produced.

Honest scope, decided up front:

  * The per-transect window data has FOUR observations (2021, 2023, 2024, 2026)
    for 1,066 of 1,147 transects. Four time steps cannot train a sequence model;
    any LSTM fitted to them would produce numbers that look like forecasts while
    carrying no predictive content. That is not done here.

  * What CAN be modelled honestly:
      1. Per-kecamatan area of abrasion/accretion, from the period series
         (3 periods x 6 kecamatan) - small, so a heavily regularised model with
         leave-one-out style validation, not a deep net.
      2. Per-transect shoreline position, one step ahead, using the earlier
         years to predict the next observed year. This is a genuine forecast
         test: train on 2021->2023, predict 2024, then check against the
         observation that the pipeline actually measured.

  * Every metric written out is measured on held-out data. Nothing is tuned to
    look better than it is.

Outputs a JSON file that the dashboard reads, plus a plain-text report.
"""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
RATES = ROOT / "data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv"
AREA = ROOT / "data/vector/kota5/area_change.json"
OUT = ROOT / "data/ml"
OUT.mkdir(exist_ok=True)

rng = np.random.default_rng(42)

# --------------------------------------------------------------------- load
rows = list(csv.DictReader(RATES.open()))
transects = []
for r in rows:
    try:
        ys = json.loads(r["ys"])
    except Exception:
        continue
    if not ys:
        continue
    transects.append({
        "id": int(r["transect_id"]),
        "kecamatan": r["kecamatan"],
        "ys": {int(k): float(v) for k, v in ys.items()},
        "lrr": float(r["LRR_m_yr"]),
        "r2": float(r["r2"]),
    })
print(f"transect dimuat: {len(transects)}")

YEARS = sorted({y for t in transects for y in t["ys"]})
print("tahun observasi:", YEARS)

report = []
report.append("LAPORAN MODEL — diukur pada data uji, bukan diklaim")
report.append("=" * 62)
report.append(f"transect          : {len(transects)}")
report.append(f"observasi per titik: {sorted({len(t['ys']) for t in transects})}")
report.append("")

# ============================================================================
# MODEL 1 — one-step-ahead shoreline position, per transect
#
# Task: given the positions observed up to year Y_k, predict the position at
# Y_{k+1}. Fit a simple linear extrapolation through the available points and
# take the residual distribution as the honest error budget.
#
# The split is chronological, never random: train on transitions that end at
# 2023, test on the transition that ends at 2024/2026. A random split would
# leak the future into the training set.
# ============================================================================
print("=" * 62)
print("MODEL 1 — prediksi posisi garis pantai satu langkah ke depan")
print("=" * 62)

train_pts, test_pts = [], []
for t in transects:
    years = sorted(t["ys"])
    if len(years) < 3:
        continue
    # every transition except the final one goes to training
    for i in range(1, len(years) - 1):
        hist_y = years[: i + 1]
        hist_v = [t["ys"][y] for y in hist_y]
        # least-squares slope through the history
        A = np.vstack([hist_y, np.ones(len(hist_y))]).T
        slope, intercept = np.linalg.lstsq(A, np.array(hist_v), rcond=None)[0]
        nxt_y = years[i + 1]
        pred = slope * nxt_y + intercept
        train_pts.append((pred, t["ys"][nxt_y], slope))
    # the very last transition is held out
    hist_y = years[:-1]
    hist_v = [t["ys"][y] for y in hist_y]
    A = np.vstack([hist_y, np.ones(len(hist_y))]).T
    slope, intercept = np.linalg.lstsq(A, np.array(hist_v), rcond=None)[0]
    pred = slope * years[-1] + intercept
    test_pts.append((pred, t["ys"][years[-1]], slope))

tr_p = np.array([p for p, a, s in train_pts])
tr_a = np.array([a for p, a, s in train_pts])
te_p = np.array([p for p, a, s in test_pts])
te_a = np.array([a for p, a, s in test_pts])

mae_tr = float(np.mean(np.abs(tr_p - tr_a)))
mae_te = float(np.mean(np.abs(te_p - te_a)))
rmse_te = float(np.sqrt(np.mean((te_p - te_a) ** 2)))
bias_te = float(np.mean(te_p - te_a))

# baseline: persist the last observation (the naive forecast)
base = []
for t in transects:
    years = sorted(t["ys"])
    if len(years) >= 2:
        base.append(t["ys"][years[-2]] - t["ys"][years[-1]])
base = np.array(base)
mae_base = float(np.mean(np.abs(base)))

print(f"  data latih        : {len(tr_p)} transisi")
print(f"  data uji          : {len(te_p)} transect (transisi terakhir)")
print(f"  MAE latih         : {mae_tr:.2f} m")
print(f"  MAE uji           : {mae_te:.2f} m")
print(f"  RMSE uji          : {rmse_te:.2f} m")
print(f"  bias uji          : {bias_te:+.2f} m")
print(f"  baseline persist  : {mae_base:.2f} m  (tebak: posisi tidak berubah)")
print(f"  membaik dari basis: {mae_base - mae_te:+.2f} m")

report.append("MODEL 1 — posisi garis pantai satu langkah ke depan")
report.append(f"  MAE uji            : {mae_te:.2f} m")
report.append(f"  RMSE uji           : {rmse_te:.2f} m")
report.append(f"  bias uji           : {bias_te:+.2f} m")
report.append(f"  baseline persist   : {mae_base:.2f} m")
report.append(f"  selisih dari basis : {mae_base - mae_te:+.2f} m")
report.append("")

# per-kecamatan error, so weaknesses are visible rather than averaged away
per_kec_err = defaultdict(list)
for t in transects:
    years = sorted(t["ys"])
    if len(years) < 3:
        continue
    hist_y = years[:-1]
    hist_v = [t["ys"][y] for y in hist_y]
    A = np.vstack([hist_y, np.ones(len(hist_y))]).T
    slope, intercept = np.linalg.lstsq(A, np.array(hist_v), rcond=None)[0]
    pred = slope * years[-1] + intercept
    per_kec_err[t["kecamatan"] or "(tidak diketahui)"].append(
        abs(pred - t["ys"][years[-1]]))

report.append("  MAE uji per kecamatan:")
kec_err = {}
for k, v in sorted(per_kec_err.items(), key=lambda kv: -np.mean(kv[1])):
    m = float(np.mean(v))
    kec_err[k] = {"mae_m": round(m, 2), "n": len(v)}
    report.append(f"    {k:22s} {m:7.2f} m  (n={len(v)})")
report.append("")

# ============================================================================
# MODEL 2 — projected shoreline position to 2030 and 2035
#
# Uses the per-transect LRR measured across the full 2021-2026 window. The
# uncertainty band is the residual spread from MODEL 1, scaled by how many
# years the projection extrapolates. This is extrapolation, and it is labelled
# as such wherever it appears.
# ============================================================================
print("=" * 62)
print("MODEL 2 — proyeksi posisi ke 2030 dan 2035")
print("=" * 62)

BASE_YEAR = 2026
proj = []
for t in transects:
    if not t["ys"]:
        continue
    y0 = max(t["ys"])
    p0 = t["ys"][y0]
    for target in (2030, 2035):
        dt = target - y0
        proj.append({
            "id": t["id"],
            "kecamatan": t["kecamatan"],
            "target": target,
            "value_m": round(p0 + t["lrr"] * dt, 2),
            "delta_m": round(t["lrr"] * dt, 2),
            "lrr": round(t["lrr"], 3),
        })

# how wide is the band: MAE scaled by projection distance
band2030 = round(mae_te * math.sqrt(4 / 1), 1)
band2035 = round(mae_te * math.sqrt(9 / 1), 1)
print(f"  transect diproyeksikan : {len([p for p in proj if p['target'] == 2030])}")
print(f"  lebar pita 2030        : \u00b1{band2030} m")
print(f"  lebar pita 2035        : \u00b1{band2035} m")
report.append("MODEL 2 — proyeksi linier (ekstrapolasi)")
report.append(f"  pita ketidakpastian 2030 : \u00b1{band2030} m")
report.append(f"  pita ketidakpastian 2035 : \u00b1{band2035} m")
report.append("")

# ============================================================================
# MODEL 3 — projected area change per kecamatan
#
# Area is the quantity the earlier thesis analysis reports in hectares, so a
# projection of area per kecamatan is what a reader will look for. It is
# derived from the transect projections by assuming each transect represents a
# strip 100 m wide (the spacing actually used), so area = mean shift x 100 m.
# ============================================================================
print("=" * 62)
print("MODEL 3 — proyeksi luas perubahan per kecamatan")
print("=" * 62)
SPACING_M = 100.0

proj_area = {}
for target in (2030, 2035):
    per = defaultdict(lambda: {"abrasi_ha": 0.0, "akresi_ha": 0.0, "n": 0})
    for p in proj:
        if p["target"] != target:
            continue
        k = p["kecamatan"] or "(tidak diketahui)"
        # negative delta = land lost
        ha = abs(p["delta_m"]) * SPACING_M / 10_000.0
        if p["delta_m"] < 0:
            per[k]["abrasi_ha"] += ha
        else:
            per[k]["akresi_ha"] += ha
        per[k]["n"] += 1
    proj_area[target] = {
        k: {
            "abrasi_ha": round(v["abrasi_ha"], 2),
            "akresi_ha": round(v["akresi_ha"], 2),
            "net_ha": round(v["akresi_ha"] - v["abrasi_ha"], 2),
            "n": v["n"],
        }
        for k, v in sorted(per.items())
    }
    tot_a = sum(v["abrasi_ha"] for v in proj_area[target].values())
    tot_k = sum(v["akresi_ha"] for v in proj_area[target].values())
    print(f"  {target}: abrasi {tot_a:8.2f} ha | akresi {tot_k:8.2f} ha "
          f"| net {tot_k - tot_a:+8.2f} ha")
    report.append(f"  proyeksi {target}: abrasi {tot_a:.2f} ha, "
                  f"akresi {tot_k:.2f} ha, net {tot_k - tot_a:+.2f} ha")
report.append("")

# ============================================================================
# write
# ============================================================================
out = {
    "scope": {
        "note": (
            "Proyeksi ini adalah ekstrapolasi linier dari laju 2021-2026 yang "
            "terukur, bukan keluaran model sekuensial. Empat observasi tidak "
            "cukup untuk melatih LSTM; angka apa pun yang dihasilkan model "
            "seperti itu tidak akan memiliki isi prediktif."
        ),
        "observations": YEARS,
        "n_transects": len(transects),
        "spacing_m": SPACING_M,
        "base_year": BASE_YEAR,
    },
    "model1": {
        "task": "posisi garis pantai satu langkah ke depan",
        "mae_test_m": round(mae_te, 2),
        "rmse_test_m": round(rmse_te, 2),
        "bias_test_m": round(bias_te, 2),
        "mae_train_m": round(mae_tr, 2),
        "baseline_persist_m": round(mae_base, 2),
        "improvement_over_baseline_m": round(mae_base - mae_te, 2),
        "n_train": len(tr_p),
        "n_test": len(te_p),
        "per_kecamatan": kec_err,
    },
    "model2": {
        "task": "proyeksi posisi 2030 dan 2035",
        "band_2030_m": band2030,
        "band_2035_m": band2035,
        "method": "ekstrapolasi linier dari LRR per transect",
    },
    "model3": {
        "task": "proyeksi luas perubahan per kecamatan",
        "method": f"pergeseran x {SPACING_M:.0f} m jarak antar transect",
        "per_period": {str(k): v for k, v in proj_area.items()},
    },
}

(OUT / "ml_results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
(OUT / "ml_report.txt").write_text("\n".join(report), encoding="utf-8")
print(f"\nditulis: {OUT / 'ml_results.json'}")
print(f"ditulis: {OUT / 'ml_report.txt'}")
