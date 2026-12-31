"""The flat roof of the coaching building at golden hour, chapter 02: Kabir and Ira talk alone.

Draw the signs, notes, chalk and floor marks once with python tools/places/rooftop.py --signs.
Build, look and bake through tools/place.py. Needs the Fab pack "Slum Alley" in KARM_ASSETS/slum
and the cloth prints of tools/places/basti.py --signs.
SUN: one low sun, 10 degrees up in the west-south-west. Its light travels (.92, .27, -.17) in Blender, [.92, -.17, .27] in the game.
"""
from hashlib import sha256
import json
import math
import os
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
PRINTS = ASSETS / "places" / "rooftop-signs"
CLOTHS = ASSETS / "places" / "basti-signs"
X, Y = 9.0, 6.5  # half the roof
SUN = (.92, .27, -.17)
EXPOSURE = 1.3  # the same as "exposure" in rooftop-effects.json
VIEWS = {
    "door": ((-1.6, 1.3, 1.6), (5.6, 4.3, 1.25), 26),
    "corner": ((-4.1, -2.6, 1.5), (-8.6, -4.7, 1.3), 24),
    "washing": ((5.7, -2.7, 1.55), (.4, -.3, 1.3), 27),
    "view": ((-7.5, 1.1, 1.7), (-16, -1.3, .35), 22),
    "wide": ((8.5, -3.6, 2.75), (-2.6, .9, .6), 20),
}


def prints():
    """Every name, price and claim is invented."""
    hand = "font-family:K;color:#1c2f66;font-size:50px;line-height:1.32;padding:44px 40px 0 96px"
    ruled = "background:linear-gradient(90deg,transparent 76px,#d98a8a 76px 79px,transparent 79px),repeating-linear-gradient(#f3ecd8 0 62px,#a9bdd3 62px 65px)"
    page = lambda body: (640, 900, f'<div style="width:100vw;height:100vh;{ruled};{hand}">{body}</div>')
    red = lambda text: f'<span style="color:#b3231c">{text}</span>'
    chalk = lambda w, h, body: (w, h, f'<svg width={w} height={h} style="background:#000;filter:blur(1.6px)" fill=none stroke="#e9e5da" stroke-width=13 stroke-linecap=round>{body}</svg>')
    text = lambda x, y, size, words, turn=0: f'<text x={x} y={y} style="font:{size}px K" fill="#e9e5da" stroke=none transform="rotate({turn} {x} {y})">{words}</text>'
    buti = "".join(f'<g transform="translate({x + (y // 74 % 2) * 37} {y}) scale(.62)"><path d="M0 26q-20-22 0-52q20 30 0 52z" fill="#a8483c"/><path d="M0 26v16M0 36q-14-2-16-14M0 36q14-2 16-14" stroke="#4d6b52" stroke-width=5 fill=none /></g>' for y in range(150, 1000, 74) for x in range(140, 1270, 74))
    return {
        "board": (2800, 860, '<div class="s v" style="transform:scaleX(-1);background:linear-gradient(#f0dfb4,#e6c98e);padding:30px 60px;border:26px solid #9c3a2e">'
                  '<span style="font:290px Y;color:#9c3a2e">मार्जिन कोचिंग</span><b style="font-size:104px;color:#3a5480">NEET की पक्की तैयारी · छत तक हमारा कैंपस</b></div>'),
        "wall": chalk(1500, 1000, '<path d="M560 930V400M640 930V396M720 930V402" stroke-width=26 /><path d="M548 392H640M644 388H734" stroke-width=17 />'
                      '<path d="M420 938H880" stroke-width=9 />' + text(60, 190, 92, "एक टप्पा आउट", -4) + text(70, 300, 70, "बाहर गई तो OUT", -3)
                      + text(990, 170, 80, "राहुल  34") + text(990, 270, 80, "मोनू  12") + text(990, 370, 80, "कबीर  0 , 0") + '<path d="M985 400H1330" stroke-width=7 />'
                      + text(1000, 500, 62, "गेंद खोई: 3") + "".join(f'<path d="M{1010 + i * 34} 560v70" stroke-width=9 />' for i in range(4)) + '<path d="M995 630L1130 560" stroke-width=9 />'),
        "air": chalk(1000, 700, text(90, 260, 230, "AIR 1", -5) + '<path d="M80 300Q300 270 610 252" stroke-width=12 />' + text(120, 420, 84, "यहीं से दिखता है ↗", -3) + text(150, 590, 74, "v² = u² + 2gh")),
        "names": chalk(1500, 700, text(60, 210, 130, "मोनू + नींद", -4) + text(840, 190, 96, "2 साल, 3 मॉक, 0 छुट्टी", 3) + text(120, 400, 84, "छत = आख़िरी बेंच", 2)
                       + "".join(f'<path d="M{980 + i % 5 * 34 + i // 5 * 230} 330v90" stroke-width=9 />' for i in range(9)) + '<path d="M965 420L1150 330" stroke-width=9 />' + text(900, 560, 80, "दिन बचे: 41 40 39")),
        "crease": chalk(1000, 1000, '<path d="M120 780H880M250 780V600M750 780V600M120 640H880" stroke-width=15 />' + text(330, 480, 90, "नो बॉल", 180) + text(640, 940, 70, "6 = OUT", 4)),
        "notice": (1200, 760, '<div class="s v" style="background:#d9a821;color:#5e1010;border:22px solid #5e1010;padding:44px"><span style="font:122px Y">छत पर आना मना है</span>'
                   '<b style="font-size:74px">पकड़े गए तो घर फ़ोन जाएगा</b><b style="font-size:54px;color:#2a2a2a">आज्ञा से: मार्जिन कोचिंग सेंटर</b></div>'),
        "motor": (900, 600, '<div class="s v" style="background:#e4ddca;color:#1d3f8f;border:14px solid #1d3f8f;padding:30px"><b style="font-size:104px;color:#b3231c">पानी की टंकी</b><b style="font-size:66px">भरते ही मोटर बंद करें</b>'
                  '<b style="font-size:52px;color:#333">(कल फिर छत डूबी थी)</b></div>'),
        "page-0": page(f'<b>{red("घर्षण")}</b><br>f = μN<br>a = g(sinθ − μcosθ)<br>N = mg cosθ<br>{red("μ भूल गया फिर से")}<br><br>प्र. 17 ✓<br>प्र. 18 ✗<br>प्र. 19 ?'),
        "page-1": page(f'<b>{red("जीव विज्ञान")}</b><br>माइटोसिस → 2<br>मियोसिस → 4<br><svg width=470 height=250 stroke="#1c2f66" fill=none stroke-width=5><circle cx=110 cy=120 r=90 /><circle cx=340 cy=120 r=90 /><path d="M80 70l50 100M130 70L80 170M320 60v120M360 60v120"/></svg><br>कल टेस्ट है!'),
        "page-2": page(f'<b>लक्ष्य</b><br>{red("180 → 650")}<br>रोज़ 14 घंटे<br><s>रोज़ 14 घंटे</s><br>रोज़ 6 घंटे<br><s>रविवार छुट्टी</s><br><br>इरा से नोट्स<br>वापस लेने हैं'),
        "paper": (1100, 800, '<div style="background:#ddd4bd;color:#2b2925;width:100vw;height:100vh;padding:26px"><span style="font:92px Y">दैनिक छत संवाद</span><hr><b style="font-size:60px">परीक्षा समय पर, नक़ल पर कड़ी नज़र</b>'
                  '<div style="columns:4;font-size:22px;line-height:1.25;margin-top:16px">' + "शहर में गर्मी से राहत नहीं। छात्रों ने कहा तैयारी पूरी है, अभिभावकों ने कहा देखते हैं। विभाग ने जाँच का भरोसा दिया। " * 12 + '</div></div>'),
        "blackboard": (1600, 900, '<div style="background:linear-gradient(120deg,#28352f,#1d2724);width:100vw;height:100vh;position:relative"><svg width=1600 height=900 fill=none stroke="#cfd3c8" stroke-width=6 style="opacity:.62;filter:blur(1.4px)">'
                       '<path d="M160 700H640L160 330zM360 470l70 52-54 74-70-52z"/><path d="M900 640h420M900 640V260"/><path d="M900 640Q1080 250 1290 300"/>'
                       '<g style="font:84px K" fill="#cfd3c8" stroke=none><text x=170 y=180>न्यूटन का दूसरा नियम</text><text x=980 y=780>F = ma</text><text x=700 y=430>θ = 37°</text></g>'
                       '<path d="M80 820Q500 560 900 830T1540 640" stroke-width=120 opacity=.13 /></svg></div>'),
        "bedsheet": (1400, 1120, f'<svg width=1400 height=1120><rect width=1400 height=1120 fill="#e6d8ba"/><rect x=36 y=36 width=1328 height=1048 fill=none stroke="#b03a34" stroke-width=26 /><rect x=78 y=78 width=1244 height=964 fill=none stroke="#2f6a58" stroke-width=9 />'
                     f'<path d="M36 62H1364M36 1058H1364" stroke="#f0c95a" stroke-width=9 stroke-dasharray="22 22"/>{buti}</svg>'),
        "sheet-blue": (1400, 1120, '<div style="width:1400px;height:1120px;background:repeating-linear-gradient(90deg,rgba(38,92,140,.62) 0 46px,transparent 46px 120px),repeating-linear-gradient(rgba(38,92,140,.5) 0 46px,transparent 46px 120px),#e6e8e2;border:solid #24527e;border-width:40px 0"></div>'),
        "towel": (600, 900, '<div style="width:600px;height:900px;background:linear-gradient(#e7743a 0 90px,#f6e2b4 90px 120px,#e7743a 120px 160px,#d5642f 160px 740px,#f6e2b4 740px 770px,#d5642f 770px)"></div>'),
        "kite": (600, 600, '<div style="width:600px;height:600px;background:conic-gradient(#d8342b 0 25%,#f2c230 0 50%,#d8342b 0 75%,#f2c230 0);border:10px solid #7a1a14"></div>'),
    }


