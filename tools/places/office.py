"""Chapter 06 exam office and records storehouse.

Render the locally shaped notices once with python tools/places/office.py --signs.
Build and bake through tools/place.py. The build stops if a goal, route or hide cannot be reached.
"""
from collections import deque
import json
import math
import os
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
NOTICES = ASSETS / "places" / "office-signs"
LEVEL = Path(__file__).with_name("office-level.json")
WALK = [-14.75, 14.75, -11.75, 9.75]
VIEWS = {
    "lobby": ((-14.1, -2.9, 1.68), (-10.9, 3.9, 1.3), 23),
    "corridor": ((-10.3, -.3, 1.62), (10, .1, 1.35), 26),
    "cabin": ((4.75, 3.0, 1.66), (1.2, 7.4, 1.2), 22),
    "storehouse": ((7.2, 2.55, 1.66), (11.6, 6.6, 1.15), 18),
    "hiding": ((12.3, 8.35, 1.5), (8.3, 8.9, .95), 20),
    "copier": ((7.95, 7.75, 1.6), (8.55, 9.3, .78), 27),
    "aisle": ((9.85, 2.6, 1.6), (9.95, 8.6, 1.2), 22),
    "forms": ((-3.4, 2.7, 1.62), (-7.0, 8.2, 1.1), 20),
    "waiting": ((13.6, -2.7, 1.62), (8.4, -9.6, 1.0), 20),
}
ROOM_SIGNS = {
    "lobby": ("समता परीक्षा कार्यालय", "रात्रि पाली · आगंतुक रजिस्टर"),
    "controller": ("परीक्षा नियंत्रक", "कक्ष ०२"),
    "records": ("अभिलेख भंडार", "फाइलें क्रम से रखें"),
    "dispatch": ("प्रेषण शाखा", "कक्ष ०३"),
    "accounts": ("लेखा शाखा", "कक्ष ०४"),
    "forms": ("प्रपत्र शाखा", "कक्ष ०१"),
    "notice": ("कार्यालय सूचना", "मूल प्रति मेज़ पर न छोड़ें"),
    "waiting": ("प्रतीक्षालय", "कृपया शांति बनाए रखें"),
}
POSTERS = {
    "poster-smoke": ("धूम्रपान निषेध", "पकड़े जाने पर ₹२०० दंड", "#d9cfae", "#8c2a1c"),
    "poster-water": ("जल ही जीवन है", "नल खुला न छोड़ें", "#c9d6cf", "#1f4a6b"),
    "poster-spit": ("यहाँ थूकना मना है", "आज्ञा से, कार्यालय अधीक्षक", "#dcc886", "#6e1d16"),
    "poster-honest": ("काम समय पर", "फाइल रोकना भी अपराध है", "#cfc3a0", "#2d4a2b"),
}
PAGES = {
    "page-roster": ("रात्रि ड्यूटी सूची", "#e2d8bb", True),
    "page-order": ("कार्यालय आदेश", "#ddd5c4", False),
    "page-exam": ("परीक्षा कार्यक्रम", "#e6dfcf", True),
    "page-lost": ("आवश्यक सूचना", "#d9c98f", False),
    "page-pink": ("अवकाश सूचना", "#d8b3a6", False),
}


def render_notices():
    sys.path.insert(0, str(ROOT / "tools"))
    import coaching

    pages = {}
    for key, (title, caption) in ROOM_SIGNS.items():
        pages[key] = (768, 248,
                      f'<div class="s v" style="background:#d8ccb0;color:#233c36;'
                      f'padding:10px 24px;border:12px solid #526557">'
                      f'<b style="font-size:76px">{title}</b>'
                      f'<span style="font-size:43px">{caption}</span></div>')
    for key, (title, caption, back, ink) in POSTERS.items():
        pages[key] = (420, 560,
                      f'<div class="s v" style="background:{back};color:{ink};padding:26px;border:9px double {ink}">'
                      f'<b style="font-size:74px;line-height:1.25">{title}</b>'
                      f'<span style="font-size:33px;line-height:1.4;margin-top:34px">{caption}</span></div>')
    rng = random.Random(7)
    words = "दिनांक कार्यालय आदेशानुसार समस्त कर्मचारी उपस्थिति पंजिका प्रतिलिपि शाखा अधीक्षक कृपया संलग्न सूची अनुसार परीक्षा केंद्र प्रभारी सूचित".split()
    for key, (title, back, table) in PAGES.items():
        if table:
            cell = lambda text: f'<td style="border:2px solid #555;padding:5px 8px">{text}</td>'
            body = "<table style='border-collapse:collapse;width:100%;font-size:19px'>" + "".join(
                "<tr>" + cell(i + 1) + cell(" ".join(rng.sample(words, 2))) + cell(f"{rng.randint(1, 28)}.12") + "</tr>"
                for i in range(9)) + "</table>"
        else:
            body = "".join(f"<p style='margin:0 0 15px;font-size:20px;line-height:1.5'>{' '.join(rng.choices(words, k=14))}।</p>"
                           for _ in range(3))
        pages[key] = (420, 594,
                      f'<div style="position:absolute;inset:0;background:{back};color:#262a33;padding:34px 36px;'
                      f'font-family:Nirmala UI,Mangal,sans-serif;overflow:hidden">'
                      f'<div style="text-align:center;font-size:19px">समता परीक्षा कार्यालय</div>'
                      f'<h1 style="text-align:center;font-size:38px;margin:4px 0 20px;border-bottom:3px solid #444">{title}</h1>'
                      f'{body}<div style="position:absolute;right:40px;bottom:30px;font-size:20px;color:#25408a">'
                      f'<i>हस्ताक्षर</i><br>अधीक्षक</div></div>')
    coaching.SIGNS = pages
    coaching.signs(NOTICES)


def check_paths(obstacles, level):
    """Flood the floor at half-metre clearance (1 m paths); raise if anything is cut off."""
    step, (x0, x1, y0, y1) = .1, WALK
    nx, ny = round((x1 - x0) / step) + 1, round((y1 - y0) / step) + 1

    def clear(x, y, gap):
        return all(math.hypot(max(abs(x-a)-w/2, 0), max(abs(y-b)-d/2, 0)) >= gap for a, b, w, d in obstacles)

    def flood(gap):
        free = {(i, j) for i in range(nx) for j in range(ny) if clear(x0+i*step, y0+j*step, gap)}
        first = min(free, key=lambda c: math.hypot(x0+c[0]*step-level["spawn"][0], y0+c[1]*step-level["spawn"][1]))
        seen, queue = {first}, deque([first])
        while queue:
            i, j = queue.popleft()
            for cell in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                if cell in free and cell not in seen:
                    seen.add(cell)
                    queue.append(cell)
        return [(x0+i*step, y0+j*step) for i, j in seen]

    wide, narrow = flood(.49), flood(.25)
    near = lambda cells, at: min(math.hypot(x-at[0], y-at[1]) for x, y in cells)
    faults = [f"{goal['id']} is cut off" for goal in level["objectives"] if near(wide, goal["at"]) > .45]
    faults += [f"hide {hide['name']} is cut off" for hide in level["hides"] if near(narrow, hide["at"]) > .15]
    faults += [f"checkpoint {at} is blocked" for at in level["checkpoints"] if near(narrow, at) > .15]
    for index, route in enumerate(level["routes"]):
        for a, b in zip(route, [*route[1:], route[0]]):
            count = max(1, round(math.dist(a, b) / .1))
            for k in range(count):
                x, y = a[0]+(b[0]-a[0])*k/count, a[1]+(b[1]-a[1])*k/count
                if not clear(x, y, .3):
                    faults.append(f"route {index} hits something at {x:.2f}, {y:.2f}")
                    break

    def hidden(a, at):
        """Straight look from a patrol point, stopped by any solid footprint."""
        count = max(2, round(math.dist(a, at)/.05))
        return any(not clear(a[0]+(at[0]-a[0])*k/count, a[1]+(at[1]-a[1])*k/count, 1e-6) for k in range(1, count))

    for hide in level["hides"]:
        seen_from = [(a[0]+(b[0]-a[0])*k/8, a[1]+(b[1]-a[1])*k/8) for route in level["routes"]
                     for a, b in zip(route, [*route[1:], route[0]]) for k in range(8)]
        seen_from = [at for at in seen_from if math.dist(at, hide["at"]) <= 6]
        share = sum(hidden(at, hide["at"]) for at in seen_from)/max(1, len(seen_from))
        print(f"HIDE {hide['name']}: covered from {share:.0%} of {len(seen_from)} patrol points within 6 m", flush=True)
        if share < .5 and not hide["name"].startswith("Under"):  # a desk covers from above, not on the plan
            faults.append(f"hide {hide['name']} has no real cover")
    if faults:
        raise ValueError("; ".join(faults))
    print("PATHS clear:", len(level["objectives"]), "objectives,", len(level["hides"]), "hides,",
          len(level["routes"]), "routes, 1 m paths", flush=True)


if sys.argv[1:] == ["--signs"]:
    render_notices()
    raise SystemExit


