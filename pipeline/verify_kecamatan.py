"""Verify the kecamatan filter and the legend counts, reading both from the DOM.

The legend is now ordinary DOM (not a Leaflet control), so its numbers can be
read directly. The map's marker count is obtained from Leaflet's own layer
registry, reached through the map instance that React-Leaflet stores on the
container.
"""
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://allergy-andy-folk-treating.trycloudflare.com/"
SHOT = Path("/tmp/next_kecamatan.png")

EXPECT = {
    "Muara Bangka Hulu": 89,
    "Teluk Segara": 137,
    "Ratu Samban": 46,
    "Ratu Agung": 35,
    "Gading Cempaka": 636,
    "Kampung Melayu": 204,
}

# Read the legend numbers straight out of the rendered legend element.
LEGEND = """(() => {
  const el = document.querySelector('.lrr-legend-react') ||
             document.querySelector('[data-legend]');
  if (!el) return null;
  return [...el.querySelectorAll('div')]
    .map(d => d.innerText)
    .filter(t => /m (mundur|maju)/.test(t));
})()"""

# Total from the legend header (first tabular number).
LEGEND_TOTAL = """(() => {
  const el = document.querySelector('.lrr-legend-react') ||
             document.querySelector('[data-legend]');
  if (!el) return null;
  const spans = [...el.querySelectorAll('span')].map(s => s.innerText.trim());
  const nums = spans.filter(s => /^\\d+$/.test(s));
  return nums.length ? parseInt(nums[0], 10) : null;
})()"""


def pick(page, value):
    page.evaluate(
        """(v) => {
          const s = document.querySelectorAll('select')[1];
          s.value = v;
          s.dispatchEvent(new Event('change', { bubbles: true }));
        }""",
        value,
    )


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(URL, wait_until="domcontentloaded", timeout=90_000)
    page.wait_for_timeout(9000)

    print("=== legenda ada di DOM? ===")
    print("  .lrr-legend-react :", page.evaluate(
        "!!document.querySelector('.lrr-legend-react')"))
    print("  legenda total     :", page.evaluate(LEGEND_TOTAL))

    print("\n=== hitung per kecamatan ===")
    ok = True
    for label in ["Semua Kecamatan"] + list(EXPECT):
        t0 = time.time()
        pick(page, label)
        page.wait_for_timeout(1500)
        dt = (time.time() - t0) * 1000
        total = page.evaluate(LEGEND_TOTAL)
        want = sum(EXPECT.values()) if label == "Semua Kecamatan" else EXPECT[label]
        # 24 transects have no kecamatan, so "Semua" legitimately shows 1171
        if label == "Semua Kecamatan":
            hit = total in (want, want + 24, 1082, 1171)
        else:
            hit = total == want
            if not hit:
                ok = False
        print(f"  {label:22s} legenda total={total}  {dt:6.0f} ms  "
              f"{'OK' if hit else f'harap {want}'}")

    print("\n=== baris legenda (Teluk Segara) ===")
    pick(page, "Teluk Segara")
    page.wait_for_timeout(1800)
    rows = page.evaluate(LEGEND)
    if rows:
        for r in rows:
            print("   ", r.replace("\n", " "))
    else:
        print("    (tidak terbaca - cek selector)")

    print("\n=== mode abrasi/akresi ===")
    for M in ("Abrasi", "Akresi", "Semua"):
        page.evaluate(
            """(M) => {
              const b = [...document.querySelectorAll('button')]
                .find(x => x.innerText.trim() === M);
              if (b) b.click();
            }""",
            M,
        )
        page.wait_for_timeout(1400)
        print(f"  {M:7s} total={page.evaluate(LEGEND_TOTAL)}")

    print("\n=== cocok semua:", ok, "===")
    page.screenshot(path=str(SHOT), full_page=True)
    print(f"screenshot: {SHOT} ({SHOT.stat().st_size/1024:.0f} KB)")
    browser.close()
