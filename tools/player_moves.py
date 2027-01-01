"""Add downloaded movement clips to a finished person.

python tools/player_moves.py kabir [--out folder]
python tools/player_moves.py path/to/person.babylon --cast
Only the skeleton's clips change; the mesh and textures stay as they are. Running it again replaces its own clips.
"""
import argparse
import json
import struct
from tempfile import NamedTemporaryFile
from pathlib import Path

import numpy as np

from mixamo_cast import AXES, BONES, unit

UAL = Path("C:/dev/karm-assets/people/ual/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb")
# clip: (source clips with the share of each to use, spine and head share of the motion, loops)
MOVES = {  # the downloaded motion at full strength; only the run is mixed, because the pure jog covers 6 m/s and the player 2.6
    "stand": ([("Idle_Loop", 0, 1)], 1, 1, True),
    "stroll": ([("Walk_Loop", 0, 1)], 1, 1, True),
    "jog": (("Walk_Loop", "Jog_Fwd_Loop", .3), 1, 1, True),  # both start on the same foot
    "crouch": ([("Crouch_Idle_Loop", 0, 1)], 1, 1, True),
    "sneak": ([("Crouch_Fwd_Loop", 0, 1)], 1, 1, True),
    "jump": ([("Jump_Start", .3, 1), ("Jump_Loop", 0, .3), ("Jump_Land", 0, .3)], 1, 1, False),
    "talk": ([("Idle_Talking_Loop", 0, 1)], 1, 1, True),
    "interact": ([("Interact", 0, 1)], 1, 1, False),
    "pickup": ([("PickUp_Table", 0, 1)], 1, 1, False),
    "push": (("Walk_Loop", "Jog_Fwd_Loop", .3, 0, "Push_Loop"), 1, 1, True),  # the library's push stands almost still: its arms, the jog's legs
    "sitdown": ([("Sitting_Enter", 0, 1)], 1, 1, False),
    "sit": ([("Sitting_Idle_Loop", 0, 1)], 1, 1, True),
    "sittalk": ([("Sitting_Talking_Loop", 0, 1)], 1, 1, True),
    "standup": ([("Sitting_Exit", 0, 1)], 1, 1, False),
    "fix": ([("Fixing_Kneeling", 0, 1)], 1, 1, True),
    "sprint": ([("Sprint_Loop", 0, 1)], 1, 1, True),
    "hit": ([("Hit_Chest", 0, 1)], 1, 1, False),
    "punch": ([("Punch_Cross", 0, 1)], 1, 1, False),
    "dance": ([("Dance_Loop", 0, 1)], 1, 1, True),
}
MIXAMO = Path("C:/dev/karm-assets/people/mixamo-cast")
TRAVERSAL = {
    "freehang": "Freehang Climb",
    "hardland": "Hard Landing",
    "roll": "Run To Rolling",
    "cover": "Crouch Turn Left 90",
    "climbtop": "Climbing To Top",  # Ira onto the roof; only asked for with --clips
}
CAST_CLIPS = ("hardland", "cover")
GRIPS = ("pickup", "push", "fix", "punch")  # these keep the library's closed hands
FEET = ("foot_l", "foot_r", "ball_l", "ball_r")
NEXT = {"thigh": "calf", "calf": "foot", "upperarm": "lowerarm", "lowerarm": "hand"}
FINGERS = ("index", "middle", "ring", "pinky", "thumb")
FLIP = np.diag([1., 1., -1., 1.])  # glTF is right-handed and faces +Z, the game is left-handed and faces -Z


def rotation(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def quaternion(m):
    k = np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0], [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0],
                  [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0],
                  [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], np.trace(m)]]) / 3
    return np.linalg.eigh(k)[1][:, -1]


def slerp(a, b, t):
    d = a @ b
    if d < 0:
        b, d = -b, -d
    if d > .9995:
        q = a + (b - a) * t
        return q / np.linalg.norm(q)
    angle = np.arccos(d)
    return (np.sin((1 - t) * angle) * a + np.sin(t * angle) * b) / np.sin(angle)


def partial(m, share):
    return rotation(slerp(np.array([0, 0, 0, 1.]), quaternion(m), share))


def between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v = np.cross(a, b)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + a @ b)


def clean(m):
    u, _, v = np.linalg.svd(m[:3, :3])
    return u @ v


