# Shoreline dashboard admin

Flask app that serves the static dashboard and exposes a write-protected
`/admin` panel for the Kota Bengkulu shoreline dataset.

## Run

```
DASH_DIR=/home/ubuntu/bengkulu_shoreline/dashboard_final \
ADMIN_PORT=8088 \
/home/ubuntu/bengkulu_shoreline/.venv-admin/bin/python \
  /home/ubuntu/bengkulu_shoreline/admin/app.py
```

Production runs under `capstone-admin.service` (port 8088, the Cloudflare
tunnel `capstone-dashboard-tunnel.service` points at it).

## Auth

- Password: `~/.bengkulu-admin-pass` (mode 600)
- Session secret: `~/.bengkulu-admin-secret` (mode 600)
- 5 failed logins per minute per IP triggers a 60 s lockout

## Data flow

`dashboard_final/data.json` is the source of truth; `data.js`
(`window.SHORE_DATA = ...`) is regenerated on every write. Both are written
to a temp file and swapped with `os.replace`, so a crash never leaves a
half-written file.

## Operations

- **Add year** — upload a GeoJSON LineString/MultiLineString in EPSG:4326.
  Transects come from `data/vector/kota5/kotabengkulu_transects_5yr.gpkg`,
  working CRS is EPSG:32730, and `dist_m = transect.project(point) - 500`.
  Points are matched to the most recent known year and hits further than
  150 m from it are rejected as outliers.
- **Edit transect** — change `ys`, `lat`, `lon`, or `kec`; LRR, EPR, NSM,
  SCE, r2, SE and period deltas are recomputed.
- **Delete year / recompute / restore** — available from the UI.

## Safety

- Every write snapshots `data.json` + `data.js` into `admin/backups/<ts>-<tag>/`.
- Audit trail: `admin/audit.log` (JSONL).
- Rollback: restore the snapshot from the UI, or copy it back by hand:
  `cp admin/backups/<ts>/data.json dashboard_final/data.json`

## Validation

Re-uploading the 2026 shoreline rebuilt from the stored intersection points
reproduced the existing `ys` with a median error of 0.000 m and p95 of
0.8 m (the residual comes from chord approximation between points, not from
the projection).