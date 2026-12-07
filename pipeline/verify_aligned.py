"""Confirm every tab now reports the same coastal-set numbers.

The failure mode being checked is disagreement between tabs, so the tabs are
visited in one session and their figures compared against each other.
"""
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://allergy-andy-folk-treating.trycloudflare.com/"
SHOT = Path("/tmp/next_aligned.png")


def goto(page, label):
    page.evaluate(
        """(l) => {
          const b = [...document.querySelectorAll('nav button')]
            .find(x => x.innerText.trim() === l);
          if (b) b.click();
        }""",
        label,
    )
    page.wait_for_timeout(1800)


def visible_text(page):
    return page.evaluate("""(() => {
      const p = [...document.querySelectorAll('main > div')]
        .find(d => !d.className.includes('hidden'));
      return p ? p.innerText : '';
    })()""")


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    page.goto(URL, wait_until="domcontentloaded", timeout=90_000)
    page.wait_for_timeout(8500)

    tabs = page.evaluate(
        "Array.from(document.querySelectorAll('nav button')).map(b=>b.innerText.trim())")
    print("tab:", " | ".join(tabs))

    found = {}
    for t in tabs:
        t0 = time.time()
        goto(page, t)
        txt = visible_text(page)
        found[t] = txt
        print(f"\n--- {t} ({(time.time()-t0)*1000:.0f} ms) ---")
        for line in txt.split("\n")[:14]:
            if line.strip():
                print("   ", line.strip()[:100])

    print("\n=== konsistensi angka lintas tab ===")
    keys = {
        "930 transect": "930",
        "73.9% erosi": "73.9",
        "akresi 16.45 ha": "16.45",
        "net -76.41": "76.41",
    }
    for k, needle in keys.items():
        where = [t for t, txt in found.items() if needle in txt]
        print(f"  {k:20s} muncul di: {where if where else 'TIDAK ADA'}")

    joined = " ".join(found.values())
    print(f"\n  1.147 (angka lama) muncul?: {'1.147' in joined or '1147' in joined}")

    page.screenshot(path=str(SHOT), full_page=True)
    print(f"screenshot: {SHOT} ({SHOT.stat().st_size/1024:.0f} KB)")
    browser.close()
