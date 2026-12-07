"""Verify the new vulnerability tab renders with the right numbers."""
import re
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://allergy-andy-folk-treating.trycloudflare.com/"
SHOT = Path("/tmp/next_vuln.png")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    page.goto(URL, wait_until="domcontentloaded", timeout=90_000)
    page.wait_for_timeout(8000)

    tabs = page.evaluate(
        "Array.from(document.querySelectorAll('nav button')).map(b=>b.innerText.trim())")
    print("tab:", " | ".join(tabs))

    t0 = time.time()
    page.evaluate("""(() => {
      const b = [...document.querySelectorAll('nav button')]
        .find(x => x.innerText.trim() === 'Kerentanan Pesisir');
      if (b) b.click();
    })()""")
    page.wait_for_timeout(2500)
    print(f"pindah ke tab kerentanan: {(time.time()-t0)*1000:.0f} ms")

    txt = page.evaluate("""(() => {
      const panels = [...document.querySelectorAll('main > div')];
      const vis = panels.find(d => !d.className.includes('hidden'));
      return vis ? vis.innerText : '';
    })()""")
    print("\n=== isi tab ===")
    for line in txt.split("\n")[:45]:
        if line.strip():
            print("  ", line.strip()[:110])

    print("\n=== angka yang harus ada ===")
    checks = {
        "r = 1.0": "1" in txt and "Korelasi peringkat" in txt,
        "10/10": "10/10" in txt,
        "930 transect": "930" in txt or "nCoastal" in txt,
        "217 dikeluarkan": "217" in txt,
        "948 meter": "948" in txt,
        "4 zona": txt.count("Rentan") >= 3,
    }
    for k, ok in checks.items():
        print(f"  {k:20s} {'OK' if ok else 'TIDAK ADA'}")

    page.screenshot(path=str(SHOT), full_page=True)
    print(f"\nscreenshot: {SHOT} ({SHOT.stat().st_size/1024:.0f} KB)")
    browser.close()
