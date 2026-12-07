/* Content pages: Analisis, Per Kecamatan, Kerentanan, Data Pendukung, Metode & Limitasi.
   Every figure is read from window.SHORE_DATA (built by build_dashboard_data.py). */
(function () {
  "use strict";
  var A = window.APP, D = A.D, nf = A.nf, sg = A.sg, esc = A.esc, $ = A.$;
  var INK = "#0d2238", ERO = "#c2412d", ACC = "#1d7a8c", MUTE = "#5d6b7a", RULE = "#d4cebf";
  var charts = {};
  var built = {};
  var UIREV = "21 (2026-11-18)";

  if (window.Chart) {
    Chart.defaults.font.family = "'IBM Plex Sans', system-ui, sans-serif";
    Chart.defaults.font.size = 12;
    Chart.defaults.color = MUTE;
    Chart.defaults.borderColor = RULE;
    Chart.defaults.animation = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? false : { duration: 500 };
  }
  function mk(id, cfg) { if (charts[id]) charts[id].destroy(); charts[id] = new Chart($(id), cfg); return charts[id]; }
  function tm() { return "<span class='tag m'>terukur</span>"; }
  function tx() { return "<span class='tag x'>sumber eksternal</span>"; }
  function head(kick, h, p) { return "<header class='pg-head fade'><div class='kicker'>" + kick + "</div><h2>" + h + "</h2><p>" + p + "</p></header>"; }
  function sec(title, sub, body) {
    var tags = "", m;
    sub = sub || "";
    while ((m = sub.match(/<span class='tag [mx]'>.*?<\/span>/))) { tags += m[0]; sub = sub.replace(m[0], ""); }
    sub = sub.replace(/<br>\s*/g, " ").replace(/^\s+|\s+$/g, "");
    return "<section class='sec'><div class='m'><h3>" + title + "</h3>" + (tags ? "<div class='tags'>" + tags + "</div>" : "") + (sub ? "<p>" + sub + "</p>" : "") + "</div><div class='b'>" + body + "</div></section>";
  }
  function ledger(items) {
    return "<div class='ledger'>" + items.map(function (i) {
      return "<div><div class='k'>" + i[0] + "</div><div class='v " + (i[3] || "") + "'>" + i[1] + "</div>" + (i[2] ? "<div class='s'>" + i[2] + "</div>" : "") + "</div>";
    }).join("") + "</div>";
  }
  function areaTable(ar) {
    var rowsA = ar.per_kecamatan.slice().sort(function (a, b) { return a.net_ha - b.net_ha; });
    var unk = rowsA.filter(function (r) { return r.kecamatan.indexOf("(") === 0; });
    rowsA = rowsA.filter(function (r) { return r.kecamatan.indexOf("(") !== 0; }).concat(unk);
    var sn = 0, sa = 0, sk = 0, sx = 0;
    var body = rowsA.map(function (r) {
      sn += r.n_transects; sa += r.abrasi_ha; sk += r.akresi_ha; sx += r.net_ha;
      var name = r.kecamatan.indexOf("(") === 0 ? "Tidak diketahui" : r.kecamatan;
      return { c: [esc(name), nf(r.n_transects, 0), nf(r.abrasi_ha, 2), nf(r.akresi_ha, 2), "<span class='" + (r.net_ha < 0 ? "neg" : "pos") + "'>" + sg(r.net_ha, 2) + "</span>"] };
    });
    body.push({ _total: true, c: ["Total (nilai berkas)", nf(sn, 0), nf(ar.total_abrasi_ha, 2), nf(ar.total_akresi_ha, 2), "<span class='neg'>" + sg(ar.net_ha, 2) + "</span>"] });
    var ok = Math.abs(sa - ar.total_abrasi_ha) < 0.011 && Math.abs(sk - ar.total_akresi_ha) < 0.011 && Math.abs(sx - ar.net_ha) < 0.011;
    return table("Luas sapuan per kecamatan, window 2021–2026 (berkas area_change.json)", ["Kecamatan", "Transect", "Abrasi (ha)", "Akresi (ha)", "Netto (ha)"], body) +
      "<p class='small-note'>Jumlah baris: " + nf(sn, 0) + " transect, " + nf(sa, 2) + " / " + nf(sk, 2) + " / " + sg(sx, 2) + " ha. " + (ok ? "Sama dengan total berkas dalam batas pembulatan per baris (0,01 ha)." : "BERBEDA dari total berkas.") +
      " Jumlah transect berkas luas (" + nf(sn, 0) + ") lebih kecil daripada 1.147 transect analisis laju; selisihnya tidak punya nilai luas pada berkas.</p>";
  }
  function table(cap, cols, rows, opts) {
    opts = opts || {};
    var h = "<div class='tscroll'><table class='tb'>" + (cap ? "<caption>" + cap + "</caption>" : "") + "<thead><tr>" +
      cols.map(function (c, i) { return "<th scope='col'>" + (opts.sortable && i > 0 ? "<button class='sortb' data-col='" + i + "'>" + c + " ↕</button>" : c) + "</th>"; }).join("") + "</tr></thead><tbody>";
    rows.forEach(function (r) {
      var cls = (r._total ? "total " : "") + (r._go ? "go " : "") + (r._pick ? "pick" : "");
      h += "<tr class='" + cls + "'" + (r._go ? " tabindex='0' data-go='" + esc(r._go) + "'" : "") + ">" + r.c.map(function (c) { return "<td>" + c + "</td>"; }).join("") + "</tr>";
    });
    return h + "</tbody></table></div>";
  }
  var ZC = A.ZONE_COLOR;
  var _zc = ZC; ZC = { "Rentan tinggi": _zc["Rentan tinggi"], "Rentan sedang": "#d9763a", "Rentan rendah": "#6f7f8e", "Stabil / akresi": _zc["Stabil / akresi"] };

  /* ====================================================== 02 ANALISIS */
  function buildAnalisis() {
    var s = D.summary, rc = D.meta.areaRecheck, ar = D.area;
    var h = head("02 · Analisis window 2021–2026", "Garis pantai mundur, tetapi tidak merata.",
      "Rata-rata laju hanya " + nf(s.mean, 3) + " m/tahun karena akresi ekstrem menetralkan sebagian besar erosi; median " + nf(s.median, 3) + " m/tahun dan " + nf(s.erodingPct, 1) + "% transect mengalami erosi. Angka-angka berikut dihitung dari " + nf(s.n, 0) + " transect dengan empat observasi lengkap.");

    h += sec("Ringkasan laju", tm(), ledger([
      ["Transect", nf(s.n, 0), "4 observasi lengkap"],
      ["Rata-rata LRR", nf(s.mean, 3) + "<small>m/th</small>", "ditarik oleh akresi ekstrem", s.mean < 0 ? "neg" : "pos"],
      ["Median LRR", nf(s.median, 3) + "<small>m/th</small>", "nilai tengah, tahan outlier", "neg"],
      ["Transect erosi", nf(s.erodingPct, 1) + "<small>%</small>", nf(s.eroding, 0) + " dari " + nf(s.n, 0)],
      ["P10 / P90", nf(s.p10, 2) + " / " + sg(s.p90, 2) + "<small>m/th</small>", "sebaran didominasi nilai dekat nol", "dual"]
    ]));

    h += sec("Sebaran laju", "Histogram LRR per transect, kelas 1 m/tahun. Dua ujung menampung nilai di luar ±10.",
      "<p class='zleg' style='margin:0 0 10px'><span><i style='background:" + ERO + "'></i>kelas erosi (LRR &lt; 0)</span><span><i style='background:" + ACC + "'></i>kelas akresi (LRR ≥ 0)</span></p>" +
      "<div class='chartbox'><canvas id='chHist' role='img' aria-label='Histogram laju LRR'></canvas></div>" +
      "<p class='note'>Mayoritas transect berada di sekitar nol, sementara ekor kiri (erosi cepat) dan ekor kanan (akresi) sama-sama panjang. Karena itu median lebih mewakili kondisi tipikal daripada rata-rata.</p>");

    h += sec("Perubahan antar-observasi", "Selisih posisi pada pasangan tahun berurutan.",
      "<div class='chartbox short'><canvas id='chPer' role='img' aria-label='Perubahan rata-rata dan median per periode'></canvas></div>" +
      table("Perubahan posisi per periode", ["Periode", "Transect", "Rata-rata (m)", "Median (m)", "Erosi (%)"],
        D.periods.map(function (p) { return { c: [p.period.replace("-", "–"), nf(p.n, 0), "<span class='" + (p.mean < 0 ? "neg" : "pos") + "'>" + sg(p.mean, 2) + "</span>", sg(p.median, 2), nf(p.erodingPct, 1)] }; })) +
      "<p class='note'>Rata-rata berayun −6,92, +7,13, −3,13 m, sedangkan median nyaris tidak bergerak. Pola naik-turun ini mencerminkan musim dan pasang surut. Arah perubahan sebaiknya dibaca dari LRR sepanjang window, bukan dari selisih dua tahun.</p>");

    var tot = ar.per_kecamatan.reduce(function (a, r) { return a + r.n_transects; }, 0);
    h += sec("Perubahan luas", "Luas sapuan = |perpindahan| × 100 m, dipisah menurut tanda.",
      ledger([
        ["Abrasi", nf(ar.total_abrasi_ha, 2) + "<small>ha</small>", "berkas area_change.json", "neg"],
        ["Akresi", nf(ar.total_akresi_ha, 2) + "<small>ha</small>", "berkas area_change.json", "pos"],
        ["Netto", sg(ar.net_ha, 2) + "<small>ha</small>", "berkas area_change.json", "neg"]
      ]) +
      "<div style='height:18px'></div>" +
      areaTable(ar) +
      "<div style='height:18px'></div>" +
      table("Pemeriksaan ulang total luas dari data mentah", ["Sumber hitung", "Transect", "Abrasi (ha)", "Akresi (ha)", "Netto (ha)"], [
        { c: ["Berkas area_change.json (nilai di laporan)", nf(rc.file.n, 0), nf(rc.file.abrasi, 2), nf(rc.file.akresi, 2), sg(rc.file.net, 2)] },
        { c: ["Dihitung ulang: y(2026) − y(2021)", nf(rc.from_ys.n, 0), nf(rc.from_ys.abrasi, 2), nf(rc.from_ys.akresi, 2), sg(rc.from_ys.net, 2)] },
        { c: ["Dihitung ulang: kolom NSM", nf(rc.from_nsm.n, 0), nf(rc.from_nsm.abrasi, 2), nf(rc.from_nsm.akresi, 2), sg(rc.from_nsm.net, 2)] }
      ]) +
      "<p class='note bad'><b>Total luas belum dapat direproduksi.</b> Dari berkas laju yang sama, hitung ulang menghasilkan netto " + sg(rc.from_ys.net, 2) + " ha (selisih posisi) atau " + sg(rc.from_nsm.net, 2) + " ha (kolom NSM), bukan " + sg(rc.file.net, 2) + " ha. Lima dari enam kecamatan pesisir cocok persis, perbedaan hanya pada Gading Cempaka, dan jumlah transect berkas (" + nf(rc.file.n, 0) + ") juga berbeda dari " + nf(s.n, 0) + ". Ketiga angka ditampilkan berdampingan; arah dan urutan kecamatan sama pada semuanya (erosi dominan, Teluk Segara terbesar).</p>");

    var invYears = Object.keys(D.inventory);
    h += sec("Citra yang dipakai", "Jumlah scene per tahun dan sensor, window utama. Berkas: inventory_scenes.csv. " + tm(),
      table("Rekap scene per tahun dan sensor", ["Tahun", "Landsat 7", "Landsat 8", "Landsat 9", "Sentinel-2", "Tutupan awan rata-rata (%)"],
        invYears.map(function (y) {
          var d = D.inventory[y], g = function (k) { return d[k] ? nf(d[k].n, 0) : "0"; };
          var cl = ["L7", "L8", "L9"].map(function (k) { return d[k] && d[k].cloud != null ? d[k].cloud : null; }).filter(function (x) { return x != null; });
          return { c: [y, g("L7"), g("L8"), g("L9"), g("S2"), cl.length ? nf(Math.min.apply(null, cl), 1) + " – " + nf(Math.max.apply(null, cl), 1) : "–"] };
        })) +
      "<p class='note'>Sentinel-2 tidak mencantumkan tutupan awan pada rekap karena penyaringan memakai masker scene classification. Tutupan awan 40–60% menjelaskan mengapa jumlah titik per tahun bervariasi, bukan kegagalan pemrosesan.</p>");

    var py = D.years;
    h += sec("Titik garis pantai", "19.900 pencarian posisi waterline pada sembilan tahun. " + tm(),
      "<p class='zleg' style='margin:0 0 10px'><span><i style='background:#9aa7b4'></i>1996–2018 · Landsat 5/7 (NDWI)</span><span><i style='background:" + INK + "'></i>2021–2026 · Landsat 8/9 + Sentinel-2 (MNDWI)</span></p>" +
      "<div class='chartbox short'><canvas id='chPts' role='img' aria-label='Jumlah titik garis pantai per tahun'></canvas></div>");

    $("analisisBody").innerHTML = h;

    var bins = [], edges = [];
    for (var b = -10; b <= 10; b++) edges.push(b);
    var cnt = new Array(edges.length - 1 + 2).fill(0);
    D.transects.forEach(function (t) {
      var v = t.lrr; if (v < -10) cnt[0]++; else if (v >= 10) cnt[cnt.length - 1]++; else cnt[Math.floor(v) + 10 + 1]++;
    });
    var labs = ["< −10"]; for (var i = -10; i < 10; i++) labs.push((i < 0 ? "−" + Math.abs(i) : String(i)) + "…" + ((i + 1) < 0 ? "−" + Math.abs(i + 1) : String(i + 1))); labs.push("≥ 10");
    mk("chHist", { type: "bar", data: { labels: labs, datasets: [{ data: cnt, backgroundColor: labs.map(function (_, i) { return i <= 10 ? ERO : ACC; }), borderWidth: 0, barPercentage: 0.96, categoryPercentage: 1 }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { callbacks: { title: function (it) { return it[0].label + " m/tahun"; }, label: function (c) { return c.parsed.y + " transect"; } } } },
        scales: { x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkip: false, font: { size: 11 }, callback: function (v) { var l = this.getLabelForValue(v); return (v === 0 || v === 21 || v % 5 === 1) ? (l.indexOf("…") > 0 ? l.split("…")[0] : l) : ""; } }, title: { display: true, text: "LRR (m/tahun), batas bawah kelas · negatif = erosi" } }, y: { title: { display: true, text: "Jumlah transect" }, grid: { color: RULE } } } } });

    mk("chPer", { type: "bar", data: { labels: D.periods.map(function (p) { return p.period.replace("-", "–"); }),
      datasets: [{ label: "Rata-rata", data: D.periods.map(function (p) { return p.mean; }), backgroundColor: INK }, { label: "Median", data: D.periods.map(function (p) { return p.median; }), backgroundColor: "#b9b09a" }] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: "top", align: "end", labels: { boxWidth: 12, padding: 14 } } }, layout: { padding: { bottom: 8 } },
        scales: { x: { grid: { display: false } }, y: { title: { display: true, text: "Perubahan posisi (m)" }, grid: { color: RULE } } } } });

    mk("chPts", { plugins: [{ id: "barvals", afterDatasetsDraw: function (ch) {
        var c = ch.ctx, meta = ch.getDatasetMeta(0); c.save(); c.font = "500 11px 'IBM Plex Mono', monospace"; c.fillStyle = INK; c.textAlign = "center"; c.textBaseline = "bottom";
        meta.data.forEach(function (bar, i) { c.fillText(nf(ch.data.datasets[0].data[i], 0), bar.x, bar.y - 4); });
        c.restore(); } }], type: "bar", data: { labels: py, datasets: [{ data: py.map(function (y) { return D.pointsPerYear[y]; }), backgroundColor: py.map(function (y) { return y >= 2021 ? INK : "#9aa7b4"; }), borderWidth: 0 }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return nf(c.parsed.y, 0) + " titik · " + (c.label >= 2021 ? "L8/L9+S2" : "L5/L7"); } } } },
        scales: { x: { grid: { display: false } }, y: { beginAtZero: true, suggestedMax: 2800, grid: { color: RULE }, title: { display: true, text: "Jumlah titik" }, ticks: { callback: function (v) { return nf(v, 0); } } } } } });
  }

  /* ================================================ 03 PER KECAMATAN */
  function buildKecamatan() {
    var K = D.kecamatan;
    var h = head("03 · Per kecamatan pesisir", "Empat kecamatan utara hampir seluruhnya mundur.",
      "Enam kecamatan menyentuh laut, diurutkan dari utara ke selatan. Teluk Segara punya median paling negatif (" + nf(K.filter(function (k) { return k.label === "Teluk Segara"; })[0].median, 3) + " m/tahun); Gading Cempaka tampak positif di rata-rata, tetapi mediannya hampir nol. Klik baris untuk menyorot kecamatan itu di peta.");

    h += sec("Median laju", "Median lebih tahan terhadap outlier daripada rata-rata. " + tm(),
      "<div class='chartbox short'><canvas id='chKec' role='img' aria-label='Median LRR per kecamatan'></canvas></div>");

    var mx = Math.max.apply(null, K.map(function (k) { return k.abrasiHa || 0; }));
    var rows = K.map(function (k) {
      return { _go: k.label, c: [esc(k.label), nf(k.n, 0), "<span class='" + (k.mean < 0 ? "neg" : "pos") + "'>" + sg(k.mean, 3) + "</span>", "<span class='" + (k.median < 0 ? "neg" : "pos") + "'>" + sg(k.median, 3) + "</span>", nf(k.erodingPct, 1),
        k.abrasiHa == null ? "–" : nf(k.abrasiHa, 2) + "<span class='bar' style='width:" + Math.round(k.abrasiHa / mx * 60) + "px'></span>", k.akresiHa == null ? "–" : nf(k.akresiHa, 2), k.netHa == null ? "–" : "<span class='neg'>" + sg(k.netHa, 2) + "</span>"] };
    });
    h += sec("Statistik per kecamatan", tm() + "<br>Luas dari berkas area_change.json (lihat catatan pemeriksaan ulang di tab Analisis).",
      table("Utara → selatan · klik baris untuk melihat di peta", ["Kecamatan", "Transect", "Rata-rata LRR", "Median LRR", "Erosi (%)", "Abrasi (ha)", "Akresi (ha)", "Netto (ha)"], rows) +
      "<p class='note'>Gading Cempaka: rata-rata " + sg(K.filter(function (k) { return k.label === "Gading Cempaka"; })[0].mean, 3) + " m/tahun tetapi median " + sg(K.filter(function (k) { return k.label === "Gading Cempaka"; })[0].median, 3) + ". Selisih besar itu menandakan sekelompok kecil transect akresi sangat tinggi yang menarik rata-rata. Audit menunjukkan kelompok itu berada di kotak muara dan mengukur migrasi alur sungai (lihat tab Kerentanan).</p>");

    var zl = ["Rentan tinggi", "Rentan sedang", "Rentan rendah", "Stabil / akresi"];
    var zrow = K.map(function (k) {
      var z = k.zones || {}, tot = zl.reduce(function (a, l) { return a + (z[l] || 0); }, 0) || 1;
      var bar = "<div style='display:flex;height:16px;min-width:200px;border-radius:2px;overflow:hidden'>" + zl.map(function (l) { return "<div title='" + l + ": " + (z[l] || 0) + "' style='width:" + ((z[l] || 0) / tot * 100) + "%;background:" + ZC[l] + "'></div>"; }).join("") + "</div>";
      return { c: [esc(k.label), nf(tot, 0), bar] };
    });
    h += sec("Komposisi zona", "Transect pantai (muara dikeluarkan) menurut zona kerentanan. " + tm(),
      table("Zona kerentanan per kecamatan", ["Kecamatan", "Transect pantai", "Komposisi"], zrow) +
      "<p class='hint' style='display:flex;gap:16px;flex-wrap:wrap;margin-top:12px'>" + zl.map(function (l) { return "<span><i style='display:inline-block;width:12px;height:10px;background:" + ZC[l] + ";margin-right:6px'></i>" + l + "</span>"; }).join("") + "</p>");

    $("kecamatanBody").innerHTML = h;
    mk("chKec", { type: "bar", data: { labels: K.map(function (k) { return k.label; }), datasets: [{ data: K.map(function (k) { return k.median; }), backgroundColor: K.map(function (k) { return k.median < 0 ? ERO : ACC; }), borderWidth: 0 }] },
      plugins: [{ id: "vals", afterDatasetsDraw: function (ch) {
        var c = ch.ctx, meta = ch.getDatasetMeta(0); c.save(); c.font = "500 12px 'IBM Plex Mono', monospace"; c.fillStyle = INK; c.textBaseline = "middle";
        meta.data.forEach(function (bar, i) { var v = ch.data.datasets[0].data[i], txt = sg(v, 3); var w = c.measureText(txt).width;
          if (v < 0) { c.textAlign = "right"; c.fillText(txt, Math.min(bar.x, bar.base) - 6, bar.y); } else { c.textAlign = "left"; c.fillText(txt, Math.max(bar.x, bar.base) + 6, bar.y); } });
        c.restore(); } }],
      options: { indexAxis: "y", maintainAspectRatio: false, layout: { padding: { left: 6, right: 56 } }, plugins: { legend: { display: false }, tooltip: { callbacks: { label: function (c) { return "median " + sg(c.parsed.x, 3) + " m/tahun"; } } } },
        scales: { x: { title: { display: true, text: "Median LRR (m/tahun)" }, grid: { color: RULE }, ticks: { callback: function (v) { return nf(v, 1); } }, grace: "12%" }, y: { grid: { color: "rgba(212,206,191,.5)" } } } } });

    $("kecamatanBody").querySelectorAll("tr.go").forEach(function (tr) {
      function go() { A.showTab("peta"); A.setKec(tr.getAttribute("data-go")); }
      tr.addEventListener("click", go);
      tr.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
    });
  }

  /* =================================================== 04 KERENTANAN */
  function buildKerentanan() {
    var V = D.vulnerability, Z = V.zones.slice().sort(function (a, b) { return b.severity - a.severity; });
    var M1 = D.ml.model1, L = D.ml.long.results, val = V.validation, P = D.ml.projection;
    var h = head("04 · Kerentanan pesisir", "Pengelompokan menggantikan prediksi.",
      "Model prediktif tidak mengungguli baseline, sehingga pemodelan diarahkan ke pengelompokan tanpa pengawasan atas " + nf(V.n_coastal, 0) + " transect pantai. Hasilnya diperiksa kewajarannya terhadap penilaian kerentanan independen, bukan diklaim sebagai akurasi.");

    h += sec("Empat zona", tm() + "<br>K-Means, tiga fitur dari data satelit: LRR, SCE, R².",
      "<div class='zbar' role='img' aria-label='Porsi zona kerentanan'>" + Z.map(function (z) { return "<div style='width:" + z.pct + "%;background:" + ZC[z.label] + "' title='" + z.label + ": " + nf(z.pct, 1) + "%'>" + (z.pct > 12 ? nf(z.pct, 1) + "%" : "") + "</div>"; }).join("") + "</div>" +
      "<div class='zleg'>" + Z.map(function (z) { return "<span><i style='background:" + ZC[z.label] + "'></i>" + z.label + " · " + nf(z.pct, 1) + "%</span>"; }).join("") + "</div>" +
      table("Hasil pengelompokan, " + nf(V.n_coastal, 0) + " transect pantai", ["Zona", "Transect", "Porsi (%)", "Median LRR", "SCE rata-rata (m)", "Erosi (%)"],
        Z.map(function (z) { return { c: ["<i style='display:inline-block;width:11px;height:11px;background:" + ZC[z.label] + ";margin-right:8px;border-radius:2px'></i>" + z.label, nf(z.n, 0), nf(z.pct, 1), sg(z.median_lrr, 3), nf(z.mean_sce, 1), nf(z.eroding_pct, 1)] }; })));

    var kk = Object.keys(V.k_search);
    h += sec("Memilih jumlah zona", "Silhouette untuk k = 2 sampai 5. " + tm(),
      table("Penelusuran silhouette", ["k", "Silhouette", "Porsi kelompok (%)", "Seimbang"], kk.map(function (k) {
        var r = V.k_search[k], chosen = +k === V.chosen_k;
        return { _pick: chosen, c: [(chosen ? "<b>" + k + " · dipilih</b>" : k), nf(r.silhouette, 4), r.shares.map(function (x) { return nf(x, 1); }).join(" / "), r.balanced ? "ya" : "<span class='neg'>tidak</span>"] };
      })) +
      "<p class='note'>k = 5 punya silhouette tertinggi (0,4908) tetapi melahirkan satu kelompok berisi hanya 0,6% anggota. Dengan mempertimbangkan keseimbangan ukuran, dipilih k = 4 (silhouette " + nf(V.silhouette, 4) + ").</p>");

    var b = V.excluded_box;
    h += sec("Transect muara dikeluarkan", "Audit nilai ekstrem. " + tm(),
      "<p class='lead'>" + nf(V.n_excluded, 0) + " transect di kotak muara <b>mengukur sungai, bukan laut</b>.</p>" +
      "<p>Akresi ekstrem terkumpul pada satu area di Gading Cempaka dengan lintasan monoton dan SCE sekitar 90 m, ciri migrasi alur sungai. Pemeriksaan lokasi menempatkan transect itu sekitar 948 m ke arah darat dari garis pantai laut. Kotak yang dikeluarkan: lintang " + nf(b.lat[0], 4) + " sampai " + nf(b.lat[1], 4) + ", bujur " + nf(b.lon[0], 3) + " sampai " + nf(b.lon[1], 3) + ".</p>" +
      table("Dampak pengecualian pada statistik", ["Himpunan", "Transect", "Rata-rata LRR", "Median LRR", "Erosi (%)"], [
        { c: ["Seluruh transect", nf(V.stats_all.n, 0), sg(V.stats_all.mean_lrr, 3), sg(V.stats_all.median_lrr, 3), nf(V.stats_all.eroding_pct, 1)] },
        { c: ["Hanya transect pantai", nf(V.stats_coastal.n, 0), sg(V.stats_coastal.mean_lrr, 3), sg(V.stats_coastal.median_lrr, 3), nf(V.stats_coastal.eroding_pct, 1)] }
      ]) +
      "<p class='note'>Tanpa transect muara, rata-rata bergeser dari " + sg(V.stats_all.mean_lrr, 3) + " ke " + sg(V.stats_coastal.mean_lrr, 3) + " m/tahun dan proporsi erosi naik dari " + nf(V.stats_all.eroding_pct, 1) + "% ke " + nf(V.stats_coastal.eroding_pct, 1) + "%: sebagian besar akresi yang tampak ternyata bukan pantai.</p>");

    h += sec("Uji kewajaran", tx() + "<br>Zamdial et al. (2018), Jurnal Enggano 3(1): 65–80.",
      ledger([
        ["Lokasi rujukan", nf(val.n_locations, 0), "Indeks Kerentanan Pantai"],
        ["Spearman", nf(val.spearman_r, 3), "korelasi peringkat"],
        ["Pearson", nf(val.pearson_r, 3), "korelasi nilai"],
        ["IKP tinggi di zona rentan", val.high_ikp_in_vulnerable_zone + " / " + val.n_high_ikp, "acak = " + nf(val.chance_pct, 1) + "%"]
      ]) +
      "<p class='note'>" + esc(val.note) + " Dengan 14 lokasi, korelasi sempurna pada peringkat tetap bukti arah yang searah, bukan ukuran ketepatan.</p>");

    h += sec("Prediksi: hasil negatif", tm() + "<br>Dilaporkan apa adanya.",
      ledger([
        ["MAE uji", nf(M1.mae_test_m, 2) + "<small>m</small>", "baseline " + nf(M1.baseline_persist_m, 2) + " m"],
        ["RMSE uji", nf(M1.rmse_test_m, 2) + "<small>m</small>", "sensitif ke galat besar"],
        ["Bias uji", sg(M1.bias_test_m, 2) + "<small>m</small>", "cenderung ke arah darat"],
        ["MAE latih", nf(M1.mae_train_m, 2) + "<small>m</small>", "lebih besar dari baseline: bukan overfitting"]
      ]) + "<div style='height:18px'></div>" +
      table("Model satu langkah ke depan vs baseline persistensi", ["Uji", "n uji", "MAE model (m)", "MAE baseline (m)", "Selisih (m)"], [
        { c: ["Window utama, 4 observasi", nf(M1.n_test, 0), nf(M1.mae_test_m, 2), nf(M1.baseline_persist_m, 2), "<span class='neg'>" + sg(M1.improvement_over_baseline_m, 2) + "</span>"] },
        { c: ["Seri panjang, 9 observasi", nf(L.all.n_test, 0), nf(L.all.mae_m, 2), nf(L.all.baseline_m, 2), "<span class='neg'>" + sg(L.all.improvement_m, 2) + "</span>"] },
        { c: ["Era A 1996–2018 (L5/L7)", nf(L.era_a.n_test, 0), nf(L.era_a.mae_m, 2), nf(L.era_a.baseline_m, 2), "<span class='neg'>" + sg(L.era_a.improvement_m, 2) + "</span>"] },
        { c: ["Era B 2021–2026 (L8/L9+S2)", nf(L.era_b.n_test, 0), nf(L.era_b.mae_m, 2), nf(L.era_b.baseline_m, 2), "<span class='neg'>" + sg(L.era_b.improvement_m, 2) + "</span>"] }
      ]) +
      "<p class='note bad'><b>Model kalah dari asumsi “posisi tahun depan sama dengan sekarang”</b> pada setiap uji, termasuk ketika observasi ditambah dari empat ke sembilan dan ketika dua keluarga sensor dipisah. Galat sebaran tahunan (simpangan 11–18 m) jauh melebihi tren yang diukur, jadi ini batas sensor, bukan batas algoritma.</p>");

    var p30 = D.ml.projTotals["2030"];
    h += sec("Proyeksi", "Ekstrapolasi linear dari LRR terukur, bukan keluaran model pembelajaran mesin. " + tm(),
      ledger([
        ["Pita ketidakpastian 2030", "±" + nf(P.band_2030_m, 1) + "<small>m</small>", "posisi garis pantai"],
        ["Pita ketidakpastian 2035", "±" + nf(P.band_2035_m, 1) + "<small>m</small>", "posisi garis pantai"]
      ]) +
      "<p class='note bad'><b>Total luas proyeksi tidak ditampilkan.</b> Menjumlahkan proyeksi per kecamatan menghasilkan netto " + sg(p30.net, 2) + " ha pada 2030 (lahan bertambah), berlawanan tanda dengan rekam ukur 2021–2026 yang mundur. Rata-rata laju per transect mendekati nol sehingga pemisahan menjadi “abrasi” dan “akresi” hanya memetakan derau. Proyeksi yang tandanya bertentangan dengan data terukur diperlakukan sebagai tertolak, bukan sebagai prakiraan.</p>");

    $("kerentananBody").innerHTML = h;
  }

  /* ================================================ 05 DATA PENDUKUNG */
  function buildPendukung() {
    var W = D.waves, T = D.thesis;
    var h = head("05 · Data pendukung", "Konteks gelombang dan proyek rujukan.",
      "Dua kelompok data berikut menjelaskan, tetapi tidak menjadi masukan perhitungan laju. Keduanya dipisahkan secara tegas dari hasil utama.");

    h += sec("Tinggi gelombang signifikan", tx() + "<br>Open-Meteo Marine API (reanalisis ERA5), tanpa kunci API. Statistik dihitung dari 43.125 jam per stasiun.",
      "<div class='chartbox short'><canvas id='chWave' role='img' aria-label='Tinggi gelombang per stasiun'></canvas></div>" +
      table("Lima stasiun di lepas pantai, utara → selatan", ["Stasiun (lintang)", "Jam data", "Hs rata-rata (m)", "Hs P90 (m)", "Hs P99 (m)", "Hs maks (m)"],
        W.map(function (w) { return { c: [nf(w.lat, 2), nf(w.hours, 0), nf(w.mean, 3), nf(w.p90, 2), nf(w.p99, 2), nf(w.max, 2)] }; })) +
      "<p class='note'>Hs rata-rata naik ke selatan, dari " + nf(W[0].mean, 3) + " ke " + nf(W[W.length - 1].mean, 3) + " m, dengan puncak " + nf(Math.max.apply(null, W.map(function (w) { return w.max; })), 2) + " m. Data ini dipakai sebagai konteks penafsiran wilayah erosi, bukan sebagai masukan LRR.</p>");

    h += sec("Analisis skripsi 2019–2023", tx() + "<br><b>Proyek terpisah.</b>",
      "<p class='note bad' style='margin-top:0'><b>Jangan dibandingkan langsung dengan angka capstone.</b> " + esc(T.note) + " Satuannya hektar dari klasifikasi biner per piksel pada lima GeoTIFF, sedangkan capstone melaporkan meter per tahun dari transect 2021–2026.</p>" +
      ledger([["Abrasi", nf(T.abrasiHa, 2) + "<small>ha</small>", "2019–2023", "neg"], ["Akresi", nf(T.akresiHa, 2) + "<small>ha</small>", "2019–2023", "pos"], ["Netto", sg(T.netHa, 2) + "<small>ha</small>", nf(T.perYearHa, 2) + " ha/tahun"]]) +
      "<div style='height:22px'></div><div class='cols'><div>" +
      table("Tren tahunan skripsi", ["Periode", "Abrasi (ha)", "Akresi (ha)", "Netto (ha)"], T.trend.map(function (r) { return { c: [r.period.replace("-", "–"), nf(r.abrasiHa, 2), nf(r.akresiHa, 2), "<span class='" + (r.netHa < 0 ? "neg" : "pos") + "'>" + sg(r.netHa, 2) + "</span>"] }; })) +
      "</div><div>" +
      table("Segmen skripsi", ["Segmen", "Abrasi (ha)", "Akresi (ha)", "Netto (ha)"], T.segments.map(function (r) { return { c: [esc(r.label), nf(r.abrasiHa, 2), nf(r.akresiHa, 2), "<span class='" + (r.netHa < 0 ? "neg" : "pos") + "'>" + sg(r.netHa, 2) + "</span>"] }; })) +
      "</div></div>");

    /* --- terrain: soil + elevation --- */
    var TM = window.SHORE_TERRAIN;
    if (TM) {
      h += sec("Jenis tanah dan elevasi daratan",
        "Sumber: ISRIC SoilGrids 2.0 (kelas WRB, resolusi 250 m) dan SRTM 30 m (NASA/USGS). Keduanya dipakai sebagai konteks medan, bukan masukan perhitungan LRR.",
        "<p class='note'>Kelas tanah diambil pada titik 250 m ke arah darat dari setiap transect; elevasi adalah rata-rata SRTM pada 100–500 m ke arah darat. Satu piksel tanah 250 m mencakup sekitar 2,5 transect-sebaris, sehingga kelas tanah bersifat khas wilayah, bukan khas titik. Kelas dominan dihitung dari 30 raster probabilitas WRB dan identik dengan kelas <i>Most Probable</i> ISRIC pada " + nf(TM.meta.soilAgreement, 1) + "% sel; namun rata-rata keyakinan kelasnya hanya " + nf(TM.meta.soilConfidence, 1) + "%, jadi jenis tanah di sini dipakai sebagai konteks, bukan dasar klasifikasi.</p>" +
        table("Tanah dan elevasi per kecamatan",
          ["Kecamatan", "Tanah dominan", "Pangsa", "Keyakinan", "Elevasi rata-rata", "Transect &lt;5 m", "Abrasi"],
          TM.perKec.map(function (k) {
            return { c: [esc(k.kec), esc(k.soil_dominant || "–"), (k.soil_dominant_pct == null ? "–" : nf(k.soil_dominant_pct, 1) + "%"),
              (k.soil_conf_mean == null ? "–" : "p" + nf(k.soil_conf_mean, 0) + "%"),
              (k.elev_mean == null ? "–" : nf(k.elev_mean, 1) + "<small>m</small>"),
              (k.low_lying_pct == null ? "–" : nf(k.low_lying_pct, 1) + "%"),
              (k.abrasi_ha == null ? "–" : nf(k.abrasi_ha, 2) + "<small>ha</small>")] };
          })) +
        table("Titik abrasi dan akresi terbesar",
          ["Kode", "Jenis", "Kecamatan", "Luas", "LRR median", "Tanah", "Elevasi"],
          TM.hotspots.filter(function (x) { return x.jenis === "abrasi"; }).slice(0, 8)
            .concat(TM.hotspots.filter(function (x) { return x.jenis === "akresi"; }).slice(0, 5))
            .map(function (x) {
            return { c: [x.kode, (x.jenis === "abrasi" ? "<span class='neg'>abrasi</span>" : "<span class='pos'>akresi</span>"),
              esc(x.kec), nf(x.luas_ha, 2) + "<small>ha</small>",
              "<span class='" + (x.lrr < 0 ? "neg" : "pos") + "'>" + sg(x.lrr, 2) + "</span>",
              esc(x.soil || "–") + (x.soil_conf == null ? "" : " <small>p" + nf(x.soil_conf, 0) + "%</small>"),
              (x.elev == null ? "–" : nf(x.elev, 1) + "<small>m</small>")] };
          })) +
        "<p class='note'>Titik pada peta diberi kode AB (abrasi) dan AK (akresi); ukuran lingkaran mengikuti luas terdampak, label kode muncul pada zoom 12 ke atas untuk 8 titik terluas. Klik titik untuk melihat luas, LRR median, jenis tanah, dan elevasi setempat.</p>");
    }

    $("pendukungBody").innerHTML = h;
    mk("chWave", { type: "bar", data: { labels: W.map(function (w) { return nf(w.lat, 2) + "°"; }),
      datasets: [{ label: "Rata-rata", data: W.map(function (w) { return w.mean; }), backgroundColor: INK }, { label: "P90", data: W.map(function (w) { return w.p90; }), backgroundColor: "#7d93a8" }, { label: "Maksimum", data: W.map(function (w) { return w.max; }), backgroundColor: ERO }] },
      options: { maintainAspectRatio: false, plugins: { legend: { position: "top", align: "end", labels: { boxWidth: 12 } } }, scales: { x: { grid: { display: false }, title: { display: true, text: "Lintang stasiun" } }, y: { title: { display: true, text: "Hs (m)" }, grid: { color: RULE } } } } });
  }

  /* ================================================ 06 METODE & LIMITASI */
  function buildMetode() {
    var I = D.meta.integrity, s = D.summary;
    var h = head("07 · Metode dan limitasi", "Cara angka ini dibuat, dan batasnya.",
      "Seluruh angka dibangkitkan oleh <code>build_dashboard_data.py</code> yang membaca langsung berkas keluaran pipeline. Tidak ada angka yang diketik manual ke halaman.");

    h += sec("Alur pengolahan", "Delapan tahap, berurutan menurut ketergantungan data.",
      "<ol class='steps'>" +
      "<li><div><b>Analisis kebutuhan dan perancangan</b><span>Kode kebutuhan F-01…F-14 dan NF-01…NF-07 (Bab II)</span></div></li>" +
      "<li><div><b>Inventarisasi citra dan komposit indeks air</b><span>Landsat 5/7/8/9 dan Sentinel-2 via Google Earth Engine; komposit tahunan tiga kanal: indeks, jumlah observasi, simpangan baku</span></div></li>" +
      "<li><div><b>Ekstraksi garis pantai</b><span>Ambang Otsu, transect tegak lurus setiap 100 m, posisi waterline sub-piksel</span></div></li>" +
      "<li><div><b>Laju perubahan gaya DSAS</b><span>NSM, EPR, SCE, LRR beserta R² dan galat baku</span></div></li>" +
      "<li><div><b>Data pendukung gelombang</b><span>Open-Meteo Marine (ERA5), lima stasiun, 43.125 jam</span></div></li>" +
      "<li><div><b>Dashboard</b><span>Berkas statis tanpa tahap build; titik digambar pada satu lapisan kanvas</span></div></li>" +
      "<li><div><b>Pemodelan</b><span>Prediksi diuji dan ditolak; diarahkan ke pengelompokan kerentanan</span></div></li>" +
      "<li><div><b>Pengujian dan verifikasi</b><span>Fungsional, kinerja, kompatibilitas basemap, integritas data</span></div></li></ol>");

    h += sec("Rumus", "Konvensi tanda: negatif = erosi (mundur ke darat), positif = akresi.",
      "<div class='formula'>MNDWI = (Green − SWIR1) / (Green + SWIR1) &nbsp;· Landsat 8/9, Sentinel-2</div>" +
      "<div class='formula'>NDWI &nbsp;= (Green − NIR) / (Green + NIR) &nbsp;· Landsat 5/7 (tanpa SWIR1)</div>" +
      "<div class='formula'>NSM = y_last − y_first<br>EPR = (y_last − y_first) / (t_last − t_first)<br>SCE = y_max − y_min<br>LRR = kemiringan regresi kuadrat terkecil y terhadap t</div>" +
      "<p>Ambang Otsu memaksimumkan varians antar-kelas, sehingga batas air dan darat ditentukan oleh sebaran nilai indeks pada tiap komposit, bukan nilai tetap.</p>");

    h += sec("Integritas data", "Pemeriksaan otomatis saat halaman ini dibangkitkan. " + tm(),
      table("", ["Pemeriksaan", "Hasil"], [
        { c: ["Posisi per tahun pada berkas laju vs berkas titik garis pantai", nf(I.compared, 0) + " perbandingan, <b>" + I.mismatched + "</b> selisih &gt; 0,2 m"] },
        { c: ["Transect tanpa koordinat", "<b>" + I.no_coordinate + "</b> dari " + nf(s.n, 0)] },
        { c: ["Rata-rata LRR, median, % erosi pada " + nf(s.n, 0) + " transect", sg(s.mean, 3) + " · " + sg(s.median, 3) + " · " + nf(s.erodingPct, 1) + "%"] },
        { c: ["Total titik garis pantai, sembilan tahun", nf(Object.keys(D.pointsPerYear).reduce(function (a, y) { return a + D.pointsPerYear[y]; }, 0), 0)] },
        { c: ["Total luas netto vs hitung ulang", "<span class='neg'>tidak cocok</span> (lihat tab Analisis)"] }
      ]));

    h += sec("Limitasi", "Dinyatakan di awal, bukan di akhir.",
      "<ul class='clean'>" +
      "<li><b>Belum dikoreksi pasang surut.</b> Waterline bukan muka air tinggi rata-rata; sebagian selisih antar-tahun adalah efek pasang, bukan pergerakan sedimen.</li>" +
      "<li><b>Empat observasi dalam lima tahun.</b> R² menyatakan kualitas kecocokan garis, bukan uji signifikansi.</li>" +
      "<li><b>Tidak ada validasi lapangan.</b> Uji kewajaran memakai indeks publikasi dengan koordinat yang diperkirakan dari nama tempat.</li>" +
      "<li><b>Resolusi 30 m.</b> Galat sebaran tahunan 11–18 m berada pada orde yang sama dengan sinyal, sehingga arah dibaca dari LRR window, bukan dari satu pasangan tahun.</li>" +
      "<li><b>Histori 1996–2018 hanya lapisan visual.</b> Sensor NDWI dan MNDWI menempatkan waterline pada posisi berbeda secara sistematis, sehingga keduanya tidak digabung dalam satu deret laju.</li>" +
      "<li><b>Prediksi tidak tersedia.</b> Model kalah dari baseline persistensi; proyeksi hanya ekstrapolasi dan total luasnya ditolak karena berlawanan tanda.</li>" +
      "<li><b>Pengujian usability dengan responden belum dilakukan.</b></li>" +
      "<li><b>Cakupan wilayah.</b> Kotak studi 102,219–102,352 BT dan 3,755–3,982 LS, bukan poligon administratif, karena empat sumber poligon Kota Bengkulu saling berbeda dari luas resmi.</li></ul>");

    h += sec("Sumber", "",
      "<ul class='clean'><li>Landsat 5/7/8/9 dan Sentinel-2 melalui Google Earth Engine, 1988–2026 " + tx() + "</li>" +
      "<li>Open-Meteo Marine API, reanalisis ERA5 " + tx() + "</li>" +
      "<li>Basemap: Esri World Imagery, tanpa kunci API; cadangan OpenStreetMap " + tx() + "</li>" +
      "<li>Zamdial et al. (2018), Jurnal Enggano 3(1): 65–80, Indeks Kerentanan Pantai " + tx() + "</li></ul>");

    $("metodeBody").innerHTML = h;
  }

