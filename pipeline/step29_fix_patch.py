"""Rebuild the dashboard patch correctly.

What went wrong before: step28 anchored on `id="hist-warn"`, but that <p> sits
AFTER the panel's closing </div>, so the table was injected outside the panel and
its script ran before the element existed in the DOM (the script block is parsed
synchronously, so querySelector returned null and the table stayed empty).

This script starts from the pre-patch backup, re-applies the whole history panel
in one piece, and puts the table INSIDE the panel before it closes. It also
labels the two periods explicitly:
    data tesis        2019-2023   (unchanged, from data.js)
    data tambahan     2021-2026   (from data_history.js)

Usage:  python step29_fix_patch.py --from-backup /tmp/index_before.html
        python step29_fix_patch.py --check
"""
import argparse
import re
import shutil
from pathlib import Path

DASH = Path("/home/ubuntu/capstone/dashboard")
HTML = DASH / "index.html"
BACKUP = Path("/tmp/index_before.html")     # state before ANY of my patches

PANEL = """<!-- history-panel -->
<div id="hist-panel" style="margin-top:18px;border-top:2px solid #e3e8ec;padding-top:14px">
  <h2 style="font-size:15px;margin:0 0 4px">Data Tambahan — Window 2021–2026</h2>
  <p style="font-size:12px;color:#65788a;margin:0 0 4px">
    Panel di atas (2019–2023) berasal dari data tesis. Panel ini menambahkan
    2024 dan 2026 dengan metode yang sama, sehingga serinya lengkap sampai 2026.
  </p>
  <p id="hist-note" style="font-size:12px;color:#65788a;margin:0 0 10px"></p>
  <div style="display:flex;gap:14px;flex-wrap:wrap;margin-bottom:10px">
    <div style="flex:1;min-width:110px">
      <div style="font-size:11px;color:#65788a">Transect</div>
      <div id="h-n" style="font-size:19px;font-weight:600">—</div>
    </div>
    <div style="flex:1;min-width:110px">
      <div style="font-size:11px;color:#65788a">Erosi</div>
      <div id="h-ero" style="font-size:19px;font-weight:600;color:#d93b3b">—</div>
    </div>
    <div style="flex:1;min-width:110px">
      <div style="font-size:11px;color:#65788a">Median LRR</div>
      <div id="h-med" style="font-size:19px;font-weight:600">—</div>
    </div>
    <div style="flex:1;min-width:110px">
      <div style="font-size:11px;color:#65788a">Gelombang (rata-rata)</div>
      <div id="h-wave" style="font-size:19px;font-weight:600">—</div>
    </div>
  </div>

  <canvas id="h-chart" height="120"></canvas>

  <div style="margin-top:14px">
    <h3 style="font-size:13px;margin:0 0 6px">Per Kecamatan (2021–2026)</h3>
    <table id="h-seg-table" style="width:100%;border-collapse:collapse;font-size:12px">
      <thead>
        <tr style="border-bottom:1px solid #dfe6ec;text-align:left">
          <th style="padding:4px 0">Kecamatan</th>
          <th style="padding:4px 0;text-align:right">n</th>
          <th style="padding:4px 0;text-align:right">Median m/th</th>
          <th style="padding:4px 0;text-align:right">Erosi</th>
        </tr>
      </thead>
      <tbody></tbody>
    </table>
    <p style="font-size:11px;color:#82570f;margin:8px 0 0">
      Batas kecamatan dibaca dari layout skripsi (grid 500 m), akurasi ±250 m.
      Sungai Serut tidak menyentuh pantai; segmen paling selatan adalah
      Kampung Melayu.
    </p>
  </div>
  <p style="font-size:11px;color:#82570f;margin:10px 0 0" id="hist-warn"></p>
</div>

<script>
(function () {
  if (typeof HISTORY === "undefined") {
    console.error("data_history.js not loaded");
    return;
  }
  var s = HISTORY.summary, w = HISTORY.waves_stats || {};

  document.getElementById("hist-note").textContent =
    s.n_observations + " observasi (" + s.window.join(", ") + ") · " +
    s.n_transects.toLocaleString("id-ID") + " transect · " + s.sensor;
  document.getElementById("h-n").textContent = s.n_transects.toLocaleString("id-ID");
  document.getElementById("h-ero").textContent = s.eroding_pct + "%";
  document.getElementById("h-med").textContent =
    (s.median_lrr > 0 ? "+" : "") + s.median_lrr.toFixed(2) + " m/th";
  document.getElementById("h-wave").textContent =
    (w.mean_m != null ? w.mean_m.toFixed(2) + " m" : "—");
  document.getElementById("hist-warn").textContent =
    "Catatan: " + (s.caveats || []).join("; ") + ".";

  // ---- per-kecamatan table ----
  var tbody = document.querySelector("#h-seg-table tbody");
  var segs = HISTORY.segments || [];
  if (tbody) {
    if (!segs.length) {
      tbody.innerHTML = "<tr><td colspan=4 style='padding:6px 0;color:#82570f'>" +
        "data segmen tidak ada di data_history.js</td></tr>";
    }
    segs.forEach(function (g) {
      var col = g.median_lrr < -0.5 ? "#d93b3b"
              : (g.median_lrr < 0 ? "#e8834a" : "#1f9d55");
      var tr = document.createElement("tr");
      tr.style.borderBottom = "1px solid #eef2f5";
      tr.innerHTML =
        "<td style='padding:3px 0'>" + g.kecamatan + "</td>" +
        "<td style='padding:3px 0;text-align:right'>" + g.n_transects + "</td>" +
        "<td style='padding:3px 0;text-align:right;color:" + col +
          ";font-weight:600'>" + (g.median_lrr > 0 ? "+" : "") +
          g.median_lrr.toFixed(2) + "</td>" +
        "<td style='padding:3px 0;text-align:right'>" + g.eroding_pct + "%</td>";
      tbody.appendChild(tr);
    });
  } else {
    console.error("#h-seg-table tbody not found");
  }

  // ---- period chart ----
  var ctx = document.getElementById("h-chart").getContext("2d");
  if (window.Chart && HISTORY.trend) {
    new Chart(ctx, {
      type: "line",
      data: {
        labels: HISTORY.trend.map(function (t) { return t.pair; }),
        datasets: [{
          label: "Perubahan rata-rata (m)",
          data: HISTORY.trend.map(function (t) { return t.mean_change_m; }),
          borderColor: "#12212e", backgroundColor: "rgba(18,33,46,.08)",
          fill: true, tension: .3, pointRadius: 4
        }]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { display: false },
          tooltip: { callbacks: { afterLabel: function (c) {
            var t = HISTORY.trend[c.dataIndex];
            return t.per_year_m + " m/th · " + t.span_years + " yr · n=" + t.n;
          } } }
        },
        scales: { y: { title: { display: true, text: "m" } } }
      }
    });
  }

  // ---- shorelines onto the existing map ----
  if (typeof map !== "undefined" && map) {
    var COL = { 2021: "#2f6f9f", 2023: "#e4572e", 2024: "#17a398", 2026: "#8e44ad" };
    Object.keys(HISTORY.lines || {}).forEach(function (y) {
      L.polyline(HISTORY.lines[y], { color: COL[y] || "#333", weight: 2.5,
                                     opacity: .9 })
        .bindTooltip("Garis pantai " + y).addTo(map);
    });
  }
})();
</script>
"""


