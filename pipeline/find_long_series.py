"""Locate the per-year shoreline positions for the long series.

The 9-observation series is not in rates_100m.csv (that file only covers
2021-2026). Candidate: dist/shoreline_points.csv.
"""
import csv
from pathlib import Path

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
for name in ("dist/shoreline_points.csv", "data/vector/kotabengkulu_rates.csv",
             "data/vector/kota/kotabengkulu_rates.csv"):
    p = ROOT / name
    if not p.exists():
        print(f"{name}: TIDAK ADA")
        continue
    rows = list(csv.DictReader(p.open()))
    print(f"\n=== {name} ===")
    print("  baris :", len(rows))
    print("  kolom :", list(rows[0].keys()))
    print("  contoh:", {k: rows[0][k] for k in list(rows[0])[:8]})
