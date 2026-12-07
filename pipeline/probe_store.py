"""Read the live Zustand store from the browser to see what happens on change.

The counts are right on load and zero after a dropdown change, so the question
is what the store actually holds afterwards. Zustand keeps its state on a
module-level object; the built bundle stores it where the window can reach it
only if exposed, so this reads the DOM consequences instead and cross-checks
them: the legend total, the marker layer size, and the table row for the
selected kecamatan.

If the legend says 0 while the table for the same kecamatan says 137, the bug is
in the component feeding the legend, not in the data or the filter.
"""
import time

from playwright.sync_api import sync_playwright

URL = "https://allergy-andy-folk-treating.trycloudflare.com/"

LEGEND_TOTAL = """(() => {
  const el = document.querySelector('.lrr-legend-react');
  if (!el) return null;
  const nums = [...el.querySelectorAll('span')]
    .map(s => s.innerText.trim()).filter(s => /^\\d+$/.test(s));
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
    logs = []
    page.on("console", lambda m: logs.append(f"{m.type}: {m.text}"))
    page.on("pageerror", lambda e: logs.append(f"ERROR: {e}"))
    page.goto(URL, wait_until="domcontentloaded", timeout=90_000)
    page.wait_for_timeout(9000)

    print("legenda saat muat        :", page.evaluate(LEGEND_TOTAL))

    print("\n--- ganti ke teluk-segara ---")
    pick(page, "teluk-segara")
    page.wait_for_timeout(2500)
    print("legenda setelah ganti    :", page.evaluate(LEGEND_TOTAL))
    print("dropdown value sekarang  :", page.evaluate(
        "document.querySelectorAll('select')[1].value"))
    print("tabel kecamatan (tab lain) tersedia:", page.evaluate(
        "document.querySelectorAll('table').length"), "tabel")

    # read the per-kecamatan table, which is driven by static DATA, not the store
    page.evaluate("""(() => {
      const b = [...document.querySelectorAll('nav button')]
        .find(x => x.innerText.includes('Per Kecamatan'));
      if (b) b.click();
    })()""")
    page.wait_for_timeout(2000)
    rows = page.evaluate("""(() => {
      const t = document.querySelector('table');
      if (!t) return [];
      return [...t.querySelectorAll('tbody tr')].slice(0, 8).map(tr =>
        [...tr.querySelectorAll('td')].map(td => td.innerText.trim()).join(' | '));
    })()""")
    for r in rows:
        print("   ", r)

    print("\n--- kembali ke Peta, cek lagi ---")
    page.evaluate("""(() => {
      const b = [...document.querySelectorAll('nav button')]
        .find(x => x.innerText.trim() === 'Peta');
      if (b) b.click();
    })()""")
    page.wait_for_timeout(2000)
    print("legenda                  :", page.evaluate(LEGEND_TOTAL))

    print("\n--- console log halaman ---")
    for l in logs[-12:]:
        print("   ", l[:150])

    browser.close()
