"""Run step4 for a year list, sequentially, with retries and a manifest.

Usage:
  python run_composites.py 2016 2017 ... 2026
  python run_composites.py --dry 1996 2001 2006 2011

Year -> sensor choice follows the archive, not taste:
  1984-1998  L5
  1999-2012  L7 (+L5 while it lasts)
  2013-2014  L8
  2015-2020  L8 + S2
  2021-2026  L8 + L9 + S2
"""
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = {
    "GEE_PROJECT": "core-craft-509312-m6",
    "GEE_SA_KEY": "/home/ubuntu/mangrove_tjt/keys/ee-mangrove.json",
    "PATH": "/usr/bin:/bin",
}
PY = "/home/ubuntu/mangrove_env/bin/python3"


def sensors_for(year: int) -> list[str]:
    if year <= 1998:
        return ["L5"]
    if year <= 2012:
        return ["L7", "L5"]
    if year <= 2014:
        return ["L8"]
    if year <= 2020:
        return ["L8", "S2"]
    return ["L8", "L9", "S2"]


def run(years: list[int], dry=False):
    man = ROOT / "data" / "composites" / "manifest.csv"
    man.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if man.exists():
        done = {r["year"] for r in csv.DictReader(open(man))}
    rows = list(csv.DictReader(open(man))) if man.exists() else []

    for y in years:
        tif = ROOT / "data" / "composites" / f"{y}_composite.tif"
        if str(y) in done and tif.exists():
            print(f"{y}: already done")
            continue
        sens = sensors_for(y)
        print(f"{y}: sensors={','.join(sens)}")
        if dry:
            continue
        import os
        env = {**os.environ, **ENV}
        p = subprocess.run(
            [PY, str(ROOT / "step4_water_index.py"), "--year", str(y),
             "--sensors", ",".join(sens)],
            capture_output=True, text=True, env=env, cwd=str(ROOT), timeout=3600)
        tail = (p.stdout + p.stderr).strip().splitlines()[-3:]
        print("   " + " | ".join(tail))
        rows.append({
            "year": y, "sensors": "|".join(sens),
            "status": "ok" if tif.exists() and p.returncode == 0 else "FAILED",
            "tif_bytes": tif.stat().st_size if tif.exists() else 0,
            "tail": " | ".join(tail),
        })
        with open(man, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
    print("manifest:", man)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    run([int(a) for a in args], dry)
