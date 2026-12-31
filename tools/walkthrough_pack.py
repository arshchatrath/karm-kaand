"""Join the walkthrough's stretches and pack them for the website: python tools/walkthrough_pack.py

Reads qa/walkthrough/<leg>[-tall]/, writes website/walk/{wide,tall}/NNN.webp and website/walk/walk.json.
"""
import json
import math
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "qa/walkthrough", ROOT / "website/walk"
DOOR, NIGHT = 24, 18  # frames for the doors to open, and from the bench to the exam office
SEAM, SHUTTER = .487, .375  # where the two doors meet, and the lower edge of the shutter, as shares of the frame


def ease(t):
    return t * t * (3 - 2 * t)


def homography(target, source):
    """PIL wants the map from the picture being made back to the one being read."""
    rows, rhs = [], []
    for (x, y), (u, v) in zip(target, source):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        rhs += [u, v]
    return np.linalg.solve(np.array(rows, float), np.array(rhs, float))


def dim(image, amount):
    return Image.eval(image, lambda v: int(v * amount))


def doors(outside, inside, t, fov):
    w, h = outside.size
    focal = h / 2 / math.tan(fov / 2)
    leaf = .6 * focal
    seam, top = SEAM * w, SHUTTER * h
    angle = math.radians(84) * ease(min(1, t * 1.25))
    zoom = 1 + 2.1 * ease(t) ** 1.2
    cx, cy = seam, .74 * h
    place = lambda x, y: (w / 2 * ease(t) + cx * (1 - ease(t)) + (x - cx) * zoom, cy + (y - cy) * zoom)
    # The room, seen small through the gap at first and filling the frame at the end.
    size = .8 + .2 * ease(t)
    room = dim(inside, .35 + .65 * ease(t)).resize((round(w * size), round(h * size)), Image.LANCZOS)
    picture = Image.new("RGB", (w, h), (9, 11, 9))
    picture.paste(room, ((w - room.width) // 2, (h - room.height) // 2))
    corners = [(0, 0), (w, 0), (w, h), (0, h)]
    wall = Image.new("L", (w, h), 255)
    left, right = max(0, seam - leaf), min(w, seam + leaf)
    wall.paste(0, (round(left), round(top), round(right), h))
    move = homography([place(*c) for c in corners], corners)
    front = outside.transform((w, h), Image.PERSPECTIVE, move, Image.BICUBIC)
    picture.paste(front, (0, 0), wall.transform((w, h), Image.PERSPECTIVE, move, Image.BICUBIC))
    for side in (-1, 1):
        hinge = seam + side * leaf
        depth = leaf * math.sin(angle)
        shrink = focal / (focal + depth)
        edge = hinge - side * leaf * math.cos(angle)
        free_x = w / 2 + (edge - w / 2) * shrink
        up, down = h / 2 + (top - h / 2) * shrink, h / 2 + (h - h / 2) * shrink
        source = [(hinge, top), (seam, top), (seam, h), (hinge, h)]
        target = [place(hinge, top), place(free_x, up), place(free_x, down), place(hinge, h)]
        back = homography(target, source)
        panel = dim(outside, 1 - .45 * math.sin(angle)).transform((w, h), Image.PERSPECTIVE, back, Image.BICUBIC)
        flat = Image.new("L", (w, h), 0)
        flat.paste(255, tuple(round(v) for v in (max(0, min(hinge, seam)), top, min(w, max(hinge, seam)), h)))
        picture.paste(panel, (0, 0), flat.transform((w, h), Image.PERSPECTIVE, back, Image.BICUBIC))
    return picture


def push(image, zoom):
    w, h = image.size
    box = (w * (1 - 1 / zoom) / 2, h * (1 - 1 / zoom) / 2, w * (1 + 1 / zoom) / 2, h * (1 + 1 / zoom) / 2)
    return image.resize((w, h), Image.BICUBIC, box)


def night(bench, office, t):
    """The light goes, then one tube in the corridor catches."""
    if t < .55:
        return dim(push(bench, 1 + .16 * ease(t / .55)), 1 - ease(t / .55))
    u = (t - .55) / .45
    return dim(office, [0, .5, .12, .75, .4, .9, 1][min(6, int(u * 7))])


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    info = {}
    for name, tail, step, quality, fov in (("wide", "", 1, 50, .8), ("tall", "-tall", 2, 52, .8 * 1.12)):
        load = lambda leg: [Image.open(p).convert("RGB") for p in sorted((RAW / (leg + tail)).glob("*.png"))]
        street, room, office = load("street"), load("class"), load("office")
        n, m = DOOR // step, NIGHT // step
        marks, frames = {}, []
        for key, part in (("street", street), ("doors", [doors(street[-1], room[0], (i + 1) / n, fov) for i in range(n)]), ("class", room),
                          ("night", [night(room[-1], office[0], (i + 1) / m) for i in range(m)]), ("office", office)):
            marks[key] = [len(frames), len(frames) + len(part) - 1]
            frames += part
        if name == "wide":
            frames = [f.resize((1440, 810), Image.LANCZOS) for f in frames]
        folder = OUT / name
        folder.mkdir(parents=True)
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(lambda e: e[1].save(folder / f"{e[0]:03d}.webp", quality=quality, method=4), enumerate(frames)))
        info[name] = dict(count=len(frames), width=frames[0].width, height=frames[0].height, marks=marks,
                          bytes=sum(p.stat().st_size for p in folder.iterdir()))
        sheet = [marks["doors"][0] + i * n // 8 for i in range(8)] + [marks["night"][0] + i * m // 6 for i in range(6)]
        small = [frames[i].resize((400, 225) if name == "wide" else (127, 225)) for i in sheet]
        picture = Image.new("RGB", (small[0].width * 4, 225 * 4))
        for i, s in enumerate(small):
            picture.paste(s, (i % 4 * s.width, i // 4 * 225))
        picture.save(RAW / f"joins-{name}.jpg")
    (OUT / "walk.json").write_text(json.dumps(info))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
