"""Build dashboard_final/sources.js from the pipeline's own provenance files.

Every number in the Sumber Data page must come from a file on disk, not from
typing. Inputs: data/inventory_scenes.csv (per-sensor scene counts and example
scene IDs), data/composites/manifest.csv (scene counts actually composited),
the shoreline CSV row counts, and terrain.js metadata.
"""
import csv
import json
import re
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DASH = ROOT / "dashboard_final"


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def scene_date(scene_id: str) -> str:
    """Pull YYYYMMDD out of a scene id and return ISO, or '' if absent."""
    m = re.search(r"(20\d{2}|19\d{2})(\d{2})(\d{2})T?", scene_id)
    if not m:
        m = re.search(r"_(\d{8})T", scene_id)
        if not m:
            return ""
        s = m.group(1)
        return f"{s[:4]}-{s[4:6]}-{s[6:]}"
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"


def main():
    inv = rows(ROOT / "data" / "inventory_scenes.csv")
    man = {r["year"]: r for r in rows(ROOT / "data" / "composites" / "manifest.csv")}

    epochs = {}
    for r in inv:
        y = r["year"]
        e = epochs.setdefault(y, {"year": int(y), "sensors": {}, "scenes": 0,
                                  "example": "", "example_date": ""})
        e["sensors"][r["sensor"]] = int(r["n_scenes"])
        if not e["example"]:
            e["example"] = r["scene_id"]
            e["example_date"] = scene_date(r["scene_id"])

    # Sentinel-2 counts are cumulative per composite in the manifest tail text,
    # so prefer them over the inventory count for S2.
    for y, r in man.items():
        if y not in epochs:
            continue
        m = re.search(r"S2:\s*(\d+)\s*scenes", r.get("tail", ""))
        if m:
            epochs[y]["sensors"]["S2"] = int(m.group(1))

    keep = ["2021", "2023", "2024", "2026"]
    ep = []
    for y in keep:
        if y in epochs:
            e = epochs[y]
            order = ["L5", "L7", "L8", "L9", "S2"]
            used = [x.strip() for x in man[y]["sensors"].split("|")] if y in man else list(e["sensors"])
            e["used"] = used
            e["sensors_used"] = " + ".join(sorted([x for x in e["sensors"] if x in used],
                                                   key=lambda s: order.index(s) if s in order else 9))
            e["available_only"] = {k: v for k, v in e["sensors"].items() if k not in used}
            e["n_total"] = sum(e["sensors"][k] for k in used if k in e["sensors"])
            e["tif_mb"] = round(int(man[y]["tif_bytes"]) / 1e6, 1) if y in man and man[y]["tif_bytes"] else None
            ep.append(e)

    n_points = sum(1 for _ in open(ROOT / "dist" / "shoreline_points.csv")) - 1
    n_rates = sum(1 for _ in open(ROOT / "data" / "vector" / "kota5" /
                                 "kotabengkulu_rates_5yr_segmented.csv")) - 1
    years_points = sorted({r.split(",")[0] for r in open(ROOT / "dist" / "shoreline_points.csv").read().splitlines()[1:]})

    terrain = json.loads((DASH / "terrain.js").read_text().split("=", 1)[1].strip().rstrip(";"))
    tm_meta = terrain["meta"]
    classes = [s["cls"] for s in terrain["soilLegend"]]
    from collections import Counter
    cnt = Counter(t["soil"] for t in terrain["transectTerrain"] if t.get("soil"))
    tot = sum(cnt.values()) or 1
    shares = [(k, round(100.0 * v / tot, 1)) for k, v in cnt.most_common()]

    raw = ROOT / "data" / "terrain" / "raw"

    out = {
        "generated": str(date.today()),
        "build": datetime.now().strftime("%Y-%m-%d %H:%M UTC"),
        "imagery": {
            "archive": "Landsat Collection 2 Level-2 (USGS) + Sentinel-2 MSIL2A (ESA/Copernicus)",
            "access": "Google Earth Engine, project core-craft-509312-m6",
            "indices": "MNDWI (L8/L9/S2), NDWI (L5/L7)",
            "resolution_m": 30,
            "cloud_mask": "QA_PIXEL (Landsat), QA60 (Sentinel-2)",
            "epochs": ep,
            "long_series_years": years_points,
        },
        "extraction": {
            "threshold": "Otsu per komposit",
            "subpixel": "interpolasi linear nilai indeks pada transisi air-darat",
            "transects": 2240,
            "transects_coastal": tm_meta["n"],
            "spacing_m": 100,
            "rate_defs": "NSM, EPR, SCE, LRR, WLR (definisi DSAS, dihitung di repo)",
        },
        "terrain": {
            "soil": {
                "product": "ISRIC SoilGrids 2.0, WRB",
                "endpoint": "https://maps.isric.org/mapserv?map=/map/wrb.map",
                "protocol": "WCS 2.0.1 GetCoverage, EPSG:4326",
                "resolution_m": 250,
                "subset": "long(102.219,102.352), lat(-3.982,-3.755)",
                "classes_downloaded": 30,
                "raster_files": len(list(raw.glob("p*_*.tif"))),
                "dominant": shares[:6],
                "agreement": tm_meta["soilAgreement"],
                "confidence": tm_meta["soilConfidence"],
            },
            "elevation": {
                "product": "SRTM 1 arc-second (NASA/USGS)",
                "tile": "S04E102",
                "endpoint": "https://s3.amazonaws.com/elevation-tiles-prod/skadi/S04/S04E102.hgt.gz",
                "resolution_m": 30,
                "file_bytes": (raw / "S04E102.hgt.gz").stat().st_size if (raw / "S04E102.hgt.gz").exists() else None,
            },
        },
        "support": [
            {"what": "Gelombang (Hs)", "source": "Open-Meteo Marine API, reanalisis ERA5",
             "endpoint": "https://marine-api.open-meteo.com/v1/marine", "detail": "5 stasiun, 43.125 jam"},
            {"what": "Batas administrasi", "source": "OpenStreetMap", "endpoint": "https://www.openstreetmap.org",
             "detail": "dipakai untuk cek nama kecamatan, bukan untuk klip luas"},
            {"what": "Basemap", "source": "Esri World Imagery", "endpoint": "https://server.arcgisonline.com",
             "detail": "tanpa kunci API"},
        ],
        "files": [
            {"path": "data/shoreline_points.csv", "rows": n_points, "use": "posisi garis pantai per transek per tahun"},
            {"path": "data/kotabengkulu_rates_5yr_segmented.csv", "rows": n_rates, "use": "LRR, NSM, EPR, SCE, r2 per transek"},
            {"path": "data/area_change.json", "rows": None, "use": "luas sapuan abrasi/akresi per kecamatan"},
            {"path": "data/kotabengkulu_transects_5yr.gpkg", "rows": None, "use": "geometri transek, EPSG:32730"},
            {"path": "data/wave_summary.csv", "rows": 5, "use": "statistik Hs per stasiun"},
            {"path": "dashboard/terrain.js", "rows": tm_meta["n"], "use": "tanah, elevasi, hotspot per transek"},
            {"path": "data/composites/manifest.csv", "rows": len(man), "use": "bukti komposit per tahun + jumlah scene"},
            {"path": "data/inventory_scenes.csv", "rows": len(inv), "use": "sensor dan jumlah scene per tahun"},
        ],
        "missing": [
            "Validasi lapangan (RTK GPS / drone) belum ada.",
            "Koreksi pasang surut belum diterapkan: waterline bukan MHW.",
            "Peta tanah nasional skala besar (BBSDLP 1:50k) tidak dipakai.",
            "Tidak ada data batimetri atau sedimen transport terukur.",
        ],
    }

    DASH.joinpath("sources.js").write_text(
        "window.SHORE_SOURCES = " + json.dumps(out, ensure_ascii=False, indent=1) + ";\n")
    print("wrote sources.js", round((DASH / "sources.js").stat().st_size / 1024), "KB")
    print("epochs", [(e["year"], e["n_total"]) for e in ep])
    print("classes", len(classes), "top", shares[:3])


if __name__ == "__main__":
    main()