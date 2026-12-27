"""Download Sketchfab models. Usage: python tools/fetch_sketchfab.py TOKEN_FILE name=model-uid [name=uid ...]

The token comes from https://sketchfab.com/settings/password. Never commit it.
"""
import json
import os
from pathlib import Path
import sys
from urllib.request import Request, urlopen

OUT = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
API = "https://api.sketchfab.com/v3/models/"


def main():
    token = Path(sys.argv[1]).read_text().strip()
    for name, uid in (arg.split("=", 1) for arg in sys.argv[2:]):
        info = json.load(urlopen(API + uid, timeout=30))
        if info["license"]["slug"] not in ("by", "cc0"):
            print("SKIPPED", name, info["license"]["label"])
            continue
        links = json.load(urlopen(Request(f"{API}{uid}/download", headers={"Authorization": "Token " + token}), timeout=30))
        folder = OUT / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.glb").write_bytes(urlopen(links["glb"]["url"], timeout=120).read())
        (folder / "source.json").write_text(json.dumps(dict(
            name=info["name"], author=info["user"]["username"], license=info["license"]["label"],
            licenseUrl=info["license"]["url"], url="https://sketchfab.com/3d-models/" + uid), indent=1))
        print("SAVED", name)


if __name__ == "__main__":
    main()
