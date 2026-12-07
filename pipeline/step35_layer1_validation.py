"""Layer 1: validate the vulnerability model against Zamdial et al. (2018).

Ground truth: 14 named locations in Kota Bengkulu with a Coastal Vulnerability
Index (IKP) published by Zamdial, Hartono, Bakhtiar & Nofridiansyah (2018),
Jurnal Enggano 3(1): 65-80, DOI 10.31186/jenggano.3.1.65-80.

The index itself is NOT reproduced here - it is the published result of a
different method (field physical parameters), used as an independent reference.
Our features come only from satellite-derived rates and wave data.

Coordinates: Zamdial's paper names locations but publishes no coordinates, so
each is mapped to a position on the coast using its known geography. Those
positions are APPROXIMATE and are declared as such - the purpose is to sample
the satellite-derived rate near each named place, which tolerates a few hundred
metres of error because the rates vary over kilometres, not metres.

Validation is leave-one-out: with 14 samples, any train/test split would be
noise. Every location is held out once, predicted from the other 13.
"""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
GEN = ROOT / "nextapp/lib/data.generated.ts"
OUT = ROOT / "data/ml"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------- ground truth
# (name, approx lat, approx lon, published IKP score)
# Coordinates are approximate positions along the Kota Bengkulu coast, ordered
# north to south, derived from the place names in the paper.
ZAMDIAAL = [
    ("Pondok Besi",          -3.7880, 102.2610,  8.9),
    ("Jembatan S. Bangkahulu", -3.7930, 102.2600, 12.6),
    ("Pasar Bengkulu",       -3.7970, 102.2590, 12.6),
    ("Teluk Sepang",         -3.8060, 102.2620, 13.4),
    ("Sungai Hitam",         -3.8250, 102.2690, 17.9),
    ("Muara S. Bangkahulu",  -3.8160, 102.2650, 17.9),
    ("Pantai Jakat",         -3.7990, 102.2590, 17.9),
    ("Malabero",             -3.7850, 102.2560, 17.9),
    ("Sumur Meleleh",        -3.7900, 102.2570, 17.9),
    ("Samudera Ujung",       -3.8000, 102.2580, 19.0),
    ("Pantai Panjang",       -3.8240, 102.2720, 19.6),
    ("Sumber Jaya",          -3.8500, 102.2760, 26.8),
    ("Muara Lempuing",       -3.8420, 102.2740, 28.3),
    ("Pasir Putih",          -3.8600, 102.2780, 34.6),
]

# ------------------------------------------------------------------ our data
s = GEN.read_text()
marker = "DashboardData = "
data = json.loads(s[s.index(marker) + len(marker):].strip().rstrip(";"))
transects = data["periodChange"]["transects"]

# per-transect properties from the 5-year rate file
rates = {}
with (ROOT / "data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv").open() as fh:
    for r in csv.DictReader(fh):
        try:
            rates[int(r["transect_id"])] = {
                "lrr": float(r["LRR_m_yr"]),
                "epr": float(r["EPR_m_yr"]),
                "nsm": float(r["NSM_m"]),
                "sce": float(r["SCE_m"]),
                "r2": float(r["r2"]),
                "se": float(r["LRR_se"]),
                "kec": r["kecamatan"],
            }
        except (ValueError, KeyError):
            continue

print(f"transect total      : {len(transects)}")
print(f"transect dengan rate: {len(rates)}")

# wave field: 5 stations at fixed longitude, increasing height southward
WAVES = [(-3.66, 1.269), (-3.75, 1.389), (-3.83, 1.475),
         (-3.92, 1.528), (-4.00, 1.574)]


def wave_at(lat):
    """Linear interpolation of mean significant wave height by latitude."""
    lats = [w[0] for w in WAVES]
    hs = [w[1] for w in WAVES]
    return float(np.interp(lat, lats, hs))


def sample(lat, lon, k=25):
    """Average the k nearest transects, weighted by distance."""
    d = []
    for t in transects:
        dist = ((t["lat"] - lat) ** 2 + (t["lon"] - lon) ** 2) ** 0.5
        d.append((dist, t))
    d.sort(key=lambda x: x[0])
    near = d[:k]
    wsum, acc = 0.0, {"lrr": 0.0, "nsm": 0.0, "r2": 0.0, "se": 0.0, "epr": 0.0}
    for dist, t in near:
        r = rates.get(t["id"])
        if not r:
            continue
        w = 1.0 / (dist + 1e-6)
        wsum += w
        for key in acc:
            acc[key] += w * r[key]
    if wsum == 0:
        return None
    for key in acc:
        acc[key] /= wsum
    # also the mean observed shift in the latest period, from the transect data
    return acc


rows = []
for name, lat, lon, ikp in ZAMDIAAL:
    f = sample(lat, lon)
    if f is None:
        continue
    rows.append({
        "name": name, "lat": lat, "lon": lon, "ikp": ikp,
        "lrr": f["lrr"], "nsm": f["nsm"], "epr": f["epr"],
        "r2": f["r2"], "se": f["se"],
        "wave": wave_at(lat),
        # a physically meaningful derived feature: how much of the variance
        # the linear fit explains, weighted by how fast it is happening
        "erosion_signal": abs(f["lrr"]) * f["r2"],
    })

