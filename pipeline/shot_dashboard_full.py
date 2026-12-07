"""Full-page screenshot + layout map of the dashboard.

The previous shot only captured the viewport, so the added panel (which sits
below the map) was invisible. This captures the whole document and also reports
where each block sits vertically, plus the 404s.
"""
import base64
import json
import time
from pathlib import Path

import requests
import websocket

URL = "http://127.0.0.1:8088/index.html"
OUT = Path("/tmp/dash_full.png")

tabs = requests.get("http://127.0.0.1:9222/json/list", timeout=20).json()
page = next((t for t in tabs if t.get("type") == "page"), None)
if page is None:
    raise SystemExit("no page target")
ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=90)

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
    r = send("Runtime.evaluate", expression=expr, returnByValue=True)
    return r.get("result", {}).get("result", {}).get("value")


send("Runtime.enable")
send("Page.enable")
send("Network.enable")
send("Emulation.setDeviceMetricsOverride", width=1440, height=900,
     deviceScaleFactor=1, mobile=False)
send("Page.navigate", url=URL)
time.sleep(10)

# --- what failed to load -----------------------------------------------------
fails = js("""(() => {
  const out = [];
  performance.getEntriesByType('resource').forEach(r => {
    if (r.responseStatus && r.responseStatus >= 400) out.push(r.name);
  });
  return out;
})()""")
print("=== resource 4xx/5xx ===")
for f in (fails or []):
    print("  ", f)

# --- vertical layout of the main blocks --------------------------------------
layout = js("""(() => {
  const ids = ['map', 'hist-panel', 'h-seg-table', 'h-chart'];
  const out = {};
  ids.forEach(id => {
    const el = document.getElementById(id);
    if (!el) { out[id] = null; return; }
    const r = el.getBoundingClientRect();
    out[id] = {top: Math.round(r.top + window.scrollY),
               bottom: Math.round(r.bottom + window.scrollY),
               h: Math.round(r.height), w: Math.round(r.width)};
  });
  out._doc = {h: document.documentElement.scrollHeight,
              w: document.documentElement.scrollWidth,
              viewport: window.innerHeight};
  return out;
})()""")
print("\n=== posisi blok (px dari atas dokumen) ===")
for k, v in (layout or {}).items():
    if k == "_doc":
        print(f"  dokumen: {v}")
        continue
    print(f"  {k:14s} {v}")

# --- full page screenshot ----------------------------------------------------
m = send("Page.getLayoutMetrics")
cs = m["result"].get("cssContentSize") or m["result"].get("contentSize")
w, h = int(cs["width"]), int(cs["height"])
print(f"\nfull page = {w} x {h}")
shot = send("Page.captureScreenshot", format="png", captureBeyondViewport=True,
            clip={"x": 0, "y": 0, "width": w, "height": min(h, 8000),
                  "scale": 0.6})
data = shot.get("result", {}).get("data")
if data:
    OUT.write_bytes(base64.b64decode(data))
    print("screenshot:", OUT, OUT.stat().st_size, "bytes")
ws.close()
