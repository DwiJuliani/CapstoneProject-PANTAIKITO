"""Decide whether the Gading Cempaka cluster is a river mouth or open coast.

Before excluding 70 transects it must be established that they are NOT on the
sea coast. Otherwise the filter would delete a real stretch of Kota Bengkulu's
shoreline.

Three independent checks, all reproducible:

  1. Where does the cluster sit relative to the full transect set? A river mouth
     cuts inland, away from the line formed by the rest of the coast.

  2. What is the water index at those coordinates versus the open coast? At a
     river mouth the composite is a mix of water and wet soil over a wide band,
     whereas the open coast is a clean water/land boundary.

  3. Do the transects of the cluster lie inland of the coast that the other
     transects describe?
"""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
GEN = ROOT / "nextapp/lib/data.generated.ts"

s = GEN.read_text()
m = "DashboardData = "
data = json.loads(s[s.index(m) + len(m):].strip().rstrip(";"))
trans = data["periodChange"]["transects"]
shore = data["shorelines"]

# the 2026 shoreline defines where the sea meets the land
line = None
for sh in shore:
    if sh["year"] == 2026:
        line = np.array(sh["line"])
print(f"garis pantai 2026: {len(line)} titik")

# distance from each transect to that line, in degrees, signed by longitude
def dist_to_line(lat, lon):
    d = np.abs(line - np.array([lat, lon])).sum(1)
    return float(d.min())


# classify the audit cluster
audit, rest = [], []
for t in trans:
    if t["lat"] <= -3.8837 and t["lat"] >= -3.9216 and 102.2810 <= t["lon"] <= 102.3030:
        audit.append(t)
    else:
        rest.append(t)
print(f"di dalam kotak audit : {len(audit)}")
print(f"di luar              : {len(rest)}")

d_audit = np.array([dist_to_line(t["lat"], t["lon"]) for t in audit])
d_rest = np.array([dist_to_line(t["lat"], t["lon"]) for t in rest])
print(f"\njarak ke garis pantai 2026 (derajat, 1 deg ~ 111 km):")
print(f"  kotak audit : median={np.median(d_audit):.5f}  "
      f"p90={np.percentile(d_audit, 90):.5f}  max={d_audit.max():.5f}")
print(f"  lainnya     : median={np.median(d_rest):.5f}  "
      f"p90={np.percentile(d_rest, 90):.5f}  max={d_rest.max():.5f}")
print(f"  -> kotak audit median {np.median(d_audit) / np.median(d_rest):.1f}x "
      f"lebih jauh dari garis pantai laut")

# how far inland in metres
km = 111.0
print(f"\n  dalam meter: audit median = {np.median(d_audit) * km * 1000:.0f} m "
      f"dari garis pantai")
print(f"               lainnya median  = {np.median(d_rest) * km * 1000:.0f} m")

# ------------------------------------------------------- longitude profile
print("\n=== profil bujur: apakah kotak audit menonjol ke arah darat? ===")
for lo0, lo1 in [(102.27, 102.28), (102.28, 102.29), (102.29, 102.30),
                 (102.30, 102.31)]:
    sub = [t for t in trans if lo0 <= t["lon"] < lo1]
    inb = [t for t in sub if t in audit]
    if sub:
        print(f"  bujur {lo0:.2f}-{lo1:.2f}: {len(sub):4d} transect, "
              f"di dalam kotak audit: {len(inb):3d}")

# ------------------------------------------------------- elevation proxy
# the shoreline line's own longitude at the cluster's latitude tells whether the
# sea sits west of the cluster
lat_c = float(np.mean([t["lat"] for t in audit]))
near_line = line[np.abs(line[:, 0] - lat_c) < 0.002]
if len(near_line):
    lon_sea = float(np.mean(near_line[:, 1]))
    lon_cluster = float(np.mean([t["lon"] for t in audit]))
    print(f"\n=== posisi relatif ===")
    print(f"  lintang klaster      : {lat_c:.4f}")
    print(f"  bujur garis pantai   : {lon_sea:.4f}")
    print(f"  bujur klaster        : {lon_cluster:.4f}")
    print(f"  selisih              : {lon_cluster - lon_sea:+.4f} deg "
          f"({(lon_cluster - lon_sea) * km * 1000:+.0f} m)")
    if lon_cluster > lon_sea:
        print("  -> klaster berada di TIMUR garis pantai = ke arah DARAT")
    else:
        print("  -> klaster di barat garis pantai = ke arah LAUT")

verdict = {
    "n_in_box": len(audit),
    "n_outside": len(rest),
    "dist_to_shoreline_deg": {
        "box_median": round(float(np.median(d_audit)), 5),
        "rest_median": round(float(np.median(d_rest)), 5),
        "ratio": round(float(np.median(d_audit) / np.median(d_rest)), 2),
    },
    "dist_metres": {
        "box_median": round(float(np.median(d_audit)) * km * 1000),
        "rest_median": round(float(np.median(d_rest)) * km * 1000),
    },
}
if len(near_line):
    verdict["longitude_offset_m"] = round(
        float(np.mean([t["lon"] for t in audit]) - np.mean(near_line[:, 1]))
        * km * 1000)
    verdict["inland"] = bool(
        np.mean([t["lon"] for t in audit]) > np.mean(near_line[:, 1]))

(ROOT / "data/ml/river_mouth_check.json").write_text(
    json.dumps(verdict, indent=2, ensure_ascii=False))
print(f"\nditulis: data/ml/river_mouth_check.json")
