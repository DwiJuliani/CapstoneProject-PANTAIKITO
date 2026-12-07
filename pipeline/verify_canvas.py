"""Measure whether the canvas fix actually made the dashboard lighter.

Everything is driven through JavaScript clicks (not simulated mouse) because a
simulated click never completed within 30s before the fix - that timeout was
itself the symptom.

The key numbers: how many DOM elements the map holds (was ~1,082 SVG paths) and
how long a filter change takes to repaint.
"""
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://allergy-andy-folk-treating.trycloudflare.com/"
SHOT = Path("/tmp/next_map_v5.png")


def click_text(page, label, scope="button"):
    page.evaluate(
        """([label, scope]) => {
          const b = [...document.querySelectorAll(scope)]
            .find(x => x.innerText.trim() === label);
          if (b) b.click();
        }""",
        [label, scope],
    )


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    t0 = time.time()
    page.goto(URL, wait_until="domcontentloaded", timeout=90_000)
    page.wait_for_timeout(8000)
    print(f"load pertama      : {(time.time()-t0)*1000:.0f} ms")

    print("\n=== DOM yang harus dikelola React/Leaflet ===")
    print("  path interaktif (SVG lama) :", page.evaluate(
        "document.querySelectorAll('path.leaflet-interactive').length"))
    print("  elemen canvas peta         :", page.evaluate(
        "document.querySelectorAll('canvas.leaflet-zoom-animated').length"))
    print("  titik marker SVG           :", page.evaluate(
        "document.querySelectorAll('path.leaflet-interactive, circle.leaflet-interactive').length"))

    print("\n=== TOGGLE ABRASI / AKRESI / SEMUA ===")
    for M in ("Abrasi", "Akresi", "Semua"):
        t0 = time.time()
        click_text(page, M)
        page.wait_for_timeout(1200)
        dt = (time.time() - t0) * 1000
        ncanvas = page.evaluate("document.querySelectorAll('canvas').length")
        print(f"  {M:7s} : {dt:6.0f} ms | elemen canvas: {ncanvas}")

    print("\n=== PINDAH TAB (yang tadinya berat) ===")
    times = []
    for label in ("Analisis 2021–2026", "Per Kecamatan", "Metode & Limitasi",
                  "Data Tambahan (Skripsi)", "Peta"):
        t0 = time.time()
        click_text(page, label, "nav button")
        page.wait_for_timeout(700)
        dt = (time.time() - t0) * 1000
        times.append(dt)
        print(f"  → {label:24s} {dt:6.0f} ms")
    print(f"\n  rata-rata: {sum(times)/len(times):.0f} ms  (sebelumnya: klik timeout >30.000 ms)")

    print("\n=== ISI HALAMAN ===")
    print("  legenda :", page.evaluate(
        "(document.querySelector('.lrr-legend')?.innerText||'').replace(/\\n/g,' | ')")[:200])
    print("  'api key' di teks:", "api key" in page.inner_text("body").lower())
    print("  host tile:", page.evaluate(
        "Array.from(new Set(Array.from(document.querySelectorAll('img.leaflet-tile'))"
        ".map(i=>i.src.split('/')[2]))).join(', ')"))

    page.screenshot(path=str(SHOT), full_page=True)
    print(f"\nscreenshot: {SHOT} ({SHOT.stat().st_size/1024:.0f} KB)")
    browser.close()
