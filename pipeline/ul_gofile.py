"""Upload a file to gofile.io and print the download page URL.

Same pattern proven in the mangrove project: anonymous server assignment, then
a single multipart POST. No key, no account.
"""
import sys
from pathlib import Path

import requests


def upload(path: Path) -> str:
    srv = requests.get("https://api.gofile.io/servers", timeout=60).json()
    server = srv["data"]["servers"][0]["name"]
    with open(path, "rb") as fh:
        r = requests.post(
            f"https://{server}.gofile.io/contents/uploadfile",
            files={"file": (path.name, fh)},
            timeout=1800,
        )
    j = r.json()
    if j.get("status") != "ok":
        raise SystemExit(f"upload failed: {j}")
    d = j["data"]
    return d.get("downloadPage") or d.get("directLink", "")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        f = Path(p)
        mb = f.stat().st_size / 1e6
        print(f"uploading {f.name} ({mb:.1f} MB) ...")
        print("  ->", upload(f))
