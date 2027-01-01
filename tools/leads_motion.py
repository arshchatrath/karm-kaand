"""The six clips every lead has: idle, walk, habit, talk, sit and sittalk.

The walk is a retargeted Quaternius clip (CC0) with planted feet; the rest is posed here, so hands
land on laps and hair instead of near them. Every clip is a closed loop.
"""
import math

from mathutils import Matrix, Quaternion, Vector
import numpy as np

import people_blender as base
from people_blender import Puppet, hand_axes, hang, loosen, plant, resample, smooth

SIDE, FRONT, UP = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
SEAT = .45
CHAIR_BACK = .29  # how far behind the feet the other seated people of the game have their hips


def turn(puppet, now, bone, axis, degrees):
    puppet.turn(now, bone, Quaternion(axis, math.radians(degrees)))


def rest_hands(puppet, now):
    """Loosely curled fingers, with the thumb resting beside the hand instead of standing off it."""
    puppet.relax(now)
    for s in "lr":
        thumb = now[f"thumb_03_{s}"].translation - now[f"thumb_01_{s}"].translation
        fingers = now[f"middle_03_{s}"].translation - now[f"hand_{s}"].translation
        puppet.turn(now, f"thumb_01_{s}", Quaternion(thumb.cross(fingers).normalized(), math.radians(24)))


def beat(t, *moments):
    """Sum of smooth bumps at (centre, half width, height) on a loop of length 1."""
    total = 0
    for centre, half, height in moments:
        gap = abs((t - centre + .5) % 1 - .5) / half
        if gap < 1:
            total += height * (1 - gap * gap * (3 - 2 * gap))
    return total


def track(t, keys):
    """Smooth closed path through (time, values...) keys."""
    keys = sorted(keys)
    keys = [(keys[-1][0] - 1, *keys[-1][1:]), *keys, (keys[0][0] + 1, *keys[0][1:])]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t < b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = u * u * u * (u * (6 * u - 15) + 10)
            return [x + (y - x) * u for x, y in zip(a[1:], b[1:])]
    return list(keys[-1][1:])


def alive(puppet, now, t, amount=1.):
    """Breathing and the small drift of a head that is never quite still. Whole numbers of cycles only."""
    wave = lambda n, shift=0.: math.sin(math.tau * (n * t + shift))
    turn(puppet, now, "spine_02", SIDE, -.35 * wave(2) * amount)
    turn(puppet, now, "spine_03", SIDE, -.75 * wave(2, -.04) * amount)
    turn(puppet, now, "neck_01", SIDE, .8 * wave(2, -.02) * amount)
    turn(puppet, now, "head", UP, (1.2 * wave(1, .1) + .7 * wave(3, .4)) * amount)
    turn(puppet, now, "head", FRONT, (.7 * wave(1, .35) + .3 * wave(2, .7)) * amount)
    turn(puppet, now, "head", SIDE, (.5 * wave(1, .6) + .35 * wave(3)) * amount)


def stand(puppet, t, cast, arms="lr"):
    now = {n: m.copy() for n, m in puppet.rest.items()}
    sway = math.sin(math.tau * t)
    hips = now["pelvis"].copy()
    hips.translation += Vector((.020 + .006 * sway, .006 + .003 * sway, cast.get("sink", -.012)))
    puppet.move(now, "pelvis", hips)
    turn(puppet, now, "pelvis", FRONT, 2.4 + .3 * sway)
    turn(puppet, now, "spine_01", FRONT, -2.4)
    turn(puppet, now, "spine_03", FRONT, -1.2 - .3 * sway)
    turn(puppet, now, "neck_01", FRONT, .8)
    turn(puppet, now, "spine_02", SIDE, cast.get("slouch", 0))
    turn(puppet, now, "neck_01", SIDE, -cast.get("slouch", 0) * .8)
    for s, x, y, toe in (("l", .090, -.012, 8), ("r", -.088, .022, -13)):
        foot = puppet.rest[f"foot_{s}"]
        turned = Quaternion(UP, math.radians(toe)).to_matrix() @ foot.to_3x3().normalized()
        puppet.reach(now, f"thigh_{s}", f"calf_{s}", f"foot_{s}", Vector((x, foot.translation.y + y, foot.translation.z)),
                     Vector((x * .5, -1, 0)), turned)
    alive(puppet, now, t)
    for s in arms:
        hang(puppet, now, s)
    rest_hands(puppet, now)
    return now


