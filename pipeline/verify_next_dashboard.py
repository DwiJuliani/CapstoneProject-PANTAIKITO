"""Verify the Next.js dashboard renders, by looking at the live DOM.

Checks each of the five tabs, and screenshots the ones that matter.
Uses the local Chrome already running with remote debugging.
"""
import base64
import json
import sys
import time
from pathlib import Path

import requests
import websocket

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3000/"
OUT = Path("/tmp/next_dash")

tabs = requests.get("http://127.0.0.1:9222/json/list", timeout=20).json()
page = next((t for t in tabs if t.get("type") == "page"), None)
if page is None:
    raise SystemExit("no chrome page target - is headless chrome running?")
ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=120)
mid = 0


def send(method, **params):
    global mid
    mid += 1
    ws.send(json.dumps({"id": mid, "method": method, "params": params}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("id") == mid:
            return msg


def js(expr):
    r = send("Runtime.evaluate", expression=expr, returnByValue=True,
             awaitPromise=True)
    res = r.get("result", {}).get("result", {})
    if "value" in res:
        return res["value"]
    return res.get("description")


def shot(name, scale=0.5, full=True):
    m = send("Page.getLayoutMetrics")
    cs = m["result"].get("cssContentSize") or m["result"].get("contentSize")
    w, h = int(cs["width"]), int(cs["height"])
    if not full:
        h = min(h, 1000)
    r = send("Page.captureScreenshot", format="png", captureBeyondViewport=True,
             clip={"x": 0, "y": 0, "width": w, "height": min(h, 6000),
                   "scale": scale})
    d = r.get("result", {}).get("data")
    if d:
        p = OUT.with_name(f"{OUT.name}_{name}.png")
        p.write_bytes(base64.b64decode(d))
        print(f"    screenshot: {p} ({p.stat().st_size // 1024} KB, {w}x{min(h,6000)})")


send("Runtime.enable")
send("Page.enable")
send("Network.enable")
send("Emulation.setDeviceMetricsOverride", width=1440, height=900,
     deviceScaleFactor=1, mobile=False)

print(f"navigating to {URL} ...")
send("Page.navigate", url=URL)
time.sleep(12)

print("\n=== console errors ===")
errs = js("""(() => {
  return (window.__errs || []).join(" | ");
})()""")
print("  ", errs or "(none captured via window, checking log below)")

print("\n=== struktur halaman ===")
print("  title        :", js("document.title"))
print("  h1           :", js("document.querySelector('h1')?.innerText"))
print("  jumlah tab   :", js("document.querySelectorAll('nav button').length"))
print("  nama tab     :", js(
    "Array.from(document.querySelectorAll('nav button')).map(b=>b.innerText).join(' | ')"))
print("  peta ada     :", js("!!document.querySelector('.leaflet-container')"))
print("  polyline     :", js("document.querySelectorAll('path.leaflet-interactive').length"))
print("  KPI card     :", js("document.querySelectorAll('[class*=rounded-xl][class*=bg-card2]').length"))
print("  canvas chart :", js("document.querySelectorAll('canvas').length"))
print("  tabel        :", js("document.querySelectorAll('table').length"))
print("  tinggi dok   :", js("document.documentElement.scrollHeight"))
print("  lebar dok    :", js("document.documentElement.scrollWidth"))
print("  overflow-x   :", js("document.documentElement.scrollWidth > window.innerWidth"))

shot("tab1_peta", full=False)

# ---- walk the tabs ----------------------------------------------------------
print("\n=== per tab ===")
labels = js("Array.from(document.querySelectorAll('nav button')).map(b=>b.innerText)")
for i, name in enumerate(labels or []):
    js(f"document.querySelectorAll('nav button')[{i}].click()")
    time.sleep(2.5)
    info = js("""(() => ({
      canvases: document.querySelectorAll('canvas').length,
      tables: document.querySelectorAll('table').length,
      map: !!document.querySelector('canvas') || !!document.querySelector('.leaflet-container'),
      scrollW: document.documentElement.scrollWidth,
      innerW: window.innerWidth,
      docH: document.documentElement.scrollHeight,
      tablesText: Array.from(document.querySelectorAll('table'))
        .map(t => t.rows.length + 'r').join(',')
    }))()""")
    overflow = info["scrollW"] > info["innerW"] + 2 if info else None
    print(f"  [{i}] {name:26s} canvas={info['canvases']} tabel={info['tables']} "
          f"({info['tablesText']}) tinggi={info['docH']} overflowX={overflow}")
    shot(f"tab{i+1}_{name.split()[0].lower()}", full=True)

ws.close()
print("\nselesai.")
