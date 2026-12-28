"""Turn downloaded models into game props and credit their authors.

Usage: python tools/props.py [prop ...]     Models live in C:/dev/karm-assets/<model>/<model>.glb with a source.json
(set KARM_ASSETS to move them; tools/fetch_sketchfab.py downloads them).
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from bake import BLENDER, ROOT

SRC = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
MODELS = {"almirah": "locker-old", "fan": "fan", "bag-a": "backpack-grey", "bag-b": "backpack-black",
          "bottle": "bottle-steel", "street": "soviet-block"}


def main():
    subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                    str(ROOT / "tools" / "props_blender.py"), "--", str(SRC), str(ROOT), *sys.argv[1:]], check=True)
    rows = []
    # The coaching centre is baked by coaching.py, so it has no prop-*.jpg of its own.
    credits = ['"Residential building" by mirzaev3d, https://www.fab.com/listings/3fe096ca-0dc7-4420-acbd-166bb748fef0\n'
               "Licence: CC BY 4.0, http://creativecommons.org/licenses/by/4.0/\n"
               "Changes: simplified, repainted and dressed as a coaching centre.\n"]
    for model in ("auto-simple", "motorcycle", "scooter-green", "cycle"):  # parked in the baked street
        info = json.loads((SRC / model / "source.json").read_text())
        credits.append(f'"{info["name"]}" by {info["author"]}, {info["url"]}\nLicence: CC BY 4.0, {info["licenseUrl"]}\n'
                       "Changes: simplified, resized and repainted for this game.\n")
    for name, model in MODELS.items():
        info = json.loads((SRC / model / "source.json").read_text())
        if info["license"] not in ("CC Attribution", "CC0 Public Domain"):
            raise SystemExit(f"{model}: {info['license']} is not cleared for the game")
        credits.append(f'"{info["name"]}" by {info["author"]}, {info["url"]}\nLicence: CC BY 4.0, {info["licenseUrl"]}\n'
                       "Changes: simplified, resized and recoloured for this game.\n")
        for file in sorted((ROOT / "public").glob(f"prop-{name}_*.jpg")):
            data = file.read_bytes()
            rows.append(dict(name=info["name"], channel=file.stem.split("_", 1)[1], authors={info["author"]: "Model"},
                             source=info["url"], url=info["url"], license="CC-BY-4.0", attribution=True, redistribution=True,
                             originalBytes=(SRC / model / f"{model}.glb").stat().st_size, shippedBytes=len(data),
                             resolution="4K" if name == "street" else "1K", chapter="01", path=f"public/{file.name}",
                             modifications="extracted, resized, simplified", sha256=hashlib.sha256(data).hexdigest()))
    manifest = ROOT / "docs" / "assets.json"
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    doc["assets"] = [a for a in doc["assets"] if a["license"] != "CC-BY-4.0"] + rows
    manifest.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    (ROOT / "public" / "CREDITS.txt").write_text("3D models used in this game\n\n" + "\n".join(credits), encoding="utf-8")


if __name__ == "__main__":
    main()
