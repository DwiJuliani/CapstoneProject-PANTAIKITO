"""Add the vulnerability zonation to the dashboard data module.

Reads zones_clean.json and validation_clean.json, and writes a `vulnerability`
block into nextapp/lib/data.generated.ts so the dashboard can render a zone map
and a validation card without a separate fetch.
"""
import json
import re
from pathlib import Path

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
GEN = ROOT / "nextapp/lib/data.generated.ts"
ZONES = ROOT / "data/ml/zones_clean.json"
VALID = ROOT / "data/ml/validation_clean.json"
AUDIT = ROOT / "data/ml/river_mouth_check.json"
FILTER = ROOT / "data/ml/coastal_filter.json"

z = json.loads(ZONES.read_text())
v = json.loads(VALID.read_text())
a = json.loads(AUDIT.read_text())

s = GEN.read_text()
marker = "DashboardData = "
i = s.index(marker) + len(marker)
body = s[i:].strip().rstrip(";")
data = json.loads(body)

# per-transect zone, keyed by id as string (matching zone_of)
data["vulnerability"] = {
    "method": z["purpose"],
    "excludedBox": z["excluded_box"],
    "nExcluded": z["n_excluded"],
    "nCoastal": z["n_coastal"],
    "features": z["features"],
    "chosenK": z["chosen_k"],
    "silhouette": z["silhouette"],
    "kSearch": z["k_search"],
    "zones": z["zones"],
    "zoneByKecamatan": z["zone_by_kecamatan"],
    "zoneOf": z["zone_of"],
    "statsAll": z["stats_all"],
    "statsCoastal": z["stats_coastal"],
    "validation": v,
    "riverMouthCheck": a,
}

new = "// GENERATED FILE - do not edit by hand.\n"
new += ("// Produced by step42_zones_clean.py and step43_validate_clean.py from "
        "this project's\n// own pipeline output. Re-run the generators to refresh.\n")
new += 'import type { DashboardData } from "./types";\n\n'
new += "export const DATA: DashboardData = "
new += json.dumps(data, ensure_ascii=False, separators=(",", ":"))
new += ";\n"

GEN.write_text(new)
print(f"data.generated.ts: {len(new) / 1024:.0f} KB")
print(f"  vulnerability.zoneOf : {len(data['vulnerability']['zoneOf'])} transect")
print(f"  zona                 : {len(data['vulnerability']['zones'])}")
print(f"  validasi             : Spearman r = {v['spearman_r']}")

# extend the type definition
TYPES = ROOT / "nextapp/lib/types.ts"
t = TYPES.read_text()
if "Vulnerability" not in t:
    t = t.replace(
        "export interface DashboardData {",
        """export interface VulnZone {
  cluster: number;
  label: string;
  n: number;
  pct: number;
  median_lrr: number;
  mean_lrr: number;
  mean_sce: number;
  mean_r2: number;
  eroding_pct: number;
  p10_lrr: number;
  p90_lrr: number;
  severity: number;
}

export interface Vulnerability {
  method: string;
  excludedBox: { lat: [number, number]; lon: [number, number] };
  nExcluded: number;
  nCoastal: number;
  features: string[];
  chosenK: number;
  silhouette: number;
  kSearch: Record<string, { silhouette: number; shares: number[]; balanced: boolean }>;
  zones: VulnZone[];
  zoneByKecamatan: Record<string, Record<string, number>>;
  zoneOf: Record<string, { zone: number; label: string; sev: number }>;
  statsAll: Record<string, number>;
  statsCoastal: Record<string, number>;
  validation: Record<string, unknown>;
  riverMouthCheck: Record<string, unknown>;
}

export interface DashboardData {""")
    t = t.replace(
        "  thesis:",
        "  vulnerability: Vulnerability;\n  thesis:")
    TYPES.write_text(t)
    print("types.ts: interface Vulnerability ditambahkan")
else:
    print("types.ts: sudah ada")
