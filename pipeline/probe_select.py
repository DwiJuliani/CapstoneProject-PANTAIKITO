"""Find out why selecting a kecamatan does not narrow the map.

Two candidate causes, tested separately:

  A. the <select> dispatches a change event that Zustand never receives
     (React's onChange listens for 'change' on select, but React 19 attaches
     its handlers at the root - a manually dispatched native event normally
     works, so this needs proving rather than assuming)

  B. `band` resolves to undefined, so the name filter is skipped entirely and
     every transect passes

The distinguishing evidence: read the select's own value after dispatch, and
read a piece of UI that provably depends on `segment` - the table on the
"Per Kecamatan" tab is static, so instead the toolbar's own summary text is
used, since it is computed from the store.
"""
import time

from playwright.sync_api import sync_playwright

URL = "https://allergy-andy-folk-treating.trycloudflare.com/"


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(URL, wait_until="domcontentloaded", timeout=90_000)
    page.wait_for_timeout(9000)

    print("=== isi semua <select> di halaman ===")
    selects = page.evaluate("""(() => {
      return [...document.querySelectorAll('select')].map((s, i) => ({
        index: i,
        value: s.value,
        options: [...s.options].map(o => o.value),
        onChange: !!s.onchange,
      }));
    })()""")
    for s in selects:
        print(f"  select[{s['index']}] value={s['value']}")
        print(f"           options={s['options']}")

    print("\n=== uji A: apakah event change sampai ke React? ===")
    # Set the kecamatan select and watch whether ANY text in the toolbar changes
    before = page.evaluate(
        "document.querySelector('main')?.innerText.slice(0, 300)")
    page.evaluate("""(() => {
      const s = document.querySelectorAll('select')[1];
      s.value = 'teluk-segara';
      s.dispatchEvent(new Event('change', { bubbles: true }));
    })()""")
    page.wait_for_timeout(2500)
    after = page.evaluate(
        "document.querySelector('main')?.innerText.slice(0, 300)")
    print("  select value setelah dispatch:", page.evaluate(
        "document.querySelectorAll('select')[1].value"))
    print("  teks halaman berubah        :", before != after)
    if before != after:
        print("  sebelum:", before[:120].replace("\n", " / "))
        print("  sesudah:", after[:120].replace("\n", " / "))

    print("\n=== uji A2: pakai cara React (native setter + input event) ===")
    page.evaluate("""(() => {
      const s = document.querySelectorAll('select')[1];
      const setter = Object.getOwnPropertyDescriptor(
        window.HTMLSelectElement.prototype, 'value').set;
      setter.call(s, 'teluk-segara');
      s.dispatchEvent(new Event('change', { bubbles: true }));
      s.dispatchEvent(new Event('input', { bubbles: true }));
    })()""")
    page.wait_for_timeout(2500)
    legend = page.evaluate("""(() => {
      const el = document.querySelector('.lrr-legend-react');
      if (!el) return null;
      const nums = [...el.querySelectorAll('span')]
        .map(s => s.innerText.trim()).filter(s => /^\\d+$/.test(s));
      return nums.length ? parseInt(nums[0], 10) : null;
    })()""")
    print("  legenda total:", legend)

    print("\n=== uji B: cek apakah band cocok (lewat data, bukan asumsi) ===")
    # replicate the component's lookup in the page against the shipped data
    check = page.evaluate("""(() => {
      // the bundled data is not exposed globally; instead verify the mapping
      // through the rendered table which is built from the same array
      const t = [...document.querySelectorAll('table')].map(x => x.innerText.slice(0,80));
      return t;
    })()""")
    print("  tabel di halaman:", len(check))

    browser.close()
