"""Attach the per-kecamatan table to the dashboard history panel.

Reads data/vector/kota5/segments.json (produced by step27) and patches two
things into ~/capstone/dashboard/index.html:

  1. a `<table id="h-seg-table">` inside the existing history panel
  2. a small script block that fills it from HISTORY.segments

data_history.js must carry `segments`; run step28 first to regenerate it.
Nothing is typed into the HTML by hand.
"""
import argparse
import json
import re
from pathlib import Path

DASH = Path("/home/ubuntu/capstone/dashboard")
HTML = DASH / "index.html"
SEG = Path("/home/ubuntu/bengkulu_shoreline/data/vector/kota5/segments.json")

MARK = "<!-- seg-table -->"

TABLE_BLOCK = MARK + """
<div style="margin-top:14px">
  <h3 style="font-size:13px;margin:0 0 6px">Per Kecamatan (2021–2026)</h3>
  <table id="h-seg-table" style="width:100%;border-collapse:collapse;font-size:12px">
    <thead>
      <tr style="border-bottom:1px solid #dfe6ec;text-align:left">
        <th style="padding:4px 0">Kecamatan</th>
        <th style="padding:4px 0;text-align:right">n</th>
        <th style="padding:4px 0;text-align:right">Median<br>m/th</th>
        <th style="padding:4px 0;text-align:right">Erosi</th>
      </tr>
    </thead>
    <tbody></tbody>
  </table>
  <p style="font-size:11px;color:#82570f;margin:8px 0 0">
    Batas kecamatan dibaca dari layout skripsi (grid 500 m) sehingga akurasinya
    ±250 m. Sungai Serut tidak menyentuh pantai; segmen paling selatan adalah
    Kampung Melayu.
  </p>
</div>
<script>
(function () {
  var seg = (typeof HISTORY !== "undefined" && HISTORY.segments) || [];
  var tb = document.querySelector("#h-seg-table tbody");
  if (!tb) { return; }
  seg.forEach(function (s) {
    var col = s.median_lrr < -0.5 ? "#d93b3b" : (s.median_lrr < 0 ? "#e8834a" : "#1f9d55");
    var tr = document.createElement("tr");
    tr.style.borderBottom = "1px solid #eef2f5";
    tr.innerHTML =
      '<td style="padding:3px 0">' + s.kecamatan + '</td>' +
      '<td style="padding:3px 0;text-align:right">' + s.n_transects + '</td>' +
      '<td style="padding:3px 0;text-align:right;color:' + col + ';font-weight:600">' +
        (s.median_lrr > 0 ? "+" : "") + s.median_lrr.toFixed(2) + '</td>' +
      '<td style="padding:3px 0;text-align:right">' + s.eroding_pct + '%</td>';
    tb.appendChild(tr);
  });
})();
</script>
"""


def main(apply: bool):
    html = HTML.read_text(encoding="utf-8")
    if MARK in html:
        print("table already present - nothing to do")
        return
    # insert after the history chart so it sits inside the same panel
    anchor = '<p style="font-size:11px;color:#82570f;margin:8px 0 0" id="hist-warn"></p>'
    if anchor not in html:
        raise SystemExit("history panel anchor not found - run step25 first")
    new = html.replace(anchor, anchor + TABLE_BLOCK, 1)
    print(f"inserting {len(TABLE_BLOCK)} bytes after the history panel anchor")
    if not apply:
        print("dry run - nothing written")
        return
    HTML.write_text(new, encoding="utf-8")
    print(f"patched {HTML} ({len(new)} bytes)")
    for must in ("data.js", "data_history.js", "h-seg-table", "hist-panel"):
        assert must in new, f"lost {must}"
    print("sanity checks passed")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    main(not ap.parse_args().dry)
