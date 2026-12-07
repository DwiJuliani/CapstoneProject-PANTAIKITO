"""Layer 2: unsupervised vulnerability zonation of the whole Kota Bengkulu coast.

Rationale, stated honestly up front:
  Layer 1 showed that 14 validation points cannot support supervised
  prediction. Layer 2 therefore does NOT claim to predict a published index.
  It groups the 2,332 transects into zones of similar physical behaviour and
  reports how those zones relate to the 14 published IKP scores - as a sanity
  check, not as a training target.

Features per transect (all produced by this project's own pipeline):
  * LRR   - mean rate of change, m/yr
  * |LRR| - magnitude of movement regardless of direction
  * NSM   - net shoreline movement over the window, m
  * SCE   - shoreline change envelope, m (how much the position varies)
  * r2    - how well a straight line explains the movement
  * SE    - standard error of the LRR fit (how trustworthy that rate is)

Clustering: k-means with k chosen by silhouette score, not by taste. Features
are standardised so no variable dominates through its unit.
"""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
RATES = ROOT / "data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv"
GEN = ROOT / "nextapp/lib/data.generated.ts"
OUT = ROOT / "data/ml"
OUT.mkdir(exist_ok=True)

rng = np.random.default_rng(42)

# ------------------------------------------------------------------- load
feat_keys = ["LRR_m_yr", "NSM_m", "SCE_m", "r2", "LRR_se"]
rows = []
with RATES.open() as fh:
    for r in csv.DictReader(fh):
        try:
            rec = {
                "id": int(r["transect_id"]),
                "kecamatan": r["kecamatan"] or "(tidak diketahui)",
                "lrr": float(r["LRR_m_yr"]),
                "nsm": float(r["NSM_m"]),
                "sce": float(r["SCE_m"]),
                "r2": float(r["r2"]),
                "se": float(r["LRR_se"]),
                "epr": float(r["EPR_m_yr"]),
            }
        except (ValueError, KeyError):
            continue
        rec["abs_lrr"] = abs(rec["lrr"])
        rows.append(rec)

print(f"transect: {len(rows)}")

# coordinates come from the dashboard data (id -> lat/lon)
s = GEN.read_text()
marker = "DashboardData = "
data = json.loads(s[s.index(marker) + len(marker):].strip().rstrip(";"))
coords = {t["id"]: (t["lat"], t["lon"]) for t in data["periodChange"]["transects"]}
for r in rows:
    r["lat"], r["lon"] = coords.get(r["id"], (None, None))
rows = [r for r in rows if r["lat"] is not None]
print(f"dengan koordinat: {len(rows)}")

# ------------------------------------------------------------------- matrix
keys = ["lrr", "abs_lrr", "nsm", "sce", "r2", "se"]
X = np.array([[r[k] for k in keys] for r in rows], dtype=float)
mu, sd = X.mean(0), X.std(0)
sd[sd == 0] = 1
Xs = (X - mu) / sd
print("fitur:", keys)
print("matriks:", Xs.shape)

# ----------------------------------------------------------- choose k honestly


def kmeans(X, k, iters=60, seeds=8):
    """Plain k-means, best of several random starts by inertia."""
    best = None
    for s_ in range(seeds):
        idx = rng.choice(len(X), k, replace=False)
        C = X[idx].copy()
        for _ in range(iters):
            d = ((X[:, None, :] - C[None, :, :]) ** 2).sum(-1)
            lab = d.argmin(1)
            newC = np.array(
                [X[lab == j].mean(0) if np.any(lab == j) else C[j]
                 for j in range(k)]
            )
            if np.allclose(newC, C):
                C = newC
                break
            C = newC
        d = ((X[:, None, :] - C[None, :, :]) ** 2).sum(-1)
        inertia = float(d.min(1).sum())
        if best is None or inertia < best[0]:
            best = (inertia, C.copy(), lab.copy())
    return best[1], best[2], best[0]


def silhouette(X, lab):
    """Mean silhouette over a sample, to keep the cost sane."""
    n = len(X)
    idx = rng.choice(n, min(600, n), replace=False)
    total = 0.0
    for i in idx:
        own = lab[i]
        same = X[(lab == own) & (np.arange(n) != i)]
        if len(same) == 0:
            continue
        a = np.linalg.norm(X[i] - same, axis=1).mean()
        b = np.inf
        for j in np.unique(lab):
            if j == own:
                continue
            other = X[lab == j]
            b = min(b, np.linalg.norm(X[i] - other, axis=1).mean())
        if max(a, b) > 0:
            total += (b - a) / max(a, b)
    return total / len(idx)


print("\n=== pemilihan k ===")
print(f"  {'k':>3s} {'inersia':>10s} {'silhouette':>11s}")
scores = {}
for k in (2, 3, 4, 5):
    C, lab, inertia = kmeans(Xs, k)
    sil = silhouette(Xs, lab)
    scores[k] = {"inertia": inertia, "silhouette": sil, "labels": lab.tolist()}
    print(f"  {k:3d} {inertia:10.1f} {sil:11.4f}")

best_k = max(scores, key=lambda k: scores[k]["silhouette"])
lab = np.array(scores[best_k]["labels"])
print(f"\n  k terpilih (silhouette tertinggi): {best_k} "
      f"({scores[best_k]['silhouette']:.4f})")

