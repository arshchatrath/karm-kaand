"""Kabir's other moves, put on his new skeleton when he is packed.

Walking, climbing out of a crouch, sitting down and the like come from the Quaternius library with the
settings of player_moves.py. The four Mixamo moves are carried over from the Kabir already in the game.
"""

import numpy as np

from player_moves import MOVES, Source, clean, quaternion, retarget, rotation, slerp, traversal_stage

CARRIED = ("freehang", "hardland", "roll", "cover")
OWN = ("talk", "sit", "sittalk")  # leads_motion.py poses these for his body
ORDER = ("idle", "walk", "habit", "stand", "stroll", "jog", "crouch", "sneak", "jump", "talk", "interact", "pickup", "push", "sitdown",
         "sit", "sittalk", "standup", "fix", "sprint", "hit", "punch", "dance", *CARRIED)
SPRINT = 5.5  # m/s for the old Kabir's legs, see player_moves.py
column = lambda values: np.array(values, float).reshape(4, 4).T


class Clips:
    """Local matrices of every bone for each frame of a packed skeleton."""

    def __init__(self, skeleton):
        self.bones = skeleton["bones"]
        self.up = {b["name"]: self.bones[b["parentBoneIndex"]]["name"] if b["parentBoneIndex"] >= 0 else None for b in self.bones}
        self.rest = self.world({b["name"]: column(b["matrix"]) for b in self.bones})
        self.ranges = {r["name"]: (r["from"], r["to"]) for r in skeleton["ranges"]}
        self.tracks = {}
        for b in self.bones:
            keys = b["animation"]["keys"]
            self.tracks[b["name"]] = np.array([k["frame"] for k in keys]), [column(k["values"]) for k in keys]

    def world(self, local):
        out = {}
        for b in self.bones:  # parents come first
            name, up = b["name"], self.up[b["name"]]
            out[name] = out[up] @ local[name] if up else local[name]
        return out

    def frames(self, clip):
        first, last = self.ranges[clip]
        return [{n: poses[np.searchsorted(times, f, "right") - 1] for n, (times, poses) in self.tracks.items()} for f in range(first, last + 1)]


class Carried:
    """A finished clip with its travel put back, in the form retarget() reads."""

    def __init__(self, old, clip, track, floor):
        self.rest = {n: m for n, m in old.rest.items() if n != "Root"}
        self.samples = [old.world(f) for f in old.frames(clip)]
        for i, sample in enumerate(self.samples):
            shift = np.array(track["path"][i] if "path" in track else (0, 0, 0), float) - (0, floor, 0)
            for m in sample.values():
                m[:3, 3] += shift

    def frames(self, *_):
        return iter(self.samples)


def mixed(a, b, share):
    out = {}
    for name in a:
        m = np.eye(4)
        m[:3, :3] = rotation(slerp(quaternion(clean(a[name])), quaternion(clean(b[name])), share))
        m[:3, 3] = a[name][:3, 3] + (b[name][:3, 3] - a[name][:3, 3]) * share
        out[name] = m
    return out


def leg(rest):
    return sum(np.linalg.norm(rest[a + "_l"][:3, 3] - rest[b + "_l"][:3, 3]) for a, b in (("thigh", "calf"), ("calf", "foot")))


def add(data, old, library):
    """Give a packed person (data) every move of the old one."""
    [skeleton], [before] = data["skeletons"], old["skeletons"]
    mine, theirs = Clips(skeleton), Clips(before)
    clips = {name: mine.frames(name) for name in mine.ranges}
    speeds = {}
    wanted = {name: move for name, move in MOVES.items() if name not in OWN}
    for clip, speed, frames in retarget(skeleton["bones"], Source(library), wanted):
        clips[clip] = frames
        if speed:
            speeds[clip] = round(speed, 4)
    speeds["sprint"] = round(before["metadata"]["moves"]["sprint"] * leg(mine.rest) / leg(theirs.rest), 4)
    # Getting on and off a chair ends and starts in his own seated pose.
    chair, down, rise = clips["sit"][0], clips["sitdown"], clips["standup"]
    ease = lambda t: t * t * t * (t * (6 * t - 15) + 10)
    clips["sitdown"] = [mixed(f, chair, ease(np.clip((i / (len(down) - 1) - .25) / .75, 0, 1))) for i, f in enumerate(down)]
    clips["standup"] = [mixed(chair, f, ease(np.clip(i / (len(rise) - 1) / .75, 0, 1))) for i, f in enumerate(rise)]
    travel, was = {}, before["metadata"]["traversal"]
    floor = -next(m for m in old["meshes"] if m["name"] in ("solid", "face"))["position"][1]
    for clip in CARRIED:
        source = Carried(theirs, clip, was[clip], floor)
        for _, _, frames in retarget(skeleton["bones"], source, {clip: ([(clip, 0, 1)], 1, 1, False)}, stage=traversal_stage(travel, 0)):
            clips[clip] = frames
    write(skeleton, clips)
    skeleton["metadata"] |= {"moves": speeds, "traversal": travel}


def write(skeleton, clips):
    at, ranges, keys = 0, [], {b["name"]: [] for b in skeleton["bones"]}
    for clip in ORDER:
        frames = clips[clip]
        ranges.append({"name": clip, "from": at, "to": at + len(frames) - 1})
        for name, track in keys.items():
            values = np.array([f[name].T.ravel() for f in frames]).round(5) + 0.
            for i, v in enumerate(values):
                if 0 < i < len(values) - 1 and (v == values[i - 1]).all() and (v == values[i + 1]).all():
                    continue
                track.append({"frame": at + i, "values": v.tolist()})
        at += len(frames) + 1
    skeleton["ranges"] = ranges
    for b in skeleton["bones"]:
        b["animation"] |= {"keys": keys[b["name"]]}
