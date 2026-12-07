"""Check what ML material exists before building the prediction tab.

Three candidate sources:
  1. DATA.thesis.modelScores in the shipped dashboard data
  2. the trained LSTM checkpoint found earlier (~/capstone/dashboard/ml_artifacts)
  3. anything in the bengkulu_shoreline pipeline output

A prediction tab must be honest: it either serves real model output, or it
states plainly what is and is not modelled.
"""
import json
from pathlib import Path

ROOT = Path("/home/ubuntu")

s = (ROOT / "bengkulu_shoreline/nextapp/lib/data.generated.ts").read_text()
m = "DashboardData = "
data = json.loads(s[s.index(m) + len(m) :].strip().rstrip(";"))

print("=== 1. thesis.modelScores (sudah ada di data dashboard) ===")
for r in data["thesis"].get("modelScores", []):
    print("  ", r)
print("\n  perYearHa (proyeksi linear skripsi):", data["thesis"].get("perYearHa"))

print("\n=== 2. arsip ML di ~/capstone/dashboard ===")
p = ROOT / "capstone/dashboard"
if p.exists():
    for f in sorted(p.rglob("*")):
        if f.is_file() and f.suffix in (".pt", ".pth", ".pkl", ".json", ".h5", ".keras"):
            print(f"  {f.relative_to(ROOT)}  {f.stat().st_size / 1024:.0f} KB")
else:
    print("  (tidak ada)")

print("\n=== 3. artefak ML di pipeline proyek ini ===")
found = False
for pat in ("*.pt", "*.pth", "*.pkl", "*.joblib", "*.h5", "*.keras", "lrr*.json",
            "*forecast*", "*predict*"):
    for f in (ROOT / "bengkulu_shoreline").rglob(pat):
        if "node_modules" in str(f) or ".next" in str(f):
            continue
        print(f"  {f.relative_to(ROOT)}  {f.stat().st_size / 1024:.0f} KB")
        found = True
if not found:
    print("  (tidak ada model tersimpan di pipeline ini)")

print("\n=== 4. data yang tersedia untuk melatih model ===")
print("  periods:", data["periods"])
print("  years  :", data["years"])
print(f"  transect di window 2021-2026: {len(data['periodChange']['transects'])}")
print("  obs per transect:", len(data["periodChange"]["transects"][0]["changes"]))