def bring(puppet, now, side, goal, pole, fingers, palm, share):
    """Blend one arm from where it is to a goal; share 0..1."""
    if share <= 1e-4:
        return
    hand = f"hand_{side}"
    here, held = now[hand].translation.copy(), now[hand].to_quaternion()
    aimed = puppet.hand(side, fingers, palm).to_quaternion()
    sign = 1 if side == "l" else -1
    hanging = Vector((sign * .3, 1, 0))
    puppet.reach(now, f"upperarm_{side}", f"lowerarm_{side}", hand, here.lerp(goal, share), hanging.lerp(pole, share),
                 held.slerp(aimed, share).to_matrix())


def tuck(puppet, now, t):
    """Ira: hooks a loose strand with two fingers and draws it back over her left ear."""
    raised = float(smooth(.10, .30, t) * (1 - smooth(.62, .84, t)))
    if raised <= 0:
        return
    along = float(smooth(.30, .52, t))
    turn(puppet, now, "head", FRONT, 5.5 * raised)
    turn(puppet, now, "head", SIDE, 4.5 * raised)
    turn(puppet, now, "head", UP, -5 * raised)
    turn(puppet, now, "clavicle_l", FRONT, -7 * raised)
    head = now["head"]
    spot = lambda x, y, z: head @ (puppet.rest["head"].inverted() @ (puppet.rest["head"].translation + Vector((x, y, z))))
    # The wrist stays outside the head; the fingertips do the work.
    front, behind = spot(.122, -.100, -.030), spot(.124, -.012, -.052)
    goal = front.lerp(behind, along) + Vector((.012, 0, .018)) * math.sin(math.pi * along)
    # Out and forward on the way, clear of the dupatta.
    goal += Vector((.30, -.34, 0)) * math.sin(math.pi * raised)
    fingers = Vector((-.42, .45, .78)).lerp(Vector((-.45, .80, .42)), along)
    bring(puppet, now, "l", goal, Vector((.75, -.25, -1)), fingers, Vector((-.80, .35, -.45)), raised)


def pinch(puppet, now, t):
    """Kabir: pushes his glasses up by the bridge."""
    raised = float(smooth(.18, .36, t) * (1 - smooth(.56, .76, t)))
    if raised <= 0:
        return
    push = float(smooth(.38, .45, t) * (1 - smooth(.50, .58, t)))
    turn(puppet, now, "head", SIDE, 5 * raised - 2 * push)
    turn(puppet, now, "clavicle_r", FRONT, 5 * raised)
    head = now["head"]
    in_head = lambda spot: head @ (puppet.rest["head"].inverted() @ (puppet.rest["head"].translation + Vector(spot)))
    bridge = in_head((-.004, -.130, .032 + .006 * push))
    aim = Vector((-.55, -.05, -1)), Vector((.55, .50, .67)), Vector((.30, .88, -.35))
    # Put the fingertip, not the wrist, on the bridge.
    last = puppet.rig.data.bones["index_03_r"]
    tip = puppet.rest["index_03_r"].inverted() @ (puppet.rig.matrix_world @ last.tail_local)
    goal = in_head((-.090, -.200, -.090))
    for _ in range(4):
        trial = {bone: place.copy() for bone, place in now.items()}
        bring(puppet, trial, "r", goal, *aim, 1)
        goal = goal + bridge - trial["index_03_r"] @ tip
    goal += Vector((-.05, -.08, 0)) * math.sin(math.pi * raised)
    bring(puppet, now, "r", goal, *aim, raised)
    # Only the first finger reaches the bridge; the others fold away.
    for finger, bend in (("middle", 34), ("ring", 46), ("pinky", 50)):
        for joint, share in (("01", 1), ("02", 1.35), ("03", .7)):
            bone = f"{finger}_{joint}_r"
            along = now[bone].to_3x3() @ puppet.rest[bone].to_3x3().inverted() @ (puppet.rest[f"{finger}_02_r"].translation - puppet.rest[f"{finger}_01_r"].translation)
            palm = now["hand_r"].to_3x3() @ puppet.rest["hand_r"].to_3x3().inverted() @ hand_axes(puppet.rig, "r")["palm"]
            turn(puppet, now, bone, along.cross(palm).normalized(), bend * share * raised)


