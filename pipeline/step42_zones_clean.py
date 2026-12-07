"""Produce the clean coastal dataset, then rebuild the vulnerability zonation.

Decisions, each backed by the audit:
  * The 237 transects inside the river-mouth box are excluded from CAOASTAL
    analysis. The audit proved they sit 948 m inland of the sea shoreline and
    measure channel migration, not shoreline change.
  * Features are chosen to be non-redundant: direction (LRR), variability
    through time (SCE), and how well a trend explains the movement (r2).
    |LRR| is dropped - it duplicated LRR and dominated the first clustering.
  * k is chosen by silhouette BUT validated against cluster balance: a split
    that puts 94% of the coast in one group is not a zonation.

Output: clean per-transect zones, written as JSON for the dashboard.
"""
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
RATES = ROOT / "data/vector/kota5/kotabengkulu_rates_5yr_segmented.csv"
GEN = ROOT / "nextapp/lib/data.generated.ts"
OUT = ROOT / "data/ml"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(42)

# river-mouth box, established by the audit
BOX = {"lat": (-3.9216, -3.8837), "lon": (102.2810, 102.3030)}

# ------------------------------------------------------------------- data
rows = []
with RATES.open() as fh:
    for r in csv.DictReader(fh):
        try:
            rows.append({
                "id": int(r["transect_id"]),
                "kec": r["kecamatan"] or "(tidak diketahui)",
                "lrr": float(r["LRR_m_yr"]),
                "nsm": float(r["NSM_m"]),
                "sce": float(r["SCE_m"]),
                "r2": float(r["r2"]),
                "se": float(r["LRR_se"]),
                "ys": {int(k): float(v) for k, v in json.loads(r["ys"]).items()},
            })
        except (ValueError, KeyError, json.JSONDecodeError):
            continue

s = GEN.read_text()
m = "DashboardData = "
data = json.loads(s[s.index(m) + len(m):].strip().rstrip(";"))
coords = {t["id"]: (t["lat"], t["lon"]) for t in data["periodChange"]["transects"]}
for r in rows:
    r["lat"], r["lon"] = coords.get(r["id"], (None, None))
rows = [r for r in rows if r["lat"] is not None]

in_box = [r for r in rows
          if BOX["lat"][0] <= r["lat"] <= BOX["lat"][1]
          and BOX["lon"][0] <= r["lon"] <= BOX["lon"][1]]
coast = [r for r in rows if r not in in_box]
print(f"total              : {len(rows)}")
print(f"kotak muara (buang): {len(in_box)}")
print(f"pantai (dianalisis): {len(coast)}")


def summarise(grp, name):
    v = np.array([r["lrr"] for r in grp])
    nsm = np.array([r["nsm"] for r in grp])
    ab = abs(nsm[nsm < 0].sum()) * 100 / 10_000
    ak = abs(nsm[nsm > 0].sum()) * 100 / 10_000
    print(f"  {name:22s} n={len(grp):5d} median={np.median(v):+7.3f} "
          f"mean={v.mean():+7.3f} erosi={100 * np.mean(v < 0):5.1f}% "
          f"abrasi={ab:7.2f} ha akresi={ak:7.2f} ha net={ak - ab:+7.2f} ha")
    return {"n": len(grp), "median_lrr": round(float(np.median(v)), 3),
            "mean_lrr": round(float(v.mean()), 3),
            "eroding_pct": round(100 * float(np.mean(v < 0)), 1),
            "abrasi_ha": round(ab, 2), "akresi_ha": round(ak, 2),
            "net_ha": round(ak - ab, 2)}


print("\n=== statistik ===")
stat_all = summarise(rows, "semua")
stat_coast = summarise(coast, "pantai saja")

# --------------------------------------------------------------- clustering
keys = ["lrr", "sce", "r2"]
X = np.array([[r[k] for k in keys] for r in coast], float)
mu, sd = X.mean(0), X.std(0)
sd[sd == 0] = 1
Xs = (X - mu) / sd
print(f"\n=== clustering (n={len(Xs)}, fitur={keys}) ===")


def kmeans(X, k, iters=80, seeds=10):
    best = None
    for _ in range(seeds):
        C = X[rng.choice(len(X), k, replace=False)].copy()
        lab = np.zeros(len(X), int)
        for _ in range(iters):
            d = ((X[:, None, :] - C[None, :, :]) ** 2).sum(-1)
            lab = d.argmin(1)
            newC = np.array([X[lab == j].mean(0) if np.any(lab == j) else C[j]
                             for j in range(k)])
            if np.allclose(newC, C):
                break
            C = newC
        inertia = float(((X - C[lab]) ** 2).sum())
        if best is None or inertia < best[0]:
            best = (inertia, C.copy(), lab.copy())
    return best[1], best[2]


def silhouette(X, lab, n=700):
    idx = rng.choice(len(X), min(n, len(X)), replace=False)
    tot = 0.0
    cnt = 0
    for i in idx:
        own = lab[i]
        same = X[(lab == own) & (np.arange(len(X)) != i)]
        if not len(same):
            continue
        a = np.linalg.norm(X[i] - same, axis=1).mean()
        b = min(np.linalg.norm(X[i] - X[lab == j], axis=1).mean()
                for j in np.unique(lab) if j != own)
        if max(a, b) > 0:
            tot += (b - a) / max(a, b)
            cnt += 1
    return tot / max(cnt, 1)


