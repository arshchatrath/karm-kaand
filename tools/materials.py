"""Acquire the classroom surfaces and record exact provenance."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
# name -> resolution of (Diffuse, nor_gl, Rough); None skips the channel
SURFACES = {
    "plywood": ("1k", "1k", "1k"),
    "granite_tile": ("2k", "2k", "1k"),
    "white_plaster_02": ("2k", "2k", "1k"),
    "white_rough_plaster": ("1k", None, None),
    "green_rough_planks": ("1k", "1k", "1k"),
}


def fetch(url: str) -> bytes:
    with urlopen(Request(url, headers={"User-Agent": "ProjectMargin/0.1"}), timeout=45) as response:
        return response.read()


def acquire(name: str) -> list[dict]:
    api = "https://api.polyhaven.com/"
    authors = json.loads(fetch(api + "info/" + name))["authors"]
    files = json.loads(fetch(api + "files/" + name))
    records = []
    for channel, res in zip(("Diffuse", "nor_gl", "Rough"), SURFACES[name]):
        if not res:
            continue
        file = files[channel][res]["jpg"]
        data = fetch(file["url"])
        if len(data) != file["size"] or not data.startswith(b"\xff\xd8"):
            raise ValueError(file["url"])
        path = Path("public", f"{name}_{channel}.jpg")
        (ROOT / path).write_bytes(data)
        records.append(dict(name=name, channel=channel, authors=authors,
                            source="https://polyhaven.com/a/" + name, url=file["url"],
                            license="CC0-1.0", attribution=False, redistribution=True,
                            originalBytes=len(data), shippedBytes=len(data), resolution=res.upper(),
                            chapter="01", path=path.as_posix(), modifications="none",
                            sha256=sha256(data).hexdigest()))
    return records


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        assets = [row for group in pool.map(acquire, SURFACES) for row in group]
    manifest = ROOT / "docs/assets.json"
    # Keep hand-registered rows (e.g. the classroom preview) that this script does not acquire.
    assets += [row for row in json.loads(manifest.read_text(encoding="utf-8"))["assets"]
               if row["name"] not in SURFACES and (ROOT / row["path"]).is_file()]
    manifest.write_text(json.dumps({"version": 1, "assets": assets}, indent=2), encoding="utf-8")
