"""Verify the Deltares-style map with Playwright (the CDP websocket kept dying).

Checks: no API-key text, CARTO tiles loading, coloured coastal segments, the
legend, and that changing the period recolours the map.
"""
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://allergy-andy-folk-treating.trycloudflare.com/"
SHOT = Path("/tmp/next_map_v2.png")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    print("navigating:", URL)
    page.goto(URL, wait_until="networkidle", timeout=90_000)
    page.wait_for_timeout(6000)

    print("\n=== peta & basemap ===")
    txt = page.inner_text("body").lower()
    print("  teks 'api key'    :", "api key" in txt)
    print("  teks 'required'   :", "required" in txt)
    hosts = page.evaluate(
        "Array.from(new Set(Array.from(document.querySelectorAll('img.leaflet-tile'))"
        ".map(i=>i.src.split('/')[2]))).join(', ')"
    )
    print("  host tile         :", hosts)
    tiles = page.evaluate("document.querySelectorAll('img.leaflet-tile').length")
    loaded = page.evaluate(
        "Array.from(document.querySelectorAll('img.leaflet-tile'))"
        ".filter(i=>i.complete&&i.naturalWidth>0).length"
    )
    print(f"  tile              : {loaded}/{tiles} ter-load")

    print("\n=== layer abrasi/akresi ===")
    marks = page.evaluate(
        "document.querySelectorAll('path.leaflet-interactive').length")
    print("  penanda pantai    :", marks)
    print("  legenda ada       :", page.evaluate(
        "!!document.querySelector('.lrr-legend')"))
    legend = page.evaluate(
        "(document.querySelector('.lrr-legend')?.innerText||'')"
        ".replace(/\\n/g,' | ').slice(0,140)")
    print("  isi legenda       :", legend)
    colors = page.evaluate(
        "Array.from(new Set(Array.from(document.querySelectorAll("
        "'path.leaflet-interactive')).map(p=>p.getAttribute('stroke')))).join(' ')")
    print("  warna terpakai    :", colors[:220])

    print("\n=== ganti periode ===")
    before = page.evaluate(
        "Array.from(document.querySelectorAll('path.leaflet-interactive'))"
        ".map(p=>p.getAttribute('stroke')).join('')")
    opts = page.evaluate(
        "Array.from(document.querySelectorAll('select')[0].options).map(o=>o.value)")
    print("  opsi periode      :", " | ".join(opts))
    page.evaluate("""(() => {
  const s = document.querySelectorAll('select')[0];
  s.value = '2021-2023';
  s.dispatchEvent(new Event('change', { bubbles: true }));
})()""")
    page.wait_for_timeout(4000)
    after = page.evaluate(
        "Array.from(document.querySelectorAll('path.leaflet-interactive'))"
        ".map(p=>p.getAttribute('stroke')).join('')")
    print("  warna berubah     :", before != after)
    print("  penanda setelah   :", page.evaluate(
        "document.querySelectorAll('path.leaflet-interactive').length"))

    print("\n=== tabel ringkas periode ===")
    rows = page.evaluate("document.querySelectorAll('table tbody tr').length")
    print("  baris tabel       :", rows)
    snippet = page.evaluate(
        "(document.querySelector('table')?.innerText||'').split('\\n')"
        ".slice(0,12).join(' / ')")
    print("  cuplikan          :", snippet[:200])

    print("\n=== struktur halaman ===")
    print("  tab               :", page.evaluate(
        "Array.from(document.querySelectorAll('nav button')).map(b=>b.innerText).join(' | ')"))
    print("  overflow-x        :", page.evaluate(
        "document.documentElement.scrollWidth > window.innerWidth + 2"))
    print("  tinggi dok        :", page.evaluate("document.documentElement.scrollHeight"))

    page.screenshot(path=str(SHOT), full_page=True)
    print(f"\nscreenshot: {SHOT} ({SHOT.stat().st_size / 1024:.0f} KB)")
    browser.close()