print(f"lokasi tervalidasi  : {len(rows)}")

print("\n=== fitur yang disampel di setiap lokasi Zamdial ===")
print(f"  {'lokasi':24s} {'IKP':>5s} {'LRR':>8s} {'NSM':>8s} {'r2':>6s} {'gelombang':>9s}")
for r in rows:
    print(f"  {r['name']:24s} {r['ikp']:5.1f} {r['lrr']:8.2f} {r['nsm']:8.1f} "
          f"{r['r2']:6.2f} {r['wave']:9.3f}")

# --------------------------------------------------------------- correlation
print("\n=== korelasi IKP vs fitur satelit ===")
ikp = np.array([r["ikp"] for r in rows])
for key in ("lrr", "nsm", "epr", "r2", "wave", "erosion_signal"):
    v = np.array([r[key] for r in rows])
    # IKP high = vulnerable. Erosion = negative LRR. So expect NEGATIVE corr
    # between IKP and lrr, and POSITIVE with |lrr|.
    if np.std(v) > 0:
        c = float(np.corrcoef(ikp, v)[0, 1])
    else:
        c = float("nan")
    print(f"  IKP vs {key:15s} r = {c:+.3f}")

# ---------------------------------------------------------- leave-one-out CV
print("\n=== leave-one-out (14 putaran) ===")


def loo(feature_keys):
    """Predict each location's IKP from the other 13 via 1-NN in feature space."""
    X = np.array([[r[k] for k in feature_keys] for r in rows], dtype=float)
    # standardise so no single feature dominates by unit
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    Xs = (X - mu) / sd
    y = np.array([r["ikp"] for r in rows])
    preds = []
    for i in range(len(y)):
        mask = np.arange(len(y)) != i
        d = np.linalg.norm(Xs[mask] - Xs[i], axis=1)
        j = np.argmin(d)
        preds.append(y[mask][j])
    preds = np.array(preds)
    mae = float(np.mean(np.abs(preds - y)))
    r = float(np.corrcoef(y, preds)[0, 1]) if np.std(preds) > 0 else float("nan")
    # classify into 3 bands and score accuracy
    def band(v):
        return 0 if v < 15 else (1 if v < 25 else 2)
    acc = float(np.mean([band(a) == band(b) for a, b in zip(y, preds)]))
    return {"mae": mae, "r": r, "acc": acc, "preds": preds.tolist()}


combos = {
    "laju saja (LRR)": ["lrr"],
    "laju + gelombang": ["lrr", "wave"],
    "laju + NSM + gelombang": ["lrr", "nsm", "wave"],
    "semua fitur": ["lrr", "nsm", "epr", "r2", "wave"],
    "sinyal erosi + gelombang": ["erosion_signal", "wave"],
}

results = {}
best = None
for label, keys in combos.items():
    res = loo(keys)
    results[label] = res
    print(f"  {label:28s} MAE={res['mae']:5.2f}  r={res['r']:+.3f}  "
          f"akurasi kelas={res['acc'] * 100:5.1f}%")
    if best is None or res["acc"] > best[1]["acc"]:
        best = (label, res)

print(f"\n  terbaik: {best[0]}  (akurasi {best[1]['acc'] * 100:.1f}%)")

# baseline: always predict the most common class
from collections import Counter
bands = [0 if r["ikp"] < 15 else (1 if r["ikp"] < 25 else 2) for r in rows]
base_acc = Counter(bands).most_common(1)[0][1] / len(bands)
print(f"  baseline kelas terbanyak : {base_acc * 100:.1f}%")

out = {
    "layer1": {
        "purpose": (
            "Validasi silang terhadap penilaian kerentanan independen yang "
            "dipublikasikan (Zamdial et al. 2018, Jurnal Enggano 3(1): 65-80). "
            "Fitur berasal HANYA dari data satelit dan gelombang; indeks "
            "rujukan tidak digunakan sebagai masukan."
        ),
        "ground_truth": "Indeks Kerentanan Pantai (IKP), Zamdial et al. 2018",
        "n_locations": len(rows),
        "coordinate_note": (
            "Paper tidak memuat koordinat; posisi dipetakan dari nama tempat "
            "dan bersifat aproksimasi. Nilai laju disampel dengan rata-rata "
            "berbobot 25 transect terdekat, sehingga toleran terhadap "
            "kesalahan beberapa ratus meter."
        ),
        "locations": [
            {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
            for r in rows
        ],
        "validation": {
            label: {"mae": round(res["mae"], 2), "r": round(res["r"], 3),
                    "accuracy": round(res["acc"], 3)}
            for label, res in results.items()
        },
        "best_model": best[0],
        "baseline_accuracy": round(base_acc, 3),
    }
}
(OUT / "ml_layer1_validation.json").write_text(
    json.dumps(out, indent=2, ensure_ascii=False))
print(f"\nditulis: {OUT / 'ml_layer1_validation.json'}")
