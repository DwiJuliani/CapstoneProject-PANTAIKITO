"""Gather the REAL source-data facts from this project's own outputs.

Nothing here may be invented: every value is read back from the pipeline's
files or from a live query, so the report's source table can be verified.
"""
import csv
import json
from pathlib import Path

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
print("=== 1. inventaris scene (inventory_scenes.csv) ===")
inv = ROOT / "inventory_scenes.csv"
if inv.exists():
    rows = list(csv.DictReader(inv.open()))
    print(f"  baris: {len(rows)}")
    print("  kolom:", list(rows[0].keys())[:10])
    for r in rows[:12]:
        print("   ", {k: r[k] for k in list(r)[:6]})
else:
    print("  (tidak ada)")

print("\n=== 2. komposit raster yang benar-benar dibuat ===")
comp = ROOT / "data/composites"
if comp.exists():
    for f in sorted(comp.glob("*.tif")):
        print(f"  {f.name}  {f.stat().st_size/1024/1024:.1f} MB")
else:
    print("  (tidak ada)")

print("\n=== 3. data gelombang ===")
for pat in ("*waves*", "*wave*", "*marine*"):
    for f in ROOT.rglob(pat):
        if f.is_file() and f.suffix in (".json", ".csv"):
            print(f"  {f.relative_to(ROOT)}  {f.stat().st_size} B")
            if f.suffix == ".json":
                d = json.loads(f.read_text())
                print("     kunci:", list(d)[:8] if isinstance(d, dict) else type(d))
            else:
                lines = f.read_text().splitlines()
                print("     baris:", len(lines), "| head:", lines[:2])
            break

print("\n=== 4. ringkasan window (summary dari pipeline) ===")
summ = ROOT / "data/vector/kota/kotabengkulu_summary.json"
if summ.exists():
    d = json.loads(summ.read_text())
    for k, v in list(d.items())[:14]:
        print(f"  {k}: {v}")

print("\n=== 5. rentang tahun yang benar-benar dipakai ===")
rates = ROOT / "data/vector/kota/kotabengkulu_rates.csv"
if rates.exists():
    rows = list(csv.DictReader(rates.open()))
    print(f"  transect: {len(rows)}")
    print("  kolom:", [c for c in rows[0]][:14])

print("\n=== 6. batas administratif: apa yang ada di sistem ===")
for pat in ("*.gpkg", "*.geojson"):
    for f in sorted(ROOT.rglob(pat)):
        if "kota" in str(f) or "vector" in str(f):
            print(f"  {f.relative_to(ROOT)}  {f.stat().st_size/1024:.0f} KB")