def floor_marks():
    """Red: tar over cracks and joints. Green: moss. Blue: bird droppings and lime. One picture for the whole floor."""
    import numpy as np
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    ppm, rng = 110, Random(61)
    w, h = round(2 * X * ppm), round(2 * Y * ppm)
    at = lambda x, y: ((x + X) * ppm, (Y - y) * ppm)
    cloud = lambda cell, seed: Image.fromarray((np.random.default_rng(seed).random((max(2, h // cell), max(2, w // cell))) * 255).astype("uint8")).resize((w, h), Image.BICUBIC)
    rough = Image.blend(cloud(60, 1), cloud(14, 2), .45)
    tar, moss, lime = (Image.new("L", (w, h)) for _ in range(3))
    pen = ImageDraw.Draw(tar)
    for x in np.arange(-X + 3, X, 3):  # screed joints, filled with tar years ago
        pen.line([at(x + rng.uniform(-.01, .01), y) for y in np.arange(-Y, Y + .5, .5)], fill=215, width=5)
    for y in (-3.25, 0, 3.25):
        pen.line([at(x, y + rng.uniform(-.01, .01)) for x in np.arange(-X, X + .5, .5)], fill=215, width=5)
    for x, y, angle, steps in ((-6.5, 1.8, -.5, 34), (-1.5, -2.8, .5, 40), (4.2, .5, -1.9, 26), (-3.6, 3.4, -2.4, 26), (7, -3.4, 2.7, 24)):
        line, turn = [at(x, y)], angle
        for _ in range(steps):
            turn += rng.uniform(-.42, .42) + (angle - turn) * .2
            x, y = x + .13 * math.cos(turn), y + .13 * math.sin(turn)
            line.append(at(x, y))
        pen.line(line, fill=255, width=rng.choice((9, 12, 15)), joint="curve")  # a brushed repair
        pen.line(line[4:], fill=255, width=20, joint="curve")
    for x, y, rx, ry in ((-2.4, -.4, .8, .5), (5.4, -1.5, .5, .75), (-5.4, 3.3, .55, .4), (.3, 2.6, .9, .42)):
        pen.polygon([at(x + rx * math.cos(a / 9 * math.tau) * rng.uniform(.75, 1.1), y + ry * math.sin(a / 9 * math.tau) * rng.uniform(.75, 1.1)) for a in range(9)], fill=235)
    pen = ImageDraw.Draw(moss)
    for lo, hi in (((-X, Y - .5), (X, Y)), ((-X, -Y), (X, -Y + .28)), ((-X, -Y), (-X + .4, Y)), ((X - .3, -Y), (X, 2.4))):
        pen.rectangle([*at(lo[0], hi[1]), *at(hi[0], lo[1])], fill=200)
    for x, y, r in ((-.7, 4.2, 1.3), (-.3, 3.4, .8), (-8.3, 5.7, .9), (5.1, 2.4, .5), (8.4, -5.9, .9), (-1.6, 4.9, 1.1)):
        pen.ellipse([*at(x - r, y + r), *at(x + r, y - r)], fill=230)
    moss = ImageChops.multiply(moss.filter(ImageFilter.GaussianBlur(26)), rough.point(lambda v: max(0, min(255, (v - 100) * 5))))
    pen = ImageDraw.Draw(lime)
    for x, y, spread, count in ((-.6, 4.3, 1.1, 60), (5, 3, .7, 46), (-3, -5.2, 1.8, 70), (8.3, -2.4, .5, 46), (-8.4, 2.2, .5, 34), (2.4, .2, 2.4, 26)):
        for _ in range(count):
            px, py, r = rng.gauss(x, spread * .5), rng.gauss(y, spread * .5), rng.choice((.008, .012, .017, .024))
            pen.ellipse([*at(px - r, py + r * rng.uniform(.6, 1.6)), *at(px + r, py - r)], fill=rng.choice((150, 210, 240)))
    tar = ImageChops.multiply(tar.filter(ImageFilter.GaussianBlur(1.3)), rough.point(lambda v: min(255, 90 + v * 2)))
    Image.merge("RGB", (tar, moss, lime.filter(ImageFilter.GaussianBlur(.8)))).save(PRINTS / "floor-marks.png")


def draw():
    sys.path.insert(0, str(ROOT / "tools"))
    import coaching

    coaching.CSS += f"<style>@font-face{{font-family:K;src:url({coaching.FONT}/Kalam-Regular.ttf)}}</style>"
    coaching.SIGNS = prints()
    coaching.signs(PRINTS)
    floor_marks()


if sys.argv[1:] == ["--signs"]:
    draw()
    raise SystemExit

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

import place_kit as kit  # noqa: E402
from facades import Opening, Panel, masonry
from place_kit import box, calc, load, marked_floor, mesh, part, put, surface, tris, wires  # noqa: E402

kit.SIGNS = PRINTS
rng = Random(204)
scene = bpy.context.scene
SOUTH, NORTH, WEST, EAST = 0, math.pi, -math.pi / 2, math.pi / 2  # the way a front looks
used, obstacles = {}, []


# ---------- materials ----------
def shader(m):
    return m.node_tree, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def over(m, amount, color, how="MIX"):
    """Lay a colour over whatever already feeds the material."""
    t, bsdf = shader(m)
    socket = bsdf.inputs["Base Color"]
    below = socket.links[0].from_socket if socket.links else tuple(socket.default_value)[:3]
    t.links.new(kit.blend(t, amount, below, color, how), socket)


def cloud(t, scale, detail=8, shift=(0, 0, 0)):
    at, n = t.nodes.new("ShaderNodeMapping"), t.nodes.new("ShaderNodeTexNoise")
    at.inputs["Scale"].default_value, at.inputs["Location"].default_value = scale, shift
    t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Position"], at.inputs["Vector"])
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = 1, detail, .62
    t.links.new(at.outputs[0], n.inputs["Vector"])
    return n.outputs[0]


def ramp(t, value, lo, hi, a=0, b=1):
    r = t.nodes.new("ShaderNodeMapRange")
    for i, v in enumerate((lo, hi, a, b), 1):
        r.inputs[i].default_value = v
    t.links.new(value, r.inputs[0])
    return r.outputs[0]


def xyz(t, what="Position"):
    split = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs[what], split.inputs[0])
    return split.outputs


def scan(t, folder, tile):
    kit.credit(kit.PH / folder, folder)
    at, n = t.nodes.new("ShaderNodeMapping"), t.nodes.new("ShaderNodeTexImage")
    at.inputs["Scale"].default_value = (1 / tile,) * 3
    t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Position"], at.inputs["Vector"])
    n.projection, n.projection_blend = "BOX", .2
    n.image = bpy.data.images.load(str(kit.PH / folder / f"{folder}_Diffuse.jpg"), check_existing=True)
    t.links.new(at.outputs[0], n.inputs[0])
    return n.outputs[0]


def aged(name, tint, under="red_brick_03", bare=.5, gain=1.6, foot=None, base="painted_plaster_wall"):
    """Old limewash: it flakes to plaster or brick, black mould runs down from the top, damp climbs from the floor (foot)."""
    m = surface(name, base, tint, 2.4, gain=gain, dirt=.42)
    t, _ = shader(m)
    own = Random(name)
    shift = tuple(own.uniform(0, 40) for _ in range(3))
    size = own.uniform(.8, 1.7)
    flake = calc(t, "ADD", cloud(t, (size, size, size * own.uniform(.7, 1.5)), 10, shift), ramp(t, cloud(t, (.33, .33, .45), 2, shift[::-1]), .36, .66, -.12, .07), clamp=False)
    edge = .72 - bare * .2
    over(m, ramp(t, flake, edge - .1, edge - .01, 0, .3), (.86, .82, .74))
    over(m, ramp(t, flake, edge - .004, edge + .03, 0, .95), scan(t, under, 1.15 if "brick" in under else 2.4))
    over(m, ramp(t, cloud(t, (3.1, 3.1, .22), 9, shift), .5, .72, 0, .85), (.2, .19, .15), "MULTIPLY")
    if foot is not None:
        wet = calc(t, "ADD", ramp(t, xyz(t)[2], foot, foot + .55, .4, 0), ramp(t, cloud(t, (1.3, 1.3, .7), 5), .35, .7, -.2, .2), clamp=False)
        over(m, ramp(t, wet, .08, .3, 0, .75), (.24, .27, .15), "MULTIPLY")
    return m


def picture(m, name, u, v, how="SCREEN", amount=None):
    """Paint drawn on black, laid over a wall or floor where u and v run from 0 to 1."""
    t, _ = shader(m)
    where, image = t.nodes.new("ShaderNodeCombineXYZ"), t.nodes.new("ShaderNodeTexImage")
    t.links.new(u, where.inputs[0])
    t.links.new(v, where.inputs[1])
    image.image, image.extension = bpy.data.images.load(str(PRINTS / f"{name}.png"), check_existing=True), "CLIP"
    t.links.new(where.outputs[0], image.inputs[0])
    if how:
        over(m, ramp(t, cloud(t, (9, 9, 9)), .3, .64, 1, .5) if amount is None else amount, image.outputs[0], how)
    return image.outputs[0]


def along(t, socket, start, length):
    """0 to 1 from start over length metres; a negative length runs backwards."""
    return calc(t, "DIVIDE", calc(t, "SUBTRACT", socket, start, clamp=False), length, clamp=False)


def glow(m, color, strength):
    _, bsdf = shader(m)
    bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (*color, 1), strength
    return m


def sheer(m, through=.55, shadow=.4):
    """Thin cloth and flex: the sun shines through it, and its shadow is soft and coloured."""
    if m.get("sheer"):
        return m
    m["sheer"] = True
    t, bsdf = shader(m)
    out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    socket = bsdf.inputs["Base Color"]
    back, thin, light, ray, clear, last = (t.nodes.new("ShaderNode" + k) for k in ("BsdfTranslucent", "MixShader", "LightPath", "Math", "BsdfTransparent", "MixShader"))
    for target in (back.inputs["Color"], clear.inputs["Color"]):
        if socket.links:
            t.links.new(socket.links[0].from_socket, target)
        else:
            target.default_value = socket.default_value
    thin.inputs[0].default_value = through
    t.links.new(bsdf.outputs[0], thin.inputs[1])
    t.links.new(back.outputs[0], thin.inputs[2])
    ray.operation, ray.inputs[1].default_value = "MULTIPLY", shadow
    t.links.new(light.outputs["Is Shadow Ray"], ray.inputs[0])
    t.links.new(ray.outputs[0], last.inputs[0])
    t.links.new(thin.outputs[0], last.inputs[1])
    t.links.new(clear.outputs[0], last.inputs[2])
    t.links.new(last.outputs[0], out.inputs["Surface"])
    return m


def print_cloth(name, folder=PRINTS):
    m = surface(f"cloth {name}", rough=.95, dirt=0)
    t, bsdf = shader(m)
    n, fade = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeHueSaturation")
    n.image = bpy.data.images.load(str(folder / f"{name}.png"), check_existing=True)
    fade.inputs["Saturation"].default_value, fade.inputs["Value"].default_value = .9, .8
    t.links.new(n.outputs[0], fade.inputs["Color"])
    t.links.new(fade.outputs[0], bsdf.inputs["Base Color"])
    return m


BRICK = surface("brick", "red_brick_03", (.95, .82, .72), 1.15, gain=1.5, dirt=.5)
CEMENT = surface("cement", "worn_plaster_wall", (.78, .74, .68), 2.2, gain=1.15, dirt=.6)
SLAB = surface("slab", "dirty_concrete", (.8, .75, .67), 2, gain=1.25, dirt=.6)
MOSSY = surface("mossy coping", "worn_mossy_plasterwall", (.85, .82, .72), 1.6, gain=1.3, dirt=.5)
CREAM = aged("cream parapet", (.92, .83, .64), bare=.62, foot=0)
AQUA = aged("aqua stair head", (.4, .74, .78), "worn_plaster_wall", .5, foot=0)
INSIDE = aged("stair well", (.72, .68, .55), "worn_plaster_wall", .4)
IRON = surface("rusted angle iron", "rusty_metal_02", (.8, .66, .56), .8, dirt=.2)
BAR = surface("rebar", tint=(.24, .1, .05), rough=.8, dirt=.3)
STEEL = surface("steel", tint=(.62, .61, .58), rough=.3, metal=.7, dirt=.15)
PIPE = surface("old white pipe", tint=(.66, .64, .57), rough=.6, dirt=.55)
WOOD = surface("grey wood", tint=(.24, .17, .11), rough=.8, dirt=.5)
BAMBOO = surface("bamboo", tint=(.46, .33, .16), rough=.7, dirt=.4)
RUBBER = surface("black cable", tint=(.02, .02, .022), rough=.45, dirt=.2)
CLAY = surface("clay", "clay_plaster", (.72, .34, .2), 1, gain=1.3, dirt=.4)
SOIL = surface("dry soil", tint=(.12, .08, .05), dirt=.2)
LEAF = surface("tulsi leaf", tint=(.12, .22, .07), dirt=.15)
STRAW = surface("dry leaf", tint=(.42, .29, .12), dirt=.2)
PAPER = surface("paper edge", tint=(.78, .72, .58), dirt=.2)
TEA = surface("tea", tint=(.4, .16, .05), rough=.2, dirt=0)
GLASS = surface("cutting chai glass", tint=(.55, .5, .42), rough=.12, dirt=0)
DARK = surface("unlit indoors", tint=(.03, .026, .022), dirt=0)
BULB = glow(surface("lit bulb", tint=(1, .8, .5), dirt=0), (1, .62, .26), 7)
BIRD = surface("pigeon", tint=(.12, .125, .14), dirt=0)

t, _ = shader(AQUA)
p = xyz(t)
picture(AQUA, "wall", along(t, p[0], 5.72, 2.25), along(t, p[2], .02, 1.5))
picture(AQUA, "air", along(t, p[1], 3.52, -1.05), along(t, p[2], 1.12, .74))

t, _ = shader(CREAM)
p = xyz(t)
u = calc(t, "ADD", along(t, p[1], -.75, 1.9), calc(t, "MULTIPLY", calc(t, "GREATER_THAN", p[0], 0), 9, clamp=False), clamp=False)  # west side only
picture(CREAM, "names", u, along(t, p[2], .06, .88))


# ---------- models ----------
SWAP = {"Brick_Hollow_Clay": BRICK, "Mortar_Rough": BRICK, "Render_Grey": CEMENT, "Concrete_Cast_Boards": SLAB}


def slum(name, limit=None):
    """One piece of the Fab pack at its own pivot, sharing materials, with textures a 6 GB card can hold."""
    key = (name, limit)
    if key in used:
        return used[key]
    had = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / "slum" / f"SM_F05_{name}.glb"))
    new = [o for o in bpy.data.objects if o not in had]
    o = next(o for o in new if o.type == "MESH")
    me = o.data
    me.transform(o.matrix_world)
    o.parent, o.matrix_world = None, Matrix()
    for i, m in enumerate(me.materials):
        base = m.name.split(".")[0].replace("MI_F05_", "")
        me.materials[i] = SWAP.get(base) or used.setdefault("material " + base, m)
        if me.materials[i] == m:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image and max(n.image.size) > 512:
                    n.image.scale(512, 512)
                    n.image.pack()
            if base.startswith(("Cloth_", "Tarp_")):
                sheer(m)
    if limit and tris(o) > limit:
        o.modifiers.new("d", "DECIMATE").ratio = limit / tris(o)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier="d")
    for other in new:
        bpy.data.objects.remove(other)
    used[key] = (me, None)
    return used[key]


def scanned(name):
    """The largest mesh of a Poly Haven or Quixel item."""
    if name not in used:
        used[name] = max(load(name).values(), key=lambda p: float(p[1][0] * p[1][1] * p[1][2]))
    return used[name]


def donated(name, height, limit):
    if name not in used:
        used[name] = kit.model(name, height=height, limit=limit)
    return used[name]


def place(item, group, at, yaw=0, scale=1, limit=None):
    return part(put(item, at, yaw, scale, limit), group)


def drop(item, group, at, turn=(0, 0, 0), scale=1, limit=None):
    """Put a tipped or stacked thing down so that its lowest point touches at[2]."""
    o = put(item, (0, 0, 0), 0, scale, limit)
    o.data = o.data.copy()
    o.data.transform(Euler(turn).to_matrix().to_4x4() @ Matrix.Diagonal((*o.scale, 1)))
    o.scale = (1, 1, 1)
    o.location = (at[0], at[1], at[2] - min(v.co.z for v in o.data.vertices))
    return part(o, group)


def block(group, lo, hi, mat):
    return part(box("block", tuple(map(min, lo, hi)), tuple(map(max, lo, hi)), mat), group)


def rod(group, a, b, radius, mat, sides=6):
    a, b = Vector(a), Vector(b)
    turn = (b - a).to_track_quat("Z", "Y")
    ring = [turn @ Vector((radius * math.cos(math.tau * i / sides), radius * math.sin(math.tau * i / sides), 0)) for i in range(sides)]
    faces = [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides) for i in range(sides)] + [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))]
    return part(mesh("rod", [tuple(end + p) for end in (a, b) for p in ring], faces, mat), group)


