"""Baked places can be walked, and shipping one place leaves every other row alone."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import place  # noqa: E402


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def clear(info, x, y, margin):
    """The same rule as canWalk in src/place.js, with a chosen body half-width."""
    x0, x1, y0, y1 = info["walk"]
    return x0 < x < x1 and y0 < y < y1 and all(abs(x - a) > w / 2 + margin or abs(y - b) > d / 2 + margin for a, b, w, d in info["obstacles"])


def reachable(info, step=.1, margin=.22):
    start = (round(info["spawn"][0] / step), round(info["spawn"][2] / step))
    seen, todo = {start}, [start]
    while todo:
        i, j = todo.pop()
        for spot in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if spot not in seen and clear(info, spot[0] * step, spot[1] * step, margin):
                seen.add(spot)
                todo.append(spot)
    return [(i * step, j * step) for i, j in seen]


def near(spots, at):
    return min(math.dist(spot, at) for spot in spots)


# A 1 m path leaves .5 m either side of its middle; the handcart needs 1.2 m.
@pytest.mark.parametrize("route, half", [(0, .5), (1, .6)])
def test_junkyard_routes_are_wide_enough(route, half):
    info, level = load("public/junkyard.json"), load("tools/places/junkyard-level.json")
    blocked = []
    for (ax, ay), (bx, by) in zip(level["routes"][route], level["routes"][route][1:]):
        count = math.ceil(math.dist((ax, ay), (bx, by)) / .05)
        for i in range(count + 1):
            x, y = ax + (bx - ax) * i / count, ay + (by - ay) * i / count
            x0, x1, y0, y1 = info["walk"]
            if not (x0 < x < x1 and y0 < y < y1):
                blocked.append((round(x, 2), round(y, 2), "outside"))
            for a, b, w, d in info["obstacles"]:
                gap = math.hypot(max(0, abs(x - a) - w / 2), max(0, abs(y - b) - d / 2))
                if gap < half - 1e-6:
                    blocked.append((round(x, 2), round(y, 2), (a, b, w, d), round(gap, 2)))
    assert not blocked, blocked[:6]


def test_junkyard_level_can_be_played():
    info, level = load("public/junkyard.json"), load("tools/places/junkyard-level.json")
    assert [o["id"] for o in level["objectives"]] == ["handcart", "bag", "exit"]
    assert len(level["hides"]) == 4 and len(level["routes"]) == 2
    spots = reachable(info)
    for hide in level["hides"]:
        assert near(spots, hide["at"]) < hide["radius"], hide
    for objective in level["objectives"]:
        assert near(spots, objective["at"]) < 1, objective
    assert all(near(spots, point[:2]) < .15 for point in level["checkpoints"])


def test_site_meeting_can_be_reached():
    info = load("public/site.json")
    spots = reachable(info)
    assert near(spots, info["entrance"]) < .6
    assert near(spots, (-1.2, 2.9)) < .15
    # The way in is 1 m wide too.
    assert near(reachable(info, margin=.5), (-.6, 2.4)) < .4


def test_ship_changes_only_its_own_rows(tmp_path, monkeypatch):
    from PIL import Image

    for folder in ("docs", "public"):
        (tmp_path / folder).mkdir()
    row = lambda name, **more: dict(path=f"public/{name}.webp", channel="baked light", source="x", **more)
    before = [row("exterior-road", source_note=1), row("other-floor", place="other"), row("demo-gone", place="demo"), dict(path="public/a.jpg", channel="color")]
    manifest = tmp_path / "docs" / "assets.json"
    manifest.write_text(json.dumps(dict(version=1, assets=before)), encoding="utf-8")
    (tmp_path / "public" / "demo-gone.webp").write_bytes(b"old")

    def bake(script, folder, size, samples, prefix, blend=None):
        Image.new("RGB", (16, 16), (90, 80, 70)).save(folder / "floor.png")
        (folder / f"{prefix}.json").write_text(json.dumps(dict(parts=[dict(name="floor", texture=f"{prefix}-floor.webp")])))
        (folder / f"{prefix}.bin").write_bytes(b"1234")
        # Another worker ships while this bake is running.
        doc = json.loads(manifest.read_text(encoding="utf-8"))
        doc["assets"].append(row("late-floor", place="late"))
        manifest.write_text(json.dumps(doc), encoding="utf-8")

    monkeypatch.setattr(place, "ROOT", tmp_path)
    monkeypatch.setattr(place, "blender", bake)
    place.ship("demo", 16, 1)
    after = json.loads(manifest.read_text(encoding="utf-8"))["assets"]
    assert [a for a in after if a.get("place") != "demo"] == [before[0], before[1], before[3], row("late-floor", place="late")]
    assert [a["path"] for a in after if a.get("place") == "demo"] == ["public/demo-floor.webp"]
    assert not (tmp_path / "public" / "demo-gone.webp").exists()


def test_blender_jobs_run_in_the_order_they_queued(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    done = tmp_path / "done.txt"
    dead = tmp_path / "karm-kaand-demo-1-1.ticket"
    dead.touch()
    first = tmp_path / "karm-kaand-demo-1-2.ticket"
    code = f"""import sys, time
sys.path.insert(0, {str(ROOT / "tools")!r})
import place
with place.fair_lock("demo"):
    with open({str(done)!r}, "a") as log:
        log.write(sys.argv[1])
    time.sleep(.3)
"""
    jobs = []
    try:
        with first.open("xb") as older:
            assert place.try_lock(older)
            for i in range(3):
                jobs.append(subprocess.Popen([sys.executable, "-c", code, str(i)], env=os.environ | dict(TEMP=str(tmp_path), TMP=str(tmp_path), TMPDIR=str(tmp_path))))
                until = time.monotonic() + 15
                while len([t for t in tmp_path.glob("*.ticket") if t not in (dead, first)]) <= i:
                    assert time.monotonic() < until, "no ticket"
                    time.sleep(.02)
            # The main lock is free, but an older live ticket is still waiting.
            time.sleep(.6)
            assert not done.exists()
            # Processes running the older code hold only the main lock.
            main = place.file_lock("demo")
            main.__enter__()
        try:
            time.sleep(.6)
            assert not done.exists()
        finally:
            main.__exit__(None, None, None)
        assert [job.wait(15) for job in jobs] == [0, 0, 0]
    finally:
        for job in jobs:
            if job.poll() is None:
                job.kill()
                job.wait()
    assert done.read_text() == "012"
    assert not list(tmp_path.glob("*.ticket"))
