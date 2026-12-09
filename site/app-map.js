/* Map tab: filters, canvas markers, legend, profile strip, detail drawer, tab routing.
   Exposes window.APP for the content pages. */
(function () {
  "use strict";
  var D = window.SHORE_DATA;
  var REDUCE = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- helpers ---------- */
  function nf(x, d) {
    if (x == null || isNaN(x)) return "–";
    d = d == null ? 1 : d;
    return Number(x).toLocaleString("id-ID", { minimumFractionDigits: d, maximumFractionDigits: d }).replace("-", "−");
  }
  function sg(x, d) { return (x > 0 ? "+" : "") + nf(x, d); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function $(id) { return document.getElementById(id); }
  function median(a) { if (!a.length) return NaN; var s = a.slice().sort(function (x, y) { return x - y; }), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; }

  var ZONE_COLOR = { "Rentan tinggi": "#a02a1b", "Rentan sedang": "#e98a52", "Rentan rendah": "#8a9aa8", "Stabil / akresi": "#1d7a8c" };
  var COLORS = ["#6e1710", "#a02a1b", "#cf4a30", "#e98a52", "#d9dde0", "#a9d8d6", "#4fb0b8", "#1d7a8c"];

  var METRICS = {
    lrr: { label: "Laju LRR 2021–2026", unit: "m/tahun", d: 2, val: function (t) { return t.lrr; },
      bounds: [-5, -2, -0.5, 0, 0.5, 2, 5, Infinity],
      labels: ["mundur > 5", "mundur 2–5", "mundur 0,5–2", "mundur 0–0,5", "nol / maju 0–0,5", "maju 0,5–2", "maju 2–5", "maju > 5"],
      hint: "Kemiringan regresi linear posisi garis pantai terhadap waktu (5 observasi). Negatif = erosi." },
    "2021-2026": { label: "Perubahan total 2021→2026", unit: "m", d: 1, val: function (t) { return t.ch["2021-2026"]; },
      bounds: [-50, -20, -5, -1, 0, 1, 5, Infinity],
      labels: ["mundur > 50", "mundur 20–50", "mundur 5–20", "mundur 1–5", "mundur 0–1", "nol / maju 0–1", "maju 1–5", "maju > 5"],
      hint: "Selisih posisi antara 2026 dan 2021 pada transect yang sama." },
    "2021-2023": { label: "Perubahan 2021→2023", unit: "m", d: 1, val: function (t) { return t.ch["2021-2023"]; }, bounds: null, labels: null, hint: "Selisih posisi antar-observasi berurutan. Skala tahunan dipengaruhi musim dan pasang surut." },
    "2023-2024": { label: "Perubahan 2023→2024", unit: "m", d: 1, val: function (t) { return t.ch["2023-2024"]; }, bounds: null, labels: null, hint: "Selisih posisi antar-observasi berurutan. Skala tahunan dipengaruhi musim dan pasang surut." },
    "2024-2025": { label: "Perubahan 2024→2025", unit: "m", d: 1, val: function (t) { return t.ch["2024-2025"]; }, bounds: null, labels: null, hint: "Selisih posisi antar-observasi berurutan. Skala tahunan dipengaruhi musim dan pasang surut." },
    "2025-2026": { label: "Perubahan 2025→2026", unit: "m", d: 1, val: function (t) { return t.ch["2025-2026"]; }, bounds: null, labels: null, hint: "Selisih posisi antar-observasi berurutan. Skala tahunan dipengaruhi musim dan pasang surut." }
  };
  ["2021-2023", "2023-2024", "2024-2025", "2025-2026"].forEach(function (k) { METRICS[k].bounds = METRICS["2021-2026"].bounds; METRICS[k].labels = METRICS["2021-2026"].labels; });
  METRICS.lrr.labels = METRICS.lrr.labels.slice();

  function klass(m, v) { for (var i = 0; i < m.bounds.length; i++) if (v < m.bounds[i]) return i; return m.bounds.length - 1; }

  /* ---------- state ---------- */
  var S = { metric: "lrr", mode: "all", kec: "all", noMouth: false, years: { 2021: true, 2026: true }, sel: null };
  var T = D.transects.filter(function (t) { return t.lat != null; });
  var byId = {}; T.forEach(function (t) { byId[t.id] = t; });
  var mouthN = T.filter(function (t) { return !t.coastal; }).length;
  var order = T.slice().sort(function (a, b) { return b.lat - a.lat; });   // north -> south

  /* ---------- map ---------- */
  var map = L.map("map", { zoomControl: false, preferCanvas: true, zoomSnap: 0.5, minZoom: 10, maxZoom: 18, attributionControl: true });
  L.control.zoom({ position: "topleft" }).addTo(map);
  var esri = L.layerGroup([
    L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", { maxZoom: 18, attribution: "Citra © Esri, Maxar, Earthstar Geographics" }),
    L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}", { maxZoom: 18, opacity: 0.85 })
  ]).addTo(map);
  var osm = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap contributors" });
  L.control.layers({ "Citra satelit": esri, "Peta jalan": osm }, null, { position: "topleft", collapsed: true }).addTo(map);
  L.control.scale({ imperial: false, position: "bottomleft" }).addTo(map);

  var renderer = L.canvas({ padding: 0.4 });
  var lineLayer = L.featureGroup().addTo(map);
  var ptLayer = L.featureGroup().addTo(map);
  var selRing = null;
  var tip = L.tooltip({ className: "tt", direction: "top", offset: [0, -10], permanent: false });

  var YEAR_COLOR = { 2021: "#ffffff", 2023: "#c4b5fd", 2024: "#f9a8d4", 2025: "#7dd3fc", 2026: "#ffd23f" };
  function drawMapLegend() {
    var on = D.years.slice().sort().filter(function (y) { return S.years[y]; });
    var el = $("mapLegend");
    if (!on.length) { el.style.display = "none"; return; }
    el.style.display = "";
    el.innerHTML = "<b>Garis pantai</b>" + on.map(function (y) {
      var hist = y < 2021;
      return "<span><i style='border-top:" + (hist ? "2px dashed #cbd5e1" : "3px solid " + YEAR_COLOR[y]) + "'></i>" + y + "</span>";
    }).join("");
  }
  function drawYears() {
    drawMapLegend();
    lineLayer.clearLayers();
    D.shorelines.forEach(function (s) {
      if (!S.years[s.year]) return;
      var hist = s.style === "historical";
      s.segs.forEach(function (seg) {
        L.polyline(seg, { renderer: renderer, interactive: false, color: hist ? "#cbd5e1" : YEAR_COLOR[s.year],
          weight: hist ? 1.6 : 2.6, opacity: hist ? 0.6 : 0.95, dashArray: hist ? "5 5" : null }).addTo(lineLayer);
      });
    });
  }

  function filtered(ignoreMode) {
    var m = METRICS[S.metric];
    return T.filter(function (t) {
      if (S.kec !== "all" && t.kec !== S.kec) return false;
      if (S.noMouth && !t.coastal) return false;
      var v = m.val(t); if (v == null) return false;
      if (!ignoreMode) {
        if (S.mode === "ero" && !(v < 0)) return false;
        if (S.mode === "acc" && !(v > 0)) return false;
      }
      return true;
    });
  }

  var visible = [];
  function radius() { var z = map.getZoom(); return z >= 16 ? 7.5 : z >= 15 ? 6.4 : z >= 14 ? 5 : z >= 13 ? 3.8 : 2.8; }
  function drawPoints() {
    var m = METRICS[S.metric];
    visible = filtered(false);
    ptLayer.clearLayers();
    var r = radius();
    /* draw small changes first so the large movements stay on top at low zoom */
    visible.slice().sort(function (a, b) { return Math.abs(m.val(a)) - Math.abs(m.val(b)); }).forEach(function (t) {
      var v = m.val(t);
      L.circleMarker([t.lat, t.lon], { renderer: renderer, interactive: false, radius: r, stroke: true, color: "rgba(255,255,255,.65)", weight: 0.6,
        fillColor: COLORS[klass(m, v)], fillOpacity: t.coastal ? 0.95 : 0.5 }).addTo(ptLayer);
    });
    renderSelRing();
  }
  function renderSelRing() {
    if (selRing) { map.removeLayer(selRing); selRing = null; }
    if (S.sel) selRing = L.circleMarker([S.sel.lat, S.sel.lon], { renderer: renderer, interactive: false, radius: radius() + 6, color: "#fff", weight: 2.5, fill: false }).addTo(map);
  }

  /* ---------- hover + click: ONE listener, nearest point ---------- */
  function nearest(ev, maxPx) {
    var best = null, bd = maxPx * maxPx, p = ev.containerPoint;
    for (var i = 0; i < visible.length; i++) {
      var q = map.latLngToContainerPoint([visible[i].lat, visible[i].lon]);
      var dx = q.x - p.x, dy = q.y - p.y, d = dx * dx + dy * dy;
      if (d < bd) { bd = d; best = visible[i]; }
    }
    return best;
  }
  var lastMove = 0, hovered = null;
  map.on("mousemove", function (ev) {
    var now = performance.now(); if (now - lastMove < 55) return; lastMove = now;
    var t = nearest(ev, 12);
    if (t === hovered) return;
    hovered = t;
    map.getContainer().style.cursor = t ? "pointer" : "";
    if (!t) { map.closeTooltip(tip); return; }
    var m = METRICS[S.metric], v = m.val(t);
    tip.setLatLng([t.lat, t.lon]).setContent("<b>#" + t.id + "</b> · " + esc(t.kec) + '<span class="v" style="color:' + (v < 0 ? "#ffb4a3" : "#9fe0e8") + '">' + sg(v, m.d) + " " + m.unit + "</span>");
    map.openTooltip(tip);
  });
  map.on("mouseout", function () { hovered = null; map.closeTooltip(tip); });
  map.on("click", function (ev) { var t = nearest(ev, 15); if (t) select(t, false); else closeDrawer(); });
  map.on("zoomend", function () { drawPoints(); });

  /* ---------- headline + legend ---------- */
  function refresh() {
    var m = METRICS[S.metric];
    var all = filtered(true);
    var vals = all.map(m.val);
    var ero = vals.filter(function (v) { return v < 0; }).length;
    var acc = vals.filter(function (v) { return v > 0; }).length;
    var zero = vals.length - ero - acc;
    var pct = all.length ? ero / all.length * 100 : 0;
    var place = S.kec === "all" ? "Kota Bengkulu" : S.kec;
    $("headline").innerHTML = "<span class='neg'>" + nf(pct, 0) + "%</span> transect mundur";
    $("lede").innerHTML = nf(all.length, 0).replace(/\s/g, "") + " transect di " + esc(place) + ". Median <b>" + sg(median(vals), m.d) + " " + m.unit + "</b>; " + ero + " mundur, " + acc + " maju" + (zero ? ", " + zero + " nol" : "") + ".";
    $("metricHint").textContent = m.hint;
    $("win").textContent = "WINDOW 2021–2026 · " + nf(all.length, 0) + " TRANSECT";

    var counts = new Array(8).fill(0);
    vals.forEach(function (v) { counts[klass(m, v)]++; });
    var h = "<div class='lab'><span>Pergeseran garis pantai</span><span class='mono'>" + m.unit + "</span></div>";
    for (var i = 0; i < 8; i++) {
      var dim = (S.mode === "ero" && i > 3) || (S.mode === "acc" && i < 4);
      h += "<div class='row" + (dim ? " dim" : "") + "'><span class='sw' style='background:" + COLORS[i] + "'></span><span>" + m.labels[i] + "</span><span class='cnt'>" + counts[i] + "</span></div>";
    }
    h += "<div class='tot'><span>Total terhitung</span><b>" + nf(counts.reduce(function (a, b) { return a + b; }, 0), 0) + "</b></div>";
    var el = $("legend"); el.innerHTML = h; el.setAttribute("data-total", counts.reduce(function (a, b) { return a + b; }, 0)); el.setAttribute("data-counts", counts.join(","));
    $("stripLab").textContent = nf(all.length, 0) + " transect · merah mundur, teal maju · skala ±" + (S.metric === "lrr" ? "8 m/th" : "40 m");
    drawStrip();
  }

  /* ---------- profile strip ---------- */
  var strip = $("strip"), sctx = strip.getContext("2d"), stripRects = [];
  function drawStrip() {
    var m = METRICS[S.metric], dpr = window.devicePixelRatio || 1;
    var W = strip.clientWidth, H = strip.clientHeight; if (!W) return;
    strip.width = W * dpr; strip.height = H * dpr; sctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    sctx.clearRect(0, 0, W, H);
    var mid = H / 2, cap = S.metric === "lrr" ? 8 : 40, n = order.length;
    sctx.strokeStyle = "#bfb8a6"; sctx.lineWidth = 1; sctx.beginPath(); sctx.moveTo(0, mid + .5); sctx.lineTo(W, mid + .5); sctx.stroke();
    var lastK = null, labelX = [];
    for (var i = 0; i < n; i++) {
      var t = order[i], v = m.val(t); if (v == null) continue;
      var on = (S.kec === "all" || t.kec === S.kec) && !(S.noMouth && !t.coastal) &&
        !(S.mode === "ero" && !(v < 0)) && !(S.mode === "acc" && !(v > 0));
      var x = Math.floor(i / n * W), h = Math.min(Math.abs(v) / cap, 1) * (mid - 1);
      sctx.globalAlpha = on ? 1 : 0.14;
      sctx.fillStyle = COLORS[klass(m, v)];
      if (v < 0) sctx.fillRect(x, mid, Math.max(1, W / n), h); else sctx.fillRect(x, mid - h, Math.max(1, W / n), h);
      if (t.kec !== lastK) { labelX.push([x, t.kec]); lastK = t.kec; }
    }
    sctx.globalAlpha = 1;
    if (S.sel) { var si = order.indexOf(S.sel); if (si >= 0) { var sx = Math.floor(si / n * W); sctx.fillStyle = "#0d2238"; sctx.fillRect(sx - 1, 0, 2, H); } }
    stripRects = { W: W, n: n };
  }
  function stripIndex(ev) { var r = strip.getBoundingClientRect(); var x = ev.clientX - r.left; return Math.max(0, Math.min(order.length - 1, Math.floor(x / r.width * order.length))); }
  strip.addEventListener("mousemove", function (ev) {
    var i = stripIndex(ev), t = order[i], m = METRICS[S.metric], tipEl = $("stripTip"), r = strip.getBoundingClientRect(), p = strip.parentElement.getBoundingClientRect();
    tipEl.textContent = "#" + t.id + " · " + t.kec + " · " + sg(m.val(t), m.d) + " " + m.unit;
    tipEl.style.left = Math.max(80, Math.min(p.width - 80, ev.clientX - p.left)) + "px"; tipEl.style.opacity = 1;
  });
  strip.addEventListener("mouseleave", function () { $("stripTip").style.opacity = 0; });
  strip.addEventListener("click", function (ev) { select(order[stripIndex(ev)], true); });
  window.addEventListener("resize", function () { drawStrip(); });

  /* ---------- drawer ---------- */
  function closeDrawer() { $("drawer").classList.remove("is-open"); S.sel = null; renderSelRing(); drawStrip(); }
  $("drawerClose").addEventListener("click", closeDrawer);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeDrawer(); });

  function sparkSvg(t) {
    var yrs = Object.keys(t.ys).map(Number).sort(), base = t.ys[yrs[0]];
    var W = 286, H = 112, pl = 30, pr = 12, pt = 10, pb = 22;
    var xs = function (y) { return pl + (y - yrs[0]) / (yrs[yrs.length - 1] - yrs[0]) * (W - pl - pr); };
    var vs = yrs.map(function (y) { return t.ys[y] - base; });
    var lo = Math.min.apply(null, vs.concat([0])), hi = Math.max.apply(null, vs.concat([0])); var pad = Math.max(1, (hi - lo) * 0.18); lo -= pad; hi += pad;
    var ys = function (v) { return pt + (hi - v) / (hi - lo) * (H - pt - pb); };
    var pts = yrs.map(function (y, i) { return xs(y).toFixed(1) + "," + ys(vs[i]).toFixed(1); });
    var fit = [yrs[0], yrs[yrs.length - 1]].map(function (y) { return xs(y).toFixed(1) + "," + ys(t.lrr * (y - yrs[0])).toFixed(1); });
    var g = "<line x1='" + pl + "' x2='" + (W - pr) + "' y1='" + ys(0).toFixed(1) + "' y2='" + ys(0).toFixed(1) + "' stroke='#bfb8a6' stroke-dasharray='3 3'/>";
    yrs.forEach(function (y) { g += "<text x='" + xs(y).toFixed(1) + "' y='" + (H - 6) + "' text-anchor='middle' font-family='IBM Plex Mono' font-size='10' fill='#5d6b7a'>" + y + "</text>"; });
    g += "<text x='4' y='" + (pt + 8) + "' font-family='IBM Plex Mono' font-size='9.5' fill='#5d6b7a'>laut ↑</text>";
    return "<svg class='spark' viewBox='0 0 " + W + " " + H + "' role='img' aria-label='Posisi garis pantai per tahun relatif terhadap " + yrs[0] + "'>" + g +
      "<polyline points='" + fit.join(" ") + "' fill='none' stroke='#c2412d' stroke-width='1.6' stroke-dasharray='5 4'/>" +
      "<polyline points='" + pts.join(" ") + "' fill='none' stroke='#0d2238' stroke-width='2'/>" +
      yrs.map(function (y, i) { return "<circle cx='" + xs(y).toFixed(1) + "' cy='" + ys(vs[i]).toFixed(1) + "' r='3.6' fill='#f3efe6' stroke='#0d2238' stroke-width='2'/>"; }).join("") + "</svg>";
  }
  function terrainBlock(t) {
    var r = window.TERRAIN_INDEX && window.TERRAIN_INDEX[t.id];
    if (!r) return "";
    return "<div class='terrain-block'><div class='kicker'>Medan di titik ini</div>" +
      "<dl class='dl'><div><dt>Jenis tanah</dt><dd>" + esc(r.soil || "–") +
      (r.conf == null ? "" : " <span class='small-note'>p" + nf(r.conf, 0) + "%</span>") + "</dd></div>" +
      "<div><dt>Elevasi daratan</dt><dd>" + (r.elev == null ? "–" : nf(r.elev, 1) + " m") + "</dd></div></dl>" +
      "<p class='small-note'>Tanah: kelas WRB dominan (SoilGrids 250 m) pada titik 250 m ke arah darat; angka p adalah keyakinan kelas rata-rata ISRIC. Elevasi: rata-rata SRTM 30 m pada 100–500 m ke arah darat dari garis pantai.</p></div>";
  }
  function select(t, pan) {
    S.sel = t;
    var zc = t.zone ? ZONE_COLOR[t.zone] : "#5d6b7a";
    var yrs = Object.keys(t.ys).map(Number).sort();
    var per = ["2021-2023", "2023-2024", "2024-2025", "2025-2026"].map(function (k) { return t.ch[k] == null ? "–" : sg(t.ch[k], 1) + " m"; }).join(" · ");
    $("dKick").textContent = "Transect #" + t.id;
    $("dTitle").textContent = t.kec;
    $("dBody").innerHTML =
      "<div class='big " + (t.lrr < 0 ? "neg" : "pos") + "'>" + sg(t.lrr, 2) + "<small>m/tahun · LRR</small></div>" +
      "<span class='badge' style='background:" + zc + "'>" + esc(t.zone || "Transect muara · di luar zonasi") + "</span>" +
      (t.coastal ? "" : "<p class='small-note'>Transect ini berada di kotak muara dan dikeluarkan dari pemodelan: pergerakannya mencerminkan migrasi alur sungai, bukan garis pantai laut.</p>") +
      "<dl class='dl'>" +
      "<div><dt>NSM</dt><dd>" + sg(t.nsm, 1) + " m</dd></div><div><dt>EPR</dt><dd>" + sg(t.epr, 2) + " m/th</dd></div>" +
      "<div><dt>SCE</dt><dd>" + nf(t.sce, 1) + " m</dd></div><div><dt>R²</dt><dd>" + nf(t.r2, 2) + "</dd></div>" +
      "<div><dt>Galat baku LRR</dt><dd>" + nf(t.se, 2) + "</dd></div><div><dt>Observasi</dt><dd>" + yrs.length + " tahun</dd></div></dl>" +
      "<div class='kicker'>Posisi relatif terhadap " + yrs[0] + "</div>" + sparkSvg(t) +
      "<p class='small-note'>Antar-observasi: " + per + "</p>" +
      "<p class='small-note'>R² menyatakan kualitas kecocokan garis, bukan uji signifikansi: lima observasi tidak cukup untuk itu. Posisi belum dikoreksi pasang surut.</p>" +
      terrainBlock(t);
    $("drawer").classList.add("is-open");
    renderSelRing(); drawStrip();
    if (pan) map.setView([t.lat, t.lon], Math.max(map.getZoom(), 15), { animate: !REDUCE });
  }

  /* ---------- controls ---------- */
  var mSel = $("metric");
  Object.keys(METRICS).forEach(function (k) { var o = document.createElement("option"); o.value = k; o.textContent = METRICS[k].label; mSel.appendChild(o); });
  mSel.addEventListener("change", function () { S.metric = mSel.value; drawPoints(); refresh(); });

  var kSel = $("kec");
  kSel.innerHTML = "<option value='all'>Semua kecamatan (utara → selatan)</option>" + D.kecamatan.map(function (k) { return "<option value='" + esc(k.label) + "'>" + esc(k.label) + " · " + k.n + "</option>"; }).join("");
  kSel.addEventListener("change", function () {
    S.kec = kSel.value; drawPoints(); refresh();
    var sub = S.kec === "all" ? T : T.filter(function (t) { return t.kec === S.kec; });
    var b = L.latLngBounds(sub.map(function (t) { return [t.lat, t.lon]; }));
    map.fitBounds(b.pad(0.25), { animate: !REDUCE, maxZoom: 16 });
  });
  $("noMouthLab").textContent = "Sembunyikan " + mouthN + " transect muara";
  $("noMouth").addEventListener("change", function (e) { S.noMouth = e.target.checked; drawPoints(); refresh(); });

  [].forEach.call($("mode").querySelectorAll("button"), function (b) {
    b.addEventListener("click", function () {
      S.mode = b.getAttribute("data-v");
      [].forEach.call($("mode").querySelectorAll("button"), function (x) { x.setAttribute("aria-pressed", x === b ? "true" : "false"); });
      drawPoints(); refresh();
    });
  });

  var yWrap = $("years");
  D.years.slice().sort().forEach(function (y) {
    var hist = y < 2021, b = document.createElement("button");
    b.className = "chip" + (hist ? " hist" : ""); b.setAttribute("data-y", y);
    b.style.setProperty("--c", hist ? "#8a7fbf" : YEAR_COLOR[y]);
    b.setAttribute("aria-pressed", S.years[y] ? "true" : "false"); b.innerHTML = "<i></i>" + y;
    b.addEventListener("click", function () { S.years[y] = !S.years[y]; b.setAttribute("aria-pressed", S.years[y] ? "true" : "false"); drawYears(); });
    yWrap.appendChild(b);
  });
  function setYears(fn) { [].forEach.call(yWrap.children, function (b) { var y = +b.getAttribute("data-y"); S.years[y] = fn(y); b.setAttribute("aria-pressed", S.years[y] ? "true" : "false"); }); drawYears(); }
  $("yrFocus").addEventListener("click", function () { setYears(function (y) { return y >= 2021; }); });
  $("yrAll").addEventListener("click", function () { setYears(function () { return true; }); });
  $("yrNone").addEventListener("click", function () { setYears(function () { return false; }); });

  $("railToggle").addEventListener("click", function () {
    var open = $("rail").classList.toggle("is-open"); this.setAttribute("aria-expanded", open ? "true" : "false"); this.textContent = open ? "Tutup" : "Kontrol";
    setTimeout(function () { map.invalidateSize(); }, 380);
  });

  /* ---------- tabs ---------- */
  var TABS = ["peta", "analisis", "kecamatan", "kerentanan", "pendukung", "sumber", "metode"], tabHooks = {};
  function showTab(name, push) {
    if (TABS.indexOf(name) < 0) name = "peta";
    TABS.forEach(function (n) { $(n).classList.toggle("is-active", n === name); });
    [].forEach.call(document.querySelectorAll(".tab"), function (b) { b.setAttribute("aria-selected", b.getAttribute("data-tab") === name ? "true" : "false"); });
    var act = document.querySelector('.tab[aria-selected="true"]');
    if (act && act.scrollIntoView) act.scrollIntoView({ inline: "nearest", block: "nearest" });
    if (name === "peta") setTimeout(function () { map.invalidateSize(); drawStrip(); }, 30);
    window.scrollTo(0, 0);
    setTimeout(function () { window.scrollTo(0, 0); }, 60);
    if (tabHooks[name]) tabHooks[name]();
    if (push !== false && location.hash !== "#" + name) history.replaceState(null, "", "#" + name);
  }
  [].forEach.call(document.querySelectorAll(".tab"), function (b, i, all) {
    b.addEventListener("click", function () { showTab(b.getAttribute("data-tab")); });
    b.addEventListener("keydown", function (e) {
      var j = e.key === "ArrowRight" ? i + 1 : e.key === "ArrowLeft" ? i - 1 : null; if (j == null) return;
      j = (j + all.length) % all.length; all[j].focus(); showTab(all[j].getAttribute("data-tab")); e.preventDefault();
    });
  });
  document.querySelector(".brand").addEventListener("click", function (e) { e.preventDefault(); showTab("peta"); });
  window.addEventListener("hashchange", function () { showTab(location.hash.replace("#", ""), false); });

  /* ---------- boot ---------- */
  var all0 = L.latLngBounds(T.map(function (t) { return [t.lat, t.lon]; }));
  map.fitBounds(all0.pad(0.06));
  drawYears(); drawPoints(); refresh();
  window.APP = { D: D, nf: nf, sg: sg, esc: esc, $: $, median: median, ZONE_COLOR: ZONE_COLOR, COLORS: COLORS, METRICS: METRICS, klass: klass,
    showTab: showTab, onTab: function (n, fn) { tabHooks[n] = fn; }, map: map, state: S, T: T, select: select, _visible: function () { return visible.length; }, _visiblePoints: function () { return visible; },
    setKec: function (label) { kSel.value = label; kSel.dispatchEvent(new Event("change")); }, mouthN: mouthN };
  showTab(location.hash.replace("#", "") || "peta", false);
})();