def pipe(group, points, radius, mat, sides=7):
    for a, b in zip(points, points[1:]):
        rod(group, a, b, radius, mat, sides)
    for q in points[1:-1]:
        lathe(((0, -radius * 1.35), (radius * 1.35, -radius * 1.35), (radius * 1.35, radius * 1.35), (0, radius * 1.35)), q, mat, group, sides)


def lathe(profile, at, mat, group, n=14):
    """Turned pots, glasses and bulbs."""
    verts = [(at[0] + r * math.cos(math.tau * i / n), at[1] + r * math.sin(math.tau * i / n), at[2] + z) for r, z in profile for i in range(n)]
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)]
    o = mesh("turned", verts, faces, mat)
    o.data.polygons.foreach_set("use_smooth", [True] * len(faces))
    return part(o, group)


def stop(x0, x1, y0, y1):
    obstacles.append([round(v, 3) for v in ((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)])


def sheet(name, at, w, h, yaw=0, tilt=0, group="signs", flat=False, lean=0):
    """A printed quad: on a wall that looks along yaw, or lying flat."""
    mat = used.get("print " + name) or used.setdefault("print " + name, kit.sign_material(name))
    turn = Matrix.Rotation(yaw, 4, "Z") @ (Matrix() if flat else Matrix.Rotation(math.pi / 2 - lean, 4, "X")) @ Matrix.Rotation(tilt, 4, "Z")
    corners = [Vector(at) + turn @ Vector((x * w / 2, y * h / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return part(mesh(name, corners, [(0, 1, 2, 3)], mat, uv=[(0, 0), (1, 0), (1, 1), (0, 1)]), group)


def grid(points, mat, group, uvs):
    """A two-sided soft surface from rows of points."""
    rows, cols = len(points), len(points[0])
    faces = [(j * cols + i, j * cols + i + 1, (j + 1) * cols + i + 1, (j + 1) * cols + i) for j in range(rows - 1) for i in range(cols - 1)]
    flat, uv = [Vector(p) for row in points for p in row], [c for row in uvs for c in row]
    normal = (flat[1] - flat[0]).cross(flat[cols] - flat[0]).normalized() * .003
    for sign in (1, -1):
        o = mesh("cloth", [p + normal * sign for p in flat], [f if sign > 0 else f[::-1] for f in faces], mat)
        layer = o.data.uv_layers.new()
        for loop in o.data.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
        o.data.polygons.foreach_set("use_smooth", [True] * len(faces))
        part(o, group)


def drape(name, at, w, h, yaw, group="fixtures", folds=5, depth=.035, tile=(1, 1), cols=19, rows=6, wave=0, folder=PRINTS):
    """Cloth hanging from its top edge, with a breeze in it (wave)."""
    mat = used.get("cloth " + name) or used.setdefault("cloth " + name, sheer(print_cloth(name, folder)))
    turn, phase = Matrix.Rotation(yaw, 4, "Z"), rng.uniform(0, 6)
    points, uvs = [], []
    for j in range(rows):
        v = j / (rows - 1)
        points.append([Vector(at) + turn @ Vector((
            (i / (cols - 1) - .5) * w * (1 + .04 * v), depth * (.35 + .8 * v) * math.sin(folds * math.tau * i / (cols - 1) + phase + .5 * v) + wave * v * v * (1 + .4 * math.sin(3 * i / cols + phase)),
            -h * v * (1 + .025 * math.sin(phase + 5 * i / cols)) - .03 * math.sin(math.pi * i / (cols - 1)) - .035 * abs(math.sin(folds * math.pi * i / (cols - 1))))) for i in range(cols)])
        uvs.append([(i / (cols - 1) * tile[0], (1 - v) * tile[1]) for i in range(cols)])
    grid(points, mat, group, uvs)


def leaves(group, at, count, spread, tall, size, mat, seed=1):
    """A bush or tree crown of small two-sided leaves inside an egg."""
    own, verts, faces = Random(seed), [], []
    for _ in range(count):
        d = Vector((own.gauss(0, 1), own.gauss(0, 1), own.gauss(0, 1))).normalized() * own.uniform(.35, 1) ** .5
        c = Vector(at) + Vector((d.x * spread, d.y * spread, d.z * tall))
        n = (d + Vector((own.gauss(0, .5), own.gauss(0, .5), .5 + own.gauss(0, .4)))).normalized()
        u = n.orthogonal().normalized() * size * own.uniform(.4, .65)
        v = n.cross(u).normalized() * size * own.uniform(.8, 1.2)
        k = len(verts)
        front = (c - v, c + u, c + v, c - u)
        verts.extend(front)
        verts.extend(p - n * .002 for p in front)
        faces.extend(((k, k + 1, k + 2, k + 3), (k + 7, k + 6, k + 5, k + 4)))
    return part(mesh("leaves", verts, faces, mat), group)


def lamp(kind, name, at, color, energy, size, aim=None):
    data = bpy.data.lights.new(name, kind)
    data.color, data.energy = color, energy
    setattr(data, "angle" if kind == "SUN" else "shadow_soft_size", size)
    o = bpy.data.objects.new(name, data)
    o.location = at
    if aim is not None:
        o.rotation_euler = Vector(aim).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)


# ---------- floor: flat quads only ----------
FLOOR = surface("roof screed", "concrete_floor_damaged_01", (.84, .82, .77), 1.85, gain=1.3, dirt=.3)
marked_floor(FLOOR, (-X, X, -Y, Y), worn=(((4.8, 3.6), (1.5, 3.4), (-1.5, 2), (-4.5, -1.6), (-6.6, -3.6)), ((6.6, 1), (6.6, -4.2))),
             oil=((-2.9, -1.4, .4, .3), (7.6, -5.2, .5, .4)), water=((-.75, 3.95, .85, .4), (-3.7, .9, .55, .3), (2.75, -2.0, .6, .3)),
             dust_tint=(1.0, .93, .82), water_color=(.098, .112, .125), pixels=36, seed=11)
t, bsdf = shader(FLOOR)
p = xyz(t)
marks = t.nodes.new("ShaderNodeSeparateColor")
t.links.new(picture(FLOOR, "floor-marks", along(t, p[0], -X, 2 * X), along(t, p[1], -Y, 2 * Y), None), marks.inputs[0])
over(FLOOR, calc(t, "MULTIPLY", marks.outputs[1], .72), (.33, .42, .17), "MULTIPLY")
over(FLOOR, calc(t, "MULTIPLY", marks.outputs[0], .88), (.028, .027, .029))
over(FLOOR, marks.outputs[2], (.74, .73, .68))
picture(FLOOR, "crease", along(t, p[0], 5.95, 1.5), along(t, p[1], .05, 1.5))
picture(FLOOR, "crease", along(t, p[0], 7.4, -1.5), along(t, p[1], -3.2, -1.5))
FLAT = lambda x0, x1, y0, y1, z, mat, group: part(mesh("flat", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], mat), group)
FLAT(-X, 5.2, -Y, Y, 0, FLOOR, "ground")
FLAT(5.2, X, -Y, 2.4, 0, FLOOR, "ground")


# ---------- parapet ----------
def coping(x0, x1, y0, y1, z):
    """Cement caps cast in lengths: some have slipped, one is gone and shows the bricks."""
    wide = x1 - x0 > y1 - y0
    at, end = (x0, x1) if wide else (y0, y1)
    while at < end - .01:
        long = min(end - at, rng.uniform(.8, 1.5))
        if end - at - long < .4:
            long = end - at
        lift, slip = rng.uniform(0, .012), rng.uniform(-.018, .018)
        if rng.random() > .1:
            lo, hi = (at + .006, y0 - .05 + slip, z), (at + long - .006, y1 + .05 + slip, z + .07 + lift)
            if not wide:
                lo, hi = (x0 - .05 + slip, at + .006, z), (x1 + .05 + slip, at + long - .006, z + .07 + lift)
            block("shell", lo, hi, MOSSY)
        else:
            for i in range(int(long / .24)):
                if rng.random() < .75:
                    a = at + .02 + i * .24
                    block("shell", (a, y0 + .02, z) if wide else (x0 + .02, a, z), (a + .22, y1 - .02, z + .068) if wide else (x1 - .02, a + .22, z + .068), BRICK)
        at += long


W = .23
for x0, x1, y0, y1, mat in ((-X - W, X + W, -Y - W, -Y, CREAM), (-X - W, -X, -Y, -5.9, CREAM), (-X - W, -X, -2.9, Y, CREAM), (-X - W, -3.2, Y, Y + W, BRICK),
                            (-3.2, 5.2, Y, Y + W, CREAM), (X, X + W, -Y, 2.4, CREAM)):
    # The rectangular parapet bays can share the metric shelf atlas with the notices.
    atlas = "signs" if max(x1 - x0, y1 - y0) <= 10 else "shell"
    block(atlas, (x0, y0, -.02), (x1, y1, .94), mat)
    coping(x0, x1, y0, y1, .94)
# pierced cement blocks beside the two chairs: the low sun falls through them
block("shell", (-X - W, -5.9, 0), (-X, -2.9, .22), CREAM)
coping(-X - W, -X, -5.9, -2.9, .94)
for j in range(3):
    for i in range(12):
        y, z, s = -5.9 + .25 * i, .22 + .24 * j, .24
        for lo, hi in (((0, 0), (.25, .028)), ((0, s - .028), (.25, s)), ((0, 0), (.028, s)), ((.222, 0), (.25, s))):
            block("shell", (-X - .17, y + lo[0], z + lo[1]), (-X - .05, y + hi[0], z + hi[1]), SLAB)
        for a, b in (((.02, .02), (.23, .22)), ((.02, .22), (.23, .02))):
            rod("shell", (-X - .11, y + a[0], z + a[1]), (-X - .11, y + b[0], z + b[1]), .02, SLAB, 4)
for x, y in ((-X - .12, -Y - .12), (-X - .12, 1.6), (-X - .12, Y + .12), (0, -Y - .12), (X + .12, -Y - .12), (X + .12, -2.1), (-3.2, Y + .12)):
    block("shell", (x - .17, y - .17, -.02), (x + .17, y + .17, 1.05), CREAM if y < 6 else BRICK)
    block("shell", (x - .2, y - .2, 1.05), (x + .2, y + .2, 1.11), MOSSY)
for x, y, yaw in ((-X - .12, Y + .12, .1), (-3.2, Y + .12, 1.6), (-X - .12, 1.6, .8), (X + .12, -Y - .12, 2)):  # bars left for one more floor
    place(slum("Column_Stub_Rebar_Starter_Bars", 800), "shell", (x, y, 1.05), yaw, (1, 1, .85))

# ---------- the stair head ----------
SX, SY, SH, D0, D1 = 5.2, 2.4, 2.55, 3.6, 4.55
for lo, hi in (((SX, SY, 0), (SX + .2, D0, SH)), ((SX, D1, 0), (SX + .2, Y + W, SH)), ((SX, D0, 2.1), (SX + .2, D1, SH)), ((SX + .2, SY, 0), (X + W, SY + .2, SH)),
               ((SX + .2, Y, 0), (X + W, Y + W, SH)), ((X, SY + .2, 0), (X + W, Y, SH))):
    # The two outside elevations and the roof slab share the distant-roof atlas.
    outside = lo[0] == X or lo[1] == Y
    block("roofs" if outside else "signs", lo, hi, AQUA)
block("roofs", (SX - .28, SY - .28, SH), (X + W + .1, Y + W + .1, SH + .13), SLAB)
for lo, hi in (((SX - .28, SY - .28), (X + W, SY - .16)), ((SX - .28, SY - .28), (SX - .16, Y + W))):  # a kerb with bars and rain spouts
    block("shell", (*lo, SH + .13), (*hi, SH + .3), MOSSY)
block("shell", (SX - .5, D0 - .25, 2.2), (SX, D1 + .25, 2.27), SLAB)
block("shell", (SX - .3, D0 - .06, 0), (SX, D1 + .06, .05), SLAB)
for lo, hi in (((SX, D0 - .05, 0), (SX + .1, D0, 2.1)), ((SX, D1, 0), (SX + .1, D1 + .05, 2.1))):
    block("shell", lo, hi, IRON)
block("shell", (SX + .2, D0 - .4, -.02), (SX + 1.1, D1 + .4, .02), SLAB)
for i in range(7):
    block("shell", (SX + 1.1 + .28 * i, D0 - .4, -1.6), (SX + 1.38 + .28 * i, D1 + .4, -.18 * (i + 1)), SLAB)
block("shell", (SX + .2, D0 - .45, -1.6), (X, D0 - .4, SH), INSIDE)
block("shell", (SX + .2, D1 + .4, -1.6), (X, D1 + .45, SH), INSIDE)
block("shell", (X - .1, D0 - .4, -1.6), (X, D1 + .4, SH), INSIDE)
rod("shell", (SX + .5, D1 + .33, .95), (SX + 3.2, D1 + .33, -.6), .02, IRON)
LEAF_SWING = -1.82
place(slum("Door_Leaf_Steel_Green", 1500), "shell", (SX - .02, D1 - .02, .03), WEST + LEAF_SWING, (1.18, 1, 1.0))
stop(SX, X, SY, Y)
stop(SX - .95, SX, D1 - .04, D1 + .42)
sheet("notice", (SX - .012, 5.95, 1.62), .8, .5, WEST, .03)
sheet("page-1", (SX - .006, 3.05, .82), .17, .24, WEST, -.05)

STAND = "Stand_Tank_Brick_Piers"
top = SH + .13
place(slum(STAND, 700), "fixtures", (7.9, 5.2, top), 0)
place(slum("Tank_Water_Black_500L", 1300), "fixtures", (7.9, 5.2, top + .7), 1)
place(slum("Antenna_TV_Mast", 900), "fixtures", (5.6, 6.2, top), .6, (1, 1, .85))
place(slum("Satellite_Dish_60cm", 900), "fixtures", (5.7, 3.1, top + .95), .5)
rod("fixtures", (5.7, 3.12, top), (5.7, 3.12, top + 1.1), .025, IRON)
drop(slum("Ladder_Timber_Lashed_3m", 900), "fixtures", (8.55, 1.95, 0), (-.2, 0, .04))
stop(8.2, 8.85, 1.5, 2.4)
rod("shell", (SX - .4, 2.6, top + .06), (SX - .1, 2.6, top + .07), .035, PIPE)

# ---------- tanks, their leak and the pipes ----------
for px in (-2.3, -.75, .8):
    block("fixtures", (px - .16, 5.05, 0), (px + .16, 6.4, .95), BRICK)
block("fixtures", (-2.6, 4.95, .95), (1.1, 6.45, 1.06), SLAB)
for px, turn in ((-1.75, .4), (.25, 2.2)):
    place(slum("Tank_Water_Black_500L", 1300), "fixtures", (px, 5.7, 1.06), turn, 1.32)
pipe("fixtures", ((-1.0, 5.55, 1.2), (-.75, 5.0, 1.2), (-.75, 4.93, 1.2), (-.75, 4.93, .07), (4.9, 4.93, .07), (4.9, 6.3, .07), (4.9, 6.3, 1.1)), .026, PIPE)
pipe("fixtures", ((.9, 5.2, 1.25), (1.25, 5.0, 1.25), (1.25, 5.0, .16), (1.25, 6.44, .16), (1.25, 6.44, 1.02), (1.25, 6.9, 1.02)), .021, PIPE)
pipe("fixtures", ((-2.7, 5.7, 1.3), (-2.95, 5.7, 1.3), (-2.95, 5.7, 3.1), (-2.7, 5.7, 3.1)), .015, PIPE, 5)
for y in (4.93, 6.3):
    rod("fixtures", (4.86, y, .07), (4.94, y, .07), .05, IRON, 8)
rod("fixtures", (-.75, 4.93, .5), (-.75, 4.86, .5), .012, IRON)
lathe(((0, 0), (.045, 0), (.045, .012), (0, .012)), (-.75, 4.85, .495), surface("valve red", tint=(.5, .05, .03), dirt=.3), "fixtures", 8)
sheet("motor", (-2.3, 5.045, .6), .3, .2, SOUTH, .02)
place(slum("Bucket_Turquoise", 420), "props", (-.55, 4.72, 0), .8)
place(slum("Bucket_White_Lidded", 420), "props", (-1.5, 5.35, 0), .3)
place(slum("Weed_Broadleaf", 500), "props", (-2.45, 4.9, 0), 0, 1.1)
place(slum("Grass_Tuft_A", 500), "props", (.95, 4.92, 0), 1, 1.1)
stop(-2.95, 1.35, 4.62, Y)
stop(1.35, SX, 4.86, Y)

# ---------- left for one more floor ----------
own = Random(9)
for layer in range(5):  # solid bricks, stacked crossways
    for i in range(6):
        for j in range(2):
            if layer == 4 and own.random() < .45:
                continue
            a, b = (.115 * i, .24 * j) if layer % 2 else (.24 * (i % 3), .115 * (i // 3 + 2 * j))
            w, d = (.105, .225) if layer % 2 else (.225, .105)
            a, b = a + own.uniform(-.008, .008), b + own.uniform(-.008, .008)
            block("props", (-6.1 + a, 5.75 + b, .075 * layer), (-6.1 + a + w, 5.75 + b + d, .075 * layer + .072), BRICK)
drop(slum("Bricks_Hollow_Stack", 2200), "props", (-7.9, 5.8, 0), (0, 0, .06))
place(slum("Sand_Pile_Shovel", 900), "props", (-4.45, 5.6, .01), .5, (.95, .85, .9))
drop(slum("Bags_Cement_Stack", 900), "props", (-8.5, 4.75, 0), (0, 0, EAST))
stop(-X, -3.55, 5.1, Y)
stop(-X, -8.05, 4.2, 5.1)
for i in range(11):  # rusted rods on bricks along the west parapet
    x, bend = -8.82 + .034 * i, own.uniform(-.05, .05)
    line = [(x + bend * k * k + own.uniform(-.004, .004), -.7 + 1.15 * k, .085 + .022 * (i % 3) + .01 * math.sin(k * 2)) for k in range(5)]
    for a, b in zip(line, line[1:]):
        rod("props", a, b, .0085, BAR, 4)
for y in (-.3, 1.5, 3.3):
    block("props", (-8.9, y, 0), (-8.4, y + .1, .075), BRICK)
stop(-X, -8.3, -.8, 4.0)

# ---------- the old signboard, seen from behind ----------
BY = -6.34
for x in (-5.2, -3.07, -.93, 1.2):
    rod("fixtures", (x, BY, 0), (x, BY, 3.12), .026, IRON, 4)
    rod("fixtures", (x, BY, 2.55), (x, -5.42, .02), .02, IRON, 4)
    block("fixtures", (x - .13, -5.56, 0), (x + .13, -5.3, .05), SLAB)
    rod("fixtures", (x, BY, 1.1), (x, -5.86, 1.1), .014, IRON, 4)
for z in (1.1, 2.08, 3.06):
    rod("fixtures", (-5.24, BY + .02, z), (1.24, BY + .02, z), .02, IRON, 4)
rod("fixtures", (-3.07, BY + .03, 1.1), (-5.2, BY + .03, 3.06), .014, IRON, 4)
rod("fixtures", (1.2, BY + .03, 1.1), (-.93, BY + .03, 3.06), .014, IRON, 4)
board = sheer(print_cloth("board"), .6, .3)
rows, cols, points, uvs = 9, 27, [], []
torn = [.1, -.25, .02, -.5, -.72, -.4, -.95, -.7, -1.15]
for j in range(rows):
    z, row, tex = 3.05 - 1.94 * j / (rows - 1), [], []
    for i in range(cols):
        x = -5.18 + (torn[j] + 5.18) * i / (cols - 1)
        slack = (i / cols) ** 2
        row.append((x, BY - .035 - .05 * math.sin(math.pi * j / (rows - 1)) * abs(math.sin((x + 5.2) / 2.13 * math.pi)) - .22 * slack * (j / rows) ** 2, z - .03 * slack * j / rows))
        tex.append(((1.2 - x) / 6.4, (z - 1.1) / 1.96))
    points.append(row)
    uvs.append(tex)
grid(points, board, "fixtures", uvs)
grid([[(.95 + .1 * i, BY - .04 - .05 * j, 3.04 - .16 * j - .02 * i * j) for i in range(3)] for j in range(5)], board, "fixtures", [[(.03 - .012 * i, .98 - .08 * j) for i in range(3)] for j in range(5)])
stop(-5.4, 1.4, -Y, -5.25)

# ---------- the corner where they sit ----------
CHAIR = scanned("plastic_monobloc_chair_01")
place(CHAIR, "props", (-7.62, -5.25, .012), 2.0, 1, 2600)
place(CHAIR, "props", (-7.4, -3.72, .012), 1.15, 1, 2600)
stop(-7.95, -7.3, -5.57, -4.93)
stop(-7.72, -7.08, -4.04, -3.4)
crate = drop(slum("Crate_Milk_Blue", 700), "props", (-8.2, -4.42, 0), (math.pi, 0, .3), 1.12)
stop(-8.45, -7.95, -4.67, -4.17)
block("props", (-8.43, -4.63, .315), (-7.97, -4.21, .327), WOOD)
for x, y, full in ((-8.32, -4.3, .05), (-8.1, -4.52, .028)):
    lathe(((0, 0), (.024, 0), (.033, .09), (.03, .09), (.026, full), (0, full)), (x, y, .328), GLASS, "props", 10)
    lathe(((.0265, full + .002), (0, full + .002)), (x, y, .328), TEA, "props", 10)
sheet("page-0", (-8.13, -4.33, .3285), .15, .21, .5, flat=True)
sheet("page-2", (-7.15, -4.62, .0205), .19, .27, -.4, flat=True)
sheet("page-1", (-6.72, -4.98, .006), .19, .27, .9, flat=True)
block("props", (-7.2, -4.66, .021), (-7.09, -4.6, .06), BRICK)
for i, tint in enumerate(((.09, .3, .55), (.5, .1, .1), (.72, .48, .1))):  # her books beside the chair
    m = surface(f"book {i}", tint=tint, rough=.5, dirt=.2)
    for grow, z0, z1, mat in ((0, 0, .003, m), (-.006, .003, .03, PAPER), (0, .03, .033, m)):
        o = block("props", (-.09 - grow, -.125 - grow, z0), (.09 + grow, .125 + grow, z1), mat)
        o.data.transform(Matrix.Translation((-6.85, -3.55, .004 + .034 * i)) @ Matrix.Rotation(.3 + .35 * i, 4, "Z"))
place(slum("Mat_Woven_Plaited", 260), "props", (-7.75, -4.5, .002), EAST + .04, (.95, .9, .3))
place(slum("Plant_Tin_Sword", 900), "props", (-8.65, -6.12, 0), 1, 1.1)
place(slum("Plant_Bucket_Tropical", 1200), "props", (-8.55, -2.55, 0), 2, .85)
stop(-X, -8.3, -Y, -5.8)
stop(-X, -8.15, -2.95, -2.2)

# bulbs on a wire: they have only just come on
P1, P2, P3, P4, P5 = (-8.86, -6.36, 2.75), (-8.86, -1.35, 2.7), (-5.2, BY, 3.1), (-2.62, 4.98, 2.75), (SX - .2, 3.0, 2.5)
for q in (P1, P2, P4):
    rod("fixtures", (q[0], q[1], 0 if q != P4 else 1.0), (q[0] + .02, q[1], q[2] + .1), .024, BAMBOO)
strings = ((P3, P1, .22), (P1, P2, .3), (P2, P4, .5), (P4, P5, .5))
part(wires(strings, .005, RUBBER), "fixtures")
bulbs = []
for a, b, sag in strings:
    n = round((Vector(b) - Vector(a)).length / .72)
    for i in range(1, n):
        k = i / n
        q = Vector(a).lerp(Vector(b), k) - Vector((0, 0, sag * 4 * k * (1 - k)))
        lathe(((0, 0), (.011, -.004), (.011, -.03)), q, RUBBER, "fixtures", 5)
        if (i + len(bulbs)) % 9 != 4:  # some never light
            lathe(((.011, -.03), (.024, -.055), (.02, -.076), (0, -.086)), q, BULB, "fixtures", 6)
            bulbs.append(q)
        else:
            lathe(((.011, -.03), (.024, -.055), (.02, -.076), (0, -.086)), q, GLASS, "fixtures", 6)
for i, x, y in ((0, -7.2, -6.2), (1, -8.7, -4.0), (2, -7.0, .4)):
    q = min(bulbs, key=lambda b: math.hypot(b.x - x, b.y - y))
    lamp("POINT", f"Wire bulb {i}", q - Vector((0, 0, .1)), (1, .58, .26), 9, .04)
HEAD = (SX - .27, 4.07, 2.1)
rod("fixtures", (SX - .27, 4.07, 2.21), HEAD, .02, RUBBER)
lathe(((.018, 0), (.035, -.04), (.03, -.075), (0, -.09)), HEAD, BULB, "fixtures", 10)
lamp("POINT", "Stair head bulb", (HEAD[0], HEAD[1], 1.95), (1, .6, .28), 26, .05)
lamp("POINT", "Stair well", (7.2, 4.07, 1.6), (1, .66, .36), 14, .08)

# ---------- washing ----------
L1, L2 = 1.3, 3.2
for x, y0, y1 in ((L1, -3.3, 1.4), (L2, -1.0, 2.25)):
    for y in (y0, y1):
        place(slum("Post_Laundry_Tin_Foot", 420), "fixtures", (x, y, 0), rng.uniform(0, 6), (1, 1, 1.02))
    part(wires([((x, y0, 2.1), (x, y1, 2.1), .05)], .005, IRON), "fixtures")
    stop(x - .16, x + .16, y0 - .12, y1 + .12)
drape("bedsheet", (L1, -.95, 2.06), 2.3, 1.42, EAST, folds=5.5, depth=.085, cols=49, rows=9, wave=.2)
drape("towel", (L1, -2.65, 2.07), .62, .92, EAST, folds=1.5, depth=.025, cols=11, wave=.06)
drape("gamcha", (L1, .75, 2.07), .6, 1.05, EAST, folds=2, cols=12, wave=.05, folder=CLOTHS)
drape("kurta", (L1, -2.02, 2.07), .5, .98, EAST, folds=1.5, cols=11, wave=.08, folder=CLOTHS)
drape("sheet-blue", (L2, 1.35, 2.06), 1.6, 1.3, EAST, folds=4.5, depth=.07, cols=37, rows=8, wave=.14)
place(slum("Laundry_Line_Short_1m8", 1500), "fixtures", (L2, -.3, 2.06), EAST, (.66, 1, 1.15))
for x, y0, y1, n in ((L1, -2.9, 1.0, 12), (L2, .7, 2.0, 5)):  # pegs
    for i in range(n):
        y = y0 + (y1 - y0) * i / (n - 1)
        block("fixtures", (x - .009, y - .005, 2.02), (x + .009, y + .005, 2.09), rng.choice((WOOD, used["cloth towel"], PIPE)))
place(slum("Basin_Laundry_Pink", 800), "props", (2.2, -1.4, 0), .4)
stop(1.95, 2.45, -1.65, -1.15)

# ---------- broken benches and the old blackboard ----------
desk, bench = scanned("SchoolDesk_01"), scanned("painted_wooden_bench")
drop(desk, "props", (2.75, -5.95, 0), (0, 0, .1), 1, 900)
drop(desk, "props", (3.75, -5.9, 0), (0, 0, -.12), 1, 900)
drop(desk, "props", (3.2, -5.95, .74), (math.pi, .06, .4), 1, 900)
drop(desk, "props", (4.75, -5.8, 0), (math.pi / 2, 0, .5), 1, 900)
drop(bench, "props", (3.2, -5.15, 0), (0, 0, .08), 1, 600)
drop(bench, "props", (4.45, -5.95, .5), (.3, .5, 1.2), 1, 600)
stop(2.25, 5.35, -Y, -4.85)
sheet("blackboard", (6.6, -6.2, .535), 1.7, .98, NORTH, .0, lean=.27)
o = block("props", (-.9, -.54, -.03), (.9, .54, -.004), WOOD)
o.data.transform(Matrix.Translation((6.6, -6.2, .535)) @ Matrix.Rotation(NORTH, 4, "Z") @ Matrix.Rotation(math.pi / 2 - .27, 4, "X"))
stop(5.6, 7.6, -Y, -5.85)
drop(scanned("old_tyre"), "props", (8.45, -5.95, 0), (0, 0, 0), 1, 600)
stop(8.1, X, -Y, -5.55)

# ---------- east side: cooler, dishes, plants, cricket ----------
for x in (8.1, 8.8):
    for y in (-1.75, -1.05):
        rod("fixtures", (x, y, 0), (x, y, .5), .018, IRON, 4)
for a, b in (((8.1, -1.75), (8.8, -1.75)), ((8.1, -1.05), (8.8, -1.05)), ((8.1, -1.75), (8.1, -1.05)), ((8.8, -1.75), (8.8, -1.05))):
    for z in (.18, .5):
        rod("fixtures", (*a, z), (*b, z), .016, IRON, 4)
place(donated("cooler", .95, 2200), "fixtures", (8.45, -1.4, .515), WEST)
stop(8.0, X, -1.85, -.95)
pipe("fixtures", ((8.75, -1.0, .6), (8.92, -.85, .6), (8.92, -.85, .05), (8.92, 2.2, .05)), .014, PIPE, 5)
place(donated("dish", 1.15, 900), "fixtures", (8.55, -3.0, 0), 2.6)
stop(8.1, X, -3.45, -2.6)
place(slum("Satellite_Dish_60cm", 900), "fixtures", (X, -4.7, 1.45), WEST)
stop(8.2, X, -5.1, -4.3)
for half, z0, z1, mat in ((.23, 0, .09, SLAB), (.18, .09, .46, CREAM), (.22, .46, .54, MOSSY), (.17, .54, .56, SOIL)):
    block("props", (8.5 - half, .1 - half, z0), (8.5 + half, .1 + half, z1), mat)
leaves("props", (8.5, .1, .84), 340, .2, .27, .029, LEAF, 5)
part(wires([((8.5, .1, .55), (8.5 + .12 * math.cos(k), .1 + .12 * math.sin(k), .95), .02) for k in range(5)], .005, WOOD), "props")
pots = ((8.62, .75, .15, 1, 0), (8.55, 1.2, .12, 0, 0), (8.6, -.45, .13, 0, 0), (-4.9, -5.0, .13, 0, 0),
        (-9.1, -.35, .11, 1, 1.02), (-9.11, .02, .09, 0, 1.02), (-9.1, 2.5, .12, 1, 1.02), (-2.0, 6.62, .11, 0, 1.02), (2.6, 6.6, .12, 1, 1.02))
for x, y, r, alive, z in pots:  # clay pots: one still green, the rest dried out
    lathe(((0, 0), (r * .68, 0), (r, r * 1.5), (r * 1.12, r * 1.55), (r * 1.12, r * 1.75), (r * .95, r * 1.75), (r * .9, r * 1.5), (0, r * 1.5)), (x, y, z + .002), CLAY, "props", 12)
    part(wires([((x, y, z + r * 1.5), (x + .16 * math.cos(k * 2.1 + x), y + .16 * math.sin(k * 2.1 + x), z + r * 1.5 + .2 + .06 * k), .03) for k in range(5)], .004, WOOD), "props")
    if alive:
        place(slum("Weed_Broadleaf", 620), "props", (x, y, z + r * 1.45), x * 7, r / .1)
    else:
        leaves("props", (x, y, z + r * 1.5 + .22), 60, .17, .16, .032, STRAW, int(x * 10))
    for _ in range(0 if alive or z else 5):
        leaves("props", (x + rng.uniform(-.4, .1), y + rng.uniform(-.3, .3), .012), 1, .01, .001, .05, STRAW, rng.random())
stop(8.2, X, -.65, 1.45)
bat = block("props", (-.055, -.018, 0), (.055, .018, .52), BAMBOO)
bat.data.transform(Matrix.Translation((7.95, 2.24, .002)) @ Matrix.Rotation(-.2, 4, "X"))
grip = rod("props", (0, 0, .5), (0, 0, .8), .017, RUBBER)
grip.data.transform(Matrix.Translation((7.95, 2.24, .002)) @ Matrix.Rotation(-.2, 4, "X"))
place(slum("Ball_Rubber_Red", 220), "props", (7.4, 1.95, .002), 0, .42)

# red chillies drying on a cloth
part(mesh("chilli cloth", [(-3.35, -4.35, .006), (-1.75, -4.5, .006), (-1.65, -3.35, .006), (-3.25, -3.25, .006)], [(0, 1, 2, 3)], print_cloth("sheet-blue"), uv=[(0, 0), (.6, 0), (.6, .5), (0, .5)]), "props")
CHILLI = surface("dry chilli", tint=(.42, .025, .012), rough=.35, dirt=.2)
verts, faces = [], []
for _ in range(420):
    x, y, a, long = -2.5 + own.gauss(0, .27), -3.86 + own.gauss(0, .2), own.uniform(0, 6.3), own.uniform(.03, .05)
    if abs(x + 2.5) > .68 or abs(y + 3.86) > .46:
        continue
    c, d, z, k = math.cos(a), math.sin(a), .008 + .05 * max(0, 1 - math.hypot((x + 2.5) / .5, (y + 3.86) / .36)) * own.random(), len(verts)
    verts += [(x - c * long, y - d * long, z), (x - d * .008, y + c * .008, z + .003), (x + c * long, y + d * long, z + .004), (x + d * .008, y - c * .008, z + .003), (x, y, z + .015)]
    faces += [(k, k + 4, k + 1), (k + 1, k + 4, k + 2), (k + 2, k + 4, k + 3), (k + 3, k + 4, k)]
part(mesh("chillies", verts, [f[::-1] for f in faces], CHILLI), "props")
for x, y in ((-3.3, -4.3), (-1.8, -4.42), (-1.72, -3.42), (-3.2, -3.32)):
    block("props", (x - .1, y - .05, .006), (x + .1, y + .05, .075), BRICK)
stop(-3.4, -1.6, -4.5, -3.25)

# what collects on and along the west parapet
for y, turn, z in ((.62, .1, 1.015), (.88, -.25, 1.015), (.74, .5, 1.09), (2.02, 1.3, 1.015), (3.3, .2, 1.015)):
    o = block("props", (-.115, -.055, 0), (.115, .055, .072), BRICK)
    o.data.transform(Matrix.Translation((-9.11, y, z)) @ Matrix.Rotation(turn, 4, "Z"))
lathe(((0, 0), (.024, 0), (.033, .09), (.03, .09), (.026, .012), (0, .012)), (-9.08, 1.12, 1.02), GLASS, "props", 10)
place(slum("Satellite_Dish_60cm", 900), "fixtures", (-9.0, 3.25, 1.5), EAST)
part(wires([((-8.985, -2.6, .86), (-8.985, -.4, .8), .05), ((-8.985, -.4, .8), (-8.985, 1.4, .83), .09), ((-8.985, 1.4, .83), (-8.985, 3.2, .7), .06), ((-8.98, -.4, .8), (-8.98, .5, .1), -.05),
            ((-8.98, 3.2, .7), (-8.98, 6.4, .8), .1)], .007, RUBBER), "fixtures")
block("fixtures", (-9, -.48, .72), (-8.94, -.3, .92), PIPE)

# small things on the floor
for name, x, y, w, h, turn in (("paper", 5.6, -.5, .55, .4, .5), ("page-0", -2.2, -4.7, .19, .27, 1.9), ("page-2", .2, 1.4, .19, .27, .4), ("paper", -4.4, 4.6, .55, .4, -.3), ("kite", 7.9, 4.0, .5, .5, .8)):
    sheet(name, (x, y, .006 if name != "kite" else top + .02), w, h, turn, flat=True)
for i in range(46):  # brick crumbs, leaves and bidi ends gather along the walls
    side = rng.randrange(4)
    x, y = ((rng.uniform(-X, X), -Y + rng.uniform(.05, .6)), (-X + rng.uniform(.05, .5), rng.uniform(-6, 6)), (rng.uniform(-5, 5), rng.uniform(3.6, 4.7)), (rng.uniform(-6, 7), rng.uniform(-4.5, 3)))[side]
    if x > SX - .3 and y > SY - .2:
        continue
    s, a = rng.uniform(.018, .05), rng.uniform(0, 6)
    if i % 3:
        c, d = s * math.cos(a), s * math.sin(a)
        part(mesh("leaf", [(x + c, y + d, .006), (x - d * .5, y + c * .5, .016), (x - c, y - d, .008), (x + d * .5, y - c * .5, .005)], [(0, 1, 2, 3)], rng.choice((STRAW, STRAW, PAPER))), "props")
    else:
        o = block("props", (-s, -s * .7, 0), (s, s * .7, s * .8), rng.choice((BRICK, SLAB)))
        o.data.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, "Z"))
place(slum("Sandals_Pair", 500), "props", (4.75, 2.85, .004), 1.2)
place(slum("Broom_Straw", 420), "props", (5.02, 5.2, .0), WEST)
place(slum("Crate_Bottles_Red", 900), "props", (4.6, 5.9, 0), .2)


# ---------- the roofs around ----------
def skin(name, tint, under, base="painted_plaster_wall"):
    return aged(name, tint, under, .6, gain=1.75, base=base)


SKINS = [skin("roof pink", (.85, .5, .42), "worn_plaster_wall"), skin("roof ochre", (.92, .7, .36), "red_brick_03"), skin("roof lime", (.88, .85, .75), "red_brick_03"),
         skin("roof blue", (.36, .55, .74), "worn_plaster_wall"), skin("roof green", (.5, .66, .46), "worn_plaster_wall"), BRICK, CEMENT]
ROOFS = [surface(f"far screed {i}", folder, tint, 3, gain=gain, dirt=.35) for i, (folder, tint, gain) in enumerate((
    ("dirty_concrete", (.86, .78, .67), 1.35), ("concrete_floor_damaged_01", (.82, .7, .58), 1.25), ("worn_mossy_plasterwall", (.8, .75, .62), 1.3)))]
NEIGHBOUR_PLASTER = (
    masonry((1.24, .73, .62), scan="painted_plaster_wall", tile=2.1),
    masonry((1.35, 1.04, .59), scan="painted_plaster_wall", tile=2.1),
    masonry((1.29, 1.24, 1.09), scan="painted_plaster_wall", tile=2.1),
    masonry((.58, .85, 1.12), scan="painted_plaster_wall", tile=2.1),
    masonry((.77, 1.02, .71), scan="painted_plaster_wall", tile=2.1),
    masonry((1.15, .92, .82), scan="red_brick_03", tile=1.25),
    masonry((1.10, 1.03, .91), scan="worn_plaster_wall", tile=2.0),
)
PANE = surface("dusty pane", tint=(.075, .085, .085), rough=.22, dirt=.3)
SHUTTER = surface("painted shutter", tint=(.12, .24, .22), rough=.6, dirt=.4)


def small_tank(x, y, z, blue=False):
    for px in (-.4, .4):
        block("roofs", (x + px - .11, y - .4, z), (x + px + .11, y + .4, z + .6), BRICK)
    block("roofs", (x - .62, y - .52, z + .6), (x + .62, y + .52, z + .68), SLAB)
    place(slum("Tank_Water_Blue_500L" if blue else "Tank_Water_Black_500L", 420), "roofs", (x, y, z + .68), rng.uniform(0, 6))


LIT_PANE = glow(surface("lit room", tint=(1, .7, .4), dirt=0), (1, .55, .22), 1.2)


def neighbour(x0, x1, y0, y1, top, seed, wall=.85, hut=None, windows=()):
    """A flat-roofed house: parapet, screed, and a stair head at hut = (x, y, yaw)."""
    body, w = SKINS[seed % len(SKINS)], .2
    sides = (
        ((x0, y0), (x1, y0), SOUTH), ((x1, y0), (x1, y1), EAST),
        ((x1, y1), (x0, y1), NORTH), ((x0, y1), (x0, y0), WEST),
    )
    nearest = min(sides, key=lambda side: math.hypot(*(a + b for a, b in zip(*side[:2]))))
    if not windows:
        a, b, yaw = nearest
        windows = tuple((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, top - 2.4, yaw)
                        for u in (.29, .71))
    for a, b, yaw in sides:
        panel = Panel(f"Neighbour facade {x0:g},{y0:g} / {yaw:.2f}", a, b, -12, top - .02, "roofs")
        openings = []
        for x, y, z, bearing, *lit in windows:
            if bearing != yaw:
                continue
            u = (Vector((x, y, -12)) - panel.start).dot(panel.across)
            hole = Opening(u - .55, u + .55, z + 12, z + 13.15, .22)
            openings.append(hole)
            panel.window(hole, LIT_PANE if lit and lit[0] else PANE, SHUTTER, SLAB,
                         grille=(seed % 3 != 1), bevel=False)
        panel.render(NEIGHBOUR_PLASTER[seed % len(NEIGHBOUR_PLASTER)], openings=openings, detail="far")
        if (a, b, yaw) == nearest:
            panel.solid("slab edge", .015, panel.width - .015, panel.height - .22, panel.height - .09,
                        -.04, .12, MOSSY)
            u = panel.width * .87
            panel.tube("rainwater pipe", [(u, panel.height - .23, .12), (u, panel.height - 1.0, .07),
                                         (u, max(.05, panel.height - 4.3), .07)], .032, BAR, 6)
    FLAT(x0, x1, y0, y1, top, ROOFS[seed % 3], "roofs")
    for lo, hi in (((x0, y0), (x1, y0 + w)), ((x0, y1 - w), (x1, y1)), ((x0, y0 + w), (x0 + w, y1 - w)), ((x1 - w, y0 + w), (x1, y1 - w))):
        block("roofs", (*lo, top), (*hi, top + wall), body)
        block("roofs", (lo[0] - .04, lo[1] - .04, top + wall), (hi[0] + .04, hi[1] + .04, top + wall + .07), MOSSY)
    if hut:
        x, y, yaw = hut
        turn = Matrix.Translation((x, y, top)) @ Matrix.Rotation(yaw, 4, "Z")
        for lo, hi, mat in (((-1.5, 0, 0), (1.5, 3, 2.4), body), ((-1.75, -.3, 2.4), (1.75, 3.2, 2.53), SLAB), ((-.45, -.03, .02), (.45, .02, 1.95), SHUTTER), ((-.7, -.4, 2.05), (.7, 0, 2.12), SLAB)):
            block("roofs", lo, hi, mat).data.transform(turn)
    for x, y in ((x0 + .1, y0 + .1), (x1 - .1, y1 - .1), (x0 + .1, y1 - .1)):
        if own.random() < .6:
            for a in (-.07, .07):
                rod("roofs", (x + a, y + a, top + wall), (x + a + own.uniform(-.05, .05), y + a, top + wall + own.uniform(.5, .95)), .011, BAR, 3)


def line_of_washing(a, b, names):
    part(wires([(a, b, .08)], .008, IRON), "roofs")
    a, b = Vector(a), Vector(b)
    yaw = math.atan2(b.y - a.y, b.x - a.x)
    for q in (a, b):
        rod("roofs", (q.x, q.y, q.z - 1.9), (q.x, q.y, q.z + .05), .025, BAMBOO, 4)
    for i, name in enumerate(names):
        k = (i + .7) / (len(names) + .4)
        drape(name, a.lerp(b, k) - Vector((0, 0, .06)), (b - a).length / (len(names) + 1.2), rng.uniform(.8, 1.25), yaw, "roofs", folds=3, cols=10, rows=4, wave=.08,
              folder=CLOTHS if (CLOTHS / f"{name}.png").is_file() else PRINTS)


# towards the sunset: lower roofs, so the light reaches ours
neighbour(-20.6, -9.6, -7.4, 1.4, -1.9, 1, hut=(-16.4, -.4, EAST))
small_tank(-12.4, -6.3, -1.9)
for name, limit, x, y, turn in (("Bricks_Hollow_Stack", 420, -15.2, .7, .1), ("Sand_Pile_Shovel", 500, -12.2, .1, 1), ("Chair_Monobloc_Blue", 420, -13.9, -2.4, 2.2)):
    place(slum(name, limit), "roofs", (x, y, -1.9), turn)
line_of_washing((-15.2, -5.6, .1), (-10.6, -4.9, .1), ("sari-1", "towel", "curtain", "sari-0"))
neighbour(-21.5, -9.6, 1.6, 11, -1.3, 2, hut=(-18.6, 6.6, EAST))
small_tank(-12, 9.4, -1.3, True)
line_of_washing((-15.4, 3.0, .7), (-15.0, 8.2, .7), ("sheet-blue", "gamcha", "sari-2"))
neighbour(-34, -23.4, -13, -4, -2.4, 0, hut=(-31, -8, EAST))
small_tank(-25.2, -11.4, -2.4)
neighbour(-33, -23.8, -3.4, 5, -4.2, 4, hut=(-26.6, 1.4, SOUTH))
small_tank(-31.2, -2, -4.2)
neighbour(-36, -24, 6, 16, -1.4, 5, hut=(-32, 11, EAST), windows=((-24, 8.5, -4, EAST),))
small_tank(-26, 14, -1.4)
neighbour(-22, -10.6, 12.2, 22, -.9, 3, hut=(-14, 18, SOUTH), windows=((-18.5, 12.2, -3.6, SOUTH), (-14, 12.2, -3.6, SOUTH, True)))
small_tank(-20, 20, -.9)
# behind the tanks: one storey higher, bare brick
neighbour(-9.6, .6, 9.2, 19, 3.1, 5, hut=(-6, 14, SOUTH), windows=((-7.4, 9.2, .75, SOUTH), (-4.4, 9.2, .75, SOUTH, True), (-1.4, 9.2, .75, SOUTH), (-7.4, 9.2, -2.3, SOUTH), (-1.4, 9.2, -2.3, SOUTH)))
small_tank(-1.4, 11, 3.1)
block("roofs", (-9.7, 9.12, -.1), (.7, 9.3, .12), SLAB)
neighbour(1, 11, 7.6, 17, -.6, 6, hut=(8.6, 12, SOUTH))
small_tank(3, 14.5, -.6, True)
line_of_washing((2.2, 9.6, 1.4), (6.8, 10.4, 1.4), ("sari-2", "kurta", "sari-0"))
# east, warm in the full sun
neighbour(9.9, 20, -8.2, 2.6, .5, 2, hut=(14.6, -2.6, WEST), windows=())
small_tank(11.6, 1.2, .5)
line_of_washing((12.2, -6.8, 2.5), (12.6, -1.8, 2.5), ("curtain", "towel", "sari-1"))
place(slum("Satellite_Dish_60cm", 500), "roofs", (9.95, -4.1, 1.9), WEST)
neighbour(9.9, 21, 3.2, 14, 3.6, 0, hut=(17, 8, WEST), windows=((9.9, 5, 1.1, WEST), (9.9, 11, 1.1, WEST)))
neighbour(22, 32, -6, 8, 2.2, 1, hut=(26, 0, WEST), windows=((22, -3.4, -.6, WEST, True), (22, .4, -.6, WEST), (22, 4.4, -.6, WEST)))
small_tank(23.5, 6.4, 2.2)
# across the street
for x0, x1, top, seed, hut in ((-31, -19.6, -3.4, 6, (-25, -21, SOUTH)), (-19.2, -8.4, -4.6, 3, (-12, -22, SOUTH)), (-8, 2.6, -2.2, 0, (-5.2, -21, NORTH)), (3, 12.6, .7, 4, (7.4, -20.5, NORTH)), (13, 24, -1.8, 5, (20, -21, NORTH))):
    neighbour(x0, x1, -26, -15.6, top, seed, hut=hut, windows=[(x, -15.6, top - 2.2, NORTH, i == 1 and seed == 4) for i, x in enumerate(np.arange(x0 + 1.8, x1 - 1, 2.9))] if top > -2.5 else ())
    small_tank(x0 + 2, -24, top, seed == 3)
line_of_washing((-6.8, -17.2, -.2), (-1.2, -17.2, -.2), ("sari-0", "sheet-blue", "gamcha", "towel"))
for x, y, z, r, seed in ((-22.4, -8.8, -3.4, 2.4, 3), (-22.6, 9.4, -3.2, 2.1, 4), (-9.6, -11.4, -4.6, 2.6, 6), (21, -10.5, .2, 2.7, 7)):  # neem trees in the lanes
    leaves("roofs", (x, y, z), 620, r, r * .8, .33, surface(f"neem {seed}", tint=(.1, .16, .045), dirt=0), seed)
    rod("roofs", (x, y, -12), (x, y, z), .22, WOOD)
LANE = surface("lanes below", "tarred_gravel", (.6, .54, .47), 4, dirt=.3)
for x in range(-60, 60, 6):  # squares, because the bake drops those nobody can see
    for y in range(-48, 48, 6):
        FLAT(x, x + 6, y, y + 6, -11.98, LANE, "roofs")

# cables and a few pigeons
mast = (5.6, 6.2, 5.1)
poles = ((-9.42, -9.2, 2.2), (9.5, -9.4, 2.6))
for x, y, z in poles:
    rod("roofs", (x, y, -12), (x, y, z), .11, SLAB, 7)
    for k in (.35, .8):
        block("roofs", (x - .8, y - .04, z - k), (x + .8, y + .04, z - k + .08), IRON)
part(wires([((poles[0][0] + d, poles[0][1], poles[0][2] - k), (poles[1][0] + d, poles[1][1], poles[1][2] - k), .7 + .2 * k + .1 * d) for d in (-.7, 0, .7) for k in (.27, .72)]
           + [((poles[0][0] + d, poles[0][1], poles[0][2] - .27), (-40, -11 + d, 1.2), 1.1 + .1 * d) for d in (-.7, .7)]
           + [(mast, (-4, 9.2, 5.6), .5), (mast, (12, 4, 4), .3), ((-9.1, 1.6, 2), (-16.6, 6.6, .6), .6), ((SX, 6.4, 2.4), (-2.7, 6.5, 2.4), .35), ((SX, 6.45, 2.3), (-3.2, 6.6, 1.9), .5),
              ((8.9, -4.7, 1.5), (8.0, 2.38, 2.5), .3), ((8.6, -3.0, .9), (8.1, 2.38, 2.45), .45)], .011, RUBBER), "roofs")
for i in range(5):  # a tangle nobody dares to cut
    a = own.uniform(0, 6)
    part(wires([((SX - .02, 6.3, 2.3 - .05 * i), (SX - .05, 5.2 + .15 * i, 2.2 - .1 * i), .3 + .16 * i)], .007, RUBBER), "fixtures")


def pigeon(x, y, z, yaw, group="roofs", size=1):
    turn = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(size, 4)
    for lo, mid, hi, r in (((-.17, 0, .075), (0, 0, .09), (.1, 0, .13), .055), ((.07, 0, .12), (.1, 0, .185), (.13, 0, .19), .028)):
        rings = [turn @ Vector(lo)]
        for k in range(1, 4):
            c = Vector(lo).lerp(Vector(mid), k / 2) if k < 2 else Vector(mid).lerp(Vector(hi), (k - 2) / 2)
            rr = r * (.7, 1, .7)[k - 1]
            rings += [turn @ (c + Vector((0, rr * math.cos(math.tau * a / 6), rr * math.sin(math.tau * a / 6)))) for a in range(6)]
        rings.append(turn @ Vector(hi))
        faces = [(0, 1 + (a + 1) % 6, 1 + a) for a in range(6)] + [(1 + 6 * j + a, 1 + 6 * j + (a + 1) % 6, 7 + 6 * j + (a + 1) % 6, 7 + 6 * j + a) for j in range(2) for a in range(6)] + [(13 + a, 13 + (a + 1) % 6, 19) for a in range(6)]
        o = mesh("pigeon", rings, faces, BIRD)
        o.data.polygons.foreach_set("use_smooth", [True] * len(faces))
        part(o, group)


for x, y, z, yaw in ((-9.3, 3.4, 1.02, 2.6), (-9.28, 3.9, 1.02, 3.4), (-9.3, 5.1, 1.02, 1.2), (-1.0, 5.75, 2.42, 2), (6.1, 2.2, top + .17, 3.5), (6.5, 2.2, top + .17, 2.2), (-12.2, 1.5, -.37, 1), (-13, 1.5, -.37, 2), (-14.6, 1.5, -.37, 3)):
    pigeon(x, y, z, yaw)

# ---------- the city beyond, sinking into dust and light ----------
AZ = math.atan2(-SUN[1], -SUN[0])
to_sun = Vector(SUN).normalized() * -1


def far(name, tint, cell=None, grain=(1.7, 1.7, .13)):
    """Sunlit walls, dark windows and haze, painted as light: this layer casts nothing on the roof."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    c = lambda *a: calc(t, *a, clamp=False)
    mix = lambda *a: kit.blend(t, *a)
    both = lambda a, b: calc(t, "MULTIPLY", a, b)
    dim = lambda k: tuple(v * k for v in tint)
    p, n = xyz(t), xyz(t, "Normal")
    color = mix(ramp(t, cloud(t, (.22, .22, .06), 5), .3, .7), tint, dim(.66))
    color = mix(ramp(t, cloud(t, grain, 6), .46, .72, 0, .72), color, dim(.27))  # rain streaks, or gaps between leaves
    if cell:  # one window to a cell of (width, storey); house() keeps its corners and tops on the same grid
        color = mix(ramp(t, n[2], .5, .9, 0, .75), color, (.4, .35, .29))
        u = c("ADD", c("MULTIPLY", p[0], c("ABSOLUTE", n[1])), c("MULTIPLY", p[1], c("ABSOLUTE", n[0])))
        at = [c("DIVIDE", c("ADD", a, 500), size) for a, size in zip((u, p[2]), cell)]
        fu, fz = (c("SUBTRACT", c("FRACT", a), .5) for a in at)
        which, dice = t.nodes.new("ShaderNodeCombineXYZ"), t.nodes.new("ShaderNodeTexWhiteNoise")
        for a, socket in zip(at, which.inputs):
            t.links.new(c("FLOOR", a), socket)
        t.links.new(which.outputs[0], dice.inputs["Vector"])
        luck = dice.outputs["Value"]
        has = both(calc(t, "LESS_THAN", c("ABSOLUTE", n[2]), .5), calc(t, "LESS_THAN", luck, .84))
        patch = lambda half, lo, hi: both(both(has, calc(t, "LESS_THAN", c("ABSOLUTE", fu), half)), both(calc(t, "GREATER_THAN", fz, lo), calc(t, "LESS_THAN", fz, hi)))
        pane = patch(.21, -.2, .2)
        color = mix(patch(.29, .2, .27), color, dim(1.35))  # the slab that keeps rain off the window
        color = mix(pane, color, mix(calc(t, "GREATER_THAN", luck, .62), (.028, .033, .042), (.09, .16, .15)))
        color = mix(calc(t, "MULTIPLY", calc(t, "LESS_THAN", c("FRACT", c("DIVIDE", c("ADD", p[2], 500.4), cell[1])), .06), .5), color, dim(.3))
    color = mix(ramp(t, p[2], -11, -4, .75, 0), color, (.02, .02, .026))
    dot = c("ADD", c("ADD", c("MULTIPLY", n[0], to_sun.x), c("MULTIPLY", n[1], to_sun.y)), c("MULTIPLY", n[2], to_sun.z))
    lit = mix(1, color, mix(calc(t, "DIVIDE", c("ADD", dot, .08), 1.08), (.21, .2, .26), (2.9, 1.55, .66)), "MULTIPLY")
    if cell:  # a few lamps are on
        lit = mix(both(pane, calc(t, "LESS_THAN", luck, .09)), lit, (.8, .37, .11))
    away = c("SQRT", c("ADD", c("MULTIPLY", p[0], p[0]), c("MULTIPLY", p[1], p[1])))
    toward = calc(t, "DIVIDE", c("ADD", c("MULTIPLY", p[0], math.cos(AZ)), c("MULTIPLY", p[1], math.sin(AZ))), away)
    haze = mix(calc(t, "POWER", toward, 4.0), (.31, .26, .31), (.85, .35, .15))  # the sky's own colours at the horizon
    amount = calc(t, "ADD", calc(t, "SUBTRACT", 1, c("EXPONENT", c("DIVIDE", c("MAXIMUM", c("SUBTRACT", away, 50), 0), -140))), ramp(t, p[2], -8, 2, .07, 0))
    shine = t.nodes.new("ShaderNodeEmission")
    t.links.new(mix(amount, lit, haze), shine.inputs[0])
    t.links.new(shine.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    return m


FAR = [(far(f"far wall {i}", tint, (wide, tall)), wide, tall) for i, (tint, wide, tall) in enumerate((
    ((.56, .3, .21), 2.4, 3.0), ((.66, .46, .23), 2.9, 3.1), ((.68, .58, .44), 2.2, 3.0), ((.3, .41, .42), 3.1, 3.2),
    ((.4, .2, .13), 2.7, 3.0), ((.62, .37, .33), 2.5, 3.0), ((.42, .46, .33), 2.6, 3.1), ((.42, .39, .36), 2.4, 3.0)))]
PLAIN, LIME, TREE = far("far plain", (.42, .36, .3)), far("far limewash", (.7, .62, .5)), far("far trees", (.12, .17, .055), grain=(2.3, 2.3, 2.3))
TANKS = [far("far tank black", (.03, .03, .034)), far("far tank blue", (.07, .2, .42))]
CLOTH = [far(f"far cloth {i}", tint) for i, tint in enumerate(((.75, .1, .07), (.85, .5, .06), (.75, .72, .66), (.08, .3, .5), (.55, .1, .35)))]
own = Random(31)


def house(x0, x1, y0, y1, low, top, mat, wide, tall, wall=.8):
    """Walls that rise past a flat roof, in one mesh."""
    ring = lambda k, z: [(x0 + k, y0 + k, z), (x1 - k, y0 + k, z), (x1 - k, y1 - k, z), (x0 + k, y1 - k, z)]
    faces = [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for k in (0, 4, 8) for i in range(4)] + [(12, 13, 14, 15)]
    part(mesh("far house", ring(0, low) + ring(0, top + wall) + ring(.25, top + wall) + ring(.25, top), faces, mat), "skyline")
    sides = (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)))
    for a, b in sides:
        panel = Panel("Sunset skyline", a, b, low, top + wall, "skyline")
        panel.solid("parapet cap", .02, panel.width - .02, panel.height - .015, panel.height + .06, -.21, .09, LIME)
        if panel.start.dot(panel.out) >= 0 or top - low < tall:
            continue
        z = math.floor((top + 500) / tall - .08) * tall - 500 + .74 * tall - low
        if z + .09 > panel.height - wall:
            continue
        for n in range(round(panel.width / wide)):
            u = (n + .5) * wide
            panel.solid("window shade", u - .28 * wide, u + .28 * wide, z, z + .09, -.025, .26, LIME)


def crown(x, y, z, r, seed):
    """A far tree: lumps of shade, with leaves breaking the edge."""
    dice = Random(seed)
    for _ in range(3):
        ball = bmesh.new()
        bmesh.ops.create_icosphere(ball, subdivisions=2, radius=1)
        cx, cy, cz = (dice.uniform(-.42, .42) * r for _ in range(3))
        size = [(v.co, dice.uniform(.5, .72) * r) for v in ball.verts]
        o = mesh("far crown", [(x + cx + q.x * k, y + cy + q.y * k, z + cz * .5 + q.z * k * .8) for q, k in size], [tuple(v.index for v in f.verts) for f in ball.faces], TREE)
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        part(o, "skyline")
        ball.free()
    near = math.hypot(x, y) < 72
    leaves("skyline", (x, y, z), 170 if near else 50, r * 1.12, r * .82, .55 if near else 1, TREE, seed)


def palm(x, y, z, lean):
    """Fronds with cut edges, dark against the evening."""
    head = Vector((x + lean, y, z))
    for a, b in (((x, y, -8), (x + lean * .3, y, z * .5 - 4)), ((x + lean * .3, y, z * .5 - 4), head)):
        rod("skyline", a, b, .2, PLAIN, 5)
    verts, faces = [], []
    for k in range(12):
        a, lift = k * math.tau / 12 + own.uniform(-.2, .2), own.uniform(-.1, 1.5)
        out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        rib = [head + out * 3.1 * v + Vector((0, 0, 2.2 * lift * v - 3 * v * v)) for v in (j / 15 for j in range(16))]
        for j in range(2, 15):
            for way in (1, -1):
                q, tip = len(verts), rib[j + 1] + side * way * .8 * (1 - abs(j / 15 - .4)) - Vector((0, 0, .4))
                root, mid = rib[j - 1], rib[j]
                normal = (mid - root).cross(tip - root).normalized()
                front = (root, mid, tip)
                verts.extend(front)
                verts.extend(p - normal * .002 for p in front)
                faces.extend(((q, q + 1, q + 2), (q + 5, q + 4, q + 3)))
    part(mesh("far palm", verts, faces, TREE), "skyline")


fit = lambda v, step: round((v + 500) / step) * step - 500
for gx in range(-14, 15):
    for gy in range(-14, 15):
        x, y = gx * 10.5 + own.uniform(-1.6, 1.6), gy * 10.5 + own.uniform(-1.6, 1.6)
        away = math.hypot(x, y)
        if away > 142 or (-41 < x < 38 and -31 < y < 28):
            continue
        off = abs((math.atan2(y, x) - AZ + math.pi) % math.tau - math.pi)
        if own.random() < .085:
            crown(x, y, own.uniform(-3.4, -1), own.uniform(3.2, 4.8), gx * 40 + gy)
            continue
        mat, wide, tall = own.choice(FAR)
        x0, y0 = fit(x - 4.3, wide), fit(y - 4.3, wide)
        nx, ny = (round(own.uniform(7.2, 9.8) / wide) for _ in "xy")
        z = fit(own.uniform(-6.4, -1.4) + (own.random() ** 3 * 9 if off > .45 else own.random() ** 4 * 3), tall)
        house(x0, x0 + nx * wide, y0, y0 + ny * wide, -8.2 if away > 58 else -12, z, mat, wide, tall)
        if away > 105:
            continue
        ux, uy, big = x0 + wide * own.choice((0, nx - 2)), y0 + wide * own.choice((0, ny - 2)), own.random() < .4
        house(ux, ux + wide * (1 + big), uy, uy + wide * (1 + big), z, z + tall * (1 if big else .8), mat, wide, tall, .6 if big else .1)
        tx, ty = (x0 + 1.1 if ux > x0 else x0 + nx * wide - 1.1), y0 + 1.1 + own.random() * (ny * wide - 2.2)
        rod("skyline", (tx, ty, z), (tx, ty, z + .8), .5, PLAIN, 4)
        rod("skyline", (tx, ty, z + .8), (tx, ty, z + 2), .62, own.choice(TANKS), 9)
        if away < 80 and own.random() < .4:  # washing out here too, square to our roof
            face = Vector((-x, -y, 0)).normalized()
            side, mid = Vector((-face.y, face.x, 0)), Vector((x0 + nx * wide / 2, y0 + ny * wide / 2, z + 1.9))
            for k in range(own.randint(3, 5)):
                a, drop_, half = mid + side * (k - 1.8) * 1.25, Vector((0, 0, own.uniform(.8, 1.5))), side * own.uniform(.35, .55)
                part(mesh("far cloth", [a - half - drop_, a + half - drop_, a + half, a - half], [(0, 1, 2, 3)], own.choice(CLOTH)), "skyline")
for gx in range(-10, 11):
    for gy in range(-10, 11):
        x, y = gx * 14, gy * 14
        if math.hypot(x, y) < 148 and not (-34 < x < 31 and -24 < y < 21):
            FLAT(x - 7, x + 7, y - 7, y + 7, -8.1, PLAIN, "skyline")
for q in ((-63, -9, 3.4, .8), (-58, -29, 2.6, -1), (-84, 6, 4.4, .6), (-47, 33, 2.8, .7)):
    palm(*q)
# a phone mast, and the town's water tower break the line
mx, my = -66, 14
for z in range(0, 30, 5):
    a, b = 1.5 - z * .04, 1.5 - (z + 5) * .04
    ring = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for (px, py), (qx, qy) in zip(ring, ring[1:] + ring[:1]):
        rod("skyline", (mx + px * a, my + py * a, z - 10), (mx + px * b, my + py * b, z - 5), .09, PLAIN, 3)
        rod("skyline", (mx + px * a, my + py * a, z - 10), (mx + qx * b, my + qy * b, z - 5), .05, PLAIN, 3)
        rod("skyline", (mx + px * b, my + py * b, z - 5), (mx + qx * b, my + qy * b, z - 5), .05, PLAIN, 3)
for k in range(3):
    part(box("aerial", (mx + math.cos(k * 2.1) - .2, my + math.sin(k * 2.1) - .2, 15), (mx + math.cos(k * 2.1) + .2, my + math.sin(k * 2.1) + .2, 17.4), PLAIN), "skyline")
tower = lambda k, n, r, z: (-72 + r * math.cos(math.tau * k / n), -44 + r * math.sin(math.tau * k / n), z)
lathe(((0, 3.6), (2.6, 3.6), (2.9, 4.2), (4.7, 6.1), (4.7, 8.4), (4.95, 8.5), (4.95, 8.8), (4.2, 9.5), (2.4, 10.3), (.5, 10.6), (.5, 11.2), (0, 11.4)), (-72, -44, 0), LIME, "skyline", 28)
lathe(((4.72, 6.9), (4.76, 7), (4.76, 7.8), (4.72, 7.9)), (-72, -44, 0), TANKS[1], "skyline", 28)
lathe(((2.8, 5.8), (5.7, 5.95), (5.7, 6.15), (4.6, 6.15)), (-72, -44, 0), PLAIN, "skyline", 28)
for k in range(18):  # its gallery
    rod("skyline", tower(k, 18, 5.6, 6.1), tower(k, 18, 5.6, 7.2), .05, PLAIN, 3)
    for z in (6.65, 7.2):
        rod("skyline", tower(k, 18, 5.6, z), tower(k + 1, 18, 5.6, z), .045, PLAIN, 3)
for k in range(8):
    rod("skyline", tower(k, 8, 3.5, -8.2), tower(k, 8, 2.7, 3.8), .27, LIME, 5)
    for z, r in ((-4, 3.2), (0, 2.93)):
        rod("skyline", tower(k, 8, r, z), tower(k + 1, 8, r, z), .17, LIME, 4)
rod("skyline", (-72, -44, -8.2), (-72, -44, 3.8), .5, LIME, 8)
rod("skyline", (-72, -44, 11.3), (-72, -44, 13.6), .05, PLAIN, 3)
city, size = kit.model("skyline")
city.materials.clear()
city.materials.append(far("far towers", (.6, .47, .38), (3, 3.4)))
for x, y, turn, tall in ((60, 205, .3, 34), (215, 40, 1.9, 38), (120, -190, 3.4, 30)):
    k = tall / float(size[2])
    part(put((city, size), (x, y, -12), turn, k), "skyline")

# ---------- sky and light ----------
SKY = "evening_road_01_puresky"
SKY_TURN = math.radians(-34.45) - AZ  # its brightest cloud (0.596 across the picture) stands over the sun
world = scene.world = bpy.data.worlds.new("Golden hour")
world.use_nodes = True
kit.credit(kit.PH / SKY, SKY)


def evening(t, output, node, strength):
    """The photograph gives the clouds; the low sun gives them their colours."""
    where, turn, photo, shine = (t.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexEnvironment", node))
    vector = where.outputs["Generated"] if node == "ShaderNodeBackground" else t.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    turn.inputs["Rotation"].default_value = (0, 0, SKY_TURN)
    t.links.new(vector, turn.inputs["Vector"])
    photo.image = bpy.data.images.load(str(kit.PH / SKY / f"{SKY}.hdr"), check_existing=True)
    t.links.new(turn.outputs[0], photo.inputs[0])
    unit, split, dot, gray = (t.nodes.new(k) for k in ("ShaderNodeVectorMath", "ShaderNodeSeparateXYZ", "ShaderNodeVectorMath", "ShaderNodeRGBToBW"))
    unit.operation, dot.operation, dot.inputs[1].default_value = "NORMALIZE", "DOT_PRODUCT", to_sun
    for a, b in ((vector, unit.inputs[0]), (unit.outputs[0], split.inputs[0]), (unit.outputs[0], dot.inputs[0]), (photo.outputs[0], gray.inputs[0])):
        t.links.new(a, b)
    c = lambda *a: calc(t, *a, clamp=False)
    mix = lambda *a: kit.blend(t, *a)
    bright = ramp(t, c("DIVIDE", gray.outputs[0], c("ADD", gray.outputs[0], 1)), .36, .8)
    toward = calc(t, "POWER", calc(t, "ADD", c("MULTIPLY", split.outputs[0], math.cos(AZ)), c("MULTIPLY", split.outputs[1], math.sin(AZ))), 1.5)
    high = ramp(t, split.outputs[2], .08, .6)
    shade = mix(high, mix(toward, (.095, .104, .162), (.117, .047, .05)), (.04, .086, .162))
    lit = mix(high, mix(toward, (.306, .225, .22), (.72, .288, .063)), (.324, .324, .36))
    sky = mix(1, mix(bright, shade, lit), mix(1, photo.outputs[0], (.06, .048, .037), "MULTIPLY"), "ADD")
    low = calc(t, "EXPONENT", c("DIVIDE", c("MAXIMUM", split.outputs[2], 0), -.075))
    sky = mix(calc(t, "MULTIPLY", low, calc(t, "ADD", calc(t, "MULTIPLY", toward, .8), .2)), sky, (.26, .085, .012), "ADD")
    for tight, color in ((14.0, (.14, .05, .006)), (150.0, (.6, .28, .075))) + (((4000.0, (9, 6, 3)),) if node == "ShaderNodeEmission" else ()):
        sky = mix(calc(t, "POWER", calc(t, "MAXIMUM", dot.outputs["Value"], 0), tight), sky, color, "ADD")
    t.links.new(sky, shine.inputs[0])
    shine.inputs["Strength"].default_value = strength
    t.links.new(shine.outputs[0], output)


evening(world.node_tree, next(n for n in world.node_tree.nodes if n.type == "OUTPUT_WORLD").inputs["Surface"], "ShaderNodeBackground", 1.5)
painted = bpy.data.materials.new("Painted evening sky")
painted.use_nodes = True
evening(painted.node_tree, next(n for n in painted.node_tree.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"], "ShaderNodeEmission", 1.5)
kit.dome(painted, 480, -5)
lamp("SUN", "Low sun in the west-south-west", (0, 0, 12), (1, .54, .22), 9, .016, SUN)
for o in scene.objects:
    if o.get("place_part") == "skyline":
        o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_shadow = False
scene.view_settings.look = "None"
scene.view_settings.view_transform = "Khronos PBR Neutral"  # the game's own tone curve, so the looks match it
scene.view_settings.exposure = math.log2(EXPOSURE)
eye = bpy.data.objects.new("Place camera", bpy.data.cameras.new("Place camera"))
eye.data.clip_end = 2000
scene.collection.objects.link(eye)
scene.camera = eye

for o in [o for o in scene.objects if o.type == "MESH"]:
    bpy.context.view_layer.update()
    if o.matrix_world != Matrix():  # scans project along world axes, as they will once exported
        o.data = o.data.copy()
        o.data.transform(o.matrix_basis)
        o.matrix_basis = Matrix()

# ---------- what the game needs ----------
WALK = [-8.8, 8.8, -6.3, 6.3]
SPAWN, EXIT = [4.15, 1.6, 3.75, -math.pi / 2], [4.85, 4.05]
for name in sorted({key[0] for key in used if isinstance(key, tuple)}):
    kit.USED.setdefault("slum pieces", dict(name="Slum Alley", author="AtlasKits", license="Fab Standard License", url="https://www.fab.com/listings/56c35579-348b-41f1-bfe5-a8e738a4e25c",
                                            modifications="Repainted, simplified, rearranged and baked into lighting atlases", sha256={}))["sha256"][f"SM_F05_{name}.glb"] = sha256((ASSETS / "slum" / f"SM_F05_{name}.glb").read_bytes()).hexdigest()
bpy.ops.outliner.orphans_purge(do_recursive=True)
count = {}
for o in scene.objects:
    if o.type == "MESH":
        count[o.get("place_part")] = count.get(o.get("place_part"), 0) + tris(o)
print("TRIANGLES", sum(count.values()), count, flush=True)
print("CREDITS", [f"{v['name']} ({v['license']})" for v in kit.USED.values()], flush=True)
kit.finish("rooftop", WALK, obstacles, SPAWN, EXIT, {"top": [.3, .42, .62], "horizon": [.95, .68, .42]}, sources=list(kit.USED.values()), chapter="02")
