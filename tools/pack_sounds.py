"""Cut the downloaded recordings (docs/SOUND_PLAN.md) into the game's ambience beds and effects.

Name some to pack only those: python tools/pack_sounds.py splash
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from place import ROOT, file_lock

LIBRARY = Path("C:/dev/karm-assets/sounds")
FS = "freesound-public-previews/"
R = "rubberduck-100/"
# name: (RMS target in dB, seconds, [(file, start, gain dB, filter)]). Each bed loops, its tail blended into its head.
BEDS = {
    "street": (-27, 24, [(FS + "india-outdoor-crowd.ogg", 20, 0, "highpass=f=90,lowpass=f=2600"), (FS + "quiet-city-night.ogg", 30, -4, "lowpass=f=900")]),
    "chai": (-26, 24, [(FS + "india-outdoor-crowd.ogg", 70, 0, "highpass=f=110,lowpass=f=3600"), (FS + "quiet-city-night.ogg", 70, -7, "lowpass=f=700")]),
    "night": (-28, 24, [(FS + "night-insects-distant-traffic.ogg", 6, 4, "highpass=f=60"), (FS + "quiet-city-night.ogg", 90, -8, "lowpass=f=700")]),
    "fan": (-28, 20, [(FS + "ceiling-fan-mumbai.ogg", 30, 0, "highpass=f=45,lowpass=f=3000")]),
    "room": (-30, 11, [("mildly-useless/ambience-room-tone-loop.wav", 0, 0, "lowpass=f=1800")]),
    "wind": (-28, 10, [("spritepilot/wind.ogg", 0, 0, "lowpass=f=1500"), (FS + "quiet-city-night.ogg", 50, -3, "lowpass=f=600")]),
    "auto": (-22, 9, [(FS + "auto-rickshaw-start-idle-rev.ogg", 18, 0, "highpass=f=50,lowpass=f=5200")]),
}
# name: (peak in dB, [(file, start, seconds, delay ms, gain dB)])
CUES = {
    "knock": (-3, [("rubberduck-wood/wood_hit_05.ogg", .05, .25, 0, 0), ("rubberduck-wood/wood_hit_05.ogg", .05, .25, 210, -2), ("rubberduck-wood/wood_hit_05.ogg", .05, .25, 440, -1)]),
    "door-open": (-3, [(R + "key_open_01.ogg", .025, .35, 0, -8), (R + "door_open.ogg", .045, .45, 120, 0), ("rubberduck-wood/wood_squeak_01.ogg", .015, .5, 200, -9)]),
    "door-close": (-3, [(R + "door_close_01.ogg", .035, .45, 0, 0), (R + "metal_02.ogg", .015, .25, 40, -14)]),
    "chair": (-3, [(FS + "chair-on-patio.ogg", 7.0, 1.1, 0, 0)]),
    "glass-down": (-3, [(R + "dishes_01.ogg", .025, .7, 0, 0), ("rubberduck-100-2/sfx100v2_wood_hit_02.ogg", .005, .2, 0, -10)]),
    "phone-table": (-3, [(FS + "phone-on-wood.ogg", .09, .42, 0, 0)]),
    "smash": (-2, [("rubberduck-break/bfh1_wood_breaking_01.ogg", .015, .3, 0, 0), ("rubberduck-break/bfh1_glass_breaking_02.ogg", 0, .4, 0, 0), ("rubberduck-break/bfh1_glass_falling_01.ogg", .01, .4, 190, -5), ("rubberduck-break/bfh1_wood_falling_02.ogg", 0, .4, 520, -4)]),
    "splash": (-3, [(R + "splash_01.ogg", 0, .7, 0, 0), (R + "splash_01.ogg", .02, .6, 190, -11)]),
    "gate": (-4, [(R + "key_open_02.ogg", 0, .35, 0, -4), ("rubberduck-wood/wood_squeak_01.ogg", .015, .5, 240, -7), (R + "metal_06.ogg", 0, .5, 900, -9)]),
    "copier": (-4, [(FS + "copy-machine.ogg", 1.5, 7.5, 0, 0)]),
    "rat": (-4, [(FS + "rat-squeak.ogg", .11, .9, 0, 0)]),
    "siren": (-6, [(FS + "distant-siren.ogg", 11, 6.5, 0, 0)]),
    "drawer": (-4, [("rubberduck-wood/wood_squeak_01.ogg", .015, .5, 0, -3), ("rubberduck-wood/wood_close_01.ogg", 0, .4, 330, 0)]),
    "zip": (-4, [("mildly-useless/foley-zipper.wav", 0, .5, 0, 0)]),
    "paper": (-4, [(R + "paper_01.ogg", .005, .4, 0, 0), (R + "paper_02.ogg", 0, .5, 170, -4)]),
    "caught": (-2, [("rubberduck-100-2/sfx100v2_wood_hit_02.ogg", .005, .4, 0, 0), ("kenney_impactsounds/impactMetal_medium_000.ogg", 0, .3, 20, -9)]),
    "click": (-3, [("kenney_interfacesounds/select_001.ogg", 0, .05, 0, 0)]),
    "goal": (-3, [("kenney_interfacesounds/confirmation_001.ogg", 0, .3, 0, 0)]),
}


def ffmpeg(*args):
    return subprocess.run(["ffmpeg", "-nostdin", "-y", "-hide_banner", *map(str, args)], check=True, capture_output=True, text=True).stderr


def level(path, word):
    return float(re.search(word + r"_volume: (-?[\d.]+) dB", ffmpeg("-i", path, "-af", "volumedetect", "-f", "null", "-"))[1])


def pack(name, parts, out, graph, target, word, rate, stage):
    inputs = [arg for file, *_ in parts for arg in ("-i", LIBRARY / file)]
    raw = stage / f"{name}.wav"
    ffmpeg(*inputs, "-filter_complex", graph, "-map", "[out]", "-ar", 48000, "-ac", 1, raw)
    gain = target - level(raw, word)
    ffmpeg("-i", raw, "-af", f"volume={gain:.2f}dB,alimiter=limit=.9:level=false", "-map_metadata", "-1",
           "-c:a", "libvorbis", "-q:a", rate, out)


def main(only=()):
    from tempfile import TemporaryDirectory
    sources = {row["file"]: row for row in json.loads((LIBRARY / "sources.json").read_text(encoding="utf-8"))["files"]}
    rows, credited = [], {}
    with TemporaryDirectory() as temp:
        stage = Path(temp)
        made = []
        for name, (target, seconds, parts) in BEDS.items():
            if only and name not in only:
                continue
            fade = 2 if seconds > 9 else 1
            graph = ";".join(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,atrim={start}:{start + seconds + fade},asetpts=PTS-STARTPTS,{tone},volume={gain}dB[p{i}]"
                             for i, (_, start, gain, tone) in enumerate(parts))
            graph += ";" + "".join(f"[p{i}]" for i in range(len(parts))) + f"amix=inputs={len(parts)}:normalize=0,asplit[a][b]"
            # Body then tail-over-head: the last frame runs straight into the first.
            graph += f";[a]atrim={fade}:{seconds + fade},asetpts=PTS-STARTPTS[body];[b]atrim=0:{fade},asetpts=PTS-STARTPTS[head]"
            graph += f";[body][head]acrossfade=d={fade}:c1=qsin:c2=qsin[out]"
            out = ROOT / "public" / "ambience" / f"{name}.ogg"
            pack(name, parts, out, graph, target, "mean", 1, stage)
            made.append((name, parts, out, "Trimmed, filtered, layered, blended tail into head and levelled as a loop"))
        for name, (target, parts) in CUES.items():
            if only and name not in only:
                continue
            graph = ";".join(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,atrim={start}:{start + length},asetpts=PTS-STARTPTS,afade=t=out:st={length * .8:.3f}:d={length * .2:.3f},volume={gain}dB,adelay={delay}[p{i}]"
                             for i, (_, start, length, delay, gain) in enumerate(parts))
            graph += ";" + "".join(f"[p{i}]" for i in range(len(parts))) + f"amix=inputs={len(parts)}:normalize=0:duration=longest[out]"
            (ROOT / "public" / "sound" / "cues").mkdir(parents=True, exist_ok=True)
            out = ROOT / "public" / "sound" / "cues" / f"{name}.ogg"
            pack(name, parts, out, graph, target, "max", 2, stage)
            made.append((name, parts, out, "Trimmed to the first contact, layered and levelled"))
    for name, parts, out, edits in made:
        used = [sources[file] for file in dict.fromkeys(part[0] for part in parts)]
        licence = "CC-BY-4.0" if any(row["licence"] == "CC-BY-4.0" for row in used) else "CC0-1.0"
        for row in used:
            if row["licence"] == "CC-BY-4.0":
                credited.setdefault(row["source"], (row, []))[1].append(out.name)
        rows.append({
            "name": name, "channel": "Audio", "authors": {row["author"]: "Recording" for row in used},
            "source": used[0]["source"], "url": used[0]["download_url"], "license": licence,
            "attribution": licence != "CC0-1.0", "redistribution": True,
            "sources": [{key: row[key] for key in ("file", "source", "author", "licence", "sha256")} for row in used],
            "originalBytes": sum((LIBRARY / row["file"]).stat().st_size for row in used), "shippedBytes": out.stat().st_size,
            "path": out.relative_to(ROOT).as_posix(), "modifications": edits,
            "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
        })
    assets, book = ROOT / "docs" / "assets.json", ROOT / "public" / "CREDITS.txt"
    with file_lock("asset-manifest"):
        records = json.loads(assets.read_text(encoding="utf-8"))
        fresh = {row["path"]: row for row in rows}
        records["assets"] = [fresh.pop(row["path"], row) for row in records["assets"]] + list(fresh.values())
        assets.write_text(json.dumps(records, ensure_ascii=True, indent=2), encoding="utf-8")
    text = book.read_text(encoding="utf-8").rstrip()
    for source, (row, _) in credited.items():
        if source not in text:
            title = Path(row["file"]).stem.replace("-", " ").capitalize()
            text += (f'\n\n"{title}" (sound) by {row["author"]}, {source}\nLicence: CC BY 4.0, {row["licence_url"]}\n'
                     "Changes: trimmed, filtered and levelled for this game.")
    book.write_text(text + "\n", encoding="utf-8")
    print("\n".join(f"{row['path']} {row['shippedBytes']:,} {row['license']}" for row in rows))


if __name__ == "__main__":
    main(sys.argv[1:])
