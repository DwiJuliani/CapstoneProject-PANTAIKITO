"""Build terrain layers (WRB soil + SRTM elevation) for the Bengkulu shoreline dashboard."""

import gzip
import json
import math
import os
import shutil

import numpy as np
import rasterio
from rasterio.features import shapes as raster_shapes
from rasterio.features import geometry_mask
from shapely.geometry import shape, mapping
from shapely.ops import unary_union

BASE = "/home/ubuntu/bengkulu_shoreline"
RAW = f"{BASE}/data/terrain/raw"
OUTDIR = f"{BASE}/dashboard_final/terrain"
os.makedirs(OUTDIR, exist_ok=True)

SPACING_M = 100.0  # transect spacing used by the dashboard

WRB = ["Acrisols", "Albeluvisols", "Alisols", "Andosols", "Arenosols", "Calcisols",
       "Cambisols", "Chernozems", "Cryosols", "Durisols", "Ferralsols", "Fluvisols",
       "Gleysols", "Gypsisols", "Histosols", "Kastanozems", "Leptosols", "Lixisols",
       "Luvisols", "Nitisols", "Phaeozems", "Planosols", "Plinthosols", "Podzols",
       "Regosols", "Solonchaks", "Solonetz", "Stagnosols", "Umbrisols", "Vertisols"]

SOIL_ID = {
    "Acrisols": "Acrisols (tanah masam, liat, mudah tererosi)",
    "Cambisols": "Cambisols (tanah berkembang sedang)",
    "Ferralsols": "Ferralsols (tanah laterit, miskin hara)",
    "Fluvisols": "Fluvisols (endapan aluvial muda)",
    "Gleysols": "Gleysols (tanah jenuh air, drainase buruk)",
    "Histosols": "Histosols (gambut, organik tebal)",
    "Nitisols": "Nitisols (tanah liat dalam, agak subur)",
    "Luvisols": "Luvisols (liat tercuci, daya ikat hara sedang)",
    "Lixisols": "Lixisols (liat, hara rendah)",
    "Arenosols": "Arenosols (pasiran, drainase sangat cepat)",
    "Plinthosols": "Plinthosols (liat berplintit)",
    "Leptosols": "Leptosols (tipis di atas batuan)",
    "Regosols": "Regosols (bahan lepas belum berkembang)",
    "Podzols": "Podzols (podsolik, masam)",
}

SOIL_COLOR = {
    "Histosols": "#4a3b2a",
    "Fluvisols": "#7fa8c9",
    "Gleysols": "#6f8f6a",
    "Acrisols": "#b5651d",
    "Ferralsols": "#a63d2f",
    "Nitisols": "#8e4b2e",
    "Cambisols": "#c9a227",
    "Luvisols": "#d98e4a",
    "Lixisols": "#c07a3e",
    "Arenosols": "#e3cf9a",
    "Plinthosols": "#9c6b4f",
    "Leptosols": "#9aa0a6",
    "Regosols": "#bdb3a4",
    "Podzols": "#6b5b7b",
}


def load_data():
    txt = open(f"{BASE}/dashboard_final/data.js").read()
    return json.loads(txt.split("=", 1)[1].strip().rstrip(";"))


def load_dem():
    hgt = f"{RAW}/S04E102.hgt"
    if not os.path.exists(hgt):
        with gzip.open(f"{RAW}/S04E102.hgt.gz", "rb") as src, open(hgt, "wb") as dst:
            shutil.copyfileobj(src, dst)
    ds = rasterio.open(hgt)
    return ds, ds.read(1).astype("float32"), ds.transform


def sample(dem, tr, lon, lat):
    col, row = ~tr * (lon, lat)
    c, r = int(col), int(row)
    if r < 0 or c < 0 or r >= dem.shape[0] or c >= dem.shape[1]:
        return None
    v = float(dem[r, c])
    return None if v <= -1000 else v


def offset(lon, lat, bearing_deg, dist_m):
    br = math.radians(bearing_deg)
    dlat = (dist_m * math.cos(br)) / 111320.0
    dlon = (dist_m * math.sin(br)) / (111320.0 * math.cos(math.radians(lat)))
    return lon + dlon, lat + dlat


