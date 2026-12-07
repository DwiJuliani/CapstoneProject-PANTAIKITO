/* Terrain overlays: WRB soil classes + SRTM elevation + abrasion/accretion hotspots.
   Consumes window.SHORE_TERRAIN produced by build_terrain_layers.py. */
(function () {
  if (!window.SHORE_TERRAIN || !window.APP) return;
  var TM = window.SHORE_TERRAIN, APP = window.APP, map = APP.map;
  var esc = APP.esc, nf = APP.nf, sg = APP.sg;

  var terrainById = window.TERRAIN_INDEX = {};
  (TM.transectTerrain || []).forEach(function (r) { terrainById[r.id] = r; });

  /* ---------- soil polygons ---------- */
  var soilLayer = L.geoJSON(TM.soil, {
    style: function (f) {
      return { color: "#f3efe6", weight: 0.4, opacity: 0.35, fillColor: f.properties.color,
               fillOpacity: 0.42, interactive: true };
    },
    onEachFeature: function (f, lyr) {
      lyr.bindTooltip("<b>" + esc(f.properties.cls) + "</b>", { sticky: true, className: "tt" });
      lyr.bindPopup("<b>" + esc(f.properties.cls) + "</b><br><span style='color:#5d6b7a'>" +
        esc(f.properties.label) + "</span><br><span style='color:#5d6b7a'>Keyakinan kelas " +
        nf(f.properties.conf, 1) + "% · sel 250 m</span>");
    }
  });

  /* ---------- elevation raster ---------- */
  var elevLayer = L.imageOverlay(TM.elev.image, TM.elev.bounds, { opacity: 0.82, interactive: false });

  /* ---------- hotspots: pill labels at high zoom, dots at low zoom ---------- */
  var hotLayer = L.layerGroup();
  var ERO = "#c2412d", ACC = "#0f8a80";
  var hotIndex = {};
  function popupHtml(h) {
    return "<div style='min-width:215px'><div style='font:600 11px/1.2 monospace;letter-spacing:.08em;color:#5d6b7a'>" +
      h.kode + " · " + h.jenis.toUpperCase() + "</div>" +
      "<div style='font:600 16px/1.3 Georgia,serif;margin:2px 0 6px'>" + esc(h.kec) + "</div>" +
      "<table style='font:12px/1.6 sans-serif;border-collapse:collapse'>" +
      "<tr><td style='color:#5d6b7a;padding-right:10px'>Luas terdampak</td><td><b>" + nf(h.luas_ha, 2) + " ha</b></td></tr>" +
      "<tr><td style='color:#5d6b7a;padding-right:10px'>Median LRR</td><td><b>" + sg(h.lrr, 2) + " m/th</b></td></tr>" +
      "<tr><td style='color:#5d6b7a;padding-right:10px'>Jenis tanah</td><td><b>" + esc(h.soil || "–") +
      "</b>" + (h.soil_conf == null ? "" : " <span style='color:#5d6b7a;font-size:11px'>p" + nf(h.soil_conf, 0) + "%</span>") + "</td></tr>" +
      "<tr><td style='color:#5d6b7a;padding-right:10px'>Elevasi daratan</td><td><b>" +
      (h.elev == null ? "–" : nf(h.elev, 1) + " m") + "</b></td></tr>" +
      "<tr><td style='color:#5d6b7a;padding-right:10px'>Transect</td><td>" + h.id_min + "–" + h.id_max + " (" + h.n + ")</td></tr>" +
      "</table></div>";
  }
  var hotLabels = L.layerGroup();
  var topKode = {};
  TM.hotspots.slice().sort(function (a, b) { return b.luas_ha - a.luas_ha; })
    .slice(0, 8).forEach(function (h) { topKode[h.kode] = true; });
  var ordered = TM.hotspots.slice().sort(function (a, b) { return b.lat - a.lat; });
  ordered.forEach(function (h, oi) {
    h.__up = (oi % 2 === 0);
    hotIndex[h.kode] = h;
    var col = h.jenis === "abrasi" ? ERO : ACC;
    var tip = "<b>" + h.kode + "</b> " + h.jenis + " · " + nf(h.luas_ha, 2) + " ha";
    var dot = L.circleMarker([h.lat, h.lon], {
      radius: 6 + Math.min(9, Math.sqrt(h.luas_ha) * 2.2),
      color: "#fff", weight: 2.4, fillColor: col, fillOpacity: 0.95
    }).bindTooltip(tip, { direction: "top", offset: [0, -4], className: "tt" }).bindPopup(popupHtml(h), { maxWidth: 290 });
    hotLayer.addLayer(dot);
    var lab = L.marker([h.lat, h.lon], {
      interactive: true,
      icon: L.divIcon({
        className: "hot-pill " + (h.__up ? "up" : "dn"),
        html: "<span style='background:" + col + "'>" + h.kode + "</span>",
        iconSize: [1, 1], iconAnchor: [0, 0]
      })
    }).bindTooltip(tip, { direction: "top", offset: [0, -8], className: "tt" }).bindPopup(popupHtml(h), { maxWidth: 290 });
    if (topKode[h.kode]) hotLabels.addLayer(lab);
  });
  var ZOOM_LABEL = 12;
  var hotGroup = L.layerGroup();
  function syncHotspots() {
    var wantLabels = map.getZoom() >= ZOOM_LABEL && hotLabels.getLayers().length > 0;
    if (hotGroup._active === wantLabels) return;
    hotGroup.clearLayers();
    hotGroup.addLayer(hotLayer);
    if (wantLabels) hotGroup.addLayer(hotLabels);
    hotGroup._active = wantLabels;
  }
  map.on("zoomend", syncHotspots);

  /* ---------- layer control ---------- */
  var overlays = {
    "Jenis tanah (WRB 250 m)": soilLayer,
    "Elevasi daratan (SRTM 30 m)": elevLayer,
    "Titik abrasi & akresi": hotGroup
  };
  var ctl = L.control.layers(null, overlays, { position: "topright", collapsed: false }).addTo(map);
  soilLayer.addTo(map);
  hotGroup.addTo(map);
  syncHotspots();

  /* keep the two thematic rasters readable: when elevation is on, soil fades */
  function setSoilOpacity(v) {
    soilLayer.setStyle({ fillOpacity: v, opacity: Math.min(0.4, v + 0.05) });
  }
  map.on("overlayadd", function (e) {
    if (e.layer === elevLayer) { setSoilOpacity(0.12); syncLegend(); }
    if (e.layer === soilLayer && map.hasLayer(elevLayer)) setSoilOpacity(0.12);
    if (e.layer === soilLayer) syncLegend();
    if (e.layer === hotGroup) hotGroup.bringToFront();
  });
  map.on("overlayremove", function (e) {
    if (e.layer === elevLayer) { setSoilOpacity(0.42); syncLegend(); }
    if (e.layer === soilLayer) { setSoilOpacity(0.42); syncLegend(); }
  });

  /* ---------- swatch legend (bottom right) ---------- */
  var lg = L.control({ position: "bottomright" });
  lg.onAdd = function () {
    var d = L.DomUtil.create("div", "terrain-legend");
    var soil = TM.soilLegend.map(function (s) {
      return "<span><i style='background:" + s.color + "'></i>" + esc(s.cls) + "</span>";
    }).join("");
    var elev = TM.elev.labels.map(function (lab, i) {
      var cols = ["#f6f1e2", "#e9ddb4", "#d8c284", "#c09c5c", "#9e743f", "#76532b"];
      return "<span><i style='background:" + cols[i] + "'></i>" + lab + "</span>";
    }).join("");
    d.innerHTML =
      "<div data-lg='soil'><b>Jenis tanah</b><div class='sw-grid'>" + soil + "</div></div>" +
      "<div data-lg='elev'><b>Elevasi</b><div class='sw-grid'>" + elev + "</div></div>" +
      "<b>Titik</b><div class='sw-grid'><span><i style='background:" + ERO + ";border-radius:50%'></i>Abrasi</span>" +
      "<span><i style='background:" + ACC + ";border-radius:50%'></i>Akresi</span></div>";
    L.DomEvent.disableClickPropagation(d);
    return d;
  };
  lg.addTo(map);

  function syncLegend() {
    var soilOn = map.hasLayer(soilLayer), elevOn = map.hasLayer(elevLayer);
    Array.prototype.forEach.call(document.querySelectorAll(".terrain-legend"), function (el) {
      var a = el.querySelector("[data-lg='soil']"), b = el.querySelector("[data-lg='elev']");
      if (a) a.style.display = soilOn ? "" : "none";
      if (b) b.style.display = elevOn ? "" : "none";
    });
  }
  syncLegend();

  window.TERRAIN_READY = true;
})();