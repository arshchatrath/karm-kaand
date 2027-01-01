"""Mend the coaching centre's front steps in the baked street: python tools/fix_front_steps.py

The lowest tread lies exactly on the pavement, so the two flicker; the pavement is the lit one and stays.
The bake also drops kerb faces that were hidden from the camera path, which left holes to see through.
Running it again changes nothing. tools/coaching.py runs it after a new bake."""
import json
from pathlib import Path
import sys

import numpy as np

PUBLIC = Path(__file__).resolve().parents[1] / "public"
STREETS = ("exterior", "exterior-night")
PAVEMENT, LANDING, KERB = .15, .6, .65
FRONT, TOP, PILLAR = -10.49, -9.558, -9.058  # z where the kerb starts, levels out, and meets the pillar
RUN = ((FRONT, 0), (FRONT, .2), (TOP, KERB), (TOP, 0))  # z, y of a kerb's sloping side
ARRAYS = (("positions", "<f4", 3), ("uvs", "<f4", 2), ("indices", "<u4", 3))


def mend(part):
    """Edits the arrays of the "rows" part. False if there is nothing to mend."""
    pos, uvs, tris = part["positions"], part["uvs"], part["indices"]
    near = lambda a, b: np.abs(a - b).max() < .002
    corners = pos[tris]
    tread = ((np.abs(corners[:, :, 1] - PAVEMENT) < .002).all(1) & (np.abs(corners[:, :, 0]) < 6.3).all(1)
             & (corners[:, :, 2] > -10.5).all(1) & (corners[:, :, 2] < -10.1).all(1))
    if not tread.any():
        return False

    def uv_at(x, y, z):
        """Texture place of a corner on the middle kerb's baked left side."""
        side = tris[(np.abs(corners[:, :, 0] - x) < .002).all(1)].ravel()
        return next(uvs[i] for i in side if near(pos[i], (x, y, z)))

    upper, foot = uv_at(-.1, KERB, TOP), uv_at(-.1, 0, TOP)
    along, up = (foot - uv_at(-.1, 0, FRONT)) / (TOP - FRONT), (upper - foot) / KERB
    lit = foot + up * .55 - along * .06  # a spot between tread and slope that the sun reached
    new_pos, new_uv, new_tris = [], [], []

    def face(points, out, places):
        """A flat polygon seen from `out`. Babylon wants the winding whose cross product points away from the eye."""
        points = np.array(points, np.float32)
        if np.dot(np.cross(points[1] - points[0], points[2] - points[0]), out) > 0:
            points, places = points[::-1], places[::-1]
        start = len(pos) + len(new_pos)
        new_pos.extend(points)
        new_uv.extend(places)
        new_tris.extend((start, start + i, start + i + 1) for i in range(1, len(points) - 1))

    face([(.1, y, z) for z, y in RUN], (1, 0, 0), [foot + up * y + along * (z - TOP) for z, y in RUN])
    for x in (-.1, .1):  # the level part, up to the pillar
        face([(x, LANDING - .02, TOP), (x, KERB, TOP), (x, KERB, PILLAR), (x, LANDING - .02, PILLAR)], (x, 0, 0), [lit] * 4)
    for x0, x1 in ((-.1, .1), (6.05, 6.25)):
        face([(x0, 0, FRONT), (x0, .2, FRONT), (x1, .2, FRONT), (x1, 0, FRONT)], (0, 0, -1), [lit] * 4)
    part["positions"] = np.concatenate([pos, np.array(new_pos, np.float32)])
    part["uvs"] = np.concatenate([uvs, np.array(new_uv, np.float32)])
    part["indices"] = np.concatenate([tris[~tread], np.array(new_tris, np.uint32)])
    return True


def fix(name, folder=PUBLIC):
    info = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    blob, out, changed = (folder / f"{name}.bin").read_bytes(), bytearray(), False
    for entry in info["parts"]:
        count = {"positions": entry["vertices"], "uvs": entry["vertices"], "indices": entry["indices"] // 3}
        part = {key: np.frombuffer(blob, kind, count[key] * n, entry[key + "Offset"]).reshape(-1, n) for key, kind, n in ARRAYS}
        if entry["name"] == "rows":
            changed = mend(part)
        entry["vertices"], entry["indices"] = len(part["positions"]), part["indices"].size
        for key, kind, _ in ARRAYS:
            entry[key + "Offset"] = len(out)
            out += part[key].astype(kind).tobytes()
    if changed:
        (folder / f"{name}.bin").write_bytes(out)
        (folder / f"{name}.json").write_text(json.dumps(info, separators=(",", ":")), encoding="utf-8")
    print(name, "mended" if changed else "already fine", flush=True)


if __name__ == "__main__":
    for street in sys.argv[1:] or STREETS:
        fix(street)
