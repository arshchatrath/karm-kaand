"""Chapter 07 exam centre. Prepare its pictures once: python tools/places/hall.py --signs, then --yard.

Use tools/place.py to build, look at and test-bake the hall.
"""
import functools
import math
import os
from pathlib import Path
import random
import sys


ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
NOTICES = ASSETS / "places" / "hall-signs"
YARD = ASSETS / "places" / "hall-sources"
WALK = [-6.88, 6.88, -12.05, 9.86]
EXIT = [0, -11.05]
TARGET = 15
APPROACH = [-.42, 1.8]
# Start just inside the door so the shoulder camera stays on the verandah.
SPAWN = [APPROACH[0], 1.6, -8.6, 0]
COLUMNS = (-5.4, -3.25, -1.1, 1.1, 3.25, 5.4)
ROWS = (6.2, 4, 1.8, -.4, -2.6, -4.8, -7)
WINDOWS = (-7.65, -4.6, -1.55, 1.55, 4.6, 7.65)
BEAMS = (-8.9, -4.45, 0, 4.45, 8.9)
BAYS = (-6.675, -2.225, 2.225, 6.675)  # the middles between the beams
SLAB = (7/12, 10/17)  # one floor stone in metres
EXPOSURE = 1.85  # the same as in hall-effects.json, so the looks match the game
VIEWS = {
    "aisle": ((.22, -8.87, 1.72), (-1.2, 6.8, 1.52), 20),
    "seat": ((.01, .45, 1.56), (-2.55, 2.1, .91), 30),
    "threshold": ((-2.98, -11.87, 1.63), (.7, -9.63, 1.39), 20),
    "front": ((-3.3, 5.96, 1.64), (.86, 9.94, 2.26), 25),
    "windows": ((5.5, -5.9, 1.64), (-6.9, 1.2, 1.25), 21),
    "back": ((-2.1, 7.2, 1.66), (1.5, -10, 1.62), 20),
    "east": ((-2.2, -3.6, 1.62), (7, 3.0, 1.95), 20),
    "yard": ((-4.9, -11.0, 1.62), (4.4, -16.5, 1.25), 20),
    "desk": ((-.86, .62, 1.62), (-1.12, 1.8, .74), 34),
}
# Everything outside is one square picture: how high each strip sits in it, from 0 at the bottom to 1 at the top.
SOUTH_SKY, WEST_SKY = (0, .38), (.38, .76)
SOUTH_GROUND, WEST_GROUND, SOUTH_WALL, WEST_WALL = (.765, .82), (.825, .88), (.885, .935), (.94, .985)
LEAVES = (.988, 1)  # leaf colours, shade on the left and light on the right
GROUND = -.34  # the yard lies this far below the verandah
TREES = ((4.2, -18.4), (-11.3, 1.2))
CYCLES = ((2.5, -14.9, 78, 7), (3.25, -14.8, 84, 8), (4.3, -15.0, 71, 7))  # x, y, heading, lean on the stand
SKYLIGHT, PATCH = 185, 52  # watts for each window: soft light into the room, and the bright patch on the floor


def render_notices():
    sys.path.insert(0, str(ROOT / "tools"))
    import coaching

    board = '''<style>
    body {background:#26302d;color:#dedbcc;padding:37px 74px;font-family:H,sans-serif}
    header {display:flex;align-items:end;justify-content:space-between;border-bottom:3px solid #babbab;
      padding:0 0 12px;margin-bottom:20px;color:#ece7d5}
    h1 {font:700 79px H;line-height:1.12} header p {font-size:44px;line-height:1.17}
    section {display:grid;grid-template-columns:1.15fr 1fr;gap:44px}
    article {font-size:47px;line-height:1.19} article + article {font-size:40px;border-left:2px solid #a1a495;padding-left:35px}
    article p + p {margin-top:14px} footer {margin-top:13px;font-size:34px;color:#e2d7a9}
    article:first-child {font-family:Kalam,H}
    </style><header><h1>समता पात्रता परीक्षा</h1><p>SAMATA QUALIFYING EXAM</p></header>
    <section><article><p>१. अपनी निर्धारित सीट पर बैठें।</p><p>२. निर्देश मिलने पर ही प्रश्नपत्र पलटें।</p>
    <p>३. समाप्ति पर उत्तर पुस्तिका मेज़ पर रखें।</p></article>
    <article><p>1. Sit at your assigned desk.</p><p>2. Turn over the paper only<br> when instructed.</p>
    <p>3. Leave the answer booklet<br> on your desk.</p></article></section>
    <footer>कक्ष ०२ / HALL 02 &nbsp; · &nbsp; 09:00 – 11:00</footer>'''

    places = range(1, len(ROWS)*len(COLUMNS) + 1)
    seats = "".join(f"<span>{value:02d}</span>" for value in places)
    plan = f'''<style>
    body {{background:#ddd5bf;color:#293337;padding:25px 31px}}
    h1 {{font-size:43px;line-height:1.05}} p {{font-size:23px;line-height:1.15}}
    header {{border-bottom:2px solid #535e57;margin-bottom:10px;padding-bottom:7px}}
    .grid {{display:grid;grid-template-columns:repeat(6,1fr);gap:4px 7px;margin:9px 0 10px;}}
    span {{border:1px solid #77817b;text-align:center;font:700 23px H;line-height:1.15}}
    span:nth-child(6n+3) {{margin-right:9px}} .front {{text-align:center;color:#434b45}}
    </style><header><h1>बैठने की योजना</h1><p>SEATING PLAN · HALL 02</p></header>
    <p class="front">श्यामपट्ट / BLACKBOARD</p><div class="grid">{seats}</div>
    <p class="front">प्रवेश / ENTRY</p>'''
    bags = '''<style>body{background:#d6cfb6;color:#623927;text-align:center;padding:12px 10px}
    b{font-size:42px;line-height:1.12}p{font-size:28px;line-height:1.23}</style>
    <b>बैग यहाँ रखें</b><p>LEAVE BAGS HERE</p>'''
    room = '''<style>body{background:#c6cabe;color:#263b38;text-align:center;padding:12px;border:8px solid #51675e}
    b{font-size:62px;line-height:1.12}p{font-size:31px;line-height:1.14}</style>
    <b>परीक्षा कक्ष ०२</b><p>EXAM HALL 02</p>'''
    quiet = '''<style>body{background:#d2cab1;color:#613c2e;text-align:center;padding:14px 10px;border:5px solid #775748}
    b{font-size:47px;line-height:1.11}p{font-size:30px;line-height:1.18}</style>
    <b>परीक्षा के दौरान मौन रखें</b><p>QUIET DURING THE EXAM</p>'''
    numbers = '''<style>body{display:grid;grid-template-columns:repeat(6,200px);grid-auto-rows:130px;background:#c79c35}
    b{color:#17150f;text-align:center;font:700 118px/146px H;letter-spacing:3px}
    .assigned{background:#dfb45a;text-decoration:underline;text-underline-offset:5px}</style>''' + \
              "".join(f'<b class="{"assigned" if value == TARGET else ""}">{value:02d}</b>' for value in places)
    booklet = f'''<style>body{{background:#ebe7da;color:#23272c;padding:30px 30px;text-align:center}}
    h1{{font-size:37px;line-height:1.2}} p{{font-size:21px;line-height:1.35}} h1+p{{margin-bottom:26px}}
    div{{border:2px solid #34383c;padding:14px 16px;text-align:left;font-size:21px;line-height:2.1}}
    i{{display:inline-block;width:36px;height:38px;border:2px solid #34383c;margin-right:-2px;vertical-align:middle}}
    footer{{margin-top:26px;font-size:23px;line-height:1.35;font-weight:700}}</style>
    <h1>समता पात्रता परीक्षा</h1><p>SAMATA QUALIFYING EXAM</p><h1>उत्तर पुस्तिका</h1><p>ANSWER BOOKLET</p>
    <div>अनुक्रमांक / Roll No.<br>{"<i></i>"*8}<br>नाम / Name<br>हस्ताक्षर / Signature</div>
    <footer>निर्देश मिलने से पहले न खोलें<br>DO NOT OPEN UNTIL TOLD</footer>'''

    def slogan(text):
        return f'''<style>body{{background:#ddd6c0;border:13px solid #7d3527;color:#7a2f22;display:grid;place-items:center}}
        b{{font-size:108px;line-height:1.35;padding-top:12px;white-space:nowrap}}</style><b>{text}</b>'''

    rules = '''<style>body{background:#e2dcc8;color:#2b3033;padding:26px 34px}h1{font-size:52px;line-height:1.25;color:#8a2c20;
    border-bottom:3px solid #8a2c20;margin-bottom:16px}li{font-size:33px;line-height:1.36;margin:0 0 13px 34px}</style>
    <h1>परीक्षा के नियम</h1><ol><li>प्रवेश पत्र मेज़ पर रखें।</li><li>मोबाइल फ़ोन, स्मार्ट घड़ी और पर्ची लाना मना है।</li>
    <li>पहले आधे घंटे कोई बाहर नहीं जाएगा।</li><li>नकल पकड़े जाने पर परीक्षा रद्द मानी जाएगी।</li></ol>'''
    lessons = ("हिन्दी", "गणित", "विज्ञान", "भूगोल", "अंग्रेज़ी", "इतिहास", "कला", "खेल")
    rows = "".join(f"<tr><th>{day}" + "".join(f"<td>{lessons[(3*i + 5*j + i*j) % len(lessons)]}" for j in range(6))
                   for i, day in enumerate(("सोम", "मंगल", "बुध", "गुरु", "शुक्र", "शनि")))
    timetable = f'''<style>body{{background:#d9dccf;color:#26333a;padding:18px 24px;text-align:center}}h1{{font-size:44px;line-height:1.3}}
    table{{border-collapse:collapse;width:100%}}td,th{{border:2px solid #56666b;font-size:23px;line-height:1.85}}</style>
    <h1>समय सारणी</h1><table>{rows}</table>'''
    staff = ("श्री गजोधर पाठक", "सुश्री मीनल त्रेहन", "श्री बटुक लोहिया", "श्रीमती उषा कटारिया", "श्री हरिओम फड़के")
    duty = '''<style>body{background:#e9e6dc;color:#2a2d31;padding:34px 28px}h1{font-size:32px;line-height:1.3;text-align:center}
    p{font-size:21px;text-align:center;margin-bottom:16px}td{border:1.5px solid #6d7073;font-size:23px;line-height:2;padding:0 9px}
    table{border-collapse:collapse;width:100%}</style><h1>कक्ष निरीक्षक ड्यूटी</h1><p>INVIGILATION DUTY</p><table>''' + \
           "".join(f"<tr><td>०{'१२३४५'[i]}<td>{name}" for i, name in enumerate(staff)) + "</table>"
    rolls = '''<style>body{background:#e6e3d8;color:#2a2d31;padding:26px 24px;columns:3;column-gap:16px}
    h1{column-span:all;font-size:31px;line-height:1.3;text-align:center;margin-bottom:12px}p{font-size:20px;line-height:1.62}</style>
    <h1>अनुक्रमांक सूची</h1>''' + "".join(f"<p>{value:02d} – 70{(value*7919) % 9000 + 1000}</p>" for value in places)
    water = '''<style>body{background:#cfd6d2;color:#1f4d6b;text-align:center;padding:16px;border:7px solid #2f6483}
    b{font-size:80px;line-height:1.2}p{font-size:37px;line-height:1.2}</style><b>पीने का पानी</b><p>DRINKING WATER</p>'''
    toilet = '''<style>body{background:#d9d2ba;color:#6b2d20;text-align:center;padding:12px}
    b{font-size:66px;line-height:1.2}p{font-size:31px;line-height:1.15}</style><b>← शौचालय</b><p>TOILETS</p>'''
    school = '''<style>body{background:#000;color:#fff;display:grid;place-items:center}
    b{font-size:112px;line-height:1.3;padding-top:14px;white-space:nowrap}</style><b>राजकीय इंटर कॉलेज, हाशियापुर</b>'''
    coaching.CSS += f'<style>@font-face{{font-family:Kalam;src:url({coaching.FONT}/Kalam-Regular.ttf)}}</style>'
    coaching.SIGNS = {
        "board": (1536, 522, board),
        "plan": (360, 440, plan),
        "bags": (420, 112, bags),
        "room": (488, 154, room),
        "quiet": (510, 138, quiet),
        "numbers": (1200, 130*len(ROWS), numbers),
        "booklet": (420, 594, booklet),
        "honesty": (1350, 196, slogan("ईमानदारी सर्वोत्तम नीति है")),
        "effort": (1350, 196, slogan("परिश्रम ही सफलता की कुंजी है")),
        "rules": (560, 540, rules),
        "timetable": (720, 540, timetable),
        "duty": (420, 594, duty),
        "rolls": (420, 594, rolls),
        "water": (620, 230, water),
        "toilet": (420, 168, toilet),
        "school": (1500, 170, school),
    }
    coaching.signs(NOTICES)