class Source:
    def __init__(self, path):
        data = path.read_bytes()
        size = struct.unpack("<I", data[12:16])[0]
        self.doc, self.bin = json.loads(data[20:20 + size]), data[28 + size:]
        self.nodes = self.doc["nodes"]
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get("children", ())}
        self.names = {n.get("name", "").lower(): i for i, n in reversed(list(enumerate(self.nodes)))}
        skin = self.doc["skins"][0]
        inverse = self.accessor(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.rest = {self.nodes[j]["name"].lower(): FLIP @ np.linalg.inv(m) @ FLIP for j, m in zip(skin["joints"], inverse)}

    def accessor(self, index):
        a = self.doc["accessors"][index]
        view = self.doc["bufferViews"][a["bufferView"]]
        assert a["componentType"] == 5126 and "byteStride" not in view
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(self.bin, "<f4", a["count"] * width, start).reshape(a["count"], width).astype(float)

    def mix(self, slow, fast, share, ahead=0, arms=None):
        """Two loops in step with each other, blended. `ahead` lines up the second one's feet with the first."""
        a, b = list(self.frames(slow, 0, 1)), list(self.frames(fast, 0, 1))
        hold = next(iter(self.frames(arms, 0, .1))) if arms else {}
        count = round(len(a) + (len(b) - len(a)) * share)
        for i in range(count):
            x = i / (count - 1)
            one, two = ({n: self.at(clip, t, n) for n in self.rest} for clip, t in ((a, x), (b, (x + ahead) % 1)))
            frame = {}
            for n in self.rest:
                frame[n] = np.eye(4)
                frame[n][:3, :3] = rotation(slerp(one[n][0], two[n][0], share))
                frame[n][:3, 3] = one[n][1] + (two[n][1] - one[n][1]) * share
                if arms and not n.startswith(("root", "pelvis", "thigh", "calf", "foot", "ball")):
                    lean = .45 if n.startswith(("spine", "neck", "head")) else 1
                    frame[n][:3, :3] = rotation(slerp(quaternion(frame[n][:3, :3]), quaternion(clean(hold[n])), lean))
            yield frame

    @staticmethod
    def at(clip, share, bone):
        x = share * (len(clip) - 1)
        i = min(int(x), len(clip) - 2)
        a, b = clip[i][bone], clip[i + 1][bone]
        return slerp(quaternion(clean(a)), quaternion(clean(b)), x - i), a[:3, 3] + (b[:3, 3] - a[:3, 3]) * (x - i)

    def frames(self, name, first, last):
        clip = next(a for a in self.doc["animations"] if a["name"] == name)
        tracks = {(c["target"]["node"], c["target"]["path"]): clip["samplers"][c["sampler"]] for c in clip["channels"]}
        data = {k: (self.accessor(s["input"])[:, 0], self.accessor(s["output"])) for k, s in tracks.items()}
        end = max(t[-1] for t, _ in data.values())
        for time in np.linspace(first * end, last * end, max(2, round((last - first) * end * 30) + 1)):
            def value(node, path, default):
                if (node, path) not in data:
                    return np.array(self.nodes[node].get(path, default), float)
                times, values = data[node, path]
                i = min(max(np.searchsorted(times, time, "right") - 1, 0), len(times) - 1)
                j = min(i + 1, len(times) - 1)
                t = 0 if i == j else np.clip((time - times[i]) / (times[j] - times[i]), 0, 1)
                return slerp(values[i], values[j], t) if path == "rotation" else values[i] + (values[j] - values[i]) * t
            world = {}
            def find(node):
                if node not in world:
                    m = np.eye(4)
                    m[:3, :3] = rotation(value(node, "rotation", (0, 0, 0, 1))) * value(node, "scale", (1, 1, 1))
                    m[:3, 3] = value(node, "translation", (0, 0, 0))
                    world[node] = find(self.parent[node]) @ m if node in self.parent else m
                return world[node]
            yield {n: FLIP @ find(self.names[n]) @ FLIP for n in self.rest}


class MixamoSource:
    """Use the local 30 fps samples from tools/mixamo_read.py."""
    def __init__(self, path):
        with np.load(path) as data:
            mapped = {i: BONES[bone] for i, bone in enumerate(data["bones"]) if bone in BONES}
            self.rest = {name: AXES @ matrix @ AXES for i, matrix in enumerate(unit(data["rest"]))
                         if (name := mapped.get(i))}
            self.samples = [{name: AXES @ sample[i] @ AXES for i, name in mapped.items()}
                            for sample in unit(data["frames"])]

    def frames(self, *_):
        return iter(self.samples)


def retarget(bones, source, moves=MOVES, stage=None):
    column = lambda values: np.array(values, float).reshape(4, 4).T
    local = {b["name"]: column(b["matrix"]) for b in bones}
    up = {b["name"]: bones[b["parentBoneIndex"]]["name"] if b["parentBoneIndex"] >= 0 else None for b in bones}
    resting = {b["name"]: column(b["animation"]["keys"][0]["values"]) for b in bones}
    rest = {}
    for b in bones:  # parents come first
        rest[b["name"]] = rest[up[b["name"]]] @ local[b["name"]] if up[b["name"]] else local[b["name"]]
    missing = [n for n in ("pelvis", "spine_01", "head", "thigh_l", "foot_r", "hand_l") if n not in rest or n not in source.rest]
    if missing:
        raise SystemExit(f"skeletons do not match: {missing}")
    align = {}
    for name in rest:
        if name not in source.rest:
            continue
        stem, side = name[:-2], name[-2:]
        align[name] = np.eye(3)
        if stem in NEXT:
            mine, theirs = (t[NEXT[stem] + side][:3, 3] - t[name][:3, 3] for t in (rest, source.rest))
            align[name] = between(mine, theirs)
        elif stem == "hand":
            align[name] = align["lowerarm" + side]
    leg = lambda t: sum(np.linalg.norm(t[a + "_l"][:3, 3] - t[b + "_l"][:3, 3]) for a, b in (("thigh", "calf"), ("calf", "foot")))
    ratio = leg(rest) / leg(source.rest)
    for clip, (parts, spine, head, loops) in moves.items():
        poses = []
        for part in [parts] if isinstance(parts, tuple) else parts:
            for frame in source.mix(*part) if isinstance(parts, tuple) else source.frames(*part):
                now = {}
                for b in bones:
                    name = b["name"]
                    now[name] = now[up[name]] @ local[name] if up[name] else local[name].copy()
                    if stage is None and clip not in GRIPS and name.split("_")[0] in FINGERS:
                        now[name] = now[up[name]] @ resting[name]  # loose hands, not the library's fists
                    elif name in align:
                        turn = clean(frame[name]) @ clean(source.rest[name]).T
                        share = head if name in ("head", "neck_01") else spine if name.startswith("spine") else 1
                        turn = partial(turn, share) if share < 1 else turn
                        now[name][:3, :3] = turn @ align[name] @ clean(rest[name])
                        if name == "pelvis":
                            move = (frame[name][:3, 3] - source.rest[name][:3, 3]) * ratio
                            now[name][:3, 3] = rest[name][:3, 3] + move
                poses.append(now)
        if stage is not None:
            stage(clip, poses, rest)
            yield clip, 0, [{n: np.linalg.inv(p[up[n]]) @ m if up[n] else m for n, m in p.items()} for p in poses]
            continue
        # Heels and toes rest on the floor at the lowest point of the clip.
        drop = min(p[f][1, 3] - rest[f][1, 3] for p in poses for f in ("foot_l", "foot_r", "ball_l", "ball_r"))
        for pose in poses:
            for m in pose.values():
                m[1, 3] -= drop
        # Ground speed of the clip: how fast the standing foot slides back under the body.
        speed = 0
        if clip in ("stroll", "jog", "sneak", "sprint", "push"):
            slides = []
            for a, b in zip(poses, poses[1:]):
                foot = min(("ball_l", "ball_r"), key=lambda f: a[f][1, 3])
                if max(a[foot][1, 3], b[foot][1, 3]) - rest[foot][1, 3] < .035:
                    slides.append((b[foot][2, 3] - a[foot][2, 3]) * 30)
            speed = float(np.median(slides))
            if clip == "sprint":
                speed = 5.5  # too few footfalls to measure; this is the stride of the clip against its cadence
            assert speed > .3, (clip, speed)
        if loops:
            poses[-1] = poses[0]
        yield clip, speed, [{n: np.linalg.inv(p[up[n]]) @ m if up[n] else m for n, m in p.items()} for p in poses]


def traversal_stage(tracks, floor):
    def stage(clip, poses, rest):
        hips = np.array([p["pelvis"][:3, 3] for p in poses])
        ankles = np.array([min(p[f][1, 3] - rest[f][1, 3] for f in FEET) for p in poses])
        # The contact samples are taken from the FBX, then fitted to the retargeted rig.
        track = {"seconds": round((len(poses) - 1) / 30, 5)}
        shifts = np.zeros_like(hips)
        if clip == "freehang":
            hands = np.array([np.mean([p[f][:3, 3] for f in ("hand_l", "hand_r")], axis=0) for p in poses])
            end = hips[-1].copy()
            end[1] = np.median(ankles[-6:])
            # Keep the hanging hands by the lip as weight shifts onto the ledge.
            # Source root motion takes over as the first foot plants on the slab.
            lip = hands[0].copy()
            for frame in range(len(poses)):
                release = np.clip((frame - 24) / 24, 0, 1)
                shifts[frame] = (lip - hands[frame]) * (1 - release)
            path = hips + shifts - end
            path[:, 1] -= hips[-1, 1] - end[1]
            track["lip"] = [round(float(v), 5) for v in lip - end]
            shifts -= path + end
        elif clip == "hardland":
            impact = 19
            base = np.median(ankles[impact:])
            path = np.zeros_like(hips)
            path[:, 1] = np.maximum(0, ankles - base)
            path[impact:, 1] = 0
            track["impact"] = impact
            shifts[:, 1] = -base - path[:, 1]
            shifts[:, (0, 2)] = -hips[:, (0, 2)]
        elif clip == "climbtop":
            # Root motion carries her up and over; the pose stays on the spot, standing on the floor it started from.
            path = hips - hips[0]
            shifts = -path
            shifts[:, 1] -= ankles[0]
        elif clip == "roll":
            path = hips - hips[0]
            path[:, 1] = 0
            shifts = -path
            shifts[:, 1] = -min(ankles)
        else:
            path = None
            shifts[:, 1] = -min(ankles)
            # Both ends are a stable low stance. Keep the full left turn between them.
            shifts[:, (0, 2)] = -hips[0, (0, 2)]
        if path is not None:
            track["path"] = path.round(5).tolist()
        for pose, shift in zip(poses, shifts):
            for matrix in pose.values():
                matrix[:3, 3] += shift + (0, floor, 0)
        tracks[clip] = track
    return stage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("person", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--cast", action="store_true", help="Append only cover and hardland, leaving all other clips intact")
    parser.add_argument("--clips", nargs="+", help="Append only these Mixamo clips, leaving all other clips intact")
    parser.add_argument("--mixamo", type=Path, default=MIXAMO, help="Folder of sampled FBXs from tools/mixamo_read.py")
    args = parser.parse_args()
    path = args.person if args.person.suffix else Path("public/people") / f"{args.person}.babylon"
    doc = json.loads(path.read_text(encoding="utf-8"))
    [skeleton] = doc["skeletons"]
    if args.clips:
        args.cast = True
    clips = tuple(args.clips) if args.clips else CAST_CLIPS if args.cast else tuple(c for c in TRAVERSAL if c != "climbtop")
    # Remove only our ranges and keys. Other clips may have been appended since the last run.
    replaced = [r for r in skeleton["ranges"] if r["name"] in clips or (not args.cast and r["name"] in MOVES)]
    skeleton["ranges"] = [r for r in skeleton["ranges"] if r not in replaced]
    at = max(r["to"] for r in skeleton["ranges"])
    for b in skeleton["bones"]:
        keys = b["animation"]["keys"]
        b["animation"]["keys"] = [k for k in keys if k["frame"] <= at and
                                  not any(r["from"] <= k["frame"] <= r["to"] for r in replaced)]

    def append(moves):
        nonlocal at
        for clip, speed, frames in moves:
            start = at + 2
            at = start + len(frames) - 1
            skeleton["ranges"].append({"name": clip, "from": start, "to": at})
            if speed:
                speeds[clip] = round(speed, 4)
            for b in skeleton["bones"]:
                values = [[round(float(v), 5) + 0. for v in f[b["name"]].T.ravel()] for f in frames]
                keys = b["animation"]["keys"]
                if keys[-1]["frame"] < start - 2:
                    keys.append({"frame": start - 2, "values": keys[-1]["values"]})
                for i, v in enumerate(values):
                    if 0 < i < len(values) - 1 and v == values[i - 1] == values[i + 1]:
                        continue
                    keys.append({"frame": start + i, "values": v})
                b["animation"]["to"] = at
            print(f"{clip}: frames {start}-{at}, {speed:.2f} m/s")

    metadata = skeleton.setdefault("metadata", {})
    speeds = {}
    if not args.cast:
        append(retarget(skeleton["bones"], Source(UAL)))
        metadata["moves"] = speeds
    tracks = metadata.setdefault("traversal", {})
    floor = -next(mesh for mesh in doc["meshes"] if mesh["name"] in ("solid", "face"))["position"][1]
    for clip in clips:
        source = MixamoSource(args.mixamo / f"clip-{TRAVERSAL[clip]}.npz")
        append(retarget(skeleton["bones"], source, {clip: ([(clip, 0, 1)], 1, 1, False)},
                        stage=traversal_stage(tracks, floor)))

    target = args.out / path.name if args.out else path
    target.parent.mkdir(parents=True, exist_ok=True)
    staged = None
    try:
        with NamedTemporaryFile(mode="w", dir=target.parent, encoding="utf-8", delete=False) as handle:
            staged = Path(handle.name)
            json.dump(doc, handle, separators=(",", ":"), ensure_ascii=False)
        staged.replace(target)
    finally:
        if staged is not None:
            staged.unlink(missing_ok=True)
    print(target, target.stat().st_size)


if __name__ == "__main__":
    main()
