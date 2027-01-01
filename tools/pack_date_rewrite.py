"""Ship the re-recorded Chai Point takes over the first ones, keeping every other voiced line.

Name some to ship only those: python tools/pack_date_rewrite.py C050
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from place import ROOT, file_lock

SOURCE = ROOT / "audio" / "gnani" / "chai-date-rewrite"


def main(only=()):
    manifest = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))
    captions_file, assets = ROOT / "src" / "voiced-lines.json", ROOT / "docs" / "assets.json"
    captions = json.loads(captions_file.read_text(encoding="utf-8"))
    rows = []
    for take in manifest["files"]:
        if only and take["id"] not in only:
            continue
        wav, out = SOURCE / take["filename"], ROOT / "public" / "dialogue" / f"{take['id']}.ogg"
        if hashlib.sha256(wav.read_bytes()).hexdigest() != take["sha256"]:
            raise ValueError(f"{take['id']}: the take differs from the manifest")
        # These takes sit about 2.5 dB under the first session.
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(wav), "-vn", "-map_metadata", "-1",
                        "-af", "volume=2.5dB,alimiter=limit=.84:level=false", "-ar", "24000", "-ac", "1",
                        "-c:a", "libopus", "-b:a", "40k", "-application", "voip", str(out)], check=True)
        captions[take["id"]] = {"speaker": take["speaker"], "text": take["text"]}
        rows.append({
            "name": take["id"], "channel": "dialogue", "source": manifest["source_url"],
            "authors": {"Voice": "Gnani Timbre v3.0", "Script": "Karm Kaand"},
            "license": "release rights unconfirmed", "attribution": True, "redistribution": False,
            "originalBytes": wav.stat().st_size, "shippedBytes": out.stat().st_size,
            "path": f"public/dialogue/{out.name}",
            "modifications": "Raised 2.5 dB with a limiter and encoded to mono Opus at 40 kb/s",
            "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
        })
    with file_lock("asset-manifest"):
        records = json.loads(assets.read_text(encoding="utf-8"))
        fresh = {row["path"]: row for row in rows}
        records["assets"] = [fresh.pop(row["path"], row) for row in records["assets"]] + list(fresh.values())
        assets.write_text(json.dumps(records, ensure_ascii=True, indent=2), encoding="utf-8")
    captions_file.write_text(json.dumps(captions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(rows)} takes shipped, {len(captions)} voiced lines in all")


if __name__ == "__main__":
    main(sys.argv[1:])
