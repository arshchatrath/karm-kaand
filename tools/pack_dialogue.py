"""Prepare the approved local dialogue takes and their script captions."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from place import ROOT, file_lock


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    source = ROOT / "audio" / "gnani" / "full-dialogue"
    manifest = json.loads((source / "dialogue-manifest.json").read_text(encoding="utf-8"))
    script = (ROOT / manifest["source"]).read_text(encoding="utf-8")
    captions = {
        cue: re.sub(r"\s*\[[^\]]+\]\s*", " ", line).strip()
        for cue, line in re.findall(r"\*\*([A-Z]+\d+[a-z]?)(?: · [^*]+)?\*\* — ([^|\r\n]+)", script)
    }
    voices = manifest["files"]
    if len(voices) != manifest["clip_count"] or len({voice["id"] for voice in voices}) != len(voices):
        raise ValueError("Dialogue manifest contains a missing or repeated cue")
    target = ROOT / "public" / "dialogue"
    rows, lines = [], {}
    with TemporaryDirectory(dir=ROOT / "qa") as temp:
        stage = Path(temp)
        for voice in voices:
            cue = voice["id"]
            wav = source / voice["filename"]
            if digest(wav) != voice["sha256"] or cue not in captions:
                raise ValueError(f"{cue}: take or caption differs from the approved script")
            out = stage / f"{cue}.ogg"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(wav), "-vn", "-map_metadata", "-1",
                            "-c:a", "libopus", "-b:a", "40k", "-application", "voip", str(out)], check=True)
            measured = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                "stream=codec_name,channels,duration", "-of", "json", str(out)]))["streams"][0]
            if measured["codec_name"] != "opus" or measured["channels"] != 1 or abs(float(measured["duration"]) - voice["duration_seconds"]) > .04:
                raise ValueError(f"{cue}: compressed audio does not match the approved take")
            lines[cue] = {"speaker": voice["character"], "text": captions[cue]}
            rows.append({
                "name": cue, "channel": "dialogue", "source": manifest["source_url"],
                "authors": {"Voice": "Gnani Timbre v3.0", "Script": "Karm Kaand"},
                "license": "release rights unconfirmed", "attribution": True, "redistribution": False,
                "originalBytes": wav.stat().st_size, "shippedBytes": out.stat().st_size,
                "path": f"public/dialogue/{out.name}", "modifications": "Encoded to mono Opus at 40 kb/s",
                "sha256": digest(out)
            })
        assets = ROOT / "docs" / "assets.json"
        with file_lock("asset-manifest"):
            records = json.loads(assets.read_text(encoding="utf-8"))
            paths = {row["path"] for row in rows}
            records["assets"] = [row for row in records["assets"] if row["path"] not in paths] + rows
            target.mkdir(exist_ok=True)
            for out in stage.glob("*.ogg"):
                out.replace(target / out.name)
            captions_file = ROOT / "src" / "voiced-lines.json"
            previous = json.loads(captions_file.read_text(encoding="utf-8")) if captions_file.exists() else {}
            previous.update(lines)
            captions_file.write_text(json.dumps(previous, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            draft = stage / "assets.json"
            draft.write_text(json.dumps(records, ensure_ascii=True, indent=2), encoding="utf-8")
            draft.replace(assets)
    print(f"{len(rows)} approved voices: {sum(row['originalBytes'] for row in rows):,} WAV bytes → "
          f"{sum(row['shippedBytes'] for row in rows):,} Opus bytes")


if __name__ == "__main__":
    main()