def div_depth_check(html: str, panel_pos: int, table_pos: int) -> tuple[int, bool]:
    """Is the table inside the panel?

    Only counts <div>/</div> OUTSIDE <script> blocks: the panel's own script
    builds table rows with div strings, which otherwise wreck the depth count.
    """
    # blank out script contents so their div strings cannot be counted
    masked = re.sub(r"<script\b.*?</script>", lambda m: " " * len(m.group(0)),
                    html[panel_pos:], flags=re.S | re.I)
    depth = 0
    close = None
    for mm in re.finditer(r"<div\b|</div>", masked, re.I):
        depth += 1 if mm.group(0).lower().startswith("<div") else -1
        if depth == 0:
            close = panel_pos + mm.end()
            break
    if close is None:
        return 0, False
    return close, table_pos < close


def main(mode: str, backup: Path):
    if mode == "check":
        h = HTML.read_text(encoding="utf-8")
        m = re.search(r'id="hist-panel"', h)
        t = re.search(r'id="h-seg-table"', h)
        print("hist-panel:", bool(m), "| h-seg-table:", bool(t))
        if m and t:
            close, inside = div_depth_check(h, m.start(), t.start())
            print(f"panel closes at {close} | table at {t.start()} | inside: {inside}")
        return

    if not backup.exists():
        raise SystemExit(f"backup not found: {backup}")
    html = backup.read_text(encoding="utf-8")
    print(f"loaded backup {backup} ({len(html)} bytes)")
    assert "hist-panel" not in html, "backup already contains a history panel"

    old_tag = '<script src="data.js?v=20260907b"></script>'
    if old_tag not in html:
        raise SystemExit("data.js script tag not found - aborting")
    html = html.replace(
        old_tag,
        old_tag + '\n<script src="data_history.js?v=20260922b"></script>', 1)

    if "</body>" not in html:
        raise SystemExit("</body> not found - aborting")
    html = html.replace("</body>", PANEL + "\n</body>", 1)

    HTML.write_text(html, encoding="utf-8")
    print(f"wrote {HTML} ({len(html)} bytes)")

    # verify the table really is inside the panel now
    m = re.search(r'id="hist-panel"', html)
    t = re.search(r'id="h-seg-table"', html)
    close, inside = div_depth_check(html, m.start(), t.start())
    print(f"panel closes at {close} | table at {t.start()} | INSIDE: {inside}")
    assert inside, "table still outside the panel"
    for must in ("data.js", "data_history.js", "map =", "leaflet"):
        assert must in html, f"lost {must}"
    print("sanity checks passed")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--from-backup", default=str(BACKUP))
    a = ap.parse_args()
    main("check" if a.check else "apply", Path(a.from_backup))