def main():
    d = load_data()
    trs = sorted([t for t in d["transects"] if t.get("lat") is not None], key=lambda t: t["id"])
    ds, dem, dem_tr = load_dem()
    print("dem", ds.shape, ds.bounds)

    # soil: dominant WRB class from the 30 per-class probability rasters (SoilGrids 2.0)
    stack = []
    for i in range(1, 31):
        f = f"{RAW}/p{i:02d}_{WRB[i - 1]}.tif"
        with rasterio.open(f) as ps:
            stack.append(ps.read(1).astype("float32"))
            soil_tr = ps.transform
    st = np.stack(stack)
    valid = st.sum(axis=0) > 0
    cls = np.where(valid, np.argmax(st, axis=0) + 1, 0).astype("int16")   # 1..30
    conf = np.where(valid, np.max(st, axis=0), 0).astype("float32")       # percent

    from rasterio.warp import Resampling, reproject
    with rasterio.open(f"{RAW}/wrb.tif") as src:
        mp = np.zeros(cls.shape, dtype="int16")
        reproject(src.read(1), mp, src_transform=src.transform, src_crs=src.crs,
                  dst_transform=soil_tr, dst_crs=src.crs, resampling=Resampling.nearest)
    both = (mp > 0) & (cls > 0)
    agree = float((mp[both] == (cls[both] - 1)).mean()) if both.any() else 0.0
    print("dominant class agrees with ISRIC MostProbable on %.1f%% of cells" % (agree * 100))
    print("mean class confidence %.1f%% (median %.1f%%)" %
          (float(conf[valid].mean()), float(np.median(conf[valid]))))

    def soil_at(lon, lat):
        col, row = ~soil_tr * (lon, lat)
        c, r = int(col), int(row)
        if r < 0 or c < 0 or r >= cls.shape[0] or c >= cls.shape[1]:
            return None
        v = int(cls[r, c])
        if not 0 < v <= len(WRB):
            return None
        return {"cls": WRB[v - 1], "conf": round(float(conf[r, c]), 1)}

    # ---- per transect: inland direction, elevation, soil ----
    rows = []
    for i, t in enumerate(trs):
        lo, la = t["lon"], t["lat"]
        a = trs[max(0, i - 3)]
        b = trs[min(len(trs) - 1, i + 3)]
        dx = (b["lon"] - a["lon"]) * 111320.0 * math.cos(math.radians(la))
        dy = (b["lat"] - a["lat"]) * 111320.0
        norm = math.hypot(dx, dy) or 1.0
        tx, ty = dx / norm, dy / norm
        nx, ny = -ty, tx
        bearing = math.degrees(math.atan2(nx, ny)) % 360.0

        cand = []
        for sign in (1, -1):
            pts = [offset(lo, la, bearing if sign > 0 else (bearing + 180) % 360, dist)
                   for dist in (100, 200, 300, 400)]
            vals = [sample(dem, dem_tr, *p) for p in pts]
            vals = [v for v in vals if v is not None]
            cand.append((np.mean(vals) if vals else -1, sign))
        land_elev, sign = max(cand)
        land_bearing = bearing if sign > 0 else (bearing + 180) % 360

        pts = [offset(lo, la, land_bearing, dist) for dist in (100, 200, 300, 400, 500)]
        vals = [sample(dem, dem_tr, *p) for p in pts]
        vals = [v for v in vals if v is not None]
        elev_land = float(np.mean(vals)) if vals else None
        elev_max = float(np.max(vals)) if vals else None

        _in = soil_at(*offset(lo, la, land_bearing, 250))
        _sh = soil_at(lo, la)

        rows.append({
            "id": t["id"], "kec": t["kec"], "lat": la, "lon": lo,
            "coastal": bool(t.get("coastal")),
            "lrr": t["lrr"], "ch": t.get("ch", {}).get("2021-2026"),
            "elev_land": elev_land, "elev_max": elev_max,
            "soil": (_in["cls"] if _in else (_sh["cls"] if _sh else None)),
            "soil_conf": (_in["conf"] if _in else (_sh["conf"] if _sh else None)),
            "soil_shore": (_sh["cls"] if _sh else None),
            "bearing": round(land_bearing, 1),
        })

    have_elev = [r for r in rows if r["elev_land"] is not None]
    print("transects with elevation", len(have_elev), "/", len(rows))

    # ---- hotspots: contiguous runs of same sign ----
    def build_hotspots(sign, threshold):
        clusters, cur = [], []
        for r in rows:
            ch = r["ch"]
            ok = (r["coastal"] and ch is not None and
                  ((ch <= -threshold) if sign < 0 else (ch >= threshold)))
            if ok:
                if cur and r["id"] - cur[-1]["id"] > 3:
                    clusters.append(cur)
                    cur = []
                cur.append(r)
            else:
                if cur:
                    clusters.append(cur)
                    cur = []
        if cur:
            clusters.append(cur)
        out = []
        for cl in clusters:
            if len(cl) < 4:
                continue
            area = sum(abs(c["ch"]) * SPACING_M for c in cl) / 10000.0
            if area < 0.8:
                continue
            w = np.array([abs(c["ch"]) for c in cl], dtype="float64")
            lat = float(np.average([c["lat"] for c in cl], weights=w))
            lon = float(np.average([c["lon"] for c in cl], weights=w))
            elevs = [c["elev_land"] for c in cl if c["elev_land"] is not None]
            soils = {}
            for c in cl:
                if c["soil"]:
                    soils[c["soil"]] = soils.get(c["soil"], 0) + 1
            dom = max(soils.items(), key=lambda kv: kv[1])[0] if soils else None
            cfs = [c["soil_conf"] for c in cl if c["soil_conf"] is not None]
            out.append({
                "kec": cl[0]["kec"], "jenis": "abrasi" if sign < 0 else "akresi",
                "lat": round(lat, 5), "lon": round(lon, 5),
                "n": len(cl), "luas_ha": round(area, 2),
                "lrr": round(float(np.median([c["lrr"] for c in cl])), 2),
                "elev": round(float(np.mean(elevs)), 1) if elevs else None,
                "soil": dom,
                "soil_conf": round(float(np.mean(cfs)), 1) if cfs else None,
                "id_min": cl[0]["id"], "id_max": cl[-1]["id"],
            })
        return sorted(out, key=lambda h: -h["luas_ha"])

    hotspots = build_hotspots(-1, 1.5) + build_hotspots(1, 1.5)
    for i, h in enumerate(hotspots, 1):
        h["kode"] = ("AB%02d" if h["jenis"] == "abrasi" else "AK%02d") % i
    print("hotspots", len(hotspots), [(h["kode"], h["luas_ha"]) for h in hotspots[:6]])

    # ---- soil polygons ----
    feats = []
    for geom, val in raster_shapes(cls.astype("int32"), transform=soil_tr):
        v = int(val)
        if v <= 0 or v > len(WRB):
            continue
        name = WRB[v - 1]
        poly = shape(geom).simplify(0.0004, preserve_topology=True)
        if poly.is_empty or poly.area < 1e-7:
            continue
        gm = geometry_mask([poly], out_shape=cls.shape, transform=soil_tr, invert=True)
        pc = float(conf[gm].mean()) if gm.any() else 0.0
        feats.append({"type": "Feature",
                      "properties": {"cls": name, "label": SOIL_ID.get(name, name),
                                     "color": SOIL_COLOR.get(name, "#999999"),
                                     "conf": round(pc, 1)},
                      "geometry": mapping(poly)})
    print("soil features", len(feats), "classes", sorted({f["properties"]["cls"] for f in feats}))

    # ---- elevation image ----
    b = d["meta"]["bounds"]
    west, south = b[0][1], b[0][0]
    east, north = b[1][1], b[1][0]
    pad = 0.004
    west, south, east, north = west - pad, south - pad, east + pad, north + pad
    win = rasterio.windows.from_bounds(west, south, east, north, dem_tr)
    el = ds.read(1, window=win, boundless=True, fill_value=0).astype("float32")
    el = np.where(el <= 0, np.nan, el)   # ocean and SRTM artefacts
    print("elev window", el.shape, "min/max", np.nanmin(el), np.nanmax(el))

    breaks = [0, 5, 10, 20, 35, 50, 1e9]
    # sequential hypsometric ramp (sand -> ochre -> brown), kept distinct from soil hues
    palette = [(0xF6, 0xF1, 0xE2), (0xE9, 0xDD, 0xB4), (0xD8, 0xC2, 0x84),
               (0xC0, 0x9C, 0x5C), (0x9E, 0x74, 0x3F), (0x76, 0x53, 0x2B)]
    # Horn hillshade baked into the tint so relief survives the overlay opacity
    filled = np.where(np.isnan(el), 0.0, el)
    gy, gx = np.gradient(filled)
    slope = np.pi / 2 - np.arctan(np.hypot(gx / 30.0, gy / 30.0))
    aspect = np.arctan2(-gx, gy)
    az, alt = np.radians(315.0), np.radians(45.0)
    shade = (np.sin(alt) * np.sin(slope) +
             np.cos(alt) * np.cos(slope) * np.cos(az - aspect))
    shade = 0.46 + 0.54 * np.clip(shade, 0, 1)

    rgb = np.zeros(el.shape + (4,), dtype="uint8")
    flat = np.array(palette, dtype="float32")
    for i in range(len(palette)):
        m = (el >= breaks[i]) & (el < breaks[i + 1])
        for k in range(3):
            rgb[:, :, k][m] = np.clip(flat[i, k] * shade[m], 0, 255).astype("uint8")
        rgb[:, :, 3][m] = 190
    rgb[np.isnan(el)] = (0, 0, 0, 0)

    from PIL import Image
    Image.fromarray(rgb, "RGBA").save(f"{OUTDIR}/elev.png")

    # ---- per kecamatan summary ----
    per_kec = []
    for kec in d["kecamatan"]:
        sub = [r for r in rows if r["kec"] == kec["label"]]
        soil_cnt = {}
        for r in sub:
            if r["soil"]:
                soil_cnt[r["soil"]] = soil_cnt.get(r["soil"], 0) + 1
        tot = sum(soil_cnt.values()) or 1
        soils = sorted(({"cls": k, "n": v, "pct": round(100 * v / tot, 1)} for k, v in soil_cnt.items()),
                       key=lambda x: -x["n"])
        elevs = [r["elev_land"] for r in sub if r["elev_land"] is not None]
        abr = [r for r in sub if r["ch"] is not None and r["ch"] < 0]
        akr = [r for r in sub if r["ch"] is not None and r["ch"] > 0]
        peat = [r for r in sub if r["soil"] == "Histosols"]
        per_kec.append({
            "kec": kec["label"], "n": len(sub),
            "soil_dominant": soils[0]["cls"] if soils else None,
            "soil_dominant_pct": soils[0]["pct"] if soils else None,
            "soils": soils[:4],
            "elev_mean": round(float(np.mean(elevs)), 1) if elevs else None,
            "elev_median": round(float(np.median(elevs)), 1) if elevs else None,
            "elev_max": round(float(np.max(elevs)), 1) if elevs else None,
            "peat_pct": round(100 * len(peat) / len(sub), 1) if sub else None,
            "soil_conf_mean": (round(float(np.mean([r["soil_conf"] for r in sub
                                                   if r["soil_conf"] is not None])), 1)
                               if any(r["soil_conf"] is not None for r in sub) else None),
            "abrasi_ha": kec.get("abrasiHa"), "akresi_ha": kec.get("akresiHa"),
            "low_lying_pct": round(100 * sum(1 for e in elevs if e < 5) / len(elevs), 1) if elevs else None,
        })

    payload = {
        "meta": {
            "soil": "ISRIC SoilGrids 2.0 — kelas WRB dominan dari 30 raster probabilitas, resolusi 250 m",
            "soilAgreement": round(agree * 100, 1),
            "soilConfidence": round(float(conf[valid].mean()), 1),
            "dem": "SRTM 30 m (NASA/USGS, tile S04E102)",
            "soilClasses": len(feats),
            "method": ("Elevasi per transek = rata-rata SRTM 100–500 m ke arah darat dari titik garis pantai. "
                       "Arah darat ditentukan dari normal garis pantai dan dipilih sisi yang lebih tinggi. "
                       "Jenis tanah = kelas WRB pada titik transek."),
            "n": len(rows),
            "elev_available": len(have_elev),
        },
        "soil": {"type": "FeatureCollection", "features": feats},
        "soilLegend": [{"cls": k, "color": SOIL_COLOR[k], "label": SOIL_ID[k]}
                       for k in sorted({f["properties"]["cls"] for f in feats})],
        "elev": {
            "image": "terrain/elev.png",
            "bounds": [[round(south, 6), round(west, 6)], [round(north, 6), round(east, 6)]],
            "breaks": breaks[:-1] + [None],
            "labels": ["0–5 m", "5–10 m", "10–20 m", "20–35 m", "35–50 m", ">50 m"],
        },
        "hotspots": hotspots,
        "perKec": per_kec,
        "transectTerrain": [{"id": r["id"], "elev": r["elev_land"], "soil": r["soil"],
                             "conf": r["soil_conf"]} for r in rows],
    }

    with open(f"{BASE}/dashboard_final/terrain.js", "w") as f:
        f.write("window.SHORE_TERRAIN = " + json.dumps(payload, ensure_ascii=False,
                                                       separators=(",", ":")) + ";\n")
    print("wrote terrain.js", round(os.path.getsize(f"{BASE}/dashboard_final/terrain.js") / 1024), "KB")
    print("png", round(os.path.getsize(f"{OUTDIR}/elev.png") / 1024), "KB")


if __name__ == "__main__":
    main()