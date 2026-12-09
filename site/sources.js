window.SHORE_SOURCES = {
 "generated": "2026-11-08",
 "build": "2026-11-08 12:24 UTC",
 "imagery": {
  "archive": "Landsat Collection 2 Level-2 (USGS) + Sentinel-2 MSIL2A (ESA/Copernicus)",
  "access": "Google Earth Engine, project core-craft-509312-m6",
  "indices": "MNDWI (L8/L9/S2), NDWI (L5/L7)",
  "resolution_m": 30,
  "cloud_mask": "QA_PIXEL (Landsat), QA60 (Sentinel-2)",
  "epochs": [
   {
    "year": 2021,
    "sensors": {
     "L8": 62,
     "L9": 7,
     "L7": 56,
     "S2": 292
    },
    "scenes": 0,
    "example": "LC08_L2SP_126062_20210726_20210804_02_T1",
    "example_date": "2021-07-26",
    "used": [
     "L8",
     "L9",
     "S2"
    ],
    "sensors_used": "L8 + L9 + S2",
    "available_only": {
     "L7": 56
    },
    "n_total": 361,
    "tif_mb": 18.0
   },
   {
    "year": 2023,
    "sensors": {
     "L8": 60,
     "L9": 59,
     "L7": 20,
     "S2": 293
    },
    "scenes": 0,
    "example": "LC08_L2SP_125063_20230927_20231003_02_T1",
    "example_date": "2023-09-27",
    "used": [
     "L8",
     "L9",
     "S2"
    ],
    "sensors_used": "L8 + L9 + S2",
    "available_only": {
     "L7": 20
    },
    "n_total": 412,
    "tif_mb": 18.0
   },
   {
    "year": 2024,
    "sensors": {
     "L8": 55,
     "L9": 60,
     "S2": 292
    },
    "scenes": 0,
    "example": "LC08_L2SP_125063_20240727_20240801_02_T1",
    "example_date": "2024-07-27",
    "used": [
     "L8",
     "L9",
     "S2"
    ],
    "sensors_used": "L8 + L9 + S2",
    "available_only": {},
    "n_total": 407,
    "tif_mb": 18.0
   },
   {
    "year": 2025,
    "sensors": {
     "S2": 344
    },
    "scenes": 0,
    "example": "S2C_47MRS_20250718_0_L2A",
    "example_date": "2025-07-18",
    "used": [
     "S2"
    ],
    "sensors_used": "S2 saja (COG AWS)",
    "available_only": {
     "L8": 0,
     "L9": 0
    },
    "n_total": 344,
    "tif_mb": 11.8,
    "note": "119 scene dipakai setelah saringan tutupan awan 60% dan masking SCL; GEE tidak dipakai karena service account sudah tidak ada"
   },
   {
    "year": 2026,
    "sensors": {
     "L8": 45,
     "L9": 43,
     "S2": 249
    },
    "scenes": 0,
    "example": "LC08_L2SP_126063_20260318_20260328_02_T1",
    "example_date": "2026-03-18",
    "used": [
     "L8",
     "L9",
     "S2"
    ],
    "sensors_used": "L8 + L9 + S2",
    "available_only": {},
    "n_total": 337,
    "tif_mb": 18.0
   }
  ],
  "long_series_years": [
   "1996",
   "2001",
   "2006",
   "2010",
   "2018",
   "2021",
   "2023",
   "2024",
   "2025",
   "2026"
  ]
 },
 "extraction": {
  "threshold": "Otsu per komposit",
  "subpixel": "interpolasi linear nilai indeks pada transisi air-darat",
  "transects": 2240,
  "transects_coastal": 1147,
  "spacing_m": 100,
  "rate_defs": "NSM, EPR, SCE, LRR, WLR (definisi DSAS, dihitung di repo)"
 },
 "terrain": {
  "soil": {
   "product": "ISRIC SoilGrids 2.0, WRB",
   "endpoint": "https://maps.isric.org/mapserv?map=/map/wrb.map",
   "protocol": "WCS 2.0.1 GetCoverage, EPSG:4326",
   "resolution_m": 250,
   "subset": "long(102.219,102.352), lat(-3.982,-3.755)",
   "classes_downloaded": 30,
   "raster_files": 48,
   "dominant": [
    [
     "Histosols",
     98.5
    ],
    [
     "Gleysols",
     1.2
    ],
    [
     "Cambisols",
     0.2
    ],
    [
     "Fluvisols",
     0.1
    ]
   ],
   "agreement": 100.0,
   "confidence": 21.5
  },
  "elevation": {
   "product": "SRTM 1 arc-second (NASA/USGS)",
   "tile": "S04E102",
   "endpoint": "https://s3.amazonaws.com/elevation-tiles-prod/skadi/S04/S04E102.hgt.gz",
   "resolution_m": 30,
   "file_bytes": 13578602
  }
 },
 "support": [
  {
   "what": "Gelombang (Hs)",
   "source": "Open-Meteo Marine API, reanalisis ERA5",
   "endpoint": "https://marine-api.open-meteo.com/v1/marine",
   "detail": "5 stasiun, 43.125 jam"
  },
  {
   "what": "Batas administrasi",
   "source": "OpenStreetMap",
   "endpoint": "https://www.openstreetmap.org",
   "detail": "dipakai untuk cek nama kecamatan, bukan untuk klip luas"
  },
  {
   "what": "Basemap",
   "source": "Esri World Imagery",
   "endpoint": "https://server.arcgisonline.com",
   "detail": "tanpa kunci API"
  }
 ],
 "files": [
  {
   "path": "data/shoreline_points.csv",
   "rows": 19900,
   "use": "posisi garis pantai per transek per tahun"
  },
  {
   "path": "data/kotabengkulu_rates_5yr_segmented.csv",
   "rows": 1147,
   "use": "LRR, NSM, EPR, SCE, r2 per transek"
  },
  {
   "path": "data/area_change.json",
   "rows": null,
   "use": "luas sapuan abrasi/akresi per kecamatan"
  },
  {
   "path": "data/kotabengkulu_transects_5yr.gpkg",
   "rows": null,
   "use": "geometri transek, EPSG:32730"
  },
  {
   "path": "data/wave_summary.csv",
   "rows": 5,
   "use": "statistik Hs per stasiun"
  },
  {
   "path": "dashboard/terrain.js",
   "rows": 1147,
   "use": "tanah, elevasi, hotspot per transek"
  },
  {
   "path": "data/composites/manifest.csv",
   "rows": 11,
   "use": "bukti komposit per tahun + jumlah scene"
  },
  {
   "path": "data/inventory_scenes.csv",
   "rows": 78,
   "use": "sensor dan jumlah scene per tahun"
  }
 ],
 "missing": [
  "Validasi lapangan (RTK GPS / drone) belum ada.",
  "Koreksi pasang surut belum diterapkan: waterline bukan MHW.",
  "Peta tanah nasional skala besar (BBSDLP 1:50k) tidak dipakai.",
  "Tidak ada data batimetri atau sedimen transport terukur."
 ]
};
