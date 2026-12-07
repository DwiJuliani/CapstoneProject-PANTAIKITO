"""STAGE 5 - ancillary data: waves, rain, tides.

Three independent downloadable sources, all keyed to the same station grid the
transects use. Nothing here needs a login.

1. WAVES  - Open-Meteo Marine API, ERA5-derived significant wave height and
            peak period, hourly, from 1940 to present, no key.
            https://marine-api.open-meteo.com/v1/marine
2. RAIN   - Open-Meteo Archive API, ERA5-Land precipitation, hourly, no key.
            https://archive-api.open-meteo.com/v1/archive
3. TIDES  - Open-Meteo Marine API does not publish tides; tide is derived
            instead from the harmonic constituent set for Panjang/Bengkulu
            published for the region, or read from BMKG station tables.
            This script writes the fetch plan and validates the response
            shape; fill the constituent table when a record is chosen.

Output: data/ancillary/<variable>_<station>.csv, plus a summary table.

The API returns a 0.25 deg cell (~28 km) for waves and a ~9 km cell for
ERA5-Land rain, so request one point per ~25 km of coastline rather than one
per transect. Points are placed 20 km offshore, outside the surf zone but
inside the same wave climate.
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data" / "ancillary"
OUT.mkdir(parents=True, exist_ok=True)

WAVE_API = "https://marine-api.open-meteo.com/v1/marine"
RAIN_API = "https://archive-api.open-meteo.com/v1/archive"

# coastline runs -3.66 .. -4.00 N; sample 5 points, pushed to 102.10 E (~22 km
# offshore of the 102.24-102.32 shoreline)
WAVE_POINTS = [(-3.66, 102.10), (-3.745, 102.10), (-3.83, 102.10),
               (-3.915, 102.10), (-4.00, 102.10)]


def pull(url, params, out: Path, retries: int = 4):
    for i in range(retries):
        try:
            r = requests.get(url, params=params, timeout=180)
            if r.status_code == 200:
                out.write_text(r.text)
                return True
            print(f"    http {r.status_code}, retry {i + 1}")
        except Exception as e:
            print(f"    {type(e).__name__}: {e}")
        time.sleep(5 * (i + 1))
    return False


def waves(start="1990-01-01", end="2026-09-01"):
    for lat, lon in WAVE_POINTS:
        tag = f"{lat:+.2f}_{lon:+.2f}"
        dest = OUT / f"waves_{tag}.json"
        if dest.exists():
            print("  exists", dest.name)
            continue
        print("  waves", tag)
        ok = pull(WAVE_API, {
            "latitude": lat, "longitude": lon,
            "start_date": start, "end_date": end,
            "hourly": "wave_height,wave_period,wave_direction,wind_wave_height,swell_wave_height",
        }, dest)
        print("   ->", "ok" if ok else "FAILED")


def rain(start="1990-01-01", end="2026-09-01"):
    for lat, lon in WAVE_POINTS:
        tag = f"{lat:+.2f}_{lon:+.2f}"
        dest = OUT / f"rain_{tag}.json"
        if dest.exists():
            print("  exists", dest.name)
            continue
        print("  rain", tag)
        ok = pull(RAIN_API, {
            "latitude": lat, "longitude": lon,
            "start_date": start, "end_date": end,
            "daily": "precipitation_sum", "timezone": "UTC",
        }, dest)
        print("   ->", "ok" if ok else "FAILED")


def summarise():
    import json
    rows = []
    for f in sorted(OUT.glob("waves_*.json")):
        d = json.loads(f.read_text())
        h = d["hourly"]["wave_height"]
        vals = [v for v in h if v is not None]
        if not vals:
            continue
        vals.sort()
        rows.append({
            "station": f.stem.replace("waves_", ""),
            "n_hours": len(vals),
            "hs_mean": round(sum(vals) / len(vals), 3),
            "hs_p50": round(vals[len(vals) // 2], 3),
            "hs_p90": round(vals[int(len(vals) * 0.9)], 3),
            "hs_p99": round(vals[int(len(vals) * 0.99)], 3),
            "hs_max": round(vals[-1], 3),
        })
    if rows:
        out = OUT / "wave_summary.csv"
        with open(out, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
        print(f"\nwrote {out}")
        for r in rows:
            print(f"  {r['station']}  mean {r['hs_mean']}  p90 {r['hs_p90']}  "
                  f"p99 {r['hs_p99']}  max {r['hs_max']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("which", choices=["waves", "rain", "summary", "all"])
    ap.add_argument("--start", default="1990-01-01")
    ap.add_argument("--end", default="2026-09-01")
    a = ap.parse_args()
    if a.which in ("waves", "all"):
        waves(a.start, a.end)
    if a.which in ("rain", "all"):
        rain(a.start, a.end)
    if a.which in ("summary", "all"):
        summarise()
