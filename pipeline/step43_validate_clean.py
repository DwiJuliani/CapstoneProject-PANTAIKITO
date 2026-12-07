"""Validate the clean 4-zone scheme against Zamdial et al. (2018).

This is a sanity check, not a trained model: 14 published IKP scores are
compared with the zone assigned to each location, using the cleaned coastal
dataset.

A meaningful result would be: locations with high published IKP fall in the
high-vulnerability zone more often than chance. Chance here is the share of the
coast in each zone, not 1/k, because the zones are unequal in size.
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
ZONES = ROOT / "data/ml/zones_clean.json"
GEN = ROOT / "nextapp/lib/data.generated.ts"

z = json.loads(ZONES.read_text())
zone_of = {int(k): v for k, v in z["zone_of"].items()}
profiles = {p["label"]: p for p in z["zones"]}

s = GEN.read_text()
m = "DashboardData = "
data = json.loads(s[s.index(m) + len(m):].strip().rstrip(";"))
coords = {t["id"]: (t["lat"], t["lon"]) for t in data["periodChange"]["transects"]}

zam = [
    ("Pondok Besi", -3.7880, 102.2610, 8.9),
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

SEV = {"Rentan tinggi": 3, "Rentan sedang": 2, "Rentan rendah": 1,
       "Stabil / akresi": 0}

print("=== zona yang ditetapkan ke setiap lokasi Zamdial ===")
print(f"  {'lokasi':24s} {'IKP':>5s}  {'zona':18s} {'sev':>4s}  "
      f"{'jarak titik terdekat':>20s}")
vals, sevs, dists = [], [], []
for name, la, lo, ikp in zam:
    best = None
    for tid, (tla, tlo) in coords.items():
        d = abs(tla - la) + abs(tlo - lo)
        if best is None or d < best[0]:
            best = (d, tid)
    if best is None or best[1] not in zone_of:
        print(f"  {name:24s}  (tidak ada transect pantai di dekatnya)")
        continue
    zz = zone_of[best[1]]
    vals.append(ikp)
    sevs.append(SEV.get(zz["label"], 0))
    dists.append(best[0] * 111_000)
    print(f"  {name:24s} {ikp:5.1f}  {zz['label']:18s} {SEV.get(zz['label'], 0):4d}  "
          f"{best[0] * 111_000:17.0f} m")

vals = np.array(vals)
sevs = np.array(sevs)
print(f"\nnilai validasi: {len(vals)} lokasi")

# ------------------------------------------------------------------ results
if len(vals) > 2 and np.std(sevs) > 0:
    r = float(np.corrcoef(vals, sevs)[0, 1])
    rho = float(__import__("scipy.stats", fromlist=["spearmanr"]).spearmanr(
        vals, sevs).statistic) if False else None
else:
    r = float("nan")

# rank correlation by hand (no scipy dependency risk)
def rank(v):
    order = np.argsort(np.argsort(v))
    return order.astype(float)


r_s = float(np.corrcoef(rank(vals), rank(sevs))[0, 1])

print(f"\n=== korelasi IKP Zamdial vs zona kita ===")
print(f"  Pearson  r = {r:+.3f}")
print(f"  Spearman r = {r_s:+.3f}")

# are the most vulnerable published locations in the top zone?
hi = vals >= np.median(vals)
print(f"\n=== lokasi dengan IKP di atas median ({np.median(vals):.1f}) ===")
hit = 0
for i, (name, la, lo, ikp) in enumerate(zam[: len(vals)]):
    if vals[i] >= np.median(vals):
        mark = "zona rentan" if sevs[i] >= 2 else "zona rendah"
        if sevs[i] >= 2:
            hit += 1
        print(f"  {name:24s} IKP {ikp:5.1f} -> {mark}")
print(f"  {hit}/{int(hi.sum())} lokasi paling rentan menurut literatur "
      f"jatuh di zona rentan tinggi/sedang")

# chance level: share of coast in those two zones
share = sum(p["pct"] for p in profiles.values()
            if p["label"] in ("Rentan tinggi", "Rentan sedang")) / 100
print(f"  peluang acak (pangsa zona rentan) : {share * 100:.1f}%")
print(f"  hasil kami                        : "
      f"{100 * hit / max(int(hi.sum()), 1):.1f}%")

out = {
    "n_locations": len(vals),
    "pearson_r": round(r, 3),
    "spearman_r": round(r_s, 3),
    "high_ikp_in_vulnerable_zone": hit,
    "n_high_ikp": int(hi.sum()),
    "chance_pct": round(share * 100, 1),
    "observed_pct": round(100 * hit / max(int(hi.sum()), 1), 1),
    "note": (
        "Pemeriksaan kewajaran terhadap penilaian lapangan independen. "
        "Bukan akurasi model. Koordinat Zamdial diestimasi dari nama tempat "
        "sehingga jarak titik terdekat dicantumkan sebagai indikator "
        "ketidakpastian."
    ),
}
(ROOT / "data/ml/validation_clean.json").write_text(
    json.dumps(out, indent=2, ensure_ascii=False))
print(f"\nditulis: data/ml/validation_clean.json")