def scratch(puppet, now, t):
    """Manu: a sheepish scratch at the back of his head."""
    raised = float(smooth(.04, .22, t) * (1 - smooth(.72, .92, t)))
    if raised <= 0:
        return
    itch = math.sin(math.tau * 14 * t) * float(smooth(.24, .30, t) * (1 - smooth(.62, .70, t)))
    turn(puppet, now, "neck_01", SIDE, 7 * raised)
    turn(puppet, now, "head", FRONT, 5 * raised)
    turn(puppet, now, "head", UP, -9 * raised)
    goal = now["head"].translation + Vector((-.105, .115, .060 + .010 * itch))
    turn(puppet, now, "clavicle_r", FRONT, 14 * raised)
    between = math.sin(math.pi * raised)
    goal = goal + Vector((-.10, -.24, -.02)) * between
    pole = Vector((-1, -.15, .25)) + Vector((-.2, .3, -1.6)) * between
    bring(puppet, now, "r", goal, pole, Vector((.80, .12, .45)), Vector((.35, -.90, -.1)), raised)


HABITS = {"ira": tuck, "kabir": pinch, "manu": scratch}


def speak(puppet, now, t, size):
    """Head and body accents that belong to talking."""
    nod = beat(t, (.08, .05, 1), (.27, .04, .7), (.46, .06, 1), (.71, .05, .8), (.88, .04, .6))
    look = track(t, [(0, 0), (.18, 5), (.36, -3), (.55, 4), (.75, -6), (.9, -1)])[0]
    turn(puppet, now, "head", SIDE, 4.2 * nod * size)
    turn(puppet, now, "head", UP, look * size)
    turn(puppet, now, "head", FRONT, track(t, [(0, 0), (.3, 3), (.6, -2.5), (.85, 1.5)])[0] * size)
    turn(puppet, now, "spine_03", UP, look * .25 * size)
    turn(puppet, now, "spine_02", SIDE, 1.6 * beat(t, (.30, .22, 1), (.72, .18, .8)) * size)


def talk(puppet, t, cast):
    now = stand(puppet, t, cast)
    speak(puppet, now, t, 1)
    chest = now["spine_03"].translation
    # Right hand explains, left joins once; small, close to the body.
    x, y, z, share, open_palm = track(t, [(0, -.17, -.25, -.16, 0, 0), (.10, -.15, -.27, -.13, .9, .2), (.22, -.21, -.31, -.09, 1, 1),
                                          (.33, -.14, -.28, -.15, .95, .3), (.45, -.19, -.32, -.07, 1, .8), (.60, -.17, -.26, -.18, .55, .2),
                                          (.72, -.17, -.25, -.20, 0, 0)])
    bring(puppet, now, "r", chest + Vector((x, y, z)), Vector((-.55, .55, -1)), Vector((.28 - .35 * open_palm, -1, .22)),
          Vector((.75 - .35 * open_palm, .1, .15 + .75 * open_palm)), share)
    x, y, z, share = track(t, [(0, .17, -.25, -.18, 0), (.36, .17, -.25, -.18, 0), (.50, .18, -.30, -.10, .9), (.64, .15, -.28, -.15, .85),
                               (.82, .17, -.25, -.20, 0)])
    bring(puppet, now, "l", chest + Vector((x, y, z)), Vector((.55, .55, -1)), Vector((-.10, -1, .22)), Vector((-.45, .1, .75)), share)
    return now