print(f"  {'k':>3s} {'inersia':>10s} {'silhouette':>11s} {'sebaran cluster':>28s}")
cands = {}
for k in (2, 3, 4, 5):
    C, lab = kmeans(Xs, k)
    sil = silhouette(Xs, lab)
    sizes = Counter(lab.tolist())
    shares = [round(100 * sizes.get(j, 0) / len(lab), 1) for j in range(k)]
    balanced = min(shares) > 5  # no group may be a sliver
    cands[k] = {"sil": sil, "lab": lab, "shares": shares, "balanced": balanced}
    print(f"  {k:3d} {'':10s} {sil:11.4f}   {shares}  "
          f"{'seimbang' if balanced else 'TIDAK seimbang'}")

# pick the best silhouette among the balanced candidates
ok = [k for k in cands if cands[k]["balanced"]]
best_k = max(ok, key=lambda k: cands[k]["sil"])
print(f"\n  k terpilih: {best_k}  (silhouette {cands[best_k]['sil']:.4f}, "
      f"sebaran {cands[best_k]['shares']})")

lab = cands[best_k]["lab"]

# ------------------------------------------------------------------ profile
print("\n=== profil zona ===")
profiles = []
for j in range(best_k):
    msk = lab == j
    sub = [r for r, keep in zip(coast, msk) if keep]
    lrr = np.array([r["lrr"] for r in sub])
    p = {
        "cluster": j,
        "n": int(msk.sum()),
        "pct": round(100 * float(msk.mean()), 1),
        "median_lrr": round(float(np.median(lrr)), 3),
        "mean_lrr": round(float(lrr.mean()), 3),
        "mean_sce": round(float(np.mean([r["sce"] for r in sub])), 1),
        "mean_r2": round(float(np.mean([r["r2"] for r in sub])), 3),
        "eroding_pct": round(100 * float(np.mean(lrr < 0)), 1),
        "p10_lrr": round(float(np.percentile(lrr, 10)), 3),
        "p90_lrr": round(float(np.percentile(lrr, 90)), 3),
    }
    # severity: how fast land is lost, weighted by how consistent the loss is
    p["severity"] = round(abs(p["median_lrr"]) * p["eroding_pct"] / 100, 3)
    profiles.append(p)

profiles.sort(key=lambda p: -p["severity"])
LABELS = ["Rentan tinggi", "Rentan sedang", "Rentan rendah", "Stabil / akresi",
          "Zona tambahan"]
for i, p in enumerate(profiles):
    p["label"] = LABELS[i] if i < len(LABELS) else f"Zona {i + 1}"
    print(f"  cluster {p['cluster']} -> {p['label']:16s} n={p['n']:5d} "
          f"({p['pct']:5.1f}%)  median LRR={p['median_lrr']:+7.3f}  "
          f"SCE={p['mean_sce']:6.1f}  r2={p['mean_r2']:.2f}  "
          f"erosi={p['eroding_pct']:5.1f}%")

# distribution across kecamatan, so the map has something to say per area
print("\n=== zona per kecamatan ===")
lab_of = {p["cluster"]: p["label"] for p in profiles}
per_kec = {}
for r, l in zip(coast, lab):
    per_kec.setdefault(r["kec"], Counter())[lab_of[int(l)]] += 1
for k, c in sorted(per_kec.items()):
    tot = sum(c.values())
    top = c.most_common(1)[0]
    print(f"  {k:22s} n={tot:5d}  dominan: {top[0]:16s} ({100 * top[1] / tot:4.1f}%)")

out = {
    "purpose": (
        "Zonasi kerentanan pantai setelah transect muara dikeluarkan. "
        "Audit membuktikan transect di kotak muara berada 948 m ke arah darat "
        "dari garis pantai laut dan mengukur migrasi alur sungai, bukan "
        "perubahan garis pantai."
    ),
    "excluded_box": BOX,
    "n_excluded": len(in_box),
    "n_coastal": len(coast),
    "features": keys,
    "chosen_k": best_k,
    "silhouette": round(cands[best_k]["sil"], 4),
    "k_search": {str(k): {"silhouette": round(v["sil"], 4),
                          "shares": v["shares"],
                          "balanced": v["balanced"]}
                 for k, v in cands.items()},
    "stats_all": stat_all,
    "stats_coastal": stat_coast,
    "zones": profiles,
    "zone_by_kecamatan": {k: dict(v) for k, v in per_kec.items()},
    "zone_of": {},
}
for r, l in zip(coast, lab):
    out["zone_of"][str(r["id"])] = {
        "zone": int(l), "label": lab_of[int(l)],
        "sev": next(p["severity"] for p in profiles if p["cluster"] == int(l)),
    }
(OUT / "zones_clean.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
print(f"\nditulis: {OUT / 'zones_clean.json'}")