def build():
    import bmesh
    import bpy

    import place_kit as kit
    from interior_detail import separate_height

    level = json.loads(LEVEL.read_text(encoding="ascii"))
    rng = random.Random(1206)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    scene.world = bpy.data.worlds.new("Night outside the office")
    scene.world.color = (.075, .09, .125)
    scene.view_settings.view_transform = "AgX"
    kit.SIGNS = NOTICES
    obstacles = []

    # ---------- materials ----------
    class Coat:
        """Paint wear over a kit surface: each layer is a colour and a mask made from world position."""

        def __init__(self, material):
            self.t = material.node_tree
            self.bsdf = next(n for n in self.t.nodes if n.type == "BSDF_PRINCIPLED")
            self.pos = self.node("NewGeometry").outputs["Position"]

        def node(self, kind, *values, **attributes):
            n = self.t.nodes.new("ShaderNode" + kind)
            for key, value in attributes.items():
                setattr(n, key, value)
            for socket, value in zip(n.inputs, values):
                if hasattr(value, "links"):
                    self.t.links.new(value, socket)
                elif value is not None:
                    socket.default_value = value
            return n

        def ramp(self, value, lo, hi):
            return self.node("MapRange", value, lo, hi).outputs[0]

        def noise(self, scale, detail=5):
            mapped = self.node("VectorMath", self.pos, scale, operation="MULTIPLY").outputs[0]
            n = self.node("TexNoise", mapped)
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1, detail
            return n.outputs[0]

        def height(self, lo, hi):
            return self.ramp(self.node("SeparateXYZ", self.pos).outputs[2], lo, hi)

        def times(self, *masks):
            total = masks[0]
            for mask in masks[1:]:
                total = self.node("Math", total, mask, operation="MULTIPLY").outputs[0]
            return total

        def over(self, mask, colour, kind="MIX"):
            base = self.bsdf.inputs["Base Color"]
            n = self.node("Mix", data_type="RGBA", blend_type=kind)
            if hasattr(mask, "links"):
                self.t.links.new(mask, n.inputs[0])
            else:
                n.inputs[0].default_value = mask
            if base.is_linked:
                self.t.links.new(base.links[0].from_socket, n.inputs[6])
            else:
                n.inputs[6].default_value = base.default_value
            if hasattr(colour, "links"):
                self.t.links.new(colour, n.inputs[7])
            else:
                n.inputs[7].default_value = (*colour, 1)
            self.t.links.new(n.outputs[2], base)

    # Red betel stains gather where walls turn, beside doors and by the benches.
    paan = [(-9, 2, .5, .42), (-9, -2, .42, .5), (-6.2, 1.88, .4, .3), (.75, 1.88, .5, .34), (8.5, -1.88, .45, .4),
            (3.55, -1.88, .4, .32), (14.88, 1.7, .5, .45), (-14.88, 9.88, .5, .5), (-9.12, -11.88, .5, .55),
            (-14.88, -1.5, .4, .35), (6.12, -11.88, .5, .5), (14.88, -5.9, .5, .4),
            (14.88, -9.9, .55, .45), (9.9, -11.88, .5, .4), (6.12, -3.2, .5, .42), (11.2, -2.12, .45, .45),
            (-14.88, -4.0, .5, .42), (-9.12, -6.0, .45, .42), (-14.88, 6.6, .5, .45), (-12.2, -11.88, .5, .4)]

    def wear_wall(material, ceiling=False):
        c = Coat(material)
        blotch = c.noise((.55, .55, .75), 7)
        high = c.height(1.2, 2.6) if not ceiling else 1.0
        c.over(c.times(c.ramp(blotch, .49, .6), high, .62 if ceiling else .85), (.33, .25, .15) if ceiling else (.27, .20, .12))
        c.over(c.times(c.ramp(blotch, .465, .49), c.ramp(blotch, .515, .492), high, .4 if ceiling else .65), (.20, .135, .075))
        # Flaked paint shows grey cement in clusters, not evenly.
        c.over(c.times(c.ramp(c.noise((6, 6, 5), 8), .575, .59), c.ramp(c.noise((.8, .8, .9), 2), .5, .57), .85),
               (.27, .25, .22))
        if ceiling:
            return
        low = c.height(.62, .12)
        c.over(c.times(c.ramp(c.noise((1.6, 1.6, 3), 7), .42, .6), low, .85), (.085, .075, .05))
        c.over(c.times(c.ramp(c.noise((1.1, 1.1, 34), 3), .62, .7), c.height(1.25, .95), .55), (.05, .045, .035))
        c.over(c.times(c.ramp(c.noise((5, 5, .35), 5), .52, .66), c.height(1.1, 2.4), .7), (.14, .105, .07))
        # The crowded rooms: head-height grease, seepage and plaster patched in bare cement.
        axes = c.node("SeparateXYZ", c.pos).outputs
        public = c.node("Math", c.ramp(axes[0], -8.8, -8.9), c.times(c.ramp(axes[0], 5.85, 5.95), c.ramp(axes[1], -1.9, -2)),
                        operation="MAXIMUM").outputs[0]
        c.over(c.times(c.ramp(c.noise((.9, .9, .5), 7), .47, .58), c.height(3, 2.2), public, .6), (.17, .13, .085))
        patch = c.noise((.62, .62, .8), 3)
        c.over(c.times(c.ramp(patch, .6, .612), public, .8), (.30, .285, .26))
        c.over(c.times(c.ramp(patch, .585, .6), c.ramp(patch, .615, .602), public, .8), (.10, .085, .065))
        c.over(c.times(c.ramp(c.noise((2.2, 2.2, .22), 6), .53, .64), c.height(.4, 2.9), public, .65), (.11, .08, .05))
        c.over(c.times(c.height(1.0, 1.25), c.height(1.85, 1.6), c.ramp(c.noise((1.5, 1.5, 2), 6), .4, .6), public, .5), (.12, .09, .06))
        spray = c.ramp(c.noise((13, 13, 4.5), 6), .47, .58)
        for x, y, z, radius in paan:
            far = c.node("VectorMath", c.pos, (x, y, z), operation="DISTANCE").outputs["Value"]
            c.over(c.times(c.ramp(far, radius, radius*.35), spray, .85), (.23, .035, .018))

    plaster = kit.surface("Aged lime plaster", "painted_plaster_wall", tint=(1.02, .93, .73), dirt=.4)
    green = kit.surface("Faded green dado", "painted_plaster_wall", tint=(.27, .50, .37), dirt=.45)
    lime = kit.surface("Damp ceiling", "plastered_wall_04", tint=(1.15, 1.1, .98), dirt=.3)
    wear_wall(plaster)
    wear_wall(green)
    wear_wall(lime, ceiling=True)

    floor = kit.surface("Cast mosaic tiles", "terrazzo_tiles", tint=(.70, .88, 1.05), tile=1.2, dirt=.75)
    separate_height(floor)
    c = Coat(floor)
    tile = c.node("VectorMath", c.pos, (.5, .5, .5), operation="SNAP").outputs[0]
    tone = c.node("TexWhiteNoise", tile).outputs[0]
    c.over(c.times(tone, .8), (.55, .52, .47), "MULTIPLY")
    c.over(c.times(c.ramp(tone, .94, .95), .7), (.17, .15, .13))
    split = c.node("SeparateXYZ", c.node("VectorMath", c.pos, (.5, .5, .5), operation="MODULO").outputs[0])
    for axis in (0, 1):
        edge = c.node("Math", split.outputs[axis], operation="ABSOLUTE").outputs[0]
        c.over(c.times(c.ramp(edge, .02, .009), .9), (.045, .04, .035))
    c.over(c.times(c.ramp(c.noise((.7, .7, 1), 7), .47, .63), .72), (.12, .10, .075))
    c.over(c.times(c.ramp(c.noise((4, 4, 1), 7), .57, .64), .6), (.075, .06, .045))

    axes = c.node("SeparateXYZ", c.pos).outputs
    away = lambda axis, at: c.node("Math", c.node("Math", axes[axis], at, operation="SUBTRACT").outputs[0],
                                   operation="ABSOLUTE").outputs[0]
    most = lambda masks: masks[0] if len(masks) == 1 else c.node("Math", masks[0], most(masks[1:]), operation="MAXIMUM").outputs[0]
    grit, rooms = c.ramp(c.noise((2.3, 2.3, 1), 7), .3, .6), c.ramp(away(1, 0), 1.9, 2)
    edges = most([c.ramp(away(1, y), .75, .14) for y in (-12, -2, 2, 10)] + [c.ramp(away(0, x), .75, .14) for x in (-15, 15)] +
                 [c.times(c.ramp(away(0, x), .75, .14), rooms) for x in (-9, -2, 6)])
    lobby = c.ramp(axes[0], -8.9, -9)
    waiting = c.times(c.ramp(axes[0], 5.9, 6), c.ramp(axes[1], -1.9, -2))
    public = most([lobby, waiting])
    lanes = most([c.ramp(away(1, 0), 1.0, .3)] + [c.times(c.ramp(away(0, x), .75, .2), c.ramp(away(1, 0), 8.6, 7))
                                                  for x in (-10.4, -7.1, -3.4, -.2, 4.5, 7.5, 12.7)])
    c.over(c.times(edges, grit, .85), (.055, .042, .03))
    c.over(c.times(c.node("Math", 1.0, lanes, operation="SUBTRACT").outputs[0], c.ramp(c.noise((1.1, 1.1, 1), 7), .36, .6), .6),
           (.105, .085, .06))
    c.over(c.times(lanes, c.ramp(c.noise((1.7, 1.7, 1), 7), .38, .62), .36), (.36, .33, .28))
    c.over(c.times(c.ramp(c.noise((.9, 14, 1), 4), .64, .7), .45), (.05, .04, .035))
    # Spills with dark rims, trodden mud and cement patches where the crowds queue.
    spill = c.noise((.85, .85, 1), 6)
    c.over(c.times(c.ramp(spill, .52, .57), public, .6), (.10, .075, .05))
    c.over(c.times(c.ramp(spill, .5, .52), c.ramp(spill, .545, .522), public, .75), (.045, .034, .025))
    c.over(c.times(c.ramp(c.noise((3.2, 3.2, 1), 8), .52, .6), public, .55), (.085, .066, .045))
    c.over(c.times(c.ramp(tone, .1, .09), public, .8), (.19, .185, .17))
    for x, y, radius in ((-10.1, -3.3, 1.1), (13.8, -5.6, 1.2)):  # around the water coolers
        far = c.node("VectorMath", c.pos, (x, y, 0), operation="DISTANCE").outputs["Value"]
        c.over(c.times(c.ramp(far, radius, radius*.6), c.ramp(c.noise((2, 2, 1), 5), .36, .5), .7), (.05, .045, .038))
    for axis in (0, 1):
        edge = c.node("Math", split.outputs[axis], operation="ABSOLUTE").outputs[0]
        c.over(c.times(c.ramp(edge, .022, .011), .75), (.04, .034, .028))

    trim = kit.surface("Scuffed enamel", "green_metal_rust", tint=(.55, .72, .62), tile=1.6, dirt=.45)
    separate_height(trim)
    steel = kit.surface("Rack angle iron", "rusty_metal_sheet", tint=(.62, .72, .72), tile=1.1, dirt=.4)
    almirah_paint = [kit.surface(name, "rusty_metal_sheet", tint=tint, tile=1.9, dirt=.5) for name, tint in (
        ("Olive almirah", (.44, .62, .62)), ("Grey almirah", (.78, .92, 1.2)), ("Brown almirah", (.50, .40, .36)))]
    for material in almirah_paint:
        c = Coat(material)
        c.over(c.times(c.ramp(c.noise((3, 3, 2.2), 8), .53, .6), c.height(.55, .1), .9), (.19, .085, .04))
        c.over(c.times(c.ramp(c.noise((9, 9, 9), 7), .63, .66), .85), (.16, .08, .045))
    rubber = kit.surface("Oxidised dark plastic", tint=(.045, .045, .04), dirt=.2)
    bakelite = kit.surface("Brown switchboard", tint=(.16, .085, .045), rough=.4, dirt=.4)
    cream = kit.surface("Yellowed switches", tint=(.68, .6, .43), rough=.4, dirt=.4)
    chrome = kit.surface("Brushed cooler steel", "rusty_metal_sheet", tint=(1.25, 1.4, 1.75), tile=3, rough=.35, dirt=.5)
    separate_height(chrome)
    felt = kit.surface("Green baize", tint=(.055, .14, .085), rough=1, dirt=.4)
    wood = kit.surface("Varnished frame", tint=(.2, .1, .045), rough=.5, dirt=.5)
    paper = kit.surface("Duplicating paper", tint=(.61, .56, .43), dirt=.24)
    pages = kit.surface("Layered page edges", tint=(.44, .36, .26), dirt=.34)
    c = Coat(pages)
    c.over(c.times(c.ramp(c.noise((7, 7, 155), 2), .47, .63), .73), (.22, .15, .095))
    c.over(c.times(c.ramp(c.noise((19, 17, 13), 4), .52, .7), .38), (.29, .25, .19))
    covers = [kit.surface(f"File cover {i}", tint=tint, dirt=.4) for i, tint in enumerate((
        (.47, .32, .17), (.55, .44, .27), (.30, .20, .12), (.42, .17, .12), (.20, .29, .25), (.50, .38, .30)))]
    cloths = [kit.surface(f"Basta cloth {i}", "cotton_jersey", tint=tint, tile=.6, dirt=.5) for i, tint in enumerate((
        (.50, .10, .08), (.82, .78, .68), (.66, .50, .30), (.40, .09, .08), (.60, .60, .60), (.72, .62, .44),
        (.30, .34, .27), (.86, .70, .62)))]
    for material in cloths:
        separate_height(material)
        c = Coat(material)
        c.over(c.times(c.ramp(c.noise((9, 9, 16), 6), .5, .66), .7), (.42, .38, .34), "MULTIPLY")
        c.over(c.times(c.ramp(c.noise((3, 3, 3), 5), .5, .64), .5), (.17, .13, .09))
    twine = kit.surface("Cotton tape", tint=(.62, .55, .42), dirt=.3)

    def glow(name, tint, strength):
        material = kit.surface(name, tint=tint, dirt=0)
        shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Emission Color"].default_value = (*tint, 1)
        shader.inputs["Emission Strength"].default_value = strength
        return material

    tube_on = glow("Lit fluorescent glass", (.8, .93, 1), 7)
    tube_dim = glow("Dying fluorescent glass", (.72, .62, .5), 1.1)
    bulb_on = glow("Tungsten bulb", (1, .62, .27), 14)

    # ---------- building blocks ----------
    def compound(name, boxes, materials):
        """One mesh from (centre, size, material index, yaw) boxes, so pieces can be reused cheaply."""
        verts, faces, index = [], [], []
        for (x, y, z), (w, d, h), slot, yaw in boxes:
            start = len(verts)
            for dx in (-w/2, w/2):
                for dy in (-d/2, d/2):
                    for dz in (-h/2, h/2):
                        verts.append((x+dx*math.cos(yaw)-dy*math.sin(yaw), y+dx*math.sin(yaw)+dy*math.cos(yaw), z+dz))
            faces += [tuple(start+i for i in face) for face in kit.BOX]
            index += [slot] * 6
        data = bpy.data.meshes.new(name)
        data.from_pydata(verts, [], faces)
        for material in materials:
            data.materials.append(material)
        data.polygons.foreach_set("material_index", index)
        return data

    def place(data, x, y, z, yaw=0, scale=1, group="furniture", bevel=0):
        obj = kit.part(kit.put((data, None), (x, y, z), yaw=yaw, scale=scale), group)
        obj.name = data.name
        if bevel:
            modifier = obj.modifiers.new("Pressed edge", "BEVEL")
            modifier.width, modifier.segments, modifier.limit_method = bevel, 1, "ANGLE"
        return obj

    def block(name, at, size, material, group="fixtures", bevel=0):
        low = tuple(v - s/2 for v, s in zip(at, size))
        high = tuple(v + s/2 for v, s in zip(at, size))
        obj = kit.part(kit.box(name, low, high, material), group)
        if bevel:
            modifier = obj.modifiers.new("Soft edge", "BEVEL")
            modifier.width, modifier.segments = bevel, 2
        return obj

    FACING = {"S": 0, "E": math.pi/2, "N": math.pi, "W": -math.pi/2}
    NORMAL = {"S": (0, -1), "E": (1, 0), "N": (0, 1), "W": (-1, 0)}

    def solid(x, y, w, d, face="S"):
        obstacles.append((x, y, w, d) if face in "SN" else (x, y, d, w))

    # ---------- shell ----------
    def arch_wall(axis, fixed, a, b, doors=(), windows=()):
        """Split walls at openings so visible jambs and collision share a footprint."""
        thickness = .24
        flat = lambda mid, length, depth: (((mid, fixed), (length, depth)) if axis == "x" else ((fixed, mid), (depth, length)))

        def atlas(mid):
            # Share the foreground atlas with the worn approaches and backdrops.
            near = (
                axis == "x" and fixed == 2 and -8 < mid < -2.7
                or axis == "x" and fixed == 10 and 7.9 < mid < 11.9
                or axis == "y" and fixed == -9 and 2 <= mid <= 6
            )
            return "copier" if near else "walls"

        def section(lo, hi, bottom, top, material):
            mid = (lo+hi)/2
            xy, size = flat(mid, hi-lo, thickness)
            block("Painted partition", (*xy, (bottom+top)/2), (*size, top-bottom), material, atlas(mid))
            return (*xy, *size)

        def bar(name, mid, z, length, depth, height, material=trim):
            xy, size = flat(mid, length, depth)
            block(name, (*xy, z), (*size, height), material, atlas(mid))

        openings = sorted([(*door, "door") for door in doors] + [(*window, "window") for window in windows])
        left = a
        for right, after, kind in (*openings, (b, b, "end")):
            if right > left:
                obstacles.append(section(left, right, 0, 1.16, green))
                section(left, right, 1.16, 3.18, plaster)
                bar("Skirting", (left+right)/2, .065, right-left, thickness+.02, .11)
                bar("Dado line", (left+right)/2, 1.165, right-left, thickness+.008, .028)
            if kind == "door":
                section(right, after, 2.32, 3.18, plaster)
                for edge in (right+.02, after-.02):
                    bar("Door jamb", edge, 1.16, .07, .30, 2.32)
                bar("Door lintel", (right+after)/2, 2.31, after-right, .30, .09)
            elif kind == "window":
                middle = (right+after)/2
                obstacles.append(section(right, after, 0, 1.16, green))
                section(right, after, 2.36, 3.18, plaster)
                bar("Skirting", middle, .065, after-right, thickness+.02, .11)
                for z in (1.18, 2.35):
                    bar("Window frame", middle, z, after-right, .30, .06)
                for edge in (right+.025, middle, after-.025):
                    bar("Window frame", edge, 1.76, .05, .1, 1.18)
                for z in (1.55, 1.95):
                    bar("Grille flat", middle, z, after-right, .012, .03, rubber)
                for k in range(1, round((after-right)/.125)):
                    bar("Window bar", right+k*.125, 1.76, .016, .016, 1.16, rubber)
            left = after

    # Subdivide the flat floor so its texels are distributed across the entire plan.
    for x in range(-15, 15, 3):
        for y in range(-12, 10, 2):
            kit.part(kit.mesh("Floor bay", [(x,y,0), (x+3,y,0), (x+3,y+2,0), (x,y+2,0)],
                              [(0,1,2,3)], floor), "ground")
    block("Ceiling slab", (0, -1, 3.26), (30.25, 22.25, .16), lime, "ceiling")
    north = [(-6.4, -5), (3.7, 5.1), (6.7, 7.9), (11.9, 13.3)]
    south = [(-6.4, -5), (1.3, 2.7), (8, 9.4), (12, 13.4)]
    west, east = [(4.3, 5.7), (-6.4, -5)], [(-8, -6.6), (-.7, .7), (4.8, 6.2)]
    arch_wall("x", -12, -15, 15, windows=south)
    arch_wall("x", 10, -15, 15, windows=north)
    arch_wall("y", 15, -12, 10, windows=east)
    arch_wall("y", -15, -12, 10, ((-1.2, 1.2),), west)
    for y in (-.59, .59):
        block("Entrance steel leaf", (-15.04, y, 1.13), (.10,1.16,2.26), trim, "walls")
        block("Entrance wired glass", (-14.977, y, 1.66), (.026,.76,.57), rubber, "walls")
        block("Entrance push rail", (-14.94, y, 1.10), (.055,.62,.035), steel, "walls")
    arch_wall("y", -9, -12, -2)
    arch_wall("y", -9, 2, 10)
    for y in (-2, 2):
        arch_wall("x", y, -9, 15, ((-8,-6.25), (-4.45,-2.7), (-1.05,.7), (3.6,5.35), (6.7,8.45), (11.95,13.7)))
    for x in (-2, 6):
        arch_wall("y", x, -12, -2)
        arch_wall("y", x, 2, 10)
    # Roof beams break up the ceiling and catch the edges of the light.
    for x in (-12, -5.5, 2, 10.5):
        for y0, y1 in ((-11.88, -2.12), (2.12, 9.88)):
            block("Ceiling beam", (x, (y0+y1)/2, 3.09), (.24, y1-y0, .18), lime, "ceiling")
    for x in (-9, -3.3, 2.15, 6.05, 10.2):
        block("Corridor beam", (x, 0, 3.09), (.24, 3.76, .18), lime, "ceiling")

    # ---------- paper on walls ----------
    sheets = {}

    def sheet(key, x, y, z, width, height, face, tilt=0, group="signs"):
        """Flat printed quad on a wall; face names the way it looks."""
        nx, ny = NORMAL[face]
        rx, ry = -ny, nx
        if key not in sheets:
            sheets[key] = kit.sign_material(key)
        corners = []
        for u, v in ((-width/2, -height/2), (width/2, -height/2), (width/2, height/2), (-width/2, height/2)):
            a, b = u*math.cos(tilt)-v*math.sin(tilt), u*math.sin(tilt)+v*math.cos(tilt)
            corners.append((x+rx*a, y+ry*a, z+b))
        kit.part(kit.mesh(key, corners, [(0,1,2,3)], sheets[key], [(0,0), (1,0), (1,1), (0,1)]), group)

    def panel(name, x, y, z, width, height, face, material, depth=.03, group="fixtures"):
        nx, ny = NORMAL[face]
        size = (width, depth, height) if ny else (depth, width, height)
        return block(name, (x+nx*depth/2, y+ny*depth/2, z), size, material, group)

    def notice(key, x, y, z, width, face):
        height = width * 248 / 768
        nx, ny = NORMAL[face]
        panel("Notice backing", x, y, z, width+.07, height+.06, face, trim, .035)
        sheet(key, x+nx*.041, y+ny*.041, z, width, height, face)

    def board(x, y, z, width, height, face):
        """Baize notice board, overfilled with curling circulars."""
        nx, ny = NORMAL[face]
        rx, ry = -ny, nx
        panel("Notice board frame", x, y, z, width+.1, height+.1, face, wood, .035)
        panel("Notice board baize", x+nx*.035, y+ny*.035, z, width, height, face, felt, .006)
        columns, rows = max(2, int(width/.27)), max(1, int(height/.36))
        for i in range(columns):
            for j in range(rows):
                if rng.random() < .13:
                    continue
                u = (i+.5)/columns*width-width/2+rng.uniform(-.03, .03)
                v = (j+.5)/rows*height-height/2+rng.uniform(-.025, .025)
                lift = .044+.002*((i+j) % 3)
                w = rng.uniform(.19, .235)
                sheet(rng.choice(list(PAGES)), x+rx*u+nx*lift, y+ry*u+ny*lift, z+v, w, w*1.41, face, rng.uniform(-.09, .09))

    wall = lambda face, line: line + (.124 if face in "NE" else -.124)
    N, S = wall("N", 0), wall("S", 0)
    notice("lobby", -11.9, 10+S, 2.45, 2.55, "S")
    board(-11.9, 10+S, 1.6, 2.3, .85, "S")
    notice("dispatch", -7.125, -2+N, 2.63, 1.25, "N")
    notice("accounts", -.175, -2+N, 2.63, 1.25, "N")
    notice("waiting", 7.575, -2+N, 2.63, 1.35, "N")
    notice("forms", -7.125, 2+S, 2.63, 1.23, "S")
    notice("controller", -.175, 2+S, 2.63, 1.58, "S")
    notice("records", 7.575, 2+S, 2.63, 1.5, "S")
    notice("notice", 14.28, 2+S, 1.72, .9, "S")
    notice("controller", 1.95, 10+S, 2.3, 1.7, "S")
    notice("notice", -2+N, 7.2, 2.35, 1.3, "E")
    board(2.15, -2+N, 1.72, 2.3, .85, "N")
    board(9.55, -2+N, 1.72, 1.6, .8, "N")
    board(-1.88, 2+S, 1.72, 1.25, .8, "S")
    board(-9-.124, -7.4, 1.65, 2.6, 1.05, "W")
    board(10.2, -2-.124, 1.7, 2.4, .85, "S")
    board(-9+.124, 4.6, 1.72, 1.3, .8, "E")
    board(6+.124, -5.2, 1.7, 1.6, .8, "E")
    for key, x, y, z, w, face, tilt in (
            ("poster-spit", -9.128, 3.0, 1.78, .5, "W", .02), ("poster-smoke", -9.128, -3.0, 1.85, .46, "W", -.03),
            ("poster-water", -5.35, -1.872, 1.8, .5, "N", .025), ("poster-honest", 6.02, 1.872, 1.85, .5, "S", -.02),
            ("poster-spit", 10.95, -1.872, 1.8, .48, "N", -.04), ("poster-smoke", 14.87, 1.35, 1.75, .45, "W", .03),
            ("poster-water", 14.87, -4.3, 1.95, .5, "W", .02), ("poster-honest", -8.872, -4.0, 1.8, .5, "E", .03),
            ("poster-honest", 6.128, 8.6, 1.85, .5, "E", -.02), ("poster-smoke", 10.2, 9.872, 1.85, .46, "S", .03),
            ("poster-spit", -14.87, -8.2, 1.8, .5, "E", -.03), ("page-roster", -10.2, 9.872, 1.6, .3, "S", .05),
            ("page-order", -14.87, 2.2, 1.65, .3, "E", -.05), ("page-exam", -14.87, 2.6, 1.7, .3, "E", .04),
            ("page-lost", 13.95, -1.872, 1.7, .3, "N", .06), ("page-pink", 14.35, -1.872, 1.62, .28, "N", -.05),
            ("page-roster", 5.872, 3.9, 1.65, .3, "W", .04), ("page-order", 9.55, 9.872, 1.6, .28, "S", -.06),
            ("page-order", 6.128, -4.05, 1.62, .3, "E", -.05), ("page-pink", 6.128, -4.4, 1.7, .28, "E", .07),
            ("page-exam", 6.128, -6.45, 1.7, .3, "E", -.06), ("page-lost", 6.128, -6.8, 1.6, .3, "E", .05),
            ("poster-water", 6.128, -10.6, 1.95, .5, "E", .04), ("page-roster", 6.45, -11.872, 1.85, .3, "N", .05),
            ("page-order", 6.85, -11.872, 1.95, .3, "N", -.04), ("poster-smoke", 7.35, -11.872, 1.9, .42, "N", .02),
            ("page-exam", 8.75, -2.128, 1.75, .3, "S", -.04), ("poster-spit", 11.7, -2.128, 1.85, .46, "S", .03),
            ("page-pink", 14.35, -2.128, 1.65, .28, "S", .06), ("page-exam", 14.87, -3.6, 1.7, .3, "W", -.05),
            ("page-roster", 14.87, -10.4, 1.6, .3, "W", .05), ("page-lost", 14.87, -9.95, 1.72, .3, "W", -.03),
            ("page-exam", -9.128, -5.55, 1.6, .3, "W", .05), ("page-pink", -9.128, -9.1, 1.7, .28, "W", -.06),
            ("poster-water", -9.128, -10.0, 1.85, .5, "W", .03), ("page-order", -9.128, 2.62, 1.6, .28, "W", .06),
            ("page-roster", -14.87, -2.6, 1.65, .3, "E", -.05), ("page-order", -14.87, -3.0, 1.72, .3, "E", .04),
            ("poster-smoke", -14.87, -3.6, 1.8, .46, "E", -.02), ("page-pink", -14.87, -8.75, 1.6, .28, "E", .06),
            ("page-exam", -14.87, -9.2, 1.7, .3, "E", -.04), ("page-lost", -13.4, 9.872, 1.65, .3, "S", -.05),
            ("poster-spit", -14.2, 9.872, 1.85, .48, "S", .03), ("page-exam", -9.5, 9.872, 1.8, .3, "S", -.04),
            ("poster-water", -8.872, 8.75, 1.95, .5, "E", -.03), ("page-roster", -8.872, 3.05, 1.7, .3, "E", .05),
            ("page-pink", -8.872, 3.42, 1.62, .28, "E", -.06), ("poster-honest", -2.128, 8.2, 1.95, .5, "W", .02),
            ("page-order", -5.72, 2.128, 1.7, .3, "N", .04), ("poster-spit", 6.128, -3.35, 1.85, .5, "E", .03),
            ("poster-smoke", 6.128, -8.3, 1.95, .5, "E", -.03), ("page-exam", 6.128, -7.75, 1.7, .3, "E", .05),
            ("page-lost", 7.65, -11.872, 1.95, .3, "N", -.05), ("poster-honest", 14.87, -11.0, 1.9, .5, "W", .03),
            ("page-order", 14.87, -8.9, 1.6, .3, "W", -.04), ("poster-honest", 14.87, 8.7, 1.85, .5, "W", .02),
            ("page-roster", 11.45, 9.872, 1.62, .3, "S", -.04), ("page-lost", 11.02, 9.872, 1.72, .28, "S", .05),
            ("poster-honest", -14.87, 6.35, 1.95, .5, "E", -.02), ("page-lost", -14.87, 8.9, 1.7, .3, "E", .04),
            ("poster-water", -14.87, -10.3, 1.9, .5, "E", .03), ("poster-water", -1.872, 8.55, 1.95, .5, "E", -.02),
            ("page-pink", 5.55, 9.872, 1.7, .28, "S", .05), ("page-exam", -2.128, 3.4, 1.7, .3, "W", .03), ("page-lost", -1.872, -4.4, 1.6, .3, "E", -.04)):
        sheet(key, x, y, z, w, w*(560/420 if key.startswith("poster") else 594/420), face, tilt)

    # ---------- models ----------
    def get(name):
        return max(kit.load(name).values(), key=lambda entry: len(entry[0].polygons))

    def welded_scan(name):
        """Join split vertices before simplification so thin scan surfaces stay connected."""
        data, dimensions = get(name)
        editing = bmesh.new()
        editing.from_mesh(data)
        bmesh.ops.remove_doubles(editing, verts=list(editing.verts), dist=.00015)
        editing.to_mesh(data)
        editing.free()
        data.update()
        return data, dimensions

    def prop(label, asset, x, y, z, size, yaw=0, limit=1400, collide=True, group="furniture"):
        _, dimensions = asset
        if isinstance(size, (int, float)):
            size = tuple(d*size/dimensions[2] for d in dimensions)
        scale = tuple(target/actual for target, actual in zip(size, dimensions))
        obj = kit.part(kit.put(asset, (x,y,z), yaw=yaw, scale=scale, limit=limit), group)
        obj.name = label
        if collide:
            w, d, _ = size
            obstacles.append((x, y, d, w) if abs(math.sin(yaw)) > .9 else (x, y, w, d))
        return obj

    desk = get("metal_office_desk")
    steel_desk = get("wbuidixga")
    box_asset = get("vgyidauaw")
    small_box = get("tkwmdexva")
    stool = get("ukknbeyaw")
    chair = welded_scan("plastic_monobloc_chair_01")
    wood_chair = get("painted_wooden_chair_01")
    bench = get("painted_wooden_bench")
    bin_asset = get("metal_trash_can")
    clock = get("wall_clock")
    lamp = welded_scan("desk_lamp_arm_01")
    pads = kit.load("office_notepads", {"office_notepads_yellow_pad", "office_notepads_sticky_stack"})
    cupboard = get("vjhledeaw")
    fixture = get("mounted_fluorescent_lights")
    wardrobe = kit.model("locker-old", height=1.95, limit=1500)
    air_cooler = kit.model("cooler", limit=1000)
    fan = kit.model("fan", limit=400)
    folder = kit.model("file-folder")
    copier = kit.model("copier", limit=10000)
    kit.credit(ASSETS / "corridor", "corridor")

    def donor_door():
        """Extract the narrow planar office door leaf from the hallway model."""
        previous = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(ASSETS / "corridor" / "corridor.glb"))
        imported = set(bpy.data.objects) - previous
        for obj in imported:
            if obj.type != "MESH":
                continue
            world = [obj.matrix_world @ v.co for v in obj.data.vertices]
            lo = [min(v[i] for v in world) for i in range(3)]
            hi = [max(v[i] for v in world) for i in range(3)]
            width, depth, height = (upper-lower for lower, upper in zip(lo,hi))
            if height > 0 and depth < height * .002 and .50 < width / height < .53:
                leaf = obj.data.copy()
                leaf.transform(obj.matrix_world)
                for vertex in leaf.vertices:
                    vertex.co.x -= (lo[0] + hi[0]) / 2
                    vertex.co.y -= (lo[1] + hi[1]) / 2
                    vertex.co.z -= lo[2]
                leaf.materials.clear()
                leaf.materials.append(trim)
                break
        else:
            raise ValueError("Door leaf missing from the corridor asset")
        for obj in imported:
            bpy.data.objects.remove(obj)
        return leaf, (width, .05, height)

    door = donor_door()
    for x, y in ((-7.91, 2.76), (4.99, 2.76), (-7.91,-2.76), (4.99,-2.76), (6.79,2.76)):
        leaf = prop("Open office door", door,x,y,.025,(1.12,.05,2.15), math.pi/2,
                    limit=450, collide=False, group="walls")
        leaf.modifiers.new("Door thickness", "SOLIDIFY").thickness = .033
        block("Door pull", (x+.027,y+math.copysign(.45,y),1.04), (.06,.10,.04), steel)
        obstacles.append((x,y,.05,1.12))

    # ---------- paper and cloth ----------
    def soft_bundle(index):
        """A cloth-tied basta, one metre cube before scaling: sagging sides, tape and a knot."""
        around, up = 12, 5
        bulge = [rng.uniform(.9, 1.06) for _ in range(around)]

        def point(i, j):
            angle, lift = math.tau*i/around, -math.pi/2+math.pi*j/up
            power = lambda v, e: math.copysign(abs(v)**e, v)
            ring = power(math.cos(lift), .2)*bulge[i % around]
            # Paper corners push through the cloth; the top slumps between them.
            return (.5*ring*power(math.cos(angle), .24), .5*ring*power(math.sin(angle), .24),
                    .5+.5*power(math.sin(lift), .42)*(1-.09*(i % 3 == 0)))

        verts = [point(i, j) for j in range(1, up) for i in range(around)] + [(0,0,0), (.03,.02,.95)]
        faces = [((j*around)+i, j*around+(i+1) % around, (j+1)*around+(i+1) % around, (j+1)*around+i)
                 for j in range(up-2) for i in range(around)]
        top, base = len(verts)-1, len(verts)-2
        faces += [((up-2)*around+i, (up-2)*around+(i+1) % around, top) for i in range(around)]
        faces += [((i+1) % around, i, base) for i in range(around)]
        slots = [0]*len(faces)
        tapes = rng.choice((((0, -.2), (0, .22), (1, .02)), ((0, .04), (1, -.05)), ((0, -.27), (0, .16)), ((0, .1), (1, .24), (1, -.2))))
        # Tape loops in both directions.
        for turn, offset in tapes:
            start, count = len(verts), 8
            for k in range(count):
                a = math.tau*(k+.5)/count
                power = lambda v: math.copysign(abs(v)**.25, v)
                u, w = .512*power(math.cos(a)), .5+.505*power(math.sin(a))
                for side in (offset-.014, offset+.014):
                    verts.append((u, side, w) if turn else (side, u, w))
            for k in range(count):
                quad = (start+2*k, start+2*k+1, start+2*((k+1) % count)+1, start+2*((k+1) % count))
                faces.append(quad if turn else quad[::-1])
                slots.append(1)
        data = bpy.data.meshes.new(f"Cloth bundle {index}")
        data.from_pydata(verts, [], faces)
        data.materials.append(cloths[index % len(cloths)])
        data.materials.append(twine if index % 3 else rubber if index % 2 else cloths[0])
        data.polygons.foreach_set("material_index", slots)
        data.polygons.foreach_set("use_smooth", [True]*len(faces))
        return data

    def file_pile(index):
        """A leaning pile of thick files, one metre cube before scaling."""
        boxes, z, count = [], 0, rng.randint(4, 5)
        thick = [rng.uniform(.6, 1.5) for _ in range(count)]
        lean = rng.uniform(-.06, .06)
        for k, share in enumerate(thick):
            t = share/sum(thick)
            x, y = lean*k*.5+rng.uniform(-.035, .035), rng.uniform(-.04, .04)
            yaw, w, d = rng.uniform(-.11, .11), rng.uniform(.8, .94), rng.uniform(.8, .94)
            # Thinner covers, with uneven page setback from one edge to the next.
            boxes.append(((x+.008*((k+index) % 3-1), y, z+t*.47), (w-.055, d-.055, t*.94), 0, yaw))
            boxes.append(((x, y, z+t*.97), (w, d, t*.06), 1+(k+index) % 3, yaw))
            z += t
        palette = [pages, *(covers[(index+k) % len(covers)] for k in range(3))]
        return compound(f"File pile {index}", boxes, palette)

    bundles = [soft_bundle(i) for i in range(21)]
    piles = [file_pile(i) for i in range(14)]

    def heap(x, y, z, w, d, h, group="records", cloth=.5, yaw=None):
        soft = rng.random() < cloth
        data = rng.choice(bundles if soft else piles)
        h = min(h, .27) if soft else h
        turned = (rng.uniform(-.12, .12) if yaw is None else yaw+rng.uniform(-.1, .1)) + rng.choice((0, math.pi))
        place(data, x, y, z, turned, (w*rng.uniform(.9, 1), d*rng.uniform(.88, 1), h*rng.uniform(.88, 1)), group)

    def floor_stack(x, y, columns, face="S", tall=.75, group="records"):
        """Stacks waiting for a shelf that never came free."""
        width = columns*.44
        for k in range(columns):
            u, z = (k+.5)*.44-width/2, 0
            top = tall*rng.uniform(.55, 1.1)
            while z < top:
                h = rng.uniform(.16, .25)
                px, py = (x+u, y) if face in "SN" else (x, y+u)
                heap(px+rng.uniform(-.02, .02), py+rng.uniform(-.03, .03), z, .41, .44, h, group, .62)
                z += h*.97
        solid(x, y, width, .46, face)

    def loose_paper(x, y, z=.004, count=3, spread=.4):
        for k in range(count):
            place(leaf_data, x+rng.uniform(-spread, spread), y+rng.uniform(-spread, spread), z+k*.002,
                  rng.uniform(0, math.tau))

    leaf_data = compound("Loose sheet", [((0,0,0), (.21,.297,.002), 0, 0)], [paper])

    # ---------- racks and almirahs ----------
    LENGTH, SHELVES = 1.7, (.1, .54, .98, 1.42, 1.86, 2.28)
    parts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(((sx*(LENGTH/2-.003), sy*.478, 1.16), (.006, .044, 2.32), 0, 0))
            parts.append(((sx*(LENGTH/2-.022), sy*.4955, 1.16), (.044, .009, 2.32), 0, 0))
    for z in SHELVES:
        parts.append(((0, 0, z), (LENGTH-.012, .975, .012), 0, 0))
        for sy in (-1, 1):
            parts.append(((0, sy*.486, z-.014), (LENGTH-.05, .012, .04), 0, 0))
    slip = compound("Index slip", [((0, 0, 0), (.09, .002, .12), 0, 0)], [paper])
    rack_data = compound("Slotted angle rack", parts, [steel])

    def rack(x, y, face, depth=.68, density=.93, top=True):
        yaw = FACING[face]
        place(rack_data, x, y, 0, yaw, (1, depth, 1), "records")
        solid(x, y, LENGTH, depth, face)
        for level_index, z in enumerate(SHELVES):
            if level_index == len(SHELVES)-1 and not top:
                break
            u = -LENGTH/2+.05
            while u < LENGTH/2-.3:
                w = rng.uniform(.33, .47)
                w = min(w, LENGTH/2-.04-u)
                if rng.random() < density:
                    room, rise = (.40 if level_index < 5 else .5)*rng.uniform(.42, 1), z+.007
                    px = x+math.cos(yaw)*(u+w/2)
                    py = y+math.sin(yaw)*(u+w/2)
                    if rng.random() < .1:
                        prop("Archive carton", rng.choice((box_asset, small_box)), px, py, rise,
                             (w-.02, depth*.8, min(room, .3)), yaw, limit=260, collide=False, group="records")
                    else:
                        layers = 2 if room > (.26 if depth > .5 else .33) else 1
                        for k in range(layers):
                            heap(px, py, rise+k*room/layers*.97, w*rng.uniform(.93, 1.02), depth*rng.uniform(.8, .97),
                                 room/layers, "records", .58, yaw)
                    if rng.random() < .3:  # index slips hang off the shelf edge
                        side = rng.choice((-1, 1))
                        lx, ly = u+w/2, side*(depth*.5+.004)
                        place(slip, x+math.cos(yaw)*lx-math.sin(yaw)*ly, y+math.sin(yaw)*lx+math.cos(yaw)*ly, z-.05,
                              yaw+rng.uniform(-.05, .05), group="records")
                u += w+.012

    almirahs = []
    for index, paint in enumerate(almirah_paint):
        parts = [((0, .012, 1.0), (.90, .45, 1.80), 0, 0), ((0, 0, 1.925), (.92, .48, .05), 0, 0),
                 ((0, 0, .10), (.92, .47, .07), 0, 0), ((0, -.232, 1.0), (.012, .012, 1.76), 1, 0),
                 ((.075, -.245, 1.03), (.022, .03, .15), 2, 0), ((.075, -.238, 1.03), (.05, .012, .2), 2, 0),
                 ((-.22, -.2265, 1.62), (.12, .006, .05), 2, 0)]
        for sx in (-1, 1):
            parts.append(((sx*.223, -.222, 1.0), (.425, .018, 1.74), 0, 0))
            parts.append(((sx*.223, -.2325, 1.42), (.33, .004, .76), 0, 0))
            parts.append(((sx*.223, -.2325, .52), (.33, .004, .66), 0, 0))
            for sy in (-1, 1):
                parts.append(((sx*.41, sy*.19, .035), (.05, .05, .07), 1, 0))
            for z in (.35, 1.0, 1.65):
                parts.append(((sx*.443, -.236, z), (.016, .016, .09), 2, 0))
        almirahs.append(compound(f"Steel almirah {index}", parts, [paint, rubber, steel]))

    def almirah(x, y, face, paint=None, load=True, group="furniture"):
        place(almirahs[rng.randrange(3) if paint is None else paint], x, y, 0, FACING[face]+rng.uniform(-.012, .012), group=group)
        solid(x, y, .92, .48, face)
        if rng.random() < .6:
            nx, ny = NORMAL[face]
            side = rng.choice((-.22, .22))
            sheet(rng.choice(list(PAGES)), x+nx*.262-ny*side, y+ny*.262+nx*side, rng.uniform(1.4, 1.6), .17, .24, face,
                  rng.uniform(-.06, .06))
        if load:
            for u in (-.23, .22):
                if rng.random() < .85:
                    px, py = (x+u, y) if face in "SN" else (x, y+u)
                    heap(px, py, 1.95, .4, .42, rng.uniform(.18, .5), "records", .55)

    def bench_at(x, y, face, width=1.5):
        prop("Waiting bench", bench, x, y, 0, (width, .5, .84), FACING[face], limit=380)

    def bin_at(x, y):
        prop("Dustbin", bin_asset, x, y, 0, (.3, .3, .38), rng.uniform(0, 1), limit=220, collide=False)
        obstacles.append((x, y, .3, .3))
        loose_paper(x+.05, y+.05, count=3, spread=.3)

    def clock_at(x, y, z, face):
        nx, ny = NORMAL[face]
        prop("Wall clock", clock, x+nx*.025, y+ny*.025, z-.17, .34, FACING[face], limit=340, collide=False, group="fixtures")
        for angle, length in ((.55, .085), (-2.2, .125)):
            sx = math.sin(angle)*length/2
            panel("Clock hand", x+nx*.052-ny*sx, y+ny*.052+nx*sx, z+math.cos(angle)*length/2, .009, .009, face, rubber, .003)

    switch_parts = [((0, -.02, 0), (.27, .04, .2), 0, 0), ((.075, -.043, -.03), (.075, .012, .08), 1, 0)]
    switch_parts += [((-.095+.047*k, -.046, .035), (.026, .016, .045), 1, 0) for k in range(4)]
    switch_parts += [((.09, -.045, .055), (.045, .02, .045), 1, 0), ((-.06, -.044, -.045), (.05, .012, .05), 1, 0)]
    switch_data = compound("Switchboard", switch_parts, [bakelite, cream])

    def switches(x, y, face, z=1.42):
        nx, ny = NORMAL[face]
        place(switch_data, x, y, z, FACING[face], group="fixtures", bevel=.003)
        panel("Surface conduit", x, y, (z+.1+2.94)/2, .024, 2.84-z, face, cream, .02)
        for h in (1.9, 2.5):
            panel("Conduit saddle", x, y, h, .05, .018, face, steel, .025)

    def water_cooler(x, y, face):
        """Steel drinking-water cooler with a drip tray, as in every public office."""
        parts = [((0, .02, .72), (.62, .46, 1.12), 0, 0), ((0, -.02, 1.305), (.66, .54, .05), 0, 0),
                 ((0, .03, 1.36), (.5, .38, .07), 0, 0), ((0, -.3, .70), (.6, .2, .03), 0, 0),
                 ((0, -.395, .735), (.6, .012, .07), 0, 0), ((0, -.212, .40), (.5, .006, .36), 0, 0),
                 ((-.17, -.213, 1.13), (.16, .008, .08), 2, 0), ((0, .02, .08), (.56, .4, .16), 1, 0)]
        for u in (-.15, .15):
            parts += [((u, -.245, .98), (.03, .1, .03), 1, 0), ((u, -.285, .955), (.022, .022, .06), 1, 0),
                      ((u, -.255, 1.01), (.065, .02, .016), 1, 0)]
        parts += [((-.15+.06*k, -.219, .3+.0), (.03, .006, .2), 1, 0) for k in range(6)]
        place(compound("Water cooler", parts, [chrome, rubber, felt]), x, y, 0, FACING[face], bevel=.006)
        solid(x, y, .66, .78, face)

    def desk_stamp(x, y, z, group):
        block("Recessed stamp pad", (x, y, z+.01), (.088, .064, .02), rubber, group, .003)
        block("Ink-stained stamp foot", (x-.10, y+.015, z+.009), (.059, .04, .018), wood, group, .004)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, location=(x-.10, y+.015, z+.031))
        grip = kit.part(bpy.context.object, group)
        grip.name = "Varnished stamp grip"
        grip.scale = (.021, .018, .022)
        grip.data.materials.append(bakelite)
        for face in grip.data.polygons:
            face.use_smooth = True

    def dress_desk(x, y, z=.785, busy=3, group="furniture"):
        for u, v in rng.sample([(-.66, .2), (-.64, -.17), (.64, .2), (.62, -.16), (-.26, .27), (.25, .27)], busy):
            height = rng.uniform(.12, .42)
            heap(x+u, y+v, z, .33, .27, min(height, .23) if group == "copier" else height, group, .15)
        prop("Office file", folder, x-.05, y-.1, z, (.33,.25,.03), rng.uniform(-.3, .3), limit=220, collide=False, group=group)
        loose_paper(x+.1, y-.06, z+.003, 3, .2)
        if group == "copier":
            desk_stamp(x+.30, y+.02, z, group)
        else:
            block("Ink pad and pens", (x+.3, y+.02, z+.05), (.07, .07, .1), bakelite, group)

    def office_desk(x, y, busy=4, seat=chair, group="furniture"):
        prop("Office desk", desk, x, y, 0, (1.73,.87,.78), limit=1000, group=group)
        dress_desk(x, y, busy=busy, group=group)
        prop("Clerk chair", seat, x+rng.uniform(-.08, .08), y+.92, 0, (.48,.52,.88), math.pi+rng.uniform(-.25, .25),
             limit=400, collide=False, group=group)
        obstacles.append((x, y+.92, .5, .54))

    # ---------- light ----------
    def add_light(name, kind, at, energy, colour, aim=None, **options):
        light = bpy.data.lights.new(name, kind)
        light.energy, light.color = energy, colour
        for key, value in options.items():
            setattr(light, key, value)
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = at
        if aim:
            from mathutils import Vector
            obj.rotation_euler = (Vector(aim)-Vector(at)).to_track_quat("-Z", "Y").to_euler()
        return obj

    def tube(x, y, state, yaw=0):
        """state: watts for a good tube, 'dim' for a dying one, 0 for a dead one."""
        prop("Fluorescent housing", fixture, x, y, 2.86, (1.35,.23,.16), yaw, limit=360, collide=False, group="fixtures")
        glass = tube_dim if state == "dim" else tube_on if state else cream
        length, breadth = (1.18, .027) if not yaw else (.027, 1.18)
        for offset in (-.056, .056):
            px, py = (x, y+offset) if not yaw else (x+offset, y)
            block("Fluorescent tube", (px,py,2.848), (length,breadth,.025), glass)
        for k in (-.5, .5):
            px, py = (x+k, y) if not yaw else (x, y+k)
            block("Fixture chain", (px, py, 3.08), (.008, .008, .2), rubber)
        if state:
            light = add_light("Tube light pool", "AREA", (x, y, 2.82), 95 if state == "dim" else state*1.15,
                              (1, .84, .64) if state == "dim" else (.74, .9, 1), shape="RECTANGLE", size=1.2, size_y=.2,
                              spread=3.1)
            light.rotation_euler.z = yaw

    turn = math.pi/2
    for x, state in ((-6.6, 210), (-.6, "dim"), (4.3, 0), (8.3, 210), (12.9, 0)):
        tube(x, 0, state)
    for x, y, state in ((-11.5, 2.3, 230), (-11.6, 7.2, 0), (-11.9, -4.2, "dim"), (-11.9, -9, 120),
                        (-5.9, 7.2, 90), (-5.9, 4.2, 0), (-5.2, -6.2, 190), (-5.2, -10, 0),
                        (1.6, -5, 0), (1.6, -8.7, "dim"), (9.4, -4.6, 0), (9.6, -8.4, 210), (13, -8.4, 0),
                        (9.85, 8.35, 175), (7.4, 4.6, "dim"), (12.28, 4.6, 0), (3.1, 3.6, 0)):
        tube(x, y, state, turn)

    # The controller's cabin: one bare tungsten bulb and a desk lamp, both warm.
    block("Bulb flex", (1.7, 5.9, 2.75), (.012, .012, .9), rubber)
    block("Bulb holder", (1.7, 5.9, 2.28), (.045, .045, .08), bakelite)
    block("Bare bulb", (1.7, 5.9, 2.205), (.062, .062, .085), bulb_on, bevel=.026)
    add_light("Bare bulb light", "POINT", (1.7, 5.9, 2.11), 150, (1, .62, .33), shadow_soft_size=.05)

    # A dark street stands outside every window: rooflines, low haze and one distant lamp each.
    night = bpy.data.materials.new("Night street")
    night.use_nodes = True
    c = Coat(night)
    c.bsdf.inputs["Base Color"].default_value = (.012, .02, .05, 1)
    axes = c.node("SeparateXYZ", c.pos).outputs
    c.over(c.height(2.7, 1.2), (.06, .042, .035))
    along = c.node("Math", axes[0], axes[1], operation="ADD").outputs[0]
    block_id = c.node("Math", along, .55, operation="SNAP").outputs[0]
    row = c.node("CombineXYZ", block_id, 0, 0).outputs[0]
    roof = c.node("Math", c.node("TexWhiteNoise", row).outputs[0], .75, 1.25, operation="MULTIPLY_ADD").outputs[0]
    c.over(c.node("Math", axes[2], roof, operation="LESS_THAN").outputs[0], (.007, .008, .012))
    views = [((a+b)/2, 11.0, "S") for a, b in north] + [((a+b)/2, -13.0, "N") for a, b in south]
    views += [(-16.0, (a+b)/2, "E") for a, b in west] + [(16.0, (a+b)/2, "W") for a, b in east]
    for k, (x, y, face) in enumerate(views):
        shift = (.3, -.35, .12, -.2)[k % 4]
        at = (x+shift, y, 1.98) if face in "NS" else (x, y+shift, 1.98)
        far = c.node("VectorMath", c.pos, at, operation="DISTANCE").outputs["Value"]
        c.over(c.times(c.ramp(far, .55, 0), .22), (.75, .33, .09))
        c.over(c.ramp(far, .05, .025), (1, .62, .25))
        nx, ny = NORMAL[face]
        rx, ry = -ny, nx
        corners = [(x+rx*u, y+ry*u, z) for u, z in ((-1.7, .5), (1.7, .5), (1.7, 3.3), (-1.7, 3.3))]
        kit.part(kit.mesh("Night street", corners, [(0,1,2,3)], night), "ceiling")
    # It glows by itself, and moon and street lamps still shine through it.
    glow_node, clear_node, mix_node = c.node("Emission"), c.node("BsdfTransparent"), c.node("MixShader")
    c.t.links.new(c.bsdf.inputs["Base Color"].links[0].from_socket, glow_node.inputs[0])
    c.t.links.new(c.node("LightPath").outputs["Is Shadow Ray"], mix_node.inputs[0])
    c.t.links.new(glow_node.outputs[0], mix_node.inputs[1])
    c.t.links.new(clear_node.outputs[0], mix_node.inputs[2])
    c.t.links.new(mix_node.outputs[0], next(n for n in c.t.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])

    moon, sodium = (.42, .6, 1), (1, .5, .16)
    add_light("Moon", "SUN", (0, 20, 12), 4, moon, aim=(-5.5, 6, 0), angle=.02)
    for windows, fixed, face in ((north, 10.32, "S"), (south, -12.32, "N")):
        for a, b in windows:
            x = (a+b)/2
            ny = NORMAL[face][1]
            add_light("Night sky at window", "AREA", (x, fixed, 1.9), 70, moon if face == "S" else sodium,
                      aim=(x, fixed+ny*3, .7), shape="RECTANGLE", size=1.4, size_y=1.2)
            if face == "N":
                add_light("Street lamp through bars", "SPOT", (x+2.2, -17, 5), 4000, sodium, aim=(x, -11.9, 1.75),
                          spot_size=.42, spot_blend=.2, shadow_soft_size=.05)
    for a, b in west:
        add_light("Street lamp through bars", "SPOT", (-19.5, (a+b)/2-1.6, 4.6), 4000, sodium,
                  aim=(-14.9, (a+b)/2, 1.75), spot_size=.42, spot_blend=.2, shadow_soft_size=.05)
    for a, b in east:
        add_light("Night sky at window", "AREA", (15.32, (a+b)/2, 1.9), 85, moon, aim=(12, (a+b)/2, .7),
                  shape="RECTANGLE", size=1.4, size_y=1.2)

    # ---------- wiring ----------
    for y in (-1.845, 1.845):
        block("High wall conduit", (2.98,y,2.94), (23.74,.029,.029), steel)
        for x in (-7.5,-3.7,.2,4.3,8.4,12.2):
            block("Conduit clamp", (x,y,2.94), (.054,.049,.045), trim)
    runs = [((x0, side*1.85, z0), (x1, side*1.85, z1), sag) for side in (-1, 1) for x0, x1, z0, z1, sag in (
        (-8.9, -5.2, 2.86, 2.82, .06), (-5.2, -.9, 2.82, 2.88, .1), (-.9, 3, 2.88, 2.8, .08), (3, 8.6, 2.8, 2.86, .12),
        (8.6, 14.8, 2.86, 2.83, .1))]
    runs += [((-9.14, 2.2, 2.9), (-9.14, 9.8, 2.82), .1), ((-14.85, -11.8, 2.9), (-14.85, -1.6, 2.8), .13),
             ((-9.14, -2.2, 2.85), (-9.14, -11.8, 2.9), .12), ((-14.85, 1.6, 2.85), (-14.85, 9.8, 2.9), .1),
             ((-8.85, 9.86, 2.8), (-2.15, 9.86, 2.9), .09), ((-1.85, 9.86, 2.85), (5.85, 9.86, 2.8), .1),
             ((6.15, 9.86, 2.85), (14.85, 9.86, 2.9), .12), ((6.14, 2.2, 2.86), (6.14, 9.8, 2.85), .1),
             ((1.7, 5.9, 3.17), (-1.86, 5.4, 2.9), .12), ((-5.35, -11.86, 2.85), (-8.86, -11.86, 2.8), .06),
             ((14.86, 2.2, 2.85), (14.86, 9.8, 2.9), .11), ((14.86, -2.2, 2.85), (14.86, -11.8, 2.9), .12)]
    kit.part(kit.wires(runs, .009), "fixtures")
    for x, y, face in ((-9.124, 2.35, "W"), (-6.05, 1.876, "S"), (.95, 1.876, "S"), (8.7, 1.876, "S"),
                       (3.4, -1.876, "N"), (11.75, -1.876, "N"), (-2.45, 2.124, "N"), (-1.45, 2.124, "N"),
                       (6.124, 3.55, "E"), (6.35, -2.124, "S"), (-2.45, -2.124, "S"), (3.2, -2.124, "S")):
        switches(x, y, face)
    # Fuse board by the storehouse.
    for k, x in enumerate((10.9, 11.3)):
        panel("Fuse box", x, 1.876, 2.3, .3, .42, "S", almirah_paint[1], .13)
        panel("Fuse box door seam", x, 1.744, 2.3, .26, .37, "S", trim, .006)
    clock_at(-14.876, 3.3, 2.35, "E")
    clock_at(4.6-1.55, 1.876, 2.45, "S")
    clock_at(-1.876, 5.6, 2.3, "E")
    clock_at(6.124, -7.2, 2.45, "E")
    clock_at(-4.7, 9.876, 2.55, "S")
    clock_at(14.876, 3.4, 2.4, "W")
    for x, y, face, z in ((-9.124, 8.6, "W", 1.5), (-9.124, -9.4, "W", 1.5), (-14.876, 3.95, "E", 1.45), (-14.876, -7.2, "E", 1.45),
                          (-6.8, 9.876, "S", 2.0), (6.124, -9.6, "E", 1.5), (11.4, -11.876, "N", 1.6), (14.876, 7.6, "W", 1.5),
                          (6.4, 9.876, "S", 2.0), (3.35, 9.876, "S", 1.6), (-8.876, -10.1, "E", 1.5)):
        switches(x, y, face, z)
    for x, y in ((-11.6, 5.1), (-11.9, -6.6), (-4.6, 5.6), (.6, 4.6), (-4.4, -8.1), (1.6, -6.9),
                 (8, -6.5), (12.4, -6.5), (-3.4, 0), (11.2, 0)):
        prop("Ceiling fan", fan, x, y, 2.62, (1.28,1.28,.50), rng.uniform(0, 2), limit=360, collide=False, group="fixtures")

    # ---------- lobby ----------
    prop("Guard desk", steel_desk, -11.3, 2.75, 0, (1.62,.88,.77), group="copier")
    prop("Guard chair", wood_chair, -11.3,3.72,0, (.48,.52,.92), math.pi, collide=False, limit=500)
    prop("Lobby wardrobe", wardrobe, -13.08, 3.45, 0, (1.15,.52,1.95), group="copier")
    heap(-13.3, 3.45, 1.95, .42, .44, .36)
    heap(-12.8, 3.45, 1.95, .42, .4, .22)
    prop("Visitors ledger", folder, -11.62,2.66,.77,(.42,.32,.05), .18, limit=220, collide=False, group="copier")
    heap(-10.75, 2.9, .77, .32, .27, .21, "copier", 0)
    heap(-11.95, 3.0, .77, .3, .27, .16, "copier", 0)
    loose_paper(-11.2, 2.6, .775, 3, .14)
    block("Desk blotter", (-11.2,2.68,.773), (.5,.35,.006), rubber, "furniture")
    prop("Guard's message pad", pads["office_notepads_yellow_pad"], -11.12, 2.49, .774,
         (.13, .19, .012), -.22, collide=False, group="copier")
    # Queue rail for the enquiry line, a standing notice and more waiting paper.
    rail = [((0, 0, z), (1.9, .035, .035), 0, 0) for z in (.5, .98)]
    rail += [((u, 0, .5), (.04, .04, 1), 0, 0) for u in (-.93, 0, .93)] + [((u, 0, .01), (.2, .2, .02), 1, 0) for u in (-.93, 0, .93)]
    place(compound("Queue rail", rail, [chrome, rubber]), -11.65, -1.02, 0, group="fixtures")
    solid(-11.65, -1.02, 1.9, .2)
    place(compound("Standing notice", [((0, .03, .62), (.6, .03, .84), 0, 0), ((-.27, .06, .3), (.03, .03, .6), 0, 0),
                                       ((.27, .06, .3), (.03, .03, .6), 0, 0), ((0, .06, .03), (.62, .3, .03), 0, 0)], [wood]),
          -13.35, 1.8, 0)
    sheet("poster-honest", -13.35, 1.81, .64, .52, .52*560/420, "S")
    solid(-13.35, 1.86, .62, .32)
    floor_stack(-9.42, -2.42, 1, "W", .85)
    floor_stack(-14.63, -1.95, 2, "E", .5)
    for y in (7.0, 7.7, 8.4):
        prop("Waiting chair", chair, -14.45,y,0,(.5,.54,.85), math.pi/2+rng.uniform(-.1, .1), limit=400, collide=False)
        obstacles.append((-14.45, y, .54, .54))
    for y in (3.4, 4.36, 5.32, 6.9):
        almirah(-9.4, y, "W")
    floor_stack(-9.42, 7.9, 2, "W", .9)
    prop("Enquiry table", steel_desk, -12.0, 6.35, 0, (1.5,.8,.77))
    dress_desk(-12.0, 6.35, .77, 5)
    floor_stack(-10.62, 6.35, 1, "E", .8)
    floor_stack(-14.63, 3.0, 3, "E", .75)
    floor_stack(-9.95, 2.45, 2, "S", .7)
    floor_stack(-13.9, 9.55, 3, "S", .7)
    floor_stack(-9.9, 9.55, 2, "S", .8)
    water_cooler(-9.53, -3.3, "W")
    bin_at(-9.4, -4.15)
    for x, y, z in ((-12.35, 1.72, 0), (-12.3, 1.7, .3), (-11.8, 1.76, 0)):
        prop("Unopened stationery", box_asset, x, y, z, (.5,.42,.3), rng.uniform(-.15, .15), limit=340, collide=False, group="copier")
    obstacles.append((-12.08, 1.73, 1.1, .5))
    bench_at(-14.55, -3.4, "E")
    bench_at(-14.55, -8.0, "E")
    for x in (-13, -11.4):
        for y in (-6.4, -8.4):
            bench_at(x, y, "N", 1.5)
    for x in (-14.35, -13.4, -12.45):
        almirah(x, -11.6, "N")
    floor_stack(-11.3, -11.6, 2, "N", .9)
    # Broken furniture waits years for a write-off order.
    prop("Condemned desk", desk, -9.98, -11.3, 0, (1.6,.8,.76), limit=800)
    prop("Condemned desk on top", desk, -9.95, -11.3, 1.53, (1.6,.8,.76), .06, limit=800, collide=False).rotation_euler.x = math.pi
    prop("Broken chair", chair, -9.5, -10.4, 0, (.5,.54,.85), 1.2, limit=340, collide=False)
    obstacles.append((-9.5, -10.4, .6, .6))

    # ---------- corridor: furniture hugs the walls, 2.7 m stays open ----------
    almirah(-5.82, 1.62, "S", 0, group="copier")
    almirah(-4.88, 1.62, "S", 1)
    bench_at(-1.88, 1.61, "S", 1.4)
    almirah(1.35, 1.62, "S", 2)
    almirah(2.30, 1.62, "S", 0)
    floor_stack(3.13, 1.63, 1, "S", .95)
    floor_stack(6.02, 1.63, 2, "S", 1.0)
    almirah(9.0, 1.62, "S", 1)
    almirah(9.95, 1.62, "S", 1)
    floor_stack(11.3, 1.63, 2, "S", .8)
    bench_at(-5.35, -1.61, "N", 1.6)
    almirah(-1.88, -1.62, "N", 2)
    bench_at(1.75, -1.61, "N", 1.6)
    bin_at(2.85, -1.68)
    almirah(6.02, -1.62, "N", 0)
    bench_at(9.5, -1.61, "N", 1.6)
    floor_stack(10.95, -1.63, 2, "N", .7)
    bin_at(14.55, -1.6)
    floor_stack(14.62, 1.45, 1, "S", .9)
    for x, height in ((-6.27, .37), (-4.43, .31), (.67, .29)):
        panel("Scuffed jamb kick plate", x, 1.85, height/2+.06, .058, height, "S", chrome, .002, "copier")
        for z in (.075, height+.043):
            panel("Kick plate pin", x, 1.848, z, .006, .006, "S", rubber, .001, "copier")

    # ---------- forms branch ----------
    office_desk(-5.35, 5.05)
    office_desk(-5.35, 8.0)
    for x in (-8.35, -7.4, -4.2, -3.25):
        almirah(x, 9.62, "S")
    rack(-8.66, 6.9, "E", .42)
    rack(-2.34, 5.2, "W", .42)
    prop("Office air cooler", air_cooler, -2.45, 7.0, 0, .95, -math.pi/2, limit=2600)
    floor_stack(-8.63, 4.75, 2, "E", .7)
    bin_at(-4.1, 5.2)
    bench_at(-5.35, 2.42, "N", 1.45)
    floor_stack(-4.36, 3.55, 1, "W", .8)
    for x, z in ((-5.75, 0), (-5.2, 0), (-5.72, .3)):
        prop("Unopened forms", box_asset, x, 4.36, z, (.5,.42,.3), rng.uniform(-.12, .12), limit=300, collide=False)
    obstacles.append((-5.48, 4.36, 1.08, .5))
    floor_stack(-2.4, 3.95, 1, "W", .9)
    for x, y in ((-3.6, 4.1), (-6.6, 3.4), (-6.7, 5.8), (-3.6, 7.6)):
        loose_paper(x, y, count=3, spread=.4)

    # ---------- controller ----------
    office_desk(2, 6.25, 3, wood_chair, group="copier")
    prop("Controller exam paper file", folder, 2.15,5.99,.79,(.33,.25,.03), .1, limit=220, collide=False)
    block("Exam paper face sheet", (2.16,5.97,.831), (.21,.285,.003), paper, "furniture")
    for row in range(7):
        block("Printed exam line", (2.145,6.05-row*.022,.833), (.13-(row % 3)*.023,.002,.001), rubber, "furniture")
    block("Desk lamp mounting plate", (2.711, 6.424, .782), (.071, .062, .012), rubber, "copier", .004)
    prop("Desk lamp", lamp, 2.72, 6.42, .785, .46, 2.4, limit=2200, collide=False, group="copier")
    add_light("Desk lamp pool", "SPOT", (2.55, 6.3, 1.22), 26, (1, .62, .3), aim=(2.2, 6.0, .78), spot_size=1.9,
              spot_blend=.6, shadow_soft_size=.03)
    prop("Controller cupboard", wardrobe, -1.2, 9.58, 0, (1.05,.54,1.95))
    heap(-1.4, 9.6, 1.95, .4, .42, .3)
    heap(-.95, 9.6, 1.95, .4, .42, .42)
    almirah(-.16, 9.62, "S", 1)
    almirah(.79, 9.62, "S", 1)
    rack(-1.66, 5.1, "E", .42)
    rack(5.66, 7.2, "W", .42)
    for x, y in ((.9, 4.85), (3.05, 4.95)):
        prop("Visitor chair", chair, x, y, 0, (.5,.54,.85), rng.uniform(-.3, .3), limit=950, collide=False, group="copier")
        obstacles.append((x, y, .54, .56))
    floor_stack(3.3, 9.62, 2, "S", .6)
    bin_at(3.25, 6.75)

    # ---------- records storehouse: three double racks make four aisles ----------
    for x in (8.65, 11.06, 13.5):
        for y in (4.05, 6.9):
            rack(x, y, "E")
    for y in (4.1, 5.05, 6.0, 6.95):
        almirah(6.38, y, "E")
    machine = prop("Old photocopier", copier, 8.5, 9.32, 0, (.80,.98,1.2), 0, limit=None)
    machine["place_part"] = "copier"
    for material in machine.data.materials:
        c = Coat(material)
        c.over(.9, (1, .86, .62), "MULTIPLY")
        c.over(c.times(c.ramp(c.noise((3, 3, 2.5), 7), .48, .66), .6), (.23, .17, .09))
        c.over(c.times(c.ramp(c.noise((11, 11, 9), 6), .62, .67), .6), (.09, .07, .05))
        c.over(c.times(c.height(.35, .02), .7), (.09, .07, .05))
    heap(9.25, 9.6, 0, .38, .4, .5, "records", 0)
    heap(9.25, 9.6, .5, .34, .3, .22, "records", 0)
    obstacles.append((9.25, 9.6, .42, .44))
    notice("records", 8.7, 9.876, 2.42, 1.4, "S")
    prop("Records desk", steel_desk, 11.05,9.38,0,(1.45,.75,.77), limit=1300, collide=False, group="copier")
    # Only the legs collide. The center under the desk remains reachable as a hide.
    for dx in (-.62,.62):
        for dy in (-.29,.29):
            obstacles.append((11.05+dx,9.38+dy,.095,.095))
    heap(10.6, 9.5, .77, .34, .28, .23, "copier", .3)
    heap(11.55, 9.52, .77, .36, .3, .15, "copier", .3)
    prop("Records register", folder, 11.05,9.3,.77,(.4,.3,.05), .1, limit=220, collide=False)
    prop("Markers for recopying", pads["office_notepads_sticky_stack"], 11.3, 9.05, .774,
         (.074, .074, .013), -.13, collide=False, group="copier")
    loose_paper(11.2, 9.25, .775, 3, .15)
    prop("Records stool", stool, 12.25,9.5,0,(.42,.42,.61), limit=800)
    for x, y, z, w in ((14.5, 9.5, 0, .55), (13.9, 9.55, 0, .5), (14.48, 9.5, .3, .48)):
        prop("Overflow carton", box_asset, x,y,z,(w,.46,.3), rng.uniform(-.1, .1), limit=300, group="records", collide=z == 0)
    prop("Dead file cupboard", cupboard, 6.42, 9.5, 0, (.62,.5,1.8), 0, limit=1000)
    for x, y in ((7.6, 3.4), (9.9, 5.6), (12.2, 7.9), (8.9, 8.4), (14.3, 5.2)):
        loose_paper(x, y, count=4, spread=.45)

    # ---------- dispatch ----------
    office_desk(-5.45, -6.6)
    office_desk(-5.45, -9.7)
    for x in (-8.35, -7.4, -4.2, -3.25):
        almirah(x, -11.62, "N")
    rack(-8.66, -6.4, "E", .42)
    rack(-8.66, -8.7, "E", .42)
    rack(-2.34, -5.6, "W", .42)
    for x, y in ((-2.5, -7.6), (-2.5, -8.2), (-2.95, -7.9)):
        place(bundles[1], x, y, 0, rng.uniform(0, 1), (.52, .5, rng.uniform(.5, .75)), "records")
    obstacles.append((-2.62, -7.9, .95, 1.15))

    # ---------- accounts ----------
    office_desk(2, -6.2)
    office_desk(2, -9.4)
    for x in (-1.35, -.4, .55, 3.5, 4.45, 5.4):
        almirah(x, -11.62, "N")
    rack(-1.66, -6.6, "E", .42)
    rack(5.66, -6.2, "W", .42)
    rack(5.66, -8.2, "W", .42)
    floor_stack(-1.63, -8.9, 2, "E", .8)

    # ---------- waiting room ----------
    for x in (8.6, 10.35):
        for y in (-6.1, -7.9):
            bench_at(x, y, "N", 1.6)
    bench_at(14.55, -9.4, "W")
    water_cooler(14.47, -5.6, "W")
    bin_at(14.6, -4.8)
    for x, y, yaw in ((12.7, -6.4, 2.8), (12.9, -7.6, 3.4), (12.6, -8.6, 2.5)):
        prop("Plastic chair", chair, x, y, 0, (.5,.54,.85), yaw, limit=400, collide=False)
        obstacles.append((x, y, .56, .56))
    for x in (10.1, 11.05):
        almirah(x, -11.62, "N", 2)
    prop("Condemned desk", desk, 7.15, -11.35, 0, (1.7,.85,.78), limit=800)
    for x, y, z, yaw in ((6.75, -11.4, .78, .3), (7.5, -11.35, .78, 2.1), (6.7, -10.5, 0, 1.0)):
        prop("Broken chair", chair, x, y, z, (.5,.54,.85), yaw, limit=340, collide=False)
    obstacles.append((6.7, -10.5, .6, .6))
    floor_stack(6.38, -8.9, 3, "E", .9)
    floor_stack(13.9, -11.6, 3, "N", .8)
    for x, y in ((-12, -1.2), (-3, .8), (5, -.9), (11.6, .4), (9.4, -4.2), (-5.8, 6.7), (.4, 5.9), (-4.2, -8),
                 (11.8, -5.4), (9.5, -9.5), (7.4, -6.9), (-13.2, -5.1), (-10.6, .4), (-13.9, 5.2), (-12.6, -9.8)):
        loose_paper(x, y, count=3, spread=.5)

    check_paths(obstacles, level)
    total, graph = {}, bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.type == "MESH":
            name = obj.get("place_part", "?")
            total[name] = total.get(name, 0) + len(obj.evaluated_get(graph).to_mesh().loop_triangles)
            obj.evaluated_get(graph).to_mesh_clear()
    print("SCENE TRIS", total, sum(total.values()), flush=True)

    # Group by the same purpose as the baked atlases, keeping the scene root clear.
    collections = {}
    for obj in list(scene.objects):
        name = obj.get("place_part", "lighting")
        if name not in collections:
            collections[name] = bpy.data.collections.new(name.capitalize())
            scene.collection.children.link(collections[name])
        collections[name].objects.link(obj)
        for collection in list(obj.users_collection):
            if collection != collections[name]:
                collection.objects.unlink(obj)
    x, y, yaw = level["spawn"]
    kit.finish("office", WALK, obstacles, [x,1.6,y,yaw], level["objectives"][-1]["at"],
               {"top": [.012,.02,.045], "horizon": [.05,.06,.09]}, chapter="06")


if __name__ == "__main__":
    build()
