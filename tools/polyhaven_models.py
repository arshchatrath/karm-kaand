"""Download CC0 Poly Haven models and surfaces for sets. Usage: python tools/polyhaven_models.py name[:1k|2k] [...]"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
from urllib.request import Request, urlopen

OUT = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets")) / "polyhaven"


def get(url):
    return urlopen(Request(url, headers={"User-Agent": "asset-fetch"}), timeout=60).read()


def fetch(arg):
    name, _, res = arg.partition(":")
    res = res or "1k"
    files = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    if "gltf" in files and not {"Displacement", "AO"} <= files.keys():
        main = files["gltf"][res]["gltf"]
        todo = {f"{name}.gltf": main["url"], **{k: v["url"] for k, v in main["include"].items()}}
    elif "Diffuse" in files:
        todo = {f"{name}_{c}.jpg": files[c][res]["jpg"]["url"] for c in ("Diffuse", "nor_gl", "Rough") if c in files}
    else:
        main = files["gltf"][res]["gltf"]
        todo = {f"{name}.gltf": main["url"], **{k: v["url"] for k, v in main["include"].items()}}
    for rel, url in todo.items():
        path = (folder / rel).resolve()
        if folder.resolve() not in path.parents:
            raise SystemExit(f"{name}: unsafe path {rel}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(get(url))
    info = json.loads(get(f"https://api.polyhaven.com/info/{name}"))
    (folder / "source.json").write_text(json.dumps(dict(
        name=info["name"], author=", ".join(info["authors"]), license="CC0 Public Domain",
        licenseUrl="https://creativecommons.org/publicdomain/zero/1.0/", url=f"https://polyhaven.com/a/{name}"), indent=1))
    return f"SAVED {name} {len(todo)} files"


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        for line in pool.map(fetch, sys.argv[1:]):
            print(line)