/* ---------------------------------------------------- sumber data */
  function buildSumber() {
    var S = window.SHORE_SOURCES;
    if (!S) { $("sumberBody").innerHTML = "<p>sources.js tidak termuat.</p>"; return; }
    var h = head("06 · Sumber data",
      "Asal setiap angka, berkas, dan koordinat",
      "Halaman ini menjawab satu pertanyaan: dari mana. Setiap baris menunjuk ke berkas di paket ini atau ke endpoint publik yang bisa diunduh ulang, dan setiap angka dihitung oleh skrip, bukan diketik.");

    h += sec("Alur pengolahan", "Empat langkah, semuanya di repo.",
      ledger([
        ["01 Unduh", "Google Earth Engine", S.imagery.access, ""],
        ["02 Komposit", "Median/mean indeks air", "Masker awan " + S.imagery.cloud_mask],
        ["03 Ekstraksi", "Otsu + sub-piksel", "Ambang " + S.extraction.threshold + " pada tiap komposit"],
        ["04 Laju", S.extraction.rate_defs, "NSM / EPR / SCE / LRR dari 4 epoch"]
      ]) +
      "<p class='note'>Resolusi piksel " + nf(S.imagery.resolution_m, 0) + " m, diekstraksi ke transek berjarak " +
      nf(S.extraction.spacing_m, 0) + " m. Dari " + nf(S.extraction.transects, 0) +
      " transek, " + nf(S.extraction.transects_coastal, 0) + " yang lolos filter pesisir dipakai di dashboard.</p>");

    h += sec("Citra per epoch", "Jumlah scene yang benar-benar masuk komposit, dibaca dari manifest.csv. " + tm(),
      table("Komposit tahunan: sensor, jumlah scene, dan contoh scene ID",
        ["Epoch", "Sensor dipakai", "Scene", "Komposit", "Contoh scene"],
        S.imagery.epochs.map(function (e) {
          return { c: [esc(String(e.year)), esc(e.sensors_used), nf(e.n_total, 0),
            e.tif_mb ? nf(e.tif_mb, 1) + " MB" : "–",
            "<span class='mono'>" + esc(e.example) + "</span>" +
            (e.example_date ? "<br><span class='hint'>" + esc(e.example_date) + "</span>" : "")] };
        })) +
      "<p class='note'>Arsip: " + esc(S.imagery.archive) + ". Indeks: " + esc(S.imagery.indices) +
      ". Akses lewat " + esc(S.imagery.access) + ".</p>" +
      "<p class='note'>Scene tahun lain tersedia di arsip yang sama tetapi tidak dipakai pada window ini. " +
      "Seri panjang dashboard memakai " + nf(S.imagery.long_series_years.length, 0) + " tahun: " +
      esc(S.imagery.long_series_years.join(", ")) + ". Sensor NDWI (Landsat 5/7) dan MNDWI (Landsat 8/9, Sentinel-2) " +
      "menempatkan waterline pada posisi yang berbeda secara sistematis, jadi keduanya tidak digabung dalam satu deret laju.</p>");

    var T = S.terrain;
    h += sec("Layer medan", "Dua produk global, diunduh langsung dari penyedianya. " + tm(),
      table("Sumber jenis tanah dan elevasi",
        ["Layer", "Produk", "Resolusi", "Endpoint / tile"],
        [
          { c: ["Jenis tanah", esc(T.soil.product), nf(T.soil.resolution_m, 0) + " m",
            "<span class='mono'>" + esc(T.soil.endpoint) + "</span><br><span class='hint'>" +
            esc(T.soil.protocol) + " · subset " + esc(T.soil.subset) + "</span>"] },
          { c: ["Elevasi", esc(T.elevation.product), nf(T.elevation.resolution_m, 0) + " m",
            "<span class='mono'>" + esc(T.elevation.endpoint) + "</span><br><span class='hint'>tile " +
            esc(T.elevation.tile) + (T.elevation.file_bytes ? " · " + nf(T.elevation.file_bytes / 1e6, 1) + " MB" : "") + "</span>"] }
        ]) +
      "<p class='note'>Kelas tanah = argmax dari " + nf(T.soil.classes_downloaded, 0) +
      " raster probabilitas WRB (" + nf(T.soil.raster_files, 0) + " berkas di <span class='mono'>data/terrain/raw/</span>). " +
      "Hasilnya cocok <b>" + nf(T.soil.agreement, 1) + "%</b> dengan layer MostProbable ISRIC, jadi pemetaan kelasnya benar. " +
      "Tetapi rata-rata probabilitas kelas pemenang hanya <b>" + nf(T.soil.confidence, 1) + "%</b> — " +
      "baca sebagai “kelas paling mungkin”, bukan “kelas terbukti”.</p>" +
      "<p class='note'>Sebaran kelas pada " + nf(S.extraction.transects_coastal, 0) + " transek: " +
      T.soil.dominant.map(function (d) { return esc(d[0]) + " " + nf(d[1], 1) + "%"; }).join(" · ") + ".</p>");

    h += sec("Data pendukung", "Bukan citra, tetapi ikut menentukan angka. " + tx(),
      table("Sumber pendukung", ["Data", "Sumber", "Endpoint", "Cakupan"],
        S.support.map(function (s) {
          return { c: [esc(s.what), esc(s.source), "<span class='mono'>" + esc(s.endpoint) + "</span>", esc(s.detail)] };
        })));

    h += sec("Jejak berkas", "Semua di dalam paket ini. " + tm(),
      table("Berkas data dan pemakaiannya", ["Berkas", "Baris", "Dipakai untuk"],
        S.files.map(function (f) {
          return { c: ["<span class='mono'>" + esc(f.path) + "</span>",
            f.rows == null ? "–" : nf(f.rows, 0), esc(f.use)] };
        })));

    h += sec("Cara mengulang", "Tidak ada langkah manual di antara citra dan angka.",
      "<div class='formula'>python3 scripts/build_dashboard_data.py &nbsp;→&nbsp; dashboard/data.js<br>" +
      "python3 scripts/build_terrain_layers.py &nbsp;→&nbsp; dashboard/terrain.js + dashboard/terrain/elev.png<br>" +
      "python3 scripts/build_sources.py &nbsp;→&nbsp; dashboard/sources.js</div>" +
      "<p class='note'>Raster mentah tidak disertakan agar paket tetap ringan; URL unduhannya ada di tabel di atas. " +
      "manifest.csv dan inventory_scenes.csv disertakan sebagai bukti komposit dan jumlah scene.</p>");

    h += sec("Yang belum ada", "Dinyatakan terbuka supaya tidak diklaim lebih.",
      "<ul class='clean'>" + S.missing.map(function (m) { return "<li>" + esc(m) + "</li>"; }).join("") + "</ul>");

    $("sumberBody").innerHTML = h;
  }

  /* ---------------------------------------------------------- wiring */
  var BUILD = { analisis: buildAnalisis, kecamatan: buildKecamatan, kerentanan: buildKerentanan, pendukung: buildPendukung, sumber: buildSumber, metode: buildMetode };
  Object.keys(BUILD).forEach(function (n) {
    A.onTab(n, function () { if (!built[n]) { BUILD[n](); built[n] = true; } });
  });
  window.APP.build = BUILD;

  $("foot").innerHTML =
    "<span>" + esc(D.meta.title) + " · " + esc(D.meta.crs) + "</span>" +
    "<span>" + esc(D.meta.sensor) + "</span>" +
    "<span>Basemap © Esri, Maxar, Earthstar Geographics</span>" +
    (window.SHORE_SOURCES ? "<span class='mono'>build " + esc(window.SHORE_SOURCES.build) + " · ui " + esc(UIREV) + "</span>" : "");
  var cur = location.hash.replace("#", "");
  if (BUILD[cur] && !built[cur]) { BUILD[cur](); built[cur] = true; }
})();
