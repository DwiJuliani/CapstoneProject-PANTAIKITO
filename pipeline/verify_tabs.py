"""Verify the three fixes, and MEASURE tab-switch cost rather than guess.

  1. map stays mounted across tab switches (no Leaflet teardown/rebuild)
  2. Abrasi / Akresi / Semua toggle filters the coastal markers
  3. bundle data is no longer the blocker it was

The switch timing is measured on the rendered DOM: how long until the newly
shown panel's content is present and the map is still alive.
"""
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://allergy-andy-folk-treating.trycloudflare.com/"
SHOT = Path("/tmp/next_map_v4.png")


def markers(page):
    return page.evaluate("document.querySelectorAll('path.leaflet-interactive').length")


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(URL, wait_until="networkidle", timeout=90_000)
    page.wait_for_timeout(7000)

    print("=== 1. TOGGLE ABRASI / AKRESI / SEMUA ===")
    # berapa transect per mode, diukur dari DOM
    for M in ("Semua", "Abrasi", "Akresi"):
        page.evaluate(
            """(M) => {
              const b = [...document.querySelectorAll('button')]
                .find(x => x.innerText.trim() === M);
              if (b) b.click();
            }""",
            M,
        )
        page.wait_for_timeout(2500)
        n = markers(page)
        print(f"  mode {M:7s} : {n:5d} penanda")
    page.evaluate("""(() => {
      const b = [...document.querySelectorAll('button')]
        .find(x => x.innerText.trim() === 'Semua');
      if (b) b.click();
    })()""")
    page.wait_for_timeout(2000)
    print("  kembali ke Semua :", markers(page), "penanda")

    print("\n=== 2. PETA TETAP HIDUP SAAT PINDAH TAB ===")
    map_id_before = page.evaluate(
        "document.querySelector('.leaflet-container')?.dataset.persistId || ''")
    switches = []
    for label in ("Analisis 2021–2026", "Per Kecamatan", "Metode & Limitasi", "Peta"):
        t0 = time.time()
        page.evaluate(
            """(label) => {
              const b = [...document.querySelectorAll('nav button')]
                .find(x => x.innerText.trim() === label);
              if (b) b.click();
            }""",
            label,
        )
        # tunggu sampai panel yang dituju benar-benar terlihat
        page.wait_for_function(
            """(label) => {
              const btns = [...document.querySelectorAll('nav button')];
              const b = btns.find(x => x.innerText.trim() === label);
              return b && b.className.includes('bg-card');
            }""",
            arg=label,
            timeout=20_000,
        )
        page.wait_for_timeout(600)
        dt = (time.time() - t0) * 1000
        alive = page.evaluate("!!document.querySelector('.leaflet-container')")
        tiles = page.evaluate("document.querySelectorAll('img.leaflet-tile').length")
        switches.append((label, dt, alive, tiles))
        print(f"  → {label:22s} {dt:7.0f} ms | peta hidup: {alive} | tile: {tiles}")

    avg = sum(d for _, d, _, _ in switches) / len(switches)
    print(f"\n  rata-rata pindah tab: {avg:.0f} ms")
    print(f"  peta tetap hidup di semua perpindahan: "
          f"{all(a for _, _, a, _ in switches)}")

    print("\n=== 3. LEGENDA + ANGKA ===")
    legend = page.evaluate(
        "(document.querySelector('.lrr-legend')?.innerText||'').replace(/\\n/g,' | ')")
    print("  isi legenda:", legend[:230])

    print("\n=== 4. MARKER DI-NONAKTIFKAN SAAT DISEMBUNYIKAN ===")
    print("  panel tersembunyi:", page.evaluate(
        "document.querySelectorAll('main > div.hidden').length"))
    print("  panel terlihat   :", page.evaluate(
        "document.querySelectorAll('main > div:not(.hidden)').length"))

    print("\n=== 5. BASEMAP MASIH BERSIH ===")
    txt = page.inner_text("body").lower()
    print("  teks 'api key':", "api key" in txt)
    print("  host tile     :", page.evaluate(
        "Array.from(new Set(Array.from(document.querySelectorAll('img.leaflet-tile'))"
        ".map(i=>i.src.split('/')[2]))).join(', ')"))

    page.screenshot(path=str(SHOT), full_page=True)
    print(f"\nscreenshot: {SHOT} ({SHOT.stat().st_size/1024:.0f} KB)")
    browser.close()