def paint_yard():
    """Paint the hazy trees, the yard and its boundary walls into one picture, so all of it costs a single part."""
    import numpy as np
    from PIL import Image

    Image.MAX_IMAGE_PIXELS = None
    size, mist = 4096, np.array((.80, .86, .90), np.float32)
    rng = np.random.default_rng(5)
    page = np.full((size, size, 3), 210, np.uint8)
    rows = lambda band: slice(round((1-band[1])*size), round((1-band[0])*size))
    linear = lambda a: np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4).astype(np.float32)
    read = lambda image: linear(np.asarray(image, np.float32)/255)

    def write(area, colour):
        colour = np.clip(colour, 0, 1)
        page[area] = (np.where(colour <= .0031308, colour*12.92, 1.055*colour**(1/2.4)-.055)*255 + .5).astype(np.uint8)

    def patches(width, height, cells):
        """Soft random blotches, about this many along each side."""
        return np.asarray(Image.fromarray(rng.random((cells[1], cells[0])).astype(np.float32)).resize((width, height), Image.BICUBIC))[..., None]

    def scan(name, wide, high, height, metres, colour):
        """A CC0 scan laid over a strip that is wide by high metres."""
        tile = Image.open(ASSETS / "polyhaven" / name / f"{name}_Diffuse.jpg").convert("RGB")
        tile = read(tile.resize((round(metres/wide*size), max(8, round(metres/high*height))), Image.LANCZOS))
        tile *= np.array(colour, np.float32)/tile.mean((0, 1))
        return np.tile(tile, (height//tile.shape[0]+1, size//tile.shape[1]+1, 1))[:height, :size]

    # Trees: 134 degrees in each strip, from 5 under the horizon to 40 above it, then plain cloud up to the zenith.
    photo = Image.open(YARD / "abandoned_waterworks_tonemapped.jpg").convert("RGB")
    per_degree = photo.width/360
    photo = photo.crop((0, round(50*per_degree), photo.width, round(95*per_degree)))
    for band, first in ((SOUTH_SKY, -92), (WEST_SKY, 42)):
        area = rows(band)
        cloud = round((area.stop-area.start)*.2)
        start = round((first+40) % 360*per_degree)
        strip = np.roll(np.asarray(photo), -start, 1)[:, :round(134*per_degree)]
        strip = read(Image.fromarray(strip).resize((size, area.stop-area.start-cloud), Image.LANCZOS))*2.15
        strip = strip*.68 + strip.mean(2, keepdims=True)*.32  # wet air takes the colour out
        up = np.linspace(40, -5, len(strip))[:, None, None]
        fog = np.interp(up, (-5, 0, 6, 16, 28, 40), (.82, .55, .34, .27, .42, 1)).astype(np.float32)
        strip = strip*(1-fog) + mist*fog
        if band == WEST_SKY:
            strip = strip*.55 + .62  # the eye is set for the hall, so the yard burns out
        top = strip[:40].mean((0, 1))
        height = np.linspace(1, 0, cloud)[:, None, None].astype(np.float32)
        edge = np.asarray(Image.fromarray((strip[:6].mean(0, keepdims=True)*127).clip(0, 255).astype(np.uint8)).resize((size, 1)), np.float32)/127
        write(slice(area.start, area.start+cloud), edge*(1-height)**3 + (1-(1-height)**3)*(top*.35 + mist*.68))
        write(slice(area.start+cloud, area.stop), strip)

    # The near edge of the ground is the bottom of its strip; dust, damp and moss gather along the walls.
    for band, wide, high in ((SOUTH_GROUND, 45, 9.6), (WEST_GROUND, 42.4, 7.76)):
        area = rows(band)
        height = area.stop-area.start
        away = np.linspace(1, 0, height)[:, None, None].astype(np.float32)
        earth = scan("sandy_gravel", wide, high, height, 3.1, (.40, .345, .275))
        mixed = .4*patches(size, height, (38, 7)) + .35*patches(size, height, (130, 22)) + .25*patches(size, height, (520, 70))
        damp = np.clip((mixed - .5)*4, 0, 1)*.6
        weeds = np.clip((patches(size, height, (150, 14)) - .60)*5, 0, 1)*np.clip(away*1.5-.55, 0, 1)
        earth = earth*(1-damp) + earth*np.array((.52, .50, .47))*damp
        earth = earth*(1-weeds*.7) + np.array((.115, .135, .06))*weeds*.7
        u = np.linspace(0, wide, size)[None, :, None].astype(np.float32)
        for x, y, *cycle in (*TREES, *CYCLES):  # soft contact shadows
            side, out = (30-x, -12.4-y) if band == SOUTH_GROUND else (y+12.4, -7.24-x)
            across, along = (.4, .75) if cycle else (2.6, 2.0)
            earth = earth*(1 - (.55 if cycle else .4)*np.exp(-((u-side)/across)**2 - ((away*high-out)/along)**2))
        earth *= 1 - .5*np.clip((away-.93)/.07, 0, 1) - .45*np.clip((.06-away)/.06, 0, 1)
        write(area, earth*(1-away*.24) + mist*away*.24 if band == SOUTH_GROUND else earth*.9 + .36)
    for band, wide, high in ((SOUTH_WALL, 45, 1.9), (WEST_WALL, 52, 1.44)):
        area = rows(band)
        height = area.stop-area.start
        z = np.linspace(high, 0, height)[:, None, None].astype(np.float32)
        x = np.linspace(0, wide, size)[None, :, None].astype(np.float32)
        paint = scan("yellow_plaster", wide, high, height, 2.4, (.47, .385, .215))
        red = scan("red_plaster_weathered", wide, high, height, 2.4, (.27, .125, .085))
        paint = np.where(z < .5, red, paint)
        if band == SOUTH_WALL:
            name = Image.open(NOTICES / "school.png").convert("L").resize((round(8.6/wide*size), round(.97/high*height)), Image.LANCZOS)
            ink = np.zeros((height, size), np.float32)
            left, low = round(25.6/wide*size), round((high-1.6)/high*height)
            ink[low:low+name.height, left:left+name.width] = np.asarray(name, np.float32)/255
            ink = ink[..., None]*(.45 + .5*patches(size, height, (420, 16)))
            paint = paint*(1-ink) + np.array((.24, .055, .035))*ink
        mould = scan("worn_mossy_plasterwall", wide, high, height, 2.1, (.30, .28, .22))
        worn = np.clip((patches(size, height, (70, 4)) - .42)*3, 0, 1)*.75
        paint = paint*(1-worn) + mould*worn
        drip = np.clip((.6*patches(size, 1, (170, 1)) + .4*patches(size, 1, (610, 1)) - .52)*3.2, 0, 1)*patches(size, 1, (60, 1))*np.clip(z/high*1.3-.25, 0, 1)
        paint *= 1 - .55*drip
        paint *= 1 - .6*np.clip((z-high+.09)/.03, 0, 1) - .35*np.clip((.12-z)/.12, 0, 1)
        pier = np.abs((x % 3) - 1.5)
        paint *= 1 - .3*np.exp(-((pier-.17)/.025)**2) + .1*(pier < .16)
        write(area, paint*.76 + mist*.24 if band == SOUTH_WALL else paint*.75 + .42)
    light = np.linspace(0, 1, size)[None, :, None].astype(np.float32)
    write(rows(LEAVES), np.repeat(np.array((.028, .042, .020))*(1-light) + np.array((.27, .33, .13))*light, rows(LEAVES).stop, 0))
    Image.fromarray(page).save(YARD / "yard.jpg", quality=95, subsampling=0)

def check_routes(obstacles):
    """Confirm a metre of clearance from the vestibule to the marked row."""
    route = [(SPAWN[0], SPAWN[2]), (0, SPAWN[2]), EXIT, (0, APPROACH[1])]
    for a, b in zip(route, route[1:]):
        steps = math.ceil(math.dist(a, b) / .05)
        for step in range(steps + 1):
            x, y = (lo + (hi - lo) * step / steps for lo, hi in zip(a, b))
            assert all(math.hypot(max(0, abs(x - ox) - w / 2), max(0, abs(y - oy) - d / 2)) >= .5
                       for ox, oy, w, d in obstacles), (x, y)
    x, y = SPAWN[0], SPAWN[2]
    assert min(x-WALK[0], WALK[1]-x, y-WALK[2], WALK[3]-y) >= .6, "the spawn is too close to the edge of the walk area"
    assert all(math.hypot(max(0, abs(x-ox)-w/2), max(0, abs(y-oy)-d/2)) >= .6 for ox, oy, w, d in obstacles), "the spawn is crowded"
    x, y = APPROACH
    assert all(abs(x - ox) > w / 2 + .22 or abs(y - oy) > d / 2 + .22
               for ox, oy, w, d in obstacles), APPROACH


@functools.cache
def average(folder):
    """Mean colour of a scan in linear light, so a surface can be asked for by how bright it should be."""
    import bpy
    import numpy as np
    import place_kit as kit

    small = bpy.data.images.load(str(kit.PH / folder / f"{folder}_Diffuse.jpg"))
    small.scale(64, 64)
    colour = np.array(small.pixels[:]).reshape(-1, 4)[:, :3]
    bpy.data.images.remove(small)
    return np.where(colour <= .04045, colour/12.92, ((colour+.055)/1.055)**2.4).mean(0)


class Coat:
    """Wear over a kit surface: each layer is a colour and a mask drawn from the position in the room."""

    def __init__(self, material):
        self.tree = material.node_tree
        self.shader = next(node for node in self.tree.nodes if node.type == "BSDF_PRINCIPLED")
        self.at = self.node("NewGeometry").outputs["Position"]
        self.x, self.y, self.z = self.node("SeparateXYZ", self.at).outputs

    def node(self, kind, *values, **settings):
        node = self.tree.nodes.new("ShaderNode" + kind)
        for key, value in settings.items():
            setattr(node, key, value)
        for socket, value in zip(node.inputs, values):
            if hasattr(value, "links"):
                self.tree.links.new(value, socket)
            else:
                socket.default_value = value
        return node

    def math(self, operation, *values):
        return self.node("Math", *values, operation=operation).outputs[0]

    def times(self, first, *others):
        for other in others:
            first = self.math("MULTIPLY", first, other)
        return first

    def ramp(self, value, lo, hi):
        return self.node("MapRange", value, lo, hi).outputs[0]

    def band(self, value, middle, half, soft):
        return self.ramp(self.math("ABSOLUTE", self.math("SUBTRACT", value, middle)), half+soft, half)

    def noise(self, scale, detail=5):
        node = self.node("TexNoise", self.node("VectorMath", self.at, scale, operation="MULTIPLY").outputs[0])
        node.inputs["Scale"].default_value, node.inputs["Detail"].default_value = 1, detail
        return node.outputs[0]

    def near(self, places, ragged):
        """1 close to any of the places (x, y, z, radius), with a torn edge."""
        best, torn = 0, self.math("SUBTRACT", ragged, .5)
        for *at, radius in places:
            away = self.node("VectorMath", self.at, at, operation="DISTANCE").outputs["Value"]
            best = self.math("MAXIMUM", best, self.ramp(self.math("MULTIPLY_ADD", torn, radius*1.9, away), radius, radius*.6))
        return best

    def photo(self, folder, metres, colour, shift=None):
        """A scan laid over the room, brought to the average colour asked for."""
        import bpy
        import place_kit as kit

        kit.credit(kit.PH / folder, folder)
        spot = self.node("VectorMath", self.at, (1/metres,)*3, operation="MULTIPLY").outputs[0]
        if shift:
            spot = self.node("VectorMath", spot, shift, operation="ADD").outputs[0]
        image = self.node("TexImage", spot, projection="BOX", projection_blend=.2)
        image.image = bpy.data.images.load(str(kit.PH / folder / f"{folder}_Diffuse.jpg"), check_existing=True)
        return kit.blend(self.tree, 1, image.outputs[0], tuple(colour/average(folder)), "MULTIPLY")

    def over(self, mask, colour, mode="MIX"):
        import place_kit as kit

        base = self.shader.inputs["Base Color"]
        under = base.links[0].from_socket if base.is_linked else tuple(base.default_value)[:3]
        self.tree.links.new(kit.blend(self.tree, mask, under, colour, mode), base)

    def flakes(self, where, under, metres=1.7):
        """Real flake shapes: the scan's paint is red and its bare plaster is not."""
        red, green, _ = self.node("SeparateColor", self.photo("peeling_painted_wall", metres, average("peeling_painted_wall"))).outputs
        bare = self.times(self.ramp(self.math("DIVIDE", green, red), .56, .68), where)
        self.over(bare, under)
        bump = self.node("Bump", invert=True)
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .6, .004
        self.tree.links.new(bare, bump.inputs["Height"])
        normal = self.shader.inputs["Normal"]
        if normal.is_linked:
            self.tree.links.new(normal.links[0].from_socket, bump.inputs["Normal"])
        self.tree.links.new(bump.outputs[0], normal)


def floor_marks():
    """Where feet, chairs and water have marked the stone: red is rubbed clean, green is grime, blue is stain."""
    import bpy
    import numpy as np

    scale = 72
    gx, gy = np.meshgrid(np.arange(-7, 7, 1/scale), np.arange(-10, 10, 1/scale))
    rng = np.random.default_rng(23)

    def patches(cell):
        u, v = (gx+7)/cell, (gy+10)/cell
        table = rng.random((int(v.max())+3, int(u.max())+3))
        i, j = u.astype(int), v.astype(int)
        a, b = u-i, v-j
        a, b = a*a*(3-2*a), b*b*(3-2*b)
        return (table[j, i]*(1-a) + table[j, i+1]*a)*(1-b) + (table[j+1, i]*(1-a) + table[j+1, i+1]*a)*b

    rough = .45*patches(1.1) + .33*patches(.4) + .22*patches(.12)
    lane = lambda away, half: np.clip(1.5 - np.abs(away)/half, 0, 1)
    rubbed = np.maximum.reduce([lane(gx, .52), .85*lane(gy+8.75, .6), .6*lane(gy-7.25, .4),
                                *(.62*lane(gx-x, .3) for x in (-4.325, -2.175, 2.175, 4.325)), .5*lane(np.abs(gx)-6.3, .26)])
    rubbed = np.clip(rubbed*(.35 + 1.3*rough), 0, 1)
    wall = np.minimum(7-np.abs(gx), 10-np.abs(gy))
    grime = np.clip(1.15 - wall/.42, 0, 1)*np.clip(rough*2.3-.35, 0, 1)
    stain = np.zeros(gx.shape)
    for y in ROWS:
        for x in COLUMNS:  # shoes scuff the stone under every desk, and chair legs drag back and forth
            feet = np.exp(-((gx-x)/.27)**2 - ((gy-y+.16)/.2)**2)
            grime = np.maximum(grime, feet*np.clip(rough*2.6-.6, 0, .8))
            for side in (-.19, .19):
                for _ in range(2):
                    bend, off = rng.uniform(-.12, .12), rng.uniform(-.02, .02)
                    line = np.abs(gx - x - side - off - bend*(gy-y+.6)) < .008
                    rubbed = np.maximum(rubbed, line*(np.abs(gy-y+.62) < rng.uniform(.18, .4))*.65)
    for x, y, r in ((5.75, 8.7, .75), (6.3, 8.2, .5), (-6.5, -3.1, .5), (-6.45, 6.1, .45), (2.2, -8.1, .4), (-2.3, 2.9, .3), (4.4, -.9, .26),
                    (-4.2, 5.1, .22), (.35, 3.1, .2), (-6.3, -8.9, .6), (3.0, 7.5, .3), (1.9, .7, .16), (-3.9, -5.9, .24)):
        away = np.hypot(gx-x, gy-y)/r + (rough-.5)*1.5
        stain = np.maximum(stain, np.maximum(.55*np.clip((1-away)*4, 0, 1), np.clip(1-np.abs(away-1)/.07, 0, 1)*.8))
    for _ in range(46):  # ink, tea and paint drops
        x, y, r = rng.uniform(-6.6, 6.6), rng.uniform(-9.4, 7.6), rng.uniform(.012, .045)
        stain = np.maximum(stain, np.clip((1-np.hypot(gx-x, gy-y)/r)*3, 0, 1)*rng.uniform(.5, 1))
    pixels = np.stack([rubbed, np.clip(grime, 0, 1), np.clip(stain, 0, 1), np.ones(gx.shape)], 2).astype(np.float32)
    image = bpy.data.images.new("Floor marks", gx.shape[1], gx.shape[0], float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    return image




def build():
    import bmesh
    import bpy
    from mathutils import Matrix, Vector
    import numpy as np

    import place_kit as kit
    from interior_detail import painted_surface, separate_height

    rng = random.Random(701)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    scene.view_settings.view_transform = "Khronos PBR Neutral"  # the game's own tone mapping
    scene.view_settings.exposure = math.log2(EXPOSURE)
    scene.world = bpy.data.worlds.new("White morning outside")
    scene.world.use_nodes = True
    world = next(node for node in scene.world.node_tree.nodes if node.type == "BACKGROUND")
    world.inputs["Color"].default_value = (.95, .94, .91, 1)
    world.inputs["Strength"].default_value = .8
    kit.SIGNS = NOTICES
    obstacles = []

    # ---------- building blocks ----------
    # Each wall: the way right runs for somebody facing it, the way it looks, and where its surface is.
    WALLS = {"front": ((1, 0), (0, -1), 10), "rear": ((-1, 0), (0, 1), -10), "east": ((0, -1), (-1, 0), 7),
             "west": ((0, 1), (1, 0), -7), "porch": ((1, 0), (0, -1), -10.22)}
    WHOLE = ((0, 0), (1, 0), (1, 1), (0, 1))

    def block(name, lo, hi, material, group="fixtures", bevel=0):
        obj = kit.part(kit.box(name, lo, hi, material), group)
        if bevel:
            edge = obj.modifiers.new("Soft edge", "BEVEL")
            edge.width, edge.segments = bevel, 2
        return obj

    def on_wall(side, along, out):
        _, (nx, ny), plane = WALLS[side]
        return (plane + nx*out, along) if nx else (along, plane + ny*out)

    def mount(name, side, along, z, width, height, depth, material, out=0, **options):
        """A box fixed to a wall, out metres in front of it."""
        a, b = on_wall(side, along-width/2, out), on_wall(side, along+width/2, out+depth)
        return block(name, (min(a[0], b[0]), min(a[1], b[1]), z-height/2),
                     (max(a[0], b[0]), max(a[1], b[1]), z+height/2), material, **options)

    def sheet(name, material, centre, right, up, width, height, uv=WHOLE, group="signs"):
        centre, right, up = Vector(centre), Vector(right)*width/2, Vector(up)*height/2
        corners = [centre-right-up, centre+right-up, centre+right+up, centre-right+up]
        return kit.part(kit.mesh(name, corners, [(0, 1, 2, 3)], material, list(uv)), group)

    notices = {}

    def pin(key, side, along, z, width, height, out=.004, tilt=0, painted=False):
        if key not in notices:
            notices[key] = kit.sign_material(key, painted=painted)
        (rx, ry), _, _ = WALLS[side]
        c, s = math.cos(tilt), math.sin(tilt)
        sheet(f"{key} notice", notices[key], (*on_wall(side, along, out), z), (rx*c, ry*c, s), (-rx*s, -ry*s, c), width, height)

    def turned(name, centre, bottom, top, height, material, sides=20, axis="z", group="fixtures"):
        """A cylinder or cone about its own centre."""
        form = bmesh.new()
        bmesh.ops.create_cone(form, cap_ends=True, segments=sides, radius1=bottom, radius2=top, depth=height)
        for face in form.faces:
            face.smooth = len(face.verts) == 4
        for edge in form.edges:
            edge.smooth = all(face.smooth for face in edge.link_faces)
        data = bpy.data.meshes.new(name)
        form.to_mesh(data)
        form.free()
        data.materials.append(material)
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location, obj.rotation_euler = centre, {"x": (0, math.pi/2, 0), "y": (math.pi/2, 0, 0), "z": (0, 0, 0)}[axis]
        return kit.part(obj, group)

    def prop(name, asset, at, size, yaw=0, limit=None, group="furniture"):
        scale = tuple(target / measured for target, measured in zip(size, asset[1]))
        obj = kit.part(kit.put(asset, at, yaw, scale, limit), group)
        obj.name = name
        return obj

    def model(name, pick=None):
        return next(iter(kit.load(name, pick).values()))

    def simplify(asset, triangles):
        template = kit.put(asset, (0, 0, 0), limit=triangles)
        graph = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(template.evaluated_get(graph))
        bpy.data.objects.remove(template)
        return mesh, asset[1]

    def scan(name, folder, colour, **options):
        """A kit surface with the average colour asked for, however dark the scan is."""
        tint = tuple(colour/average(folder))
        if "metal" in options:
            material = kit.surface(name, folder, tint=tint, **options)
            separate_height(material)
            return material
        return painted_surface(name, folder, tint, **options)

    def printed(key):
        """Fresh print, without the years of sun in sign_material."""
        material = kit.surface(f"Printed {key}", rough=.9, dirt=0)
        coat = Coat(material)
        image = coat.node("TexImage")
        image.image = bpy.data.images.load(str(NOTICES / f"{key}.png"))
        coat.tree.links.new(image.outputs[0], coat.shader.inputs["Base Color"])
        return material, coat

    def glowing(name, colour, strength):
        material = kit.surface(name, tint=colour, rough=.5, dirt=.1)
        shader = Coat(material).shader
        shader.inputs["Emission Color"].default_value = (*colour, 1)
        shader.inputs["Emission Strength"].default_value = strength
        return material

    def lamp(name, at, aim, power, size, width, colour, spread=180):
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.color, light.spread = power, colour, math.radians(spread)
        light.shape, light.size, light.size_y = "RECTANGLE", size, width
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = at
        obj.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()

    # ---------- materials: scans carry the detail, coats carry the years ----------
    leaks = [(7, -7.7, 4.2, 1.3), (7, 3.5, 4.4, 1.2), (6.7, 10, 4.3, .9), (-7, -2.9, 4.1, 1.0), (-6.8, 10, 4.3, 1.3), (-6.4, -10, 4, 1.3),
             (3.6, -10, 4.3, .9), (7, 9.3, .9, .7), (-7, -9.4, 1.1, 1.0), (7, -2.4, .8, .8)]

    upper = scan("Cream distemper", "painted_plaster_wall", (.66, .62, .50), tile=2.9, dirt=.22)
    coat = Coat(upper)
    coat.over(coat.times(coat.ramp(coat.noise((.5, .5, .7), 6), .46, .60), .45), (.55, .52, .44))
    coat.over(coat.ramp(coat.y, -10.1, -10.12), coat.photo("yellow_plaster", 2.3, (.50, .40, .215)))
    wet = coat.near(leaks, coat.noise((1.7, 1.7, 1.4), 7))
    coat.over(wet, coat.photo("concrete_wall_003", 2.5, (.58, .50, .39)))
    coat.over(coat.times(coat.ramp(wet, .02, .3), coat.ramp(wet, .8, .4), .4), (.38, .28, .17))
    coat.over(coat.times(coat.ramp(coat.noise((6, 6, .28), 5), .55, .70), coat.ramp(coat.z, 1.4, 3.9), .42), (.27, .22, .15))
    coat.flakes(coat.ramp(coat.noise((.6, .6, .75), 4), .51, .57), (.35, .325, .28))
    coat.over(coat.times(coat.band(coat.z, 1.36, .12, .2), coat.ramp(coat.noise((1.3, 1.3, 2.4), 6), .47, .64), .32), (.24, .19, .13))

    lower = scan("Sea-green enamel", "blue_plaster_weathered", (.16, .295, .262), tile=2.1, dirt=.28)
    coat = Coat(lower)
    coat.over(coat.ramp(coat.y, -10.1, -10.12), coat.photo("red_plaster_weathered", 2.2, (.29, .12, .08)))
    coat.over(coat.times(coat.near(leaks, coat.noise((1.7, 1.7, 1.4), 7)), .85), coat.photo("concrete_wall_003", 2.5, (.40, .34, .26)))
    coat.flakes(coat.ramp(coat.noise((.7, .7, .9), 4), .48, .55), (.36, .335, .285))
    coat.over(coat.times(coat.ramp(coat.z, .62, .1), coat.ramp(coat.noise((1.5, 1.5, 3), 7), .40, .60), .72), (.17, .155, .125))
    coat.over(coat.times(coat.ramp(coat.noise((1.1, 1.1, 34), 3), .60, .72), coat.band(coat.z, .78, .12, .14), .5), (.05, .055, .05))
    wobble = coat.math("MULTIPLY_ADD", coat.noise((3, 3, .1), 2), .02, coat.z)
    coat.over(coat.times(coat.ramp(wobble, 1.112, 1.118), .92), (.17, .045, .032))

    roof = scan("Limewashed slab", "plastered_wall_04", (.74, .73, .68), tile=3.3, dirt=.12)
    coat = Coat(roof)
    seep = coat.noise((.34, .34, .5), 7)
    coat.over(coat.math("MAXIMUM", coat.ramp(seep, .655, .70), coat.near(leaks, coat.noise((1.2, 1.2, 1.4), 7))),
              coat.photo("concrete_wall_003", 2.9, (.62, .56, .46)))
    coat.over(coat.times(coat.ramp(seep, .615, .655), coat.ramp(seep, .69, .66), .4), (.36, .25, .14))
    coat.flakes(coat.ramp(coat.noise((.55, .55, .7), 4), .60, .66), (.44, .42, .37))
    boards = coat.math("PINGPONG", coat.y, .16)  # the planks this slab was cast on
    coat.over(coat.times(coat.ramp(boards, .009, .002), coat.ramp(coat.noise((.8, .8, 1), 3), .42, .6), .4), (.42, .40, .36))

    floor = kit.surface("Kota stone", tint=(.3, .3, .3), rough=.5, dirt=0)
    coat = Coat(floor)
    chance = coat.node("TexWhiteNoise", coat.node("VectorMath", coat.at, (*SLAB, 9), operation="SNAP").outputs[0]).outputs["Color"]
    tone, shade, broken = coat.node("SeparateColor", chance).outputs
    shift = coat.node("VectorMath", chance, (9, 9, 9), operation="MULTIPLY").outputs[0]
    coat.over(1, coat.photo("concrete_floor_worn_001", 1.15, (.268, .278, .248), shift))
    coat.over(.42, coat.photo("dirty_concrete", 1.7, (.25, .252, .22), shift))
    coat.over(coat.times(coat.ramp(tone, .45, 1), .6), (.92, .76, .60), "MULTIPLY")
    coat.over(coat.times(coat.ramp(shade, .3, 1), .7), (.60, .65, .66), "MULTIPLY")
    coat.over(coat.times(coat.ramp(coat.noise((1.7, 3.2, 1), 8), .44, .66), .5), (.66, .67, .62), "MULTIPLY")
    coat.over(coat.times(coat.ramp(broken, .965, .97), .9), coat.photo("dirty_concrete", .9, (.42, .405, .37)))
    spot = coat.node("VectorMath", coat.node("VectorMath", coat.at, (7, 10, 0), operation="ADD").outputs[0], (1/14, 1/20, 1), operation="MULTIPLY")
    marks = coat.node("TexImage", spot.outputs[0], extension="EXTEND")
    marks.image = floor_marks()
    rubbed, grime, stain = coat.node("SeparateColor", marks.outputs[0]).outputs
    coat.over(coat.times(coat.math("SUBTRACT", 1, rubbed), coat.ramp(coat.noise((1.3, 1.3, 1), 8), .30, .58), .78), (.15, .134, .105))
    coat.over(coat.times(rubbed, .9), (.46, .455, .415))
    coat.over(coat.times(coat.ramp(coat.y, 5.4, 8), coat.ramp(coat.noise((3.2, 3.2, 1), 7), .43, .66), .55), (.56, .56, .54))
    coat.over(coat.times(grime, .82), (.105, .092, .072))
    coat.over(coat.times(stain, .85), (.12, .092, .062))
    shade = coat.node("AmbientOcclusion", samples=8)
    shade.inputs["Distance"].default_value = .85
    coat.over(coat.times(coat.ramp(shade.outputs["AO"], .97, .45), .62), (.30, .28, .25), "MULTIPLY")
    gap = coat.math("MINIMUM", *(coat.math("PINGPONG", axis, size/2) for axis, size in zip((coat.x, coat.y), SLAB)))
    coat.over(coat.times(coat.ramp(gap, .05, .004), coat.ramp(coat.noise((5, 5, 1), 6), .40, .62), .45), (.14, .125, .10))
    coat.over(coat.times(coat.ramp(gap, .0072, .0038), .92), (.07, .063, .053))

    cement = scan("Verandah cement", "dirty_concrete", (.35, .325, .28), tile=2.3, dirt=0)
    coat = Coat(cement)
    coat.over(coat.times(coat.ramp(coat.noise((1.1, 1.6, 1), 8), .42, .64), .6), (.19, .165, .13))
    coat.over(coat.times(coat.band(coat.x, 0, .5, .7), coat.ramp(coat.noise((2.4, 2.4, 1), 6), .36, .62), .5), (.47, .44, .385))
    coat.over(coat.times(coat.ramp(coat.y, -11.9, -12.3), coat.ramp(coat.noise((2, 2, 1), 7), .36, .6), .6), (.42, .36, .27))
    for y in (-12.12, -10.36):  # a red oxide border runs round the verandah
        coat.over(coat.times(coat.band(coat.y, y, .06, .004), coat.ramp(coat.noise((5, 5, 1), 6), .66, .50), .85), (.27, .10, .07))
    skirting = scan("Black skirting paint", "dirty_concrete", (.075, .072, .066), tile=1.9, dirt=.2)
    oxide = scan("Red oxide platform", "dirty_concrete", (.30, .115, .08), tile=1.8, dirt=.25)
    coat = Coat(oxide)
    coat.over(coat.times(coat.ramp(coat.noise((2.2, 2.2, 2), 7), .52, .64), .6), (.34, .27, .22))
    iron = scan("Green enamel on old iron", "green_metal_rust", (.085, .15, .118), tile=1.1, dirt=.3)
    coat = Coat(iron)
    coat.over(coat.times(coat.ramp(coat.noise((16, 16, 9), 7), .60, .66), .85), (.17, .075, .035))
    jamb = scan("Plaster window reveals", "plastered_wall_04", (.58, .55, .46), tile=1.3, dirt=.35)
    sill = scan("Cement sills", "dirty_concrete", (.42, .395, .345), tile=1.6, dirt=.2)
    wood = scan("Dark varnished timber", "plywood", (.15, .078, .038), tile=.8, dirt=.35)
    felt = scan("Green baize", "cotton_jersey", (.05, .125, .08), tile=.5, dirt=.3)
    kraft = scan("Brown paper cover", "cotton_jersey", (.40, .275, .155), tile=1.4, dirt=.25)
    plastic = kit.surface("Yellowed switch plastic", tint=(.62, .57, .44), rough=.45, dirt=.35)
    bakelite = kit.surface("Brown bakelite", tint=(.07, .038, .022), rough=.35, dirt=.2)
    cable = kit.surface("Old black cable", tint=(.025, .025, .027), rough=.6, dirt=.2)
    pages = kit.surface("Paper edges", tint=(.68, .65, .56), rough=.95, dirt=.1)
    steel = scan("Dented stainless steel", "rusty_metal_sheet", (.52, .53, .54), tile=1.6, dirt=.2, metal=.45)
    trunk = scan("Black trunk paint", "rusty_metal_sheet", (.045, .055, .06), tile=1.2, dirt=.2)
    brass = kit.surface("Handled brass", tint=(.48, .32, .10), rough=.3, dirt=.3, metal=.7)
    bucket = scan("Red fire bucket", "red_plaster_weathered", (.36, .045, .03), tile=.7, dirt=.35)
    frosted = glowing("Frosted window glass", (.80, .87, .90), .42)
    vent = glowing("White sky in the vents", (.86, .92, .97), .72)
    tube_on = glowing("Lit tube", (.90, .96, 1), 1.5)
    tube_off = kit.surface("Dead tube", tint=(.60, .62, .60), rough=.4, dirt=.4)

    # ---------- the yard: a picture that glows by itself and takes no part in the lighting ----------
    kit.credit(YARD, "abandoned_waterworks")
    for source in ("sandy_gravel", "yellow_plaster", "red_plaster_weathered", "worn_mossy_plasterwall"):
        kit.credit(kit.PH / source, source)
    outside = kit.surface("Hazy schoolyard", dirt=0)
    tree = outside.node_tree
    photo, glow = tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeEmission")
    photo.image, photo.extension = bpy.data.images.load(str(YARD / "yard.jpg")), "EXTEND"
    glow.inputs["Strength"].default_value = .62
    tree.links.new(photo.outputs[0], glow.inputs["Color"])
    tree.links.new(glow.outputs[0], next(node for node in tree.nodes if node.type == "OUTPUT_MATERIAL").inputs["Surface"])

    def picture(name, quads):
        """Quads as (corners, uv), from the left bottom corner round to the left top."""
        corners = [point for quad, _ in quads for point in quad]
        obj = kit.part(kit.mesh(name, corners, [tuple(range(i, i+4)) for i in range(0, len(corners), 4)], outside), "sky")
        layer = obj.data.uv_layers.active or obj.data.uv_layers.new(name="UVMap")
        layer.uv.foreach_set("vector", [value for _, uv in quads for pair in uv for value in pair])
        obj.visible_diffuse = obj.visible_glossy = obj.visible_transmission = obj.visible_shadow = False

    def strip(u0, u1, v0, v1):
        return (u0, v0), (u1, v0), (u1, v1), (u0, v1)

    def far(turn, up):
        t, e = math.radians(turn), math.radians(up)
        return -60*math.sin(t)*math.cos(e), -4 - 60*math.cos(t)*math.cos(e), 1.6 + 60*math.sin(e)

    quads, levels = [], (-5, 0, 6, 12, 19, 26, 33, 40, 55, 72, 89.5)
    for (lo, hi), first in ((SOUTH_SKY, -92), (WEST_SKY, 42)):
        at = lambda up: lo + .001 + (hi-lo-.002)*(.8*(up+5)/45 if up <= 40 else .8 + .2*(up-40)/50)
        for i in range(16):
            a, b = first + 134*i/16, first + 134*(i+1)/16
            quads += [((far(a, low), far(b, low), far(b, high), far(a, high)), strip(i/16, (i+1)/16, at(low), at(high)))
                      for low, high in zip(levels, levels[1:])]
    z = GROUND
    inner = lambda band: strip(0, 1, band[0]+.001, band[1]-.001)
    quads += [(((30, -12.4, z), (-15, -12.4, z), (-15, -22, z), (30, -22, z)), inner(SOUTH_GROUND)),
              (((-7.24, -12.4, z), (-7.24, 30, z), (-15, 30, z), (-15, -12.4, z)), inner(WEST_GROUND)),
              (((30, -22, z), (-15, -22, z), (-15, -22, z+1.9), (30, -22, z+1.9)), inner(SOUTH_WALL)),
              (((-15, -22, z), (-15, 30, z), (-15, 30, z+1.44), (-15, -22, z+1.44)), inner(WEST_WALL))]
    picture("Trees, clouds and yard", quads)

    def tubes(name, paths, radius, material, sides=2, swell=None):
        """Bent pipe as one mesh; swell gives each point its own thickness."""
        data = bpy.data.curves.new(name, "CURVE")
        data.dimensions, data.bevel_depth, data.bevel_resolution, data.use_fill_caps = "3D", radius, sides, True
        for path in paths:
            line = data.splines.new("POLY")
            line.points.add(len(path)-1)
            for i, (point, corner) in enumerate(zip(line.points, path)):
                point.co = (*corner, 1)
                point.radius = swell[i] if swell else 1
            line.use_smooth = True
        data.materials.append(material)
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        made = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(obj)
        return made

    def place(mesh, at=(0, 0, 0), yaw=0, group="fixtures", scale=1):
        return kit.part(kit.put((mesh,), at, yaw, scale), group)

    bark = kit.surface("Neem bark", tint=(.20, .155, .115), rough=.95, dirt=.4)
    coat = Coat(bark)
    coat.over(coat.times(coat.ramp(coat.noise((9, 9, 1.3), 7), .45, .58), .8), (.06, .045, .034))
    ragged = coat.math("MULTIPLY_ADD", coat.noise((5, 5, 2), 5), .12, coat.z)
    coat.over(coat.times(coat.ramp(ragged, .93, .90), .9), (.34, .10, .06))  # lime and red ochre, as painted round school trees
    coat.over(coat.times(coat.ramp(ragged, .74, .71), coat.ramp(coat.noise((7, 7, 3), 6), .66, .52)), (.60, .58, .50))

    def neem(x, y, seed, eye, height=4.1, wide=3.2):
        own = random.Random(seed)
        fork = (x+.12, y-.05, height-2.35)
        place(tubes("Neem trunk", [[(x-.04, y, z-.1), (x, y, z+.12), (x+.05, y+.02, 1.0), fork]], .2, bark, 3, (1.55, 1.12, .93, .85)), group="walls")
        clumps, sprigs = [], []
        for _ in range(44):
            out = Vector((own.gauss(0, 1), own.gauss(0, 1), own.gauss(0, 1))).normalized()*own.uniform(.4, 1)
            clumps.append(Vector((x + out.x*wide, y + out.y*wide*.8, height + out.z*1.45 - .1*out.x*out.x*wide + own.uniform(-.35, .35))))
        for clump in clumps[:13]:
            middle = Vector(fork).lerp(clump, .5) + Vector((0, 0, -.18))
            place(tubes("Neem branch", [[fork, middle, clump]], .075, bark, 0, (1, .6, .2)), group="walls")
        for _ in range(3800):
            clump = own.choice(clumps)
            at = clump + Vector((own.gauss(0, .40), own.gauss(0, .40), own.gauss(-.08, .30)))
            towards = (Vector(eye) - at).normalized()
            along = Vector((own.gauss(0, 1), own.gauss(0, 1), own.gauss(-1.1, .5)))
            along = (along - towards*along.dot(towards)*.8).normalized()
            across = along.cross(towards)
            across = across.normalized()*own.uniform(.022, .04)
            along = along*own.uniform(.10, .19)
            light = .30 + .32*(at.z-height)/1.6 + .5*(at.z-clump.z) + own.uniform(-.2, .24)
            u = min(.99, max(.01, light))
            sprigs.append(((at-along, at-across, at+along, at+across), strip(u-.004, u+.004, LEAVES[0]+.003, LEAVES[1]-.003)))
        # The game draws one side only, so every leaf shows its front to whoever stands inside.
        turned_in = []
        for (a, b, c, d), uv in sprigs:
            facing = (b-a).cross(d-a).dot(Vector(eye)-a) > 0
            turned_in.append(((a, b, c, d) if facing else (a, d, c, b), uv))
        picture("Neem leaves", turned_in)

    neem(*TREES[0], 3, (1, -11.2, 1.6))
    neem(*TREES[1], 8, (-4, 0, 1.6), 3.15, 2.9)
    wheels = kit.surface("Worn tyre", tint=(.035, .033, .031), dirt=.3), kit.surface("Dull rim", tint=(.42, .41, .38), rough=.4, metal=.5, dirt=.3)
    cycle = kit.vehicle("cycle", 1.8, wheels=("Bicycle-Back-Tire", "Bicycle-Front-Tire"), wheel_materials=wheels)
    for x, y, yaw, lean in CYCLES:
        parked = kit.part(kit.put(cycle, (x, y, z), math.radians(yaw), 1, 3000), "fixtures")
        parked.rotation_euler.x = math.radians(lean)

    # ---------- shell ----------
    def flat(name, x0, x1, y0, y1, material, height=0):
        kit.part(kit.mesh(name, [(x0, y0, height), (x1, y0, height), (x1, y1, height), (x0, y1, height)], [(0, 1, 2, 3)], material, list(WHOLE)), "ground")

    for i in range(6):
        for j in range(17):
            flat("Stone floor", -7+i*7/3, -7+(i+1)*7/3, -10+j*20/17, -10+(j+1)*20/17, floor)
    for i in range(6):
        flat("Verandah floor", -7+i*7/3, -7+(i+1)*7/3, -12.42, -10, cement)
    solid = lambda name, lo, hi, material: block(name, lo, hi, material, "walls")
    solid("Ceiling slab", (-7.24, -10.22, 4.45), (7.24, 10.24, 4.65), roof)

    def wall(name, x0, x1, y0, y1, z0, z1):
        for low, high, material in ((-.34, .105, skirting), (.105, 1.16, lower), (1.16, 4.46, upper)):
            if max(z0, low) < min(z1, high):
                solid(name, (x0, y0, max(z0, low)), (x1, y1, min(z1, high)), material)

    wall("Front wall", -7.24, 7.24, 10, 10.24, 0, 4.46)
    for x0, x1 in ((-7.24, -.96), (.96, 7.24)):
        wall("Door wall", x0, x1, -10.22, -10, 0, 4.46)
        a, b = max(-7, x0), min(7, x1)
        obstacles.append(((a+b)/2, -10.11, b-a, .22))
    wall("Door lintel", -.96, .96, -10.22, -10, 2.43, 4.46)
    for x in (-.94, .94):
        solid("Door jamb", (x-.053, -10.255, 0), (x+.053, -9.96, 2.45), iron)
    solid("Door head", (-.995, -10.255, 2.38), (.995, -9.96, 2.45), iron)
    block("Door saddle", (-.883, -10.235, -.011), (.883, -9.97, .004), sill)
    mount("Door leaf", "rear", 1.83, 1.18, 1.72, 2.34, .07, iron)
    for low, high in ((.18, 1.02), (1.15, 2.17)):
        mount("Door panel", "rear", 1.83, (low+high)/2, 1.43, high-low, .014, wood, .07)
    mount("Door latch", "rear", 2.6, 1.07, .16, .05, .03, steel, .07, bevel=.006)

    # East wall: blank to eye level, with ventilators under the ceiling.
    wall("East wall", 7, 7.24, -10, 10, 0, 3.32)
    solid("East wall head", (7, -10, 3.88), (7.24, 10, 4.46), upper)
    last = -10
    for y in (*BAYS, None):
        solid("East wall between vents", (7, last, 3.32), (7.24, 10 if y is None else y-.92, 3.88), upper)
        if y is None:
            break
        last = y+.92
        block("Ventilator pane", (7.13, y-.92, 3.32), (7.16, y+.92, 3.88), vent)
        block("Ventilator sill", (6.96, y-.97, 3.285), (7.13, y+.97, 3.322), sill)
        for step in range(-4, 5):
            block("Ventilator bar", (7.06, y+step*.2-.008, 3.32), (7.076, y+step*.2+.008, 3.88), iron)
        lamp("Ventilator daylight", (6.98, y, 3.6), (3, y, 2.0), 12, 1.8, .5, (1, .985, .945))

    # West wall: six barred windows, lower sashes open.
    wall("Under the windows", -7.24, -7, -10, 10, 0, 1.16)
    solid("Over the windows", (-7.24, -10, 3.20), (-7, 10, 4.46), upper)
    last = -10
    for centre in (*WINDOWS, None):
        y0, y1 = (10, 10) if centre is None else (centre-1.08, centre+1.08)
        solid("Between the windows", (-7.24, last, 1.16), (-7, y0, 3.20), upper)
        if centre is None:
            break
        last = y1
        solid("Window sill", (-7.35, y0-.085, 1.114), (-6.88, y1+.085, 1.167), sill)
        solid("Window head", (-7.28, y0, 3.16), (-6.98, y1, 3.22), jamb)
        for end in (y0, y1):
            solid("Window reveal", (-7.27, end-.028, 1.16), (-6.98, end+.028, 3.2), jamb)
        for bar in (y0+.054, centre, y1-.054):
            block("Window mullion", (-7.177, bar-.027, 1.16), (-7.096, bar+.027, 3.173), iron)
        for level in (1.21, 2.67, 3.139):
            block("Window rail", (-7.177, y0+.038, level-.026), (-7.096, y1-.038, level+.026), iron)
        for left, right in ((y0+.075, centre-.028), (centre+.028, y1-.075)):
            block("Frosted transom", (-7.15, left, 2.683), (-7.143, right, 3.115), frosted)
        for offset in (-.77, -.52, -.26, .25, .50, .76):
            block("Grille bar", (-7.086, centre+offset-.008, 1.226), (-7.07, centre+offset+.008, 3.13), iron)
        for level in (1.52, 1.94, 2.35):
            block("Grille tie", (-7.071, y0+.05, level-.006), (-7.058, y1-.05, level+.006), iron)
        # White sky through the opening, then the bright patch it throws on the floor.
        lamp("Window daylight", (-7.42, centre, 2.05), (0, centre, 1.75), SKYLIGHT, 1.95, 1.83, (1, .98, .935))
        lamp("Window floor patch", (-6.93, centre, 2.2), (-5.0, centre, 0), PATCH, 1.9, .9, (1, .975, .92), 110)

    for y in BEAMS:
        solid("Beam", (-7.04, y-.16, 4.18), (7.04, y+.16, 4.46), roof)
        for x0, x1 in ((6.84, 7.08), (-7.08, -6.84)):
            if x0 > 0 or all(abs(y-w) > 1.3 for w in WINDOWS):
                wall("Pier", x0, x1, y-.19, y+.19, 0, 4.2)
                obstacles.append(((x0+x1)/2, y, .24, .38))

    # ---------- verandah ----------
    solid("Verandah roof", (-7.24, -12.92, 2.96), (7.24, -10.2, 3.14), roof)
    solid("Verandah beam", (-7.24, -12.40, 2.74), (7.24, -12.14, 2.98), upper)
    solid("Plinth", (-7.24, -12.43, z-.1), (7.24, -12.2, -.004), cement)
    for x0, x1 in ((-7.24, -6.93), (6.93, 7.24)):
        wall("Verandah end wall", x0, x1, -12.42, -10.2, 0, 2.98)
    pillars = (-6.8, -4.3, -1.62, 1.62, 4.3, 6.8)
    for x in pillars:
        wall("Verandah pillar", x-.15, x+.15, -12.42, -12.12, 0, 2.76)
        solid("Pillar foot", (x-.19, -12.45, 0), (x+.19, -12.085, .16), oxide)
    for a, b in zip(pillars, pillars[1:]):
        if a != -1.62:
            wall("Parapet", a+.14, b-.14, -12.36, -12.16, 0, .74)
            solid("Parapet coping", (a+.13, -12.39, .74), (b-.13, -12.13, .80), oxide)
    for i in range(2):
        solid("Verandah step", (-1.6, -12.75-.3*i, z-.1), (1.6, -12.42, -.115*(i+1)), cement)
    lamp("Open yard", (0, -12.9, 1.75), (0, -10, 1.1), 95, 12, 1.9, (1, .985, .945))

    # School gate and the wall it hangs in.
    for x in (11.7, 15.3):
        solid("Gate pillar", (x-.24, -22.15, z), (x+.24, -21.6, 2.05), upper)
        solid("Gate pillar cap", (x-.31, -22.2, 2.05), (x+.31, -21.53, 2.16), oxide)
    for x0, x1 in ((11.98, 13.47), (13.53, 15.02)):
        solid("Gate leaf", (x0, -21.86, z+.1), (x1, -21.82, 1.2), iron)
        solid("Gate rail", (x0, -21.83, 1.62), (x1, -21.77, 1.68), iron)
        for i in range(8):
            solid("Gate bar", (x0+.02+i*.2, -21.82, z+.1), (x0+.05+i*.2, -21.78, 1.84 if i % 2 else 1.74), iron)

    # ---------- wiring, fans and tubes ----------
    mount("East conduit", "east", 0, 3.16, 19.9, .024, .024, jamb)
    mount("West conduit", "west", 0, 3.72, 19.9, .024, .024, jamb)

    def switchboard(side, along, height, top):
        mount("Switchboard", side, along, height, .44, .34, .05, wood, bevel=.008)
        mount("Switchboard face", side, along, height, .40, .30, .008, bakelite, .05)
        for i in range(4):
            for level in (.075, -.025):
                mount("Switch", side, along-.13+i*.075, height+level, .044, .064, .016, plastic, .058, bevel=.004)
        mount("Socket", side, along+.14, height-.085, .075, .075, .014, plastic, .058, bevel=.004)
        mount("Fan regulator", side, along-.10, height-.115, .06, .05, .03, plastic, .058, bevel=.01)
        for shift in (-.09, .02):
            mount("Switchboard conduit", side, along+shift, (height+.17+top)/2, .022, top-height-.17, .022, jamb)

    switchboard("rear", -1.62, 1.52, 3.72)
    switchboard("east", -8.55, 1.52, 3.16)
    mount("Rear conduit", "rear", -3.0, 3.72, 7.9, .024, .024, jamb)
    slack = []
    for y in BEAMS:
        block("Beam conduit", (-6.99, y+.16, 4.24), (6.99, y+.18, 4.262), jamb)
        mount("Junction box", "east", y+.26, 3.16, .11, .11, .05, bakelite, bevel=.006)
        slack.append(((6.97, y+.26, 3.2), (6.8, y+.18, 4.25), .03))
    cuts = (-9.8, -6.1, -3.1, 0, 3.1, 6.1, 9.8)
    slack += [((-6.965, a, 3.60+.03*(i % 2)), (-6.965, b, 3.60+.03*((i+1) % 2)), .07+.035*(i % 3)) for i, (a, b) in enumerate(zip(cuts, cuts[1:]))]
    slack += [((6.97, 1.2, 3.15), (6.97, 4.2, 3.15), .22), ((-1.7, -9.97, 3.7), (.2, -9.97, 3.25), .12)]

    fan = kit.load("ceiling_fan")
    motor, blades = simplify(fan["ceiling_fan"], 620), simplify(fan["ceiling_fan_blades"], 560)
    for i, y in enumerate(BAYS):
        for x in (-3.5, 3.5):
            yaw, spinning = rng.uniform(0, 2), {(-3.5, 1): "fan-rear", (3.5, 2): "fan-front"}.get((x, i))
            prop("Fan motor", motor, (x, y, 3.441), (.32, .32, .791), yaw, group="fixtures")
            prop("Fan blades", blades, (x, y, 3.55), (1.5, 1.5, .076), yaw, group=spinning or "fixtures")
            turned("Fan rod", (x, y, 4.32), .012, .012, .27, iron, 8)
            turned("Fan canopy", (x, y, 4.41), .035, .075, .08, iron, 12)
            near = min(BEAMS, key=lambda beam: abs(beam-y))
            slack.append(((x, y+(.05 if near > y else -.05), 4.40), (x, near+(-.17 if near > y else .19), 4.25), .10))
    wire = kit.part(kit.wires(slack, .0065, cable), "fixtures")
    wire.name = "Slack cables"
    for y in BEAMS:
        for x in (-3.15, 3.15):
            lit = x > 0 and y != BEAMS[1]
            block("Tube batten", (x-.62, y-.032, 4.135), (x+.62, y+.032, 4.18), plastic)
            turned("Tube", (x, y, 4.112), .0145, .0145, 1.17, tube_on if lit else tube_off, 8, "x")
            for end in (-.6, .6):
                block("Tube holder", (x+end-.016, y-.022, 4.092), (x+end+.016, y+.022, 4.137), plastic)
            if lit:
                lamp("Tube light", (x, y, 4.09), (x, y, 0), 16, 1.15, .06, (.90, .96, 1))

    # ---------- board, dais and clock ----------
    block("Dais", (-3, 7.945, -.008), (3.8, 9.995, .15), oxide)
    block("Dais nosing", (-3, 7.93, .123), (3.8, 7.96, .151), sill)
    obstacles.append((.4, 8.97, 6.8, 2.05))
    mount("Blackboard", "front", 0, 2.305, 5.46, 1.91, .068, wood)
    sheet("Chalk instructions", printed("board")[0], (0, 9.929, 2.323), (1, 0, 0), (0, 0, 1), 5.32, 1.807)
    mount("Chalk ledge", "front", 0, 1.375, 5.48, .06, .19, wood)
    mount("Duster", "front", 1.63, 1.428, .17, .046, .09, felt, .07, bevel=.008)
    for x, turn in ((1.36, .2), (-.8, 1.4), (-1.93, .5)):
        block("Chalk", (x, 9.86, 1.405), (x+.05, 9.871, 1.416), pages)
    clock = model("wall_clock", {"wall_clock"})
    # The dial cannot be seen through its glass in the exporter's visibility pass.
    form = bmesh.new()
    form.from_mesh(clock[0])
    bmesh.ops.delete(form, geom=[face for face in form.faces if "glass" in clock[0].materials[face.material_index].name], context="FACES")
    form.to_mesh(clock[0])
    form.free()
    prop("Wall clock", clock, (0, 9.9605, 3.43), (.46, .079, .46), limit=1500, group="fixtures")
    for length, angle, width in ((.096, 268, .011), (.14, 336, .008)):
        x, h = math.sin(math.radians(angle))*length/2, math.cos(math.radians(angle))*length/2
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        sheet("Clock hand", cable, (x, 9.918, 3.66+h), (c, 0, -s), (s, 0, c), width, length, group="fixtures")

    # ---------- notices ----------
    pin("honesty", "front", -3.95, 3.66, 3.1, .45)
    pin("effort", "front", 3.95, 3.66, 3.1, .45)
    mount("Notice board", "east", 6.7, 1.86, 2.3, 1.22, .03, wood)
    mount("Notice board felt", "east", 6.7, 1.86, 2.2, 1.12, .004, felt, .03)
    for key, along, height, w, h, tilt in (("duty", 5.98, 1.87, .50, .707, .02), ("rolls", 6.58, 1.84, .50, .707, -.025), ("timetable", 7.32, 1.98, .76, .57, .012)):
        pin(key, "east", along, height, w, h, .038, tilt)
    pin("rules", "east", 2.4, 1.86, .80, .771, tilt=-.012)
    pin("quiet", "east", 1.2, 2.45, 1.15, .312, tilt=.01)
    pin("rolls", "east", -4.0, 1.75, .42, .594, tilt=.03)
    for along, w, h in ((-.6, .5, .64), (-1.45, .56, .72), (-2.32, .5, .64)):  # portraits, covered for the exam
        mount("Frame", "east", along, 2.42, w, h, .035, wood, bevel=.006)
        mount("Brown paper", "east", along, 2.42, w-.07, h-.07, .004, kraft, .035)
    for along, height in ((-3.05, 2.46), (3.9, 2.1), (4.25, 2.1)):  # where a frame and two charts used to hang
        mount("Nail", "east", along, height, .012, .012, .03, cable)
    pin("plan", "porch", -1.45, 1.61, .57, .697, tilt=-.026)
    pin("room", "porch", 0, 2.6, 1.0, .315, out=.04)
    pin("bags", "porch", 2.75, 1.42, .90, .24)
    pin("duty", "porch", -2.25, 1.60, .49, .693, tilt=.02)
    pin("toilet", "porch", -5.4, 2.07, .60, .24, painted=True)
    pin("rolls", "porch", 1.5, 1.66, .49, .693, tilt=.03)

    # ---------- steel almirahs, drinking water and other old stock ----------
    olive = scan("Olive almirah paint", "rusty_metal_sheet", (.17, .20, .145), tile=1.8, dirt=.35)
    grey = scan("Grey almirah paint", "rusty_metal_sheet", (.25, .28, .30), tile=1.8, dirt=.35)

    def almirah(along, paint):
        mount("Almirah", "east", along, .99, .90, 1.82, .45, paint, .02, bevel=.008)
        mount("Almirah top", "east", along, 1.92, .93, .05, .49, paint)
        for side in (-1, 1):
            mount("Almirah door", "east", along+side*.223, .99, .43, 1.74, .016, paint, .47, bevel=.004)
            for height, tall in ((1.42, .74), (.51, .64)):
                mount("Almirah panel", "east", along+side*.223, height, .33, tall, .005, paint, .486, bevel=.002)
            for height in (.35, 1.0, 1.65):
                mount("Almirah hinge", "east", along+side*.443, height, .018, .09, .012, steel, .484)
            for out in (.05, .41):
                mount("Almirah foot", "east", along+side*.41, .04, .05, .08, .05, cable, out)
        mount("Almirah handle", "east", along+.075, 1.02, .022, .15, .03, brass, .49, bevel=.004)
        obstacles.append((6.75, along, .52, .95))

    almirah(-6.0, olive)
    almirah(-6.98, grey)
    pin("room", "east", -6.0, 1.52, .30, .095, out=.496)
    twine = kit.surface("Cotton twine", tint=(.55, .48, .36), rough=.95, dirt=.2)
    for i, (y, w, h) in enumerate(((-5.8, .36, .20), (-6.22, .33, .27), (-6.8, .40, .16), (-7.2, .32, .24))):  # tied answer bundles
        block("Answer bundle", (6.62, y-w/2, 1.946), (6.9, y+w/2, 1.946+h), kraft if i % 2 else pages, "fixtures", .012)
        block("Twine", (6.615, y-.006, 1.945), (6.905, y+.006, 1.949+h), twine)

    drum = (5.75, 9.42)
    for dx in (-.24, .24):
        for dy in (-.24, .24):
            block("Drum stand leg", (drum[0]+dx-.016, drum[1]+dy-.016, 0), (drum[0]+dx+.016, drum[1]+dy+.016, .60), iron)
    for level in (.18, .585):
        block("Drum stand shelf", (drum[0]-.27, drum[1]-.27, level), (drum[0]+.27, drum[1]+.27, level+.022), iron)
    turned("Water drum", (*drum, .93), .255, .255, .64, steel, 28)
    for level in (.64, .80, 1.06, 1.235):
        turned("Drum hoop", (*drum, level), .263, .263, .018, steel, 28)
    turned("Drum lid", (*drum, 1.268), .275, .262, .035, steel, 28)
    turned("Lid knob", (*drum, 1.30), .02, .026, .035, bakelite, 10)
    turned("Tap", (drum[0], drum[1]-.30, .70), .014, .014, .10, brass, 8, "y")
    turned("Tap spout", (drum[0], drum[1]-.345, .672), .010, .013, .055, brass, 8)
    block("Tap lever", (drum[0]-.03, drum[1]-.335, .716), (drum[0]+.03, drum[1]-.323, .724), brass)
    turned("Drip bucket", (drum[0], drum[1]-.35, .14), .115, .15, .27, bucket, 20)
    turned("Steel tumbler", (drum[0]+.17, drum[1]-.2, 1.335), .028, .036, .10, steel, 14)
    obstacles.append((5.75, 9.32, .66, .84))
    pin("water", "front", 5.75, 1.78, .90, .334)

    teacher = model("wooden_table_02")
    prop("Invigilator's table", teacher, (.38, 8.62, .15), (1.92, .72, .77), -.025)
    old_chair = model("painted_wooden_chair_01")
    for material in old_chair[0].materials:
        Coat(material).over(1, (.62, .42, .28), "MULTIPLY")
    prop("Invigilator's chair", old_chair, (.47, 9.28, .15), (.46, .5, .92), math.pi+.07, 1500)
    block("Attendance register", (-.18, 8.55, .921), (.10, 8.77, .946), pages, "furniture", .003)
    block("Register cloth cover", (-.19, 8.54, .946), (.11, 8.78, .951), felt, "furniture")
    pad = model("office_notepads", {"office_notepads_yellow_pad"})
    prop("Invigilator's tally pad", pad, (-.41, 8.59, .919), (.12, .17, .012), .18, 450, group="fixtures")
    for i in range(3):
        block("Sealed question packet", (.62-.01*i, 8.44+.012*i, .921+.05*i), (.98-.012*i, 8.70+.01*i, .97+.05*i), kraft, "furniture", .006)
    turned("Bell", (1.12, 8.72, .955), .052, .022, .07, brass, 18, group="furniture")
    turned("Bell handle", (1.12, 8.72, 1.02), .010, .014, .07, wood, 8, group="furniture")
    block("Tin trunk", (-1.95, 8.98, .15), (-1.10, 9.46, .55), trunk, "furniture", .01)
    block("Tin trunk lid", (-1.965, 8.965, .55), (-1.085, 9.475, .60), trunk, "furniture", .012)
    block("Trunk hasp", (-1.56, 8.95, .47), (-1.49, 8.967, .585), brass, "furniture")
    prop("Waste bin", model("metal_trash_can"), (-3.45, 9.55, 0), (.34, .34, .42), .4, 700)
    obstacles.append((-3.45, 9.55, .36, .36))
    prop("Ladder", model("wooden_ladder"), (-6.62, -9.72, 0), (.5, .42, 2.6), .12, 500)
    obstacles.append((-6.62, -9.7, .55, .5))

    # ---------- chairs: bent steel tube with a plywood seat, as government schools buy them ----------
    frame = scan("Chair frame paint", "green_metal_rust", (.07, .085, .08), tile=.7, dirt=.25)
    coat = Coat(frame)
    coat.over(coat.times(coat.ramp(coat.noise((22, 22, 12), 6), .57, .62), .9), (.26, .13, .07))
    plies = []
    for i, tint in enumerate(((.42, .27, .145), (.35, .20, .10), (.47, .33, .20), (.30, .155, .075))):
        ply = scan(f"Chair plywood {i}", "plywood", tint, tile=.32, dirt=.2)
        coat = Coat(ply)
        coat.over(coat.times(coat.ramp(coat.noise((9, 9, 9), 7), .50, .63), .55), (.20, .125, .07))
        coat.over(coat.times(coat.ramp(coat.noise((70, 5, 40), 4), .62, .68), .6), (.60, .47, .33))
        plies.append(ply)
    paths = []
    for x in (-.178, .178):
        paths += [[(x*1.1, .20, 0), (x, .172, .43), (x, .150, .448), (x, -.155, .448), (x, -.182, .470), (x, -.238, .87)],
                  [(x, -.10, .445), (x*1.12, -.245, 0)], [(x*1.06, .188, .17), (x*1.08, -.19, .17)]]
    paths += [[(-.178, y, h), (.178, y, h)] for y, h in ((.13, .447), (-.15, .447), (-.196, .23))]
    chair_frame = tubes("Chair frame", paths, .0115, frame)
    form = bmesh.new()
    rows = [[form.verts.new((x, y, h)) for y, h in ((.195, .456), (.195, .468), (.06, .464), (-.10, .463), (-.175, .470), (-.175, .458))] for x in (-.195, -.06, .06, .195)]
    for a, b in zip(rows, rows[1:]):
        for i in range(6):
            form.faces.new((a[i], b[i], b[(i+1) % 6], a[(i+1) % 6]))
    form.faces.new(rows[0][::-1])
    form.faces.new(rows[-1])
    rails = []
    for x in (-.20, -.13, -.045, .045, .13, .20):
        bow = -.028*(1-(x/.2)**2)
        rails.append([form.verts.new((x, y+bow, h)) for y, h in ((-.194, .69), (-.217, .86), (-.206, .861), (-.183, .691))])
    for a, b in zip(rails, rails[1:]):
        for i in range(4):
            form.faces.new((a[i], a[(i+1) % 4], b[(i+1) % 4], b[i]))
    form.faces.new(rails[0])
    form.faces.new(rails[-1][::-1])
    bmesh.ops.recalc_face_normals(form, faces=form.faces)
    boards = []
    for ply in plies:
        data = bpy.data.meshes.new("Chair boards")
        form.to_mesh(data)
        data.materials.append(ply)
        boards.append(data)
    form.free()

    numbers, coat = printed("numbers")
    coat.over(coat.times(coat.ramp(coat.noise((38, 38, 38), 7), .60, .64), .85), (.30, .20, .11))
    booklet, _ = printed("booklet")

    def number(index, centre, right, up, width, height):
        column, row = (index-1) % 6, (index-1) // 6
        sheet(f"Seat number {index:02d}", numbers, centre, right, up, width, height,
              strip((column+.02)/6, (column+.98)/6, (6-row+.02)/7, (6-row+.98)/7))

    def chair(x, y, yaw=0, floor_z=0, seat=None, wood_kind=0):
        place(chair_frame, (x, y, floor_z), yaw, "furniture").name = "Chair frame"
        place(boards[wood_kind], (x, y, floor_z), yaw, "fixtures" if seat == TARGET else "furniture").name = "Chair boards"
        if seat:
            c, s = math.cos(yaw), math.sin(yaw)
            dy = -.2375
            number(seat, (x-s*dy, y+c*dy, .775), (c, s, 0), (0, -.13, .9915), .11, .0715)

    for i in range(5):
        chair(6.35+.004*i, -9.42-.035*i+.09, 1.57+rng.uniform(-.03, .03), .088*i, wood_kind=i % 4)
    obstacles.append((6.3, -9.4, .6, .6))

    # ---------- the grid ----------
    desk = simplify(model("SchoolDesk_01"), 1050)
    desks = []
    for tint, grime in (((.95, .86, .72), .5), ((.72, .62, .50), .65), ((1.05, .98, .86), .4), ((.62, .56, .49), .7), ((.90, .74, .55), .55), ((.80, .78, .74), .6)):
        mesh = desk[0].copy()
        for slot, material in enumerate(mesh.materials):
            mesh.materials[slot] = material = material.copy()
            coat = Coat(material)
            top = coat.ramp(coat.z, .745, .755)
            grain = coat.photo("plywood", .34, tuple(base * channel for base, channel in zip((.27, .165, .085), tint)))
            coat.over(top, tuple(1.15*c for c in tint), "MULTIPLY")
            coat.over(coat.times(top, .68), grain)
            scratches = coat.ramp(coat.noise((7, 145, 3), 3), .68, .78)
            coat.over(coat.times(top, scratches, .62), (.48, .37, .24))
            coat.over(coat.times(top, coat.ramp(coat.noise((3.1, 3.1, 3), 7), .44, .66), grime), (.42, .32, .23), "MULTIPLY")
            coat.over(coat.times(top, coat.ramp(coat.noise((4, 95, 4), 4), .70, .76), .3), (.55, .44, .32))
            coat.over(coat.times(top, coat.ramp(coat.noise((21, 21, 21), 3), .745, .76), .85), (.02, .025, .07))
        desks.append((mesh, desk[1]))
    for row, y in enumerate(ROWS):
        for column, x in enumerate(COLUMNS):
            index = row*6 + column + 1
            yaw = 0 if index == TARGET else rng.uniform(-.012, .012)
            c, s = math.cos(yaw), math.sin(yaw)
            on_desk = lambda u, v, h: (x+u*c-v*s, y+u*s+v*c, h)
            prop(f"Exam desk {index:02d}", desks[(index*5 + row) % 6], (x, y, 0), (.69, .52, .78), yaw, group="fixtures" if index == TARGET else "furniture")
            number(index, on_desk(-.225, .165, .7815), (c, s, 0), (-s, c, 0), .175, .114)
            turn = yaw + rng.uniform(-.015, .015)
            paper = kit.part(kit.box("Answer booklet", (-.105, -.1485, 0), (.105, .1485, .005), pages), "furniture")
            paper.location, paper.rotation_euler = on_desk(.06, -.03, .7806), (0, 0, turn)
            sheet("Answer booklet cover", booklet, on_desk(.06, -.03, .7865), (math.cos(turn), math.sin(turn), 0), (-math.sin(turn), math.cos(turn), 0), .208, .295)
            crooked = {TARGET: -.16, 34: .21}.get(index, 0)
            cx, cy = x + rng.uniform(-.012, .012) + crooked*.2, y - .605 - abs(crooked)*.15
            chair(cx, cy, crooked + rng.uniform(-.02, .02), seat=index, wood_kind=rng.randrange(4))
            obstacles.extend(((x, y, .72, .555), (cx, cy, .46+abs(crooked)*.28, .53+abs(crooked)*.2)))

    # ---------- what the students left ----------
    for x, y, turn in ((.62, -8.35, .5), (-2.2, -5.95, 2.1), (2.25, -1.65, 1.1), (-4.25, 2.75, .3), (.55, 5.25, 2.6), (4.4, 5.2, 1.7), (-.5, -3.75, .9), (4.1, -8.6, 2.9), (-5.9, 7.7, .7), (.3, .75, 1.3), (-.55, -6.7, 2.3), (2.0, 3.0, .2)):
        plain = rng.random() < .5
        sheet("Dropped paper", pages if plain else booklet, (x, y, .004), (math.cos(turn), math.sin(turn), 0), (-math.sin(turn), math.cos(turn), 0), .21, .297)
    bag_models = [kit.model("backpack-black"), kit.model("backpack-grey")]
    bags = [simplify(asset, limit) for asset, limit in zip(bag_models, (750, 850))]
    near_bags = [simplify(asset, 1800) for asset in bag_models]
    for index, x in enumerate((-6.3, -5.7, -4.55, -3.95, -3.27, 2.57, 3.18, 3.82, 4.46, 5.2)):
        width, depth = rng.uniform(.36, .46), rng.uniform(.28, .38)
        y = -10.24 - depth/2 - rng.uniform(.03, .1)
        models = near_bags if index in (2, 3, 4) else bags
        prop("Left backpack", models[index % 2], (x, y, 0), (width, depth, rng.uniform(.36, .52)),
             rng.uniform(-.5, .5), group="fixtures")
        obstacles.append((x, y, width+.07, depth+.10))
    outline = [(-.028, -.125), (0, -.137), (.028, -.125), (.031, -.04), (.043, .05), (.040, .10), (.018, .132), (-.012, .135), (-.034, .11), (-.040, .05), (-.030, -.04)]
    for index, (x, y) in enumerate(((-1.32, -10.42), (-1.62, -10.47), (-1.98, -10.40), (1.28, -10.44), (1.62, -10.38), (1.95, -10.50), (-2.4, -10.55))):
        rubber = kit.surface(f"Rubber slipper {index}", tint=((.05, .11, .22), (.30, .28, .25), (.22, .05, .04), (.035, .035, .04))[index % 4], rough=.8, dirt=.45)
        turn = math.pi + rng.uniform(-.35, .35)
        for side in (-1, 1):
            n = len(outline)
            sole = kit.mesh("Slipper sole", [(a*side, b, h) for h in (0, .016) for a, b in outline],
                            [tuple(range(n, 2*n))[::side], *(((i, (i+1) % n, n+(i+1) % n, n+i))[::side] for i in range(n))], rubber)
            strap = place(tubes("Slipper strap", [[(-.036, .02, .014), (-.02, .06, .042), (0, .098, .016)], [(.036, .02, .014), (.02, .06, .042), (0, .098, .016)]], .005, rubber, 0))
            spread, own = side*rng.uniform(.05, .07), turn + rng.uniform(-.2, .2)
            for obj in (kit.part(sole, "fixtures"), strap):
                obj.location = (x + spread*math.cos(turn), y + spread*math.sin(turn) + rng.uniform(-.01, .01), .003)
                obj.rotation_euler.z = own
    check_routes(obstacles)
    bpy.context.view_layer.update()
    graph, totals = bpy.context.evaluated_depsgraph_get(), {}
    for obj in scene.objects:
        if obj.type in ("MESH", "CURVE"):
            mesh = obj.evaluated_get(graph).to_mesh()
            mesh.calc_loop_triangles()
            totals[obj["place_part"]] = totals.get(obj["place_part"], 0) + len(mesh.loop_triangles)
            obj.evaluated_get(graph).to_mesh_clear()
    print("SCENE TRIS", totals, sum(totals.values()), flush=True)
    kit.finish("hall", WALK, obstacles, SPAWN, EXIT, {"top": [.68, .73, .81], "horizon": [.84, .86, .88]}, chapter="07")


if __name__ == "__main__":
    if "--signs" in sys.argv:
        render_notices()
    elif "--yard" in sys.argv:
        paint_yard()
    else:
        build()
