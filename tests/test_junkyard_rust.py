from pathlib import Path
import json

import numpy as np
from PIL import Image


def test_junkyard_dented_car_skins():
    # The exposed side of the east stack faces +Z in game space. Use its
    # positions, since smart-project can move islands anywhere on the atlas.
    folder = Path(__file__).resolve().parents[1] / "public"
    info = json.loads((folder / "junkyard.json").read_bytes())
    part = next(p for p in info["parts"] if p["name"] == "fixtures")
    data = (folder / "junkyard.bin").read_bytes()
    indices = np.frombuffer(data, "<u4", part["indices"], part["indicesOffset"]).reshape(-1, 3)
    xyz = np.frombuffer(data, "<f4", part["vertices"] * 3, part["positionsOffset"]).reshape(-1, 3)
    uv = np.frombuffer(data, "<f4", part["vertices"] * 2, part["uvsOffset"]).reshape(-1, 2)
    a, b, c = xyz[indices].transpose(1, 0, 2)
    centers = (a + b + c) / 3
    x, y, z = centers.T
    normals = np.cross(c - a, b - a)
    area = np.linalg.norm(normals, axis=1)
    side = ((x > 9.7) & (x < 13.1) & (z > -9.95) & (z < -9.38)
            & (y > 0) & (y < 1.65) & (area > .003))
    front = side & (normals[:, 2] > .75 * area)
    back = side & (normals[:, 2] < -.75 * area)

    # The skins are 2 mm apart. With opposite diagonals, the two triangle
    # centers separate by centimeters. Some inner faces are culled at bake time.
    distances = np.linalg.norm(centers[front, None] - centers[back], axis=2)
    assert back.sum() > 100
    assert (distances.min(axis=0) < .004).mean() > .75

    with Image.open(folder / part["texture"]) as img:
        u, v = uv[indices[front]].mean(axis=1).T
        samples = np.asarray(img)[((1 - v) * img.height).astype(int), (u * img.width).astype(int)]
    # Allow isolated shadows. Crossed skins blacked out 100 of 384 centers.
    assert (samples.max(axis=1) < 8).mean() < .03