# ------------------------------------------------- label clusters by severity
print("\n=== profil setiap cluster ===")
profiles = []
for j in range(best_k):
    m = lab == j
    sub = [r for r, keep in zip(rows, m) if keep]
    prof = {
        "cluster": j,
        "n": int(m.sum()),
        "pct": round(100 * m.sum() / len(rows), 1),
        "mean_lrr": round(float(np.mean([r["lrr"] for r in sub])), 3),
        "median_lrr": round(float(np.median([r["lrr"] for r in sub])), 3),
        "mean_abs_lrr": round(float(np.mean([r["abs_lrr"] for r in sub])), 3),
        "mean_nsm": round(float(np.mean([r["nsm"] for r in sub])), 2),
        "mean_r2": round(float(np.mean([r["r2"] for r in sub])), 3),
        "eroding_pct": round(
            100 * float(np.mean([r["lrr"] < 0 for r in sub])), 1),
    }
    profiles.append(prof)

# severity = how much land is lost and how fast: mean_abs_lrr x eroding share
for p in profiles:
    p["severity"] = round(p["mean_abs_lrr"] * p["eroding_pct"] / 100, 3)
profiles.sort(key=lambda p: -p["severity"])

LABELS = ["Rentan tinggi", "Rentan sedang", "Rentan rendah", "Stabil / akresi"]
for i, p in enumerate(profiles):
    p["label"] = LABELS[i] if i < len(LABELS) else f"Zona {i + 1}"
    print(f"  cluster {p['cluster']} -> {p['label']:18s} "
          f"n={p['n']:5d} ({p['pct']:5.1f}%)  "
          f"LRR rata2={p['mean_lrr']:7.3f}  |LRR|={p['mean_abs_lrr']:6.3f}  "
          f"r2={p['mean_r2']:5.2f}  erosi={p['eroding_pct']:5.1f}%")

lab_of = {p["cluster"]: p["label"] for p in profiles}
sev_of = {p["cluster"]: p["severity"] for p in profiles}

# ----------------------------------- relation to the published IKP (sanity)
zam = [
    ("Pantai Pondok Besi", -3.7880, 102.2610, 8.9),
    ("Jembatan S. Bangkahulu", -3.7930, 102.2600, 12.6),
    ("Pasar Bengkulu", -3.7970, 102.2590, 12.6),
    ("Teluk Sepang", -3.8060, 102.2620, 13.4),
    ("Sungai Hitam", -3.8250, 102.2690, 17.9),
    ("Muara S. Bangkahulu", -3.8160, 102.2650, 17.9),
    ("Pantai Jakat", -3.7990, 102.2590, 17.9),
    ("Malabero", -3.7850, 102.2560, 17.9),
    ("Sumur Meleleh", -3.7900, 102.2570, 17.9),
    ("Samudera Ujung", -3.8000, 102.2580, 19.0),
    ("Pantai Panjang", -3.8240, 102.2720, 19.6),
    ("Sumber Jaya", -3.8500, 102.2760, 26.8),
    ("Muara Lempuing", -3.8420, 102.2740, 28.3),
    ("Pasir Putih", -3.8600, 102.2780, 34.6),
]
print("\n=== zona kita vs IKP Zamdial (14 lokasi) ===")
print(f"  {'lokasi':24s} {'IKP':>5s}  {'zona kita':18s} {'severity':>9s}")
zk, ik = [], []
for name, la, lo, ikp in zam:
    d = [(abs(r["lat"] - la) + abs(r["lon"] - lo), r) for r in rows]
    d.sort(key=lambda x: x[0])
    near = d[:15]
    j = int(np.bincount([lab[rows.index(r)] for _, r in near],
                        minlength=best_k).argmax())
    zk.append(sev_of[j])
    ik.append(ikp)
    print(f"  {name:24s} {ikp:5.1f}  {lab_of[j]:18s} {sev_of[j]:9.3f}")
r_ikp = float(np.corrcoef(ik, zk)[0, 1])
print(f"\n  korelasi IKP Zamdial vs severity zona kita: r = {r_ikp:+.3f}")

# ------------------------------------------------------------------- output
zone_of = {}
for r, l in zip(rows, lab):
    zone_of[r["id"]] = {
        "zone": int(l),
        "label": lab_of[int(l)],
        "severity": sev_of[int(l)],
    }

out = {
    "layer2": {
        "purpose": (
            "Segmentasi kerentanan tanpa pengawasan (unsupervised) untuk "
            "seluruh garis pantai, karena 14 titik validasi tidak cukup untuk "
            "melatih model supervised. Zona dibentuk dari perilaku fisik yang "
            "terukur, bukan dari indeks rujukan."
        ),
        "method": "k-means pada fitur terstandardisasi",
        "features": keys,
        "chosen_k": best_k,
        "silhouette": round(scores[best_k]["silhouette"], 4),
        "k_search": {str(k): {"inertia": round(v["inertia"], 1),
                              "silhouette": round(v["silhouette"], 4)}
                     for k, v in scores.items()},
        "zones": profiles,
        "n_transects": len(rows),
        "validation_vs_zamdial": {
            "note": (
                "Korelasi antara severity zona dan IKP Zamdial, dipakai "
                "sebagai pemeriksaan kewajaran. Angka ini bukan akurasi model."
            ),
            "r": round(r_ikp, 3),
            "n": len(zam),
        },
    },
    "zone_of": zone_of,
}
(OUT / "ml_layer2_zones.json").write_text(
    json.dumps(out, indent=2, ensure_ascii=False))
print(f"\nditulis: {OUT / 'ml_layer2_zones.json'}")
