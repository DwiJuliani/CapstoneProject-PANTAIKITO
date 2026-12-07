"""Render the diagrams to PNG so they can be inspected visually.

A diagram that is only checked as source XML is a diagram nobody has looked at.
LibreOffice is not installed, so rsvg-convert or Inkscape is tried, then
Playwright's Chromium as the fallback renderer.
"""
import subprocess
from pathlib import Path

SRC = Path("/home/ubuntu/bengkulu_shoreline/diagrams")
converter = None
for cmd in (["rsvg-convert", "--version"], ["inkscape", "--version"]):
    try:
        subprocess.run(cmd, capture_output=True, check=True)
        converter = cmd[0]
        break
    except Exception:
        continue

print("konverter:", converter or "tidak ada (pakai Playwright)")

svgs = sorted(SRC.glob("*.svg"))
if converter:
    for s in svgs:
        out = s.with_suffix(".png")
        subprocess.run([converter, "-w", "1600", str(s), "-o", str(out)],
                       capture_output=True)
        print(f"  {out.name}: {'ok' if out.exists() else 'GAGAL'}")
else:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        pg = b.new_page(viewport={"width": 1600, "height": 1000},
                        device_scale_factor=1.6)
        for s in svgs:
            pg.goto(s.as_uri(), wait_until="load")
            pg.wait_for_timeout(400)
            el = pg.query_selector("svg")
            out = s.with_suffix(".png")
            if el:
                el.screenshot(path=str(out))
            else:
                pg.screenshot(path=str(out), full_page=True)
            print(f"  {out.name}: {'ok' if out.exists() else 'GAGAL'}")
        b.close()

print("\nhasil:")
for f in sorted(SRC.glob("*.png")):
    print(f"  {f.name}  {f.stat().st_size / 1024:.0f} KB")
