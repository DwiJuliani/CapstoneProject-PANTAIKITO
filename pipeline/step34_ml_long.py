"""Long-series model on the real 9-observation data.

Source: dist/shoreline_points.csv - one row per (year, transect) with the
measured distance from the reference line. 19,900 rows.

This is the honest test the user asked for. Two results matter:

  1. does the long series beat the persist baseline?
  2. does the sensor boundary (Landsat 5/7 NDWI up to 2018, L8/L9 + S2 MNDWI
     from 2021) dominate the signal?

Metric 2 is measured by looking at the implied speed across each transition:
if the standard deviation of the year-to-year move is much larger than its
mean, the series is noise-dominated and no model can extract a trend from it.
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
SRC = ROOT / "dist/shoreline_points.csv"
OUT = ROOT / "data/ml"
OUT.mkdir(exist_ok=True)

# ------------------------------------------------------------------ load
series = defaultdict(dict)
with SRC.open() as fh:
    for r in csv.DictReader(fh):
        try:
            series[int(r["transect_id"])][int(r["year"])] = float(r["dist_m"])
        except (ValueError, TypeError):
            continue

series = {k: v for k, v in series.items() if len(v) >= 3}
YEARS = sorted({y for v in series.values() for y in v})
print(f"transect dengan >=3 observasi : {len(series)}")
print(f"tahun                         : {YEARS}")
obs = sorted({len(v) for v in series.values()})
print(f"jumlah observasi per transect : {obs}")

lines = []
lines.append("LAPORAN MODEL — SERI PANJANG (9 observasi, 1996-2026)")
lines.append("=" * 64)
lines.append(f"transect : {len(series)}")
lines.append(f"tahun    : {YEARS}")
lines.append("")

# ------------------------------------------------- signal strength per step
print("\n=== kekuatan sinyal per transisi ===")
print(f"  {'transisi':14s} {'n':>6s} {'rata2 m/th':>11s} {'simpangan':>10s} "
      f"{'rasio':>7s}  {'catatan':<22s}")
lines.append("Kekuatan sinyal per transisi (m/tahun):")
signal = {}
for a, b in zip(YEARS, YEARS[1:]):
    vals = []
    for v in series.values():
        if a in v and b in v:
            dt = b - a
            if dt > 0:
                vals.append((v[b] - v[a]) / dt)
    if not vals:
        continue
    arr = np.array(vals)
    mean, sd = float(arr.mean()), float(arr.std())
    ratio = abs(mean) / sd if sd > 0 else float("inf")
    era = "L5/L7 (NDWI)" if b <= 2018 else "L8/L9+S2 (MNDWI)"
    boundary = "  <-- BATAS SENSOR" if a <= 2018 < b else ""
    note = "sinyal lemah" if ratio < 1 else "sinyal kuat"
    signal[f"{a}-{b}"] = {"n": len(arr), "mean": round(mean, 3),
                          "sd": round(sd, 3), "ratio": round(ratio, 3),
                          "era": era, "sensor_boundary": bool(boundary)}
    print(f"  {a}-{b:<9d} {len(arr):6d} {mean:11.3f} {sd:10.3f} {ratio:7.3f}  "
          f"{era}{boundary}  {note}")
    lines.append(f"  {a}-{b}: rata2 {mean:+.3f}, simpangan {sd:.3f}, "
                 f"rasio {ratio:.3f}  ({era}{boundary.strip()})")

# --------------------------------------------- one-step-ahead, chronological
print("\n=== uji satu langkah ke depan (kronologis) ===")


def evaluate(subset, label):
    train, test, persist = [], [], []
    for tid, v in series.items():
        years = [y for y in sorted(v) if y in subset]
        if len(years) < 3:
            continue
        for i in range(1, len(years) - 1):
            h, vals = years[: i + 1], [v[y] for y in years[: i + 1]]
            A = np.vstack([h, np.ones(len(h))]).T
            sl, ic = np.linalg.lstsq(A, np.array(vals), rcond=None)[0]
            train.append((sl * years[i + 1] + ic, v[years[i + 1]]))
        h, vals = years[:-1], [v[y] for y in years[:-1]]
        A = np.vstack([h, np.ones(len(h))]).T
        sl, ic = np.linalg.lstsq(A, np.array(vals), rcond=None)[0]
        test.append((sl * years[-1] + ic, v[years[-1]]))
        persist.append(v[years[-2]] - v[years[-1]])

    if not test:
        print(f"  {label}: tidak ada data uji")
        return None
    tp = np.array([p for p, _ in test])
    ta = np.array([a for _, a in test])
    mae = float(np.mean(np.abs(tp - ta)))
    rmse = float(np.sqrt(np.mean((tp - ta) ** 2)))
    base = float(np.mean(np.abs(np.array(persist))))
    print(f"  {label:28s} n={len(tp):5d}  MAE={mae:8.2f}  RMSE={rmse:8.2f}  "
          f"baseline={base:8.2f}  selisih={base - mae:+8.2f}")
    lines.append("")
    lines.append(f"Uji satu langkah - {label}")
    lines.append(f"  n uji      : {len(tp)}")
    lines.append(f"  MAE        : {mae:.2f} m")
    lines.append(f"  RMSE       : {rmse:.2f} m")
    lines.append(f"  baseline   : {base:.2f} m")
    lines.append(f"  selisih    : {base - mae:+.2f} m")
    return {"label": label, "n_test": len(tp), "mae_m": round(mae, 2),
            "rmse_m": round(rmse, 2), "baseline_m": round(base, 2),
            "improvement_m": round(base - mae, 2)}


era_a = [y for y in YEARS if y <= 2018]
era_b = [y for y in YEARS if y >= 2021]
r_all = evaluate(YEARS, "seluruh seri")
r_a = evaluate(era_a, "era A (1996-2018, L5/L7)")
r_b = evaluate(era_b, "era B (2021-2026, L8/L9+S2)")

# ---------------------------------------------------------------- conclusion
ok = r_all and r_all["improvement_m"] > 0
print("\n=== KESIMPULAN ===")
if ok:
    print(f"  seri panjang LEBIH BAIK dari baseline "
          f"({r_all['improvement_m']:+.2f} m)")
else:
    print(f"  seri panjang TETAP LEBIH BURUK dari baseline "
          f"({r_all['improvement_m']:+.2f} m)")
    print("  => menambah observasi tidak memperbaiki model")

worst = max(signal.items(), key=lambda kv: kv[1]["sd"])
print(f"  transisi paling bising: {worst[0]} "
      f"(simpangan {worst[1]['sd']:.2f} m/th)")

out = {
    "scope": {
        "years": YEARS,
        "n_transects": len(series),
        "source": "dist/shoreline_points.csv",
        "note": (
            "Seri panjang mencakup sembilan observasi namun menggabungkan dua "
            "keluarga sensor berbeda. Uji ini memeriksa apakah jumlah observasi "
            "yang lebih banyak menghasilkan model yang lebih baik."
        ),
    },
    "signal_strength": signal,
    "results": {"all": r_all, "era_a": r_a, "era_b": r_b},
    "conclusion": {
        "beats_baseline": bool(ok),
        "note": (
            "Menambah observasi dari empat menjadi sembilan tidak menghasilkan "
            "model yang mengalahkan baseline persist."
            if not ok else
            "Seri panjang mengalahkan baseline persist."
        ),
    },
}
(OUT / "ml_long_series.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
lines.append("")
lines.append("KESIMPULAN")
lines.append("  " + out["conclusion"]["note"])
(OUT / "ml_long_report.txt").write_text("\n".join(lines), encoding="utf-8")
print(f"\nditulis: {OUT / 'ml_long_series.json'}")
