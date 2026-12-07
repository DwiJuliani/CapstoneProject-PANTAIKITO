"""Compare the kecamatan names in the two places they appear.

The legend counts went to zero after switching the filter from a latitude band
to a name match, so the two name sources must be compared byte for byte rather
than assumed equal.
"""
import json
from collections import Counter
from pathlib import Path

s = Path("/home/ubuntu/bengkulu_shoreline/nextapp/lib/data.generated.ts").read_text()
marker = "DashboardData = "
data = json.loads(s[s.index(marker) + len(marker) :].strip().rstrip(";"))

labels = [k["label"] for k in data["kecamatan"]]
ids = [k["id"] for k in data["kecamatan"]]
names = Counter(t.get("kecamatan") for t in data["periodChange"]["transects"])

print("label di DATA.kecamatan :")
for lab in labels:
    print(f"  {lab!r}")
print("\nnama di transects:")
for nm, n in names.most_common():
    print(f"  {nm!r}  n={n}")

print("\nperbandingan:")
for lab, kid in zip(labels, ids):
    hit = names.get(lab, 0)
    print(f"  id={kid:20s} label={lab!r:26s} cocok_transect={hit}")

print("\nid vs label cocok?", set(ids) == {n for n in names if n})
print("\nkarakter label (repr penuh):")
for lab in labels:
    print(f"  {lab} -> len={len(lab)} bytes={lab.encode('utf-8')!r}")
