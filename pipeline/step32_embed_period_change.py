"""Add the per-period change data into the generated dashboard module."""
import json
import re
from pathlib import Path

ROOT = Path("/home/ubuntu/bengkulu_shoreline")
GEN = ROOT / "nextapp" / "lib" / "data.generated.ts"
TYPES = ROOT / "nextapp" / "lib" / "types.ts"
PC = ROOT / "data" / "vector" / "kota5" / "period_change.json"

s = GEN.read_text()
d = json.loads(re.search(r"export const DATA: DashboardData = (.+);", s, re.S).group(1))
pc = json.loads(PC.read_text())
d["periodChange"] = pc
head = s[: s.index("export const DATA: DashboardData = ")]
GEN.write_text(head + "export const DATA: DashboardData = " + json.dumps(d) + ";\n")
print(f"periodChange: {len(pc['transects'])} transect, {len(pc['periods'])} periode")
print(f"data.generated.ts: {GEN.stat().st_size / 1024:.0f} KB")

ts = TYPES.read_text()
if "periodChange" not in ts:
    ts = ts.replace(
        "  shorelines: Shoreline[];",
        """  shorelines: Shoreline[];
  periodChange: {
    periods: string[];
    observations: number[];
    transects: {
      id: number;
      lat: number;
      lon: number;
      kecamatan: string | null;
      changes: Record<string, number>;
    }[];
    per_period_kecamatan: Record<
      string,
      {
        kecamatan: string;
        n: number;
        mean_m: number;
        median_m: number;
        eroding_pct: number;
        max_ero_m: number;
        max_acc_m: number;
      }[]
    >;
  };""",
    )
    TYPES.write_text(ts)
    print("types.ts diperbarui")
else:
    print("types.ts sudah punya periodChange")
