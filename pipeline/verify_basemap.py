"""Verify the basemap by LOOKING at the tiles, not by reading DOM text.

Why: the previous check passed while the map was covered in "API KEY REQUIRED"
watermarks, because that watermark is drawn INSIDE the tile images - innerText
never sees it.

Method: download the tiles the browser actually requested, then measure how much
of each tile is near-white (a watermark overlay is a large, bright, high-contrast
text block; a clean dark basemap is nearly uniform).
"""
from collections import Counter
from pathlib import Path

import requests
from PIL import Image
from playwright.sync_api import sync_playwright

URL = "https://allergy-andy-folk-treating.trycloudflare.com/"
SHOT = Path("/tmp/next_map_v3.png")


def analyse_tile(data: bytes, name: str) -> dict:
    im = Image.open(__import__("io").BytesIO(data)).convert("L")
    px = list(im.getdata())
    n = len(px)
    bright = sum(1 for v in px if v > 200) / n          # watermark text
    dark = sum(1 for v in px if v < 60) / n             # clean basemap
    return {"name": name, "mean": round(statistics_mean(px), 1),
            "bright_pct": round(bright * 100, 1),
            "dark_pct": round(dark * 100, 1)}


def statistics_mean(vals):
    return sum(vals) / len(vals)


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    tiles = []
    page.on("response", lambda r: tiles.append((r.url, r))
            if "/tile/" in r.url or "arcgisonline" in r.url or "cartocdn" in r.url
            else None)
    print("navigating:", URL)
    page.goto(URL, wait_until="networkidle", timeout=90_000)
    page.wait_for_timeout(8000)

    print("\n=== tile yang diminta browser ===")
    hosts = Counter(u.split("/")[2] for u, _ in tiles)
    for h, c in hosts.items():
        print(f"  {h}: {c} permintaan")

    print("\n=== isi tile (deteksi watermark) ===")
    ok, bad = 0, 0
    for url, resp in tiles[:8]:
        try:
            body = resp.body()
        except Exception:
            continue
        a = analyse_tile(body, url.split("/")[-1][:18])
        status = "BERSIH"
        if a["bright_pct"] > 12:
            status = "ADA WATERMARK TERANG"
            bad += 1
        else:
            ok += 1
        print(f"  {a['name']:20s} mean={a['mean']:6.1f} "
              f"terang={a['bright_pct']:5.1f}% gelap={a['dark_pct']:5.1f}%  {status}")
    print(f"\n  ringkas: {ok} bersih, {bad} berwatermark")

    print("\n=== tile di DOM ===")
    info = page.evaluate("""(() => {
      const imgs = Array.from(document.querySelectorAll('img.leaflet-tile'));
      return {
        total: imgs.length,
        loaded: imgs.filter(i => i.complete && i.naturalWidth > 0).length,
        hosts: [...new Set(imgs.map(i => i.src.split('/')[2]))],
        sample: imgs.length ? imgs[0].src.slice(0, 110) : null,
      };
    })()""")
    print("  total      :", info["total"])
    print("  ter-load   :", info["loaded"])
    print("  host       :", ", ".join(info["hosts"]))
    print("  contoh url :", info["sample"])

    print("\n=== penanda pantai & legenda ===")
    print("  penanda :", page.evaluate(
        "document.querySelectorAll('path.leaflet-interactive').length"))
    print("  legenda :", page.evaluate("!!document.querySelector('.lrr-legend')"))

    page.screenshot(path=str(SHOT), full_page=True)
    print(f"\nscreenshot: {SHOT} ({SHOT.stat().st_size / 1024:.0f} KB)")
    browser.close()
