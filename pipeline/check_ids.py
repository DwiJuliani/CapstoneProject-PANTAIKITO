"""Print exactly what the dropdown sends and what the data expects.

Legend counts are correct on first load (1082) and drop to zero as soon as the
dropdown changes, so the value coming out of the <select> must not match any
DATA.kecamatan[].id.
"""
import json
import re
from pathlib import Path

s = Path("/home/ubuntu/bengkulu_shoreline/nextapp/lib/data.generated.ts").read_text()
marker = "DashboardData = "
data = json.loads(s[s.index(marker) + len(marker) :].strip().rstrip(";"))

print("DATA.kecamatan[].id :")
for k in data["kecamatan"]:
    print(f"  id={k['id']!r}   label={k['label']!r}")

# what the toolbar renders into the <select>
tb = Path("/home/ubuntu/bengkulu_shoreline/nextapp/components/filter-toolbar.tsx").read_text()
print("\n--- filter-toolbar: bagian select kecamatan ---")
i = tb.find("SEGMENTS")
while i != -1:
    print(tb[max(0, i - 200) : i + 400])
    print("  ...")
    i = tb.find("SEGMENTS", i + 1)
    if i > len(tb):
        break

st = Path("/home/ubuntu/bengkulu_shoreline/nextapp/store/filters.ts").read_text()
print("\n--- store: SEGMENTS ---")
i = st.find("SEGMENTS")
print(st[i : i + 500])