def seated(puppet, t, cast, speaking=False):
    now = {n: m.copy() for n, m in puppet.rest.items()}
    rest = puppet.rest
    hips = now["pelvis"].copy()
    ankle = rest["foot_l"].translation
    hips.translation = Vector((0, rest["pelvis"].translation.y, SEAT + cast["seat"]))
    puppet.move(now, "pelvis", hips)
    turn(puppet, now, "pelvis", SIDE, -7)
    turn(puppet, now, "spine_01", SIDE, 7)
    turn(puppet, now, "spine_02", SIDE, 3 + cast.get("slouch", 0))
    turn(puppet, now, "neck_01", SIDE, -2 - cast.get("slouch", 0))
    for s, sign in (("l", 1), ("r", -1)):
        foot = rest[f"foot_{s}"]
        ahead = (rest["thigh_l"].translation - rest["calf_l"].translation).length
        turned = Quaternion(UP, math.radians(5 * sign)).to_matrix() @ foot.to_3x3().normalized()
        goal = Vector((sign * cast["knees"], hips.translation.y - ahead + .055 + (.03 if s == "r" else -.02), ankle.z))
        puppet.reach(now, f"thigh_{s}", f"calf_{s}", f"foot_{s}", goal, Vector((sign * .10, -.35, 1)), turned)
    alive(puppet, now, t, .8)
    if speaking:
        speak(puppet, now, t, .85)
    for s, sign in (("l", 1), ("r", -1)):
        hang(puppet, now, s)
        thigh, knee = now[f"thigh_{s}"].translation, now[f"calf_{s}"].translation
        lap = thigh.lerp(knee, .60 if s == "l" else .52) + Vector((-sign * .012, 0, cast["lap"]))
        lap.z += .001 * math.sin(math.tau * 2 * t)
        # Hands lie on the thighs, fingers forward and a little inward.
        bring(puppet, now, s, lap, Vector((sign * .8, .75, -.5)), Vector((-sign * .32, -1, -.10)), Vector((0, .06, -1)), 1)
        if speaking and s == "r":
            x, y, z, share = track(t, [(0, 0, 0, 0, 0), (.12, .03, -.02, .13, 1), (.24, -.05, -.06, .17, 1), (.36, .02, -.03, .12, 1),
                                       (.48, -.03, -.05, .15, 1), (.62, 0, 0, 0, 0)])
            bring(puppet, now, s, lap + Vector((x, y, z)), Vector((-.7, .8, -.7)), Vector((.12, -1, .28)), Vector((.55, .1, .25)), share)
    rest_hands(puppet, now)
    return now


def poses(name, rig, cast):
    """World matrices of every bone for every frame of the six clips, plus the walking speed."""
    source_rest, motion = base.read_source({"walk": "Walk_Loop"})
    puppet = Puppet(rig, source_rest)
    base.ARM_ROOM = cast["arm_room"]
    loop = lambda count, make: [make(i / count) for i in range(count)]
    clips = {"idle": loop(180, lambda t: stand(puppet, t, cast))}

    length, count, ease = cast["gait"]
    source = resample(motion["Walk_Loop"], count)
    walk = [puppet.pose(f, length) for f in [*source, source[0]]]
    stride = max(abs(now["foot_l"].translation.y - now["foot_r"].translation.y) for now in walk)
    for now in walk:
        rest_hands(puppet, now)
        apart = (now["foot_l"].translation.y - now["foot_r"].translation.y) / stride
        planted = math.tanh((now["foot_r"].translation.z - now["foot_l"].translation.z) / .05)
        loosen(puppet, now, ease, -apart, planted)
        turn(puppet, now, "spine_02", SIDE, cast.get("slouch", 0))
        turn(puppet, now, "neck_01", SIDE, -cast.get("slouch", 0) * .8)
        for s, swing in (("l", apart), ("r", -apart)):
            hang(puppet, now, s, swing * cast["swing"])
    speed, slide = plant(puppet, walk)

    def habit(t):
        now = stand(puppet, t, cast)
        HABITS[name](puppet, now, t)
        return now

    clips["walk"] = walk
    clips["habit"] = loop(180, habit)
    clips["talk"] = loop(240, lambda t: talk(puppet, t, cast))
    clips["sit"] = loop(150, lambda t: seated(puppet, t, cast))
    clips["sittalk"] = loop(240, lambda t: seated(puppet, t, cast, True))
    for key, frames in clips.items():
        if key != "walk":
            frames.append(frames[0])
    return clips, speed, slide
