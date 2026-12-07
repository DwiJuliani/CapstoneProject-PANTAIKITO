"""Open the dashboard in headless Chrome over CDP and read the console.

This is the check that reading the HTML statically could not do: it reports
exactly which script threw, and whether the segment table ended up with rows.
"""
import json
import time
from pathlib import Path

import requests
import websocket   # websocket-client

TARGET = "http://127.0.0.1:8088/index.html"

# ---- open a fresh tab -------------------------------------------------------
tabs = requests.get("http://127.0.0.1:9222/json/list", timeout=20).json()
page = next((t for t in tabs if t.get("type") == "page"), None)
if page is None:
    page = requests.put("http://127.0.0.1:9222/json/new?about:blank",
                        timeout=20).json()
ws_url = page["webSocketDebuggerUrl"]

ws = websocket.create_connection(ws_url, timeout=60)
mid = 0


def send(method, **params):
    global mid
    mid += 1
    ws.send(json.dumps({"id": mid, "method": method, "params": params}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("id") == mid:
            return msg


send("Runtime.enable")
send("Log.enable")
send("Page.enable")
send("Page.navigate", url=TARGET)
time.sleep(9)

# drain whatever arrived
events = []
ws.settimeout(1.0)
try:
    while True:
        events.append(json.loads(ws.recv()))
except Exception:
    pass
ws.settimeout(60)

print("=== console / log events ===")
found = 0
for e in events:
    m = e.get("method", "")
    if m == "Runtime.consoleAPICalled":
        args = " ".join(str(a.get("value", a.get("description", "")))
                        for a in e["params"].get("args", []))
        print(f"  [{e['params']['type']}] {args}")
        found += 1
    elif m == "Runtime.exceptionThrown":
        d = e["params"]["exceptionDetails"]
        print(f"  [exception] {d.get('text')} @ line {d.get('lineNumber')}")
        if d.get("exception"):
            print(f"              {d['exception'].get('description', '')[:300]}")
        found += 1
    elif m == "Log.entryAdded":
        en = e["params"]["entry"]
        print(f"  [log:{en.get('level')}] {en.get('text')}")
        found += 1
if not found:
    print("  (tidak ada pesan console)")

# ---- inspect the rendered DOM ----------------------------------------------
def js(expr):
    r = send("Runtime.evaluate", expression=expr, returnByValue=True)
    return r.get("result", {}).get("result", {}).get("value")


print("\n=== hasil render DOM ===")
print("  #hist-panel ada       :", js("!!document.getElementById('hist-panel')"))
print("  #h-seg-table ada      :", js("!!document.getElementById('h-seg-table')"))
print("  baris tabel           :", js(
    "document.querySelectorAll('#h-seg-table tbody tr').length"))
print("  isi baris pertama     :", js(
    "(document.querySelector('#h-seg-table tbody tr')||{}).innerText"))
print("  HISTORY termuat       :", js("typeof HISTORY !== 'undefined'"))
print("  kanvas chart ada      :", js("!!document.getElementById('h-chart')"))
print("  peta leaflet ada      :", js("!!document.querySelector('.leaflet-container')"))
print("  jumlah layer polyline :", js(
    "document.querySelectorAll('path.leaflet-interactive').length"))
print("  judul h1              :", js(
    "document.querySelector('h1') && document.querySelector('h1').innerText"))

# screenshot for the record
shot = send("Page.captureScreenshot", format="png")
if shot.get("result", {}).get("data"):
    import base64
    out = Path("/tmp/dash_after.png")
    out.write_bytes(base64.b64decode(shot["result"]["data"]))
    print("\n  screenshot:", out, out.stat().st_size, "bytes")

ws.close()
