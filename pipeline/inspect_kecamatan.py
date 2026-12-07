"""Inspect the generated dashboard data: how is a transect's kecamatan stored?

The complaint: picking a kecamatan should leave only that kecamatan's markers,
but markers from elsewhere stay visible. So what field actually identifies a
transect's kecamatan - a lat band, or a name?
"""
import json
from collections import Counter
from pathlib import Path

s = Path("/home/ubuntu/bengkulu_shoreline/nextapp/lib/data.generated.ts").read_text()
marker = "DashboardData = "
i = s.index(marker) + len(marker)
body = s[i:].strip().rstrip(";")
data = json.loads(body)

print("top-level keys:", sorted(data.keys()))

kec = data.get("kecamatan") or []
print(f"\n--- kecamatan ({len(kec)}) ---")
for k in kec:
    print("  ", {kk: k[kk] for kk in k if kk not in ("line", "polygon")})

pc = data.get("periodChange") or {}
tr = pc.get("transects") or []
print(f"\n--- periodChange.transects ({len(tr)}) ---")
if tr:
    print("  fields:", sorted(tr[0].keys()))
    print("  contoh:", {k: v for k, v in list(tr[0].items())[:7]})
    named = sum(1 for t in tr if t.get("kecamatan"))
    print(f"  punya nama kecamatan: {named} / {len(tr)}")
    c = Counter(str(t.get("kecamatan")) for t in tr)
    for name, n in c.most_common():
        print(f"    {name:26s} {n}")

print("\n--- per_period_kecamatan ---")
for per, rows in (pc.get("per_period_kecamatan") or {}).items():
    print(f"  {per}: {len(rows)} baris")
    for r in rows[:2]:
        print("    ", {kk: r[kk] for kk in list(r)[:5]})
