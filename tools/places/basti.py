"""Kabir's basti lane and one-room PG, chapters 01 and 07.

Draw the signs, study notes and cloth prints once with python tools/places/basti.py --signs.
Build, look and bake through tools/place.py. Needs the Fab pack "Slum Alley" in KARM_ASSETS/slum.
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
PRINTS = ASSETS / "places" / "basti-signs"
VIEWS = {
    "lane": ((-10.9, -.35, 1.6), (0, .15, 1.75), 25),
    "bend": ((2.0, -.75, 1.6), (2.75, 9, 2.0), 24),
    "door": ((-1.75, -.85, 1.6), (.12, 3.2, 1.25), 22),
    "room": ((.3, 1.72, 1.68), (-1.05, 4.5, .72), 17),
    "desk": ((-.95, 2.85, 1.55), (.42, 4.55, 1.0), 24),
    "taps": ((-.9, .75, 1.6), (4.1, -.35, 1.1), 24),
    "back": ((2.2, .35, 1.6), (-6, .1, 2.0), 22),
}

NIGHT = os.environ.get("BASTI") == "night"  # the same place at two in the morning, saved as basti-night: chapter 07's study
if NIGHT:
    VIEWS = {f"night-{name}": VIEWS[name] for name in ("room", "desk", "lane")}

HAND = "font-family:K;color:#1c2f66;padding:46px 40px;line-height:1.32;font-size:44px"
RULED = "background:linear-gradient(90deg,transparent 88px,#d98b8b 88px 91px,transparent 91px),repeating-linear-gradient(#f3eedd 0 55px,#a9bdd0 55px 58px)"
WHITE = "background:#efeadc"
YELLOW = "background:#f2dc6a"


def note(body, back=RULED, more=""):
    return (640, 900, f'<div style="width:100vw;height:100vh;{back};{HAND};{more}">{body}</div>')


def red(text):
    return f'<span style="color:#b3231c">{text}</span>'


def calendar():
    days = [""] * 3 + list(range(1, 31))  # 1 April 2026 is a Wednesday
    cells = "".join(
        f'<div style="{"color:#b3231c;" if i % 7 == 0 else ""}{"border:9px solid #c22;border-radius:50%;" if d == 26 else ""}">{d}'
        f'{"<i>✕</i>" if d and d < 17 else ""}</div>' for i, d in enumerate(days))
    return (720, 1080, f'''<style>.g{{display:grid;grid-template-columns:repeat(7,1fr);font:700 50px H;text-align:center;color:#222;padding:0 20px;line-height:84px}}
    .g div{{position:relative;height:84px}}i{{position:absolute;left:0;right:0;top:0;color:#24408c;font:400 74px K}}</style>
    <div style="background:#f1ead8;width:100vw;height:100vh;text-align:center;color:#8c1414">
    <svg width=720 height=430><defs><linearGradient id=a x2=0 y2=1><stop stop-color="#e8703a"/><stop offset=1 stop-color="#f7d078"/></linearGradient></defs>
    <rect width=720 height=430 fill="url(#a)"/><circle cx=500 cy=190 r=62 fill="#fff0b0"/><rect y=290 width=720 height=140 fill="#4f7fa0"/>
    <path d="M0 290V200h50l20-70 20 70h40v-40l35-90 35 90v40h60l15-50 15 50h50v90z" fill="#8a3d2c"/>
    <path d="M0 290h340l40 20H0z" fill="#b98a5a"/><path d="M440 345q80 40 170 0l-20 38h-130z" fill="#3a2418"/>
    <path d="M430 320h140M400 372h250M90 350h220" stroke="#f7d9a0" stroke-width=5 /></svg>
    <div style="font:62px Y;margin-top:4px">गोमती साड़ी संसार</div><div style="font:700 28px H;color:#17336b">शादी · ब्याह · तीज-त्योहार</div>
    <div style="font:700 48px H;background:#8c1414;color:#ffe25a;margin:8px 0;padding-top:12px">अप्रैल 2026</div>
    <div class=g>{"".join(f"<b style='font-size:34px;color:#17336b'>{d}</b>" for d in ("रवि","सोम","मंगल","बुध","गुरु","शुक्र","शनि"))}{cells}</div></div>''')


def rangoli():
    petals = lambda n, r, w, color, off=0: "".join(
        f'<ellipse cx=500 cy={500 - r} rx={w} ry={w * 2.1} fill="none" stroke="{color}" stroke-width=13 transform="rotate({360 * i / n + off} 500 500)"/>' for i in range(n))
    dots = "".join(f'<circle cx=500 cy=52 r=13 fill="#fff" transform="rotate({15 * i} 500 500)"/>' for i in range(24))
    return (1000, 1000, f'<svg width=1000 height=1000 style="background:#000;filter:blur(2px)"><circle cx=500 cy=500 r=75 fill="#e39a17"/>'
            f'{petals(8, 170, 48, "#fff")}{petals(8, 170, 24, "#d6336c", 0)}{petals(16, 320, 42, "#e8842b")}<circle cx=500 cy=500 r=245 fill=none stroke="#fff" stroke-width=12 />'
            f'<circle cx=500 cy=500 r=415 fill=none stroke="#fff" stroke-width=15 />{dots}</svg>')


def sari(base, border, butti):
    return (1024, 1024, f'''<svg width=1024 height=1024><defs><pattern id=b width=86 height=86 patternUnits=userSpaceOnUse><path d="M43 18q18 18 0 42q-18-24 0-42z" fill="{butti}"/></pattern>
    <pattern id=z width=64 height=150 patternUnits=userSpaceOnUse><rect width=64 height=150 fill="{border}"/><path d="M0 40L32 8L64 40M0 142L32 110L64 142" stroke="{base}" stroke-width=9 fill=none /><circle cx=32 cy=76 r=17 fill="{base}"/><circle cx=32 cy=76 r=8 fill="{butti}"/></pattern></defs>
    <rect width=1024 height=1024 fill="{base}"/><rect width=1024 height=1024 fill="url(#b)"/><rect width=1024 height=150 fill="url(#z)"/><rect y=874 width=1024 height=150 fill="url(#z)" transform="translate(0 0)"/></svg>''')


def packets(seed):
    r = Random(seed)
    words = ("चटपटा", "मस्ती", "झकास", "टन टना", "मीठी", "ताज़ा", "फटाफट", "सुगंध")
    colors = (("#c4201d", "#ffe25a"), ("#17539c", "#fff"), ("#0d7a43", "#ffe25a"), ("#e39a17", "#8c1414"), ("#6a2580", "#ffd23c"), ("#d8d4c8", "#b01c1c"))
    cells = ""
    for _ in range(4):
        bg, fg = r.choice(colors)
        cells += "".join(f'<div style="background:linear-gradient(90deg,rgba(0,0,0,.35),transparent 18% 78%,rgba(0,0,0,.4)),{bg};color:{fg};border-top:7px dashed #ddd;border-bottom:4px solid #222;'
                         f'font:62px Y;display:grid;place-items:center;height:128px;width:256px"><span>{w}<br><b style="font:700 28px H">₹{r.choice((2, 5, 10))}</b></span></div>'
                         for w in [r.choice(words)] * 2)
    return (256, 1024, f'<div style="background:#222;text-align:center;line-height:.8">{cells}</div>')


def cover(bg, fg, title, small):
    return (560, 760, f'<div class="s v" style="background:linear-gradient(90deg,rgba(0,0,0,.35),transparent 6%),{bg};color:{fg};padding:50px 24px"><b style="font-size:36px">संजीवनी सीरीज़</b>'
            f'<span style="font:118px Y;line-height:1.1">{title}</span><b style="font-size:42px;background:{fg};color:{bg};padding:18px 20px 6px">{small}</b></div>')


def plate(number):
    return (420, 270, f'<div class="s v" style="background:#17407c;border:12px solid #e8e4d8;padding:12px"><b style="font-size:42px">शांति नगर बस्ती</b><b style="font-size:112px">{number}</b></div>')


def prints():
    """Every name, price and brand is invented."""
    table = "".join(f'<div style="border:3px solid #17336b;height:74px;background:{("#f6c9a8", "#cfe3b4", "#bcd6ea", "#f1e29a")[(i * 7 + i // 9) % 4]};font:700 30px H;padding:8px">{s}</div>'
                    for i, s in enumerate("H . . . . . . He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru".split()))
    return {
        "shop": (2048, 380, '<div class=s style="background:#f1c02a;padding:0 60px;border:14px solid #8c1414;color:#8c1414"><span style="font:176px Y;padding-top:28px">राम भरोसे किराना</span>'
                 '<b style="font-size:74px;text-align:center;color:#17336b;line-height:1.15">आटा · दाल · चावल<br>उधार कल मिलेगा</b></div>'),
        "pg": (1200, 480, '<div class="s v" style="background:#1f5d46;padding:26px;border:12px solid #e9dfc4"><span style="font:150px Y;color:#ffd23c">शिव कुटी PG</span>'
               '<b style="font-size:66px">सिर्फ़ पढ़ने वाले लड़कों के लिए</b><b style="font-size:46px;color:#e9dfc4">पानी सुबह 6 से 7 · किराया 1 तारीख़ तक</b></div>'),
        "tuition": (1200, 860, '<div class="s v" style="background:#e9dfc4;color:#17336b;border:20px solid #17336b;padding:44px"><span style="font:150px Y;color:#a51d1d">ज्योति ट्यूशन</span>'
                    '<b style="font-size:96px">गणित · विज्ञान</b><b style="font-size:70px">कक्षा 6 से 12 तक</b><b style="font-size:62px;background:#a51d1d;color:#fff;padding:26px 34px 12px">पहले पढ़ो, फ़ीस बाद में*</b></div>'),
        "fan": (1500, 860, '<div class="s v" style="background:#2c6f9c;color:#fff6d8;border:20px solid #fff6d8;padding:40px"><span style="font:92px Y">गर्मी भगाए, बिजली बचाए</span>'
                '<span style="font:230px Y;color:#ffd23c">पवनराज पंखे</span><b style="font-size:70px">घर घर की हवा</b></div>'),
        "clean": (1100, 420, '<div class="s v" style="background:#ded3bb;color:#a51d1d;padding:30px"><span style="font:130px Y">यहाँ कूड़ा न डालें</span><b style="font-size:64px;color:#17336b">आपका पड़ोसी देख रहा है</b></div>'),
        "bill-0": (600, 850, '<div class="s v" style="background:#f0df62;color:#7a1010;padding:30px"><b style="font-size:70px">कंप्यूटर कोर्स</b><b style="font-size:150px">₹499</b><span style="font:80px Y">3 महीने में एक्सपर्ट</span><b style="font-size:44px">TALLY · TYPING · DTP</b></div>'),
        "bill-1": (600, 850, '<div class="s v" style="background:#e8b9b0;color:#17336b;padding:30px"><span style="font:104px Y;line-height:1.1">कमरा किराये पर</span><b style="font-size:58px">1 कमरा, 1 खिड़की</b><b style="font-size:58px">आधा सूरज मुफ़्त</b></div>'),
        "bill-2": (600, 850, '<div class="s v" style="background:#dfe4dc;color:#0c6b3c;padding:30px"><b style="font-size:60px">मोहल्ला क्रिकेट कप</b><span style="font:140px Y;color:#a51d1d;line-height:1.1">रविवार<br>सुबह 7</span><b style="font-size:46px">इनाम: एक मुर्गा व ट्रॉफ़ी</b></div>'),
        **{f"plate-{i}": plate(n) for i, n in enumerate(("42/7", "42/9", "43/1", "41/6"))},
        "calendar": calendar(),
        "note-0": note(f'<b>{red("गति के समीकरण")}</b><br>v = u + at<br>s = ut + ½at²<br>v² = u² + 2as<br><br>{red("★ हर बार आता है")}<br>F = ma<br>p = mv<br>W = F·s cosθ<br>P = W / t'),
        "note-1": note(f'<b>{red("प्रकाशिकी")}</b><br>1/f = 1/v − 1/u<br>n = sin i / sin r<br><svg width=520 height=330 fill=none stroke="#1c2f66" stroke-width=5><path d="M0 165H520M260 20q50 145 0 290q-50-145 0-290M60 165V70M60 70H260L470 250M60 70L470 250M470 165V250"/></svg><br>m = v / u', WHITE),
        "note-2": note(f'<b>{red("मोल कॉन्सेप्ट")}</b><br>n = m / M<br>PV = nRT<br>M₁V₁ = M₂V₂<br>pH = −log[H⁺]<br>ΔG = ΔH − TΔS<br><br>R = 8.314<br>Nₐ = 6.022 × 10²³<br><br>{red("कल फिर से करो!!")}', YELLOW),
        "note-3": note(f'<b>{red("कोशिका")}</b><svg width=560 height=560 fill=none stroke="#1c2f66" stroke-width=5><ellipse cx=280 cy=270 rx=250 ry=200 /><ellipse cx=280 cy=270 rx=236 ry=186 /><circle cx=250 cy=260 r=75 fill="#e9b9c4"/><circle cx=262 cy=250 r=24 fill="#a33"/><ellipse cx=400 cy=200 rx=62 ry=28 /><path d="M350 200q12-20 24 0t24 0t24 0t24 0M110 330q40-30 80 0t80 20M390 330q30-24 60 0M380 350q36-24 70 0"/><path d="M300 230L430 60M420 200L500 100" stroke="#b3231c"/></svg>केन्द्रक · माइटोकॉन्ड्रिया<br>= पावरहाउस', WHITE),
        "note-4": note(f'<b>टाइम टेबल</b><br>4:30 उठना {red("(पक्का)")}<br>5 – 7 Physics<br>7 – 8 पानी भरना<br>9 – 4 कोचिंग<br>5 – 8 Chemistry<br>9 – 1 Biology<br>1 – 2 रोना {red("मना है")}<br><br><b>रोज़ 200 सवाल</b>', YELLOW),
        "note-5": (640, 900, f'<div style="width:100vw;height:100vh;{WHITE};color:#222;padding:44px;font:700 38px H"><div style="text-align:center;font-size:44px">मार्जिन कोचिंग सेंटर<br>MOCK TEST 11</div><hr><br>NAME: KABIR<br>PHYSICS &nbsp; 11 / 60<br>CHEMISTRY 13 / 60<br>BIOLOGY &nbsp; 14 / 60<div style="font:170px K;color:#c22;transform:rotate(-9deg);margin-top:40px;text-align:center">38<span style="font-size:90px">/180</span></div><div style="font:46px K;color:#c22">घर पर बात कराओ</div></div>'),
        "note-6": note(f'<b>{red("बिजली")}</b><br>V = IR<br>P = VI = I²R<br><svg width=520 height=280 fill=none stroke="#1c2f66" stroke-width=5><path d="M60 40H170l12-22 22 44 22-44 22 44 22-44 22 44 12-22H460V220H290M250 220H60V40M250 180V260M290 200V240"/></svg><br>R = R₁ + R₂<br>1/R = 1/R₁ + 1/R₂'),
        "note-7": note(f'<b style="font-size:92px;line-height:1.15">{red("इस बार<br>नहीं तो<br>कभी नहीं")}</b><br><br><span style="font-size:58px">— पापा को<br>फ़ोन रविवार को</span>', WHITE),
        "note-8": note(f'<b>{red("त्रिकोणमिति")}</b><br>sin²θ + cos²θ = 1<br>sin 2θ = 2 sinθ cosθ<br><svg width=520 height=260 fill=none stroke="#1c2f66" stroke-width=5><path d="M0 130H520M20 10V250M20 130Q80 0 140 130T260 130T380 130T500 130"/></svg><br>d/dx sin x = cos x<br>∫ cos x dx = sin x'),
        "note-9": note(f'<b>{red("हार्मोन")}</b><br>इंसुलिन → शर्करा ↓<br>ग्लूकागॉन → शर्करा ↑<br>थायरॉक्सिन → चयापचय<br>एड्रिनल → डर, भागो<br><br>{red("याद: इग्लू था एक")}<br><br>DNA → RNA → प्रोटीन', YELLOW),
        "table": (1300, 900, f'<div style="background:#efeadc;width:100vw;height:100vh;padding:30px"><b style="font:70px Y;color:#8c1414">आवर्त सारणी</b><div style="display:grid;grid-template-columns:repeat(8,1fr);gap:6px;color:#17336b">{table}</div></div>'),
        "page-0": note(f'<b>प्र. 41</b><br>m = 2 kg, v = 5 m/s<br>K = ½mv²<br>= ½ × 2 × 25<br>= 25 J ✓<br><br><b>प्र. 42</b><br>{red("?? फिर से देखो")}<br>T = 2π√(l/g)<br>= 2 × 3.14 × ...'),
        "page-1": note(f'<b>प्र. 43</b><br><svg width=460 height=230 fill=none stroke="#1c2f66" stroke-width=5><path d="M20 210H430L20 40zM190 110l60 25-22 52-60-25z"/></svg><br>N = mg cosθ<br>f = μN<br>a = g(sinθ − μcosθ)<br>{red("μ भूल जाता हूँ !!")}'),
        "book-0": cover("#17539c", "#ffe25a", "भौतिकी", "11000 सवाल"),
        "book-1": cover("#a51d1d", "#f3e6c4", "रसायन", "सूत्र संग्रह"),
        "book-2": cover("#1b7a4a", "#fff", "जीव विज्ञान", "चित्र सहित"),
        "book-3": cover("#e3a21c", "#5a1010", "पिछले 20 साल", "हल सहित"),
        "sari-0": sari("#8e1537", "#d9a32c", "#e2b64a"),
        "sari-1": sari("#0f6a62", "#c8362e", "#e8d9a0"),
        "sari-2": sari("#d98a1e", "#8a1f5c", "#f5e3b2"),
        "gamcha": (512, 1024, '<div style="width:512px;height:1024px;background:repeating-linear-gradient(90deg,rgba(176,28,34,.62) 0 34px,transparent 34px 68px),repeating-linear-gradient(rgba(176,28,34,.62) 0 34px,transparent 34px 68px),#efe6d4;border:solid #a5181c;border-width:60px 0"></div>'),
        "curtain": (1024, 1024, '<svg width=1024 height=1024><defs><pattern id=p width=128 height=128 patternUnits=userSpaceOnUse><path d="M64 14q34 30 0 78q-34-48 0-78zM64 34q14 16 0 38q-14-22 0-38z" fill="#b5402c" fill-rule=evenodd /><circle cx=64 cy=108 r=7 fill="#274b7a"/><circle cx=0 cy=64 r=9 fill="#274b7a"/><circle cx=128 cy=64 r=9 fill="#274b7a"/></pattern></defs><rect width=1024 height=1024 fill="#e6d5ae"/><rect width=1024 height=1024 fill="url(#p)"/><rect y=930 width=1024 height=94 fill="#b5402c"/></svg>'),
        "dhurrie": (1024, 1536, '<div style="width:1024px;height:1536px;background:repeating-linear-gradient(#7c2430 0 70px,#d8c49a 70px 88px,#27456b 88px 150px,#d8c49a 150px 168px,#a8622a 168px 214px,#d8c49a 214px 232px)"></div>'),
        "kurta": (512, 1024, '<svg width=512 height=1024><defs><pattern id=k width=22 height=64 patternUnits=userSpaceOnUse><rect width=22 height=64 fill="#8fa9bd"/><path d="M4 0V64" stroke="#d9e2e6" stroke-width=3 /><circle cx=14 cy=20 r=3 fill="#2f4f73"/></pattern></defs><rect width=512 height=1024 fill="url(#k)"/><path d="M228 0h56v340h-56z" fill="#6f8ba3" stroke="#2f4f73" stroke-width=6 /><path d="M200 0h112v26h-112z" fill="#5d7a93"/><g fill="#f0ead8"><circle cx=256 cy=80 r=10 /><circle cx=256 cy=170 r=10 /><circle cx=256 cy=260 r=10 /></g></svg>'),
        "stapu": (1000, 1000, '<svg width=1000 height=1000 style="background:#000;filter:blur(1.5px)" fill=none stroke="#e6e2d8" stroke-width=13 stroke-linecap=round><path d="M392 960L398 770L602 775L608 962zM398 770L400 590L598 586L602 775M250 588L748 584L752 400L246 406zM498 586L500 402M400 402L404 236L600 232L604 400M404 236q100 -190 196 -4"/>'
                  '<g style="font:110px K" fill="#e6e2d8" stroke=none text-anchor=middle><text x=500 y=905>1</text><text x=500 y=720>2</text><text x=372 y=535>3</text><text x=626 y=535>4</text><text x=500 y=355>5</text><text x=502 y=205 style="font-size:70px">घर</text></g></svg>'),
        "rangoli": rangoli(),
        **{f"packets-{i}": packets(40 + i) for i in range(4)},
    }


def draw():
    sys.path.insert(0, str(ROOT / "tools"))
    import coaching

    coaching.CSS += f"<style>@font-face{{font-family:K;src:url({coaching.FONT}/Kalam-Regular.ttf)}}</style>"
    coaching.SIGNS = prints()
    coaching.signs(PRINTS)


if sys.argv[1:] == ["--signs"]:
    draw()
    raise SystemExit


import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import place_kit as kit  # noqa: E402
from place_kit import BOX, box, load, mesh, part, put, surface, tris, vehicle, wires  # noqa: E402
from facades import Opening, Panel, masonry

kit.SIGNS = PRINTS
rng = Random(427)
scene = bpy.context.scene
SOUTH, NORTH, WEST, EAST = 0, math.pi, -math.pi / 2, math.pi / 2  # the way a wall's front looks
used, obstacles = {}, []


# ---------- materials ----------
def nodes_of(m):
    return m.node_tree, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def mapped(t, scale, shift=(0, 0, 0)):
    pos, at = t.nodes.new("ShaderNodeNewGeometry"), t.nodes.new("ShaderNodeMapping")
    at.inputs["Scale"].default_value, at.inputs["Location"].default_value = scale, shift
    t.links.new(pos.outputs["Position"], at.inputs["Vector"])
    return at.outputs[0]


def ramp(t, value, lo, hi, a=0, b=1):
    r = t.nodes.new("ShaderNodeMapRange")
    for i, v in enumerate((lo, hi, a, b), 1):
        r.inputs[i].default_value = v
    t.links.new(value, r.inputs[0])
    return r.outputs[0]


def add(t, a, b, how="ADD"):
    n = t.nodes.new("ShaderNodeMath")
    n.operation = how
    for i, v in enumerate((a, b)):
        t.links.new(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v)
    return n.outputs[0]


def blend(m, amount, color, how="MIX"):
    """Lay a colour over whatever already feeds the material."""
    t, bsdf = nodes_of(m)
    socket = bsdf.inputs["Base Color"]
    n = t.nodes.new("ShaderNodeMix")
    n.data_type, n.blend_type = "RGBA", how
    t.links.new(amount, n.inputs[0])
    if socket.links:
        t.links.new(socket.links[0].from_socket, n.inputs[6])
    else:
        n.inputs[6].default_value = socket.default_value
    if hasattr(color, "links"):
        t.links.new(color, n.inputs[7])
    else:
        n.inputs[7].default_value = (*color, 1)
    t.links.new(n.outputs[2], socket)


def noise(t, scale, detail=9, shift=(0, 0, 0)):
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = 1, detail, .62
    t.links.new(mapped(t, scale, shift), n.inputs["Vector"])
    return n.outputs[0]


def scan(t, folder, tile):
    n = t.nodes.new("ShaderNodeTexImage")
    n.projection, n.projection_blend = "BOX", .2
    n.image = bpy.data.images.load(str(kit.PH / folder / f"{folder}_Diffuse.jpg"), check_existing=True)
    t.links.new(mapped(t, (1 / tile,) * 3), n.inputs[0])
    return n.outputs[0]


def aged(name, tint, under="worn_plaster_wall", bare=.5, tile=2.4, gain=1.7, dirt=.42, damp=.9, base="painted_plaster_wall"):
    """Old paint: it peels to plaster or brick, most of all near the ground, and damp climbs the foot."""
    m = surface(name, base, tint, tile, gain=gain, dirt=dirt)
    t, _ = nodes_of(m)
    z = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(mapped(t, (1, 1, 1)), z.inputs[0])
    own = Random(name)  # every colour gets its own flake size, shape and spread
    shift = tuple(own.uniform(0, 40) for _ in range(3))
    size, tall = own.uniform(.7, 2.1), own.uniform(.6, 1.7)
    patch = add(t, noise(t, (size, size, size * tall), 10, shift), ramp(t, z.outputs[2], 0, .7, .1, 0))
    patch = add(t, patch, ramp(t, noise(t, (.33, .33, .45), 2, shift[::-1]), .36, .66, -.14, .065))  # whole stretches stay sound
    edge = .73 - bare * .2
    blend(m, ramp(t, patch, edge - .11, edge - .01, 0, own.uniform(.2, .4)), (.86, .82, .74))  # thin, chalky paint
    blend(m, ramp(t, patch, edge - .004, edge + own.uniform(.006, .05), 0, own.uniform(.75, 1)), scan(t, under, 1.15 if "brick" in under else 2.4))
    wet = add(t, ramp(t, z.outputs[2], .05, damp, .42, 0), ramp(t, noise(t, (1.1, 1.1, .5), 5), .35, .7, -.18, .2))
    blend(m, ramp(t, wet, .1, .3, 0, .62), (.2, .19, .13), "MULTIPLY")
    return m


def stencil(m, name, at, size, how="SCREEN", worn=.5):
    """Colour powder or paint straight on a floor, drawn on black."""
    t, _ = nodes_of(m)
    where = t.nodes.new("ShaderNodeMapping")
    where.inputs["Location"].default_value = (.5 - at[0] / size, .5 - at[1] / size, 0)
    where.inputs["Scale"].default_value = (1 / size,) * 3
    t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Position"], where.inputs["Vector"])
    image = t.nodes.new("ShaderNodeTexImage")
    image.image, image.extension = bpy.data.images.load(str(PRINTS / f"{name}.png")), "CLIP"
    t.links.new(where.outputs[0], image.inputs[0])
    blend(m, ramp(t, noise(t, (9, 9, 9)), .3, .62, .95, worn), image.outputs[0], how)


def print_cloth(name):
    m = surface(f"cloth {name}", rough=.95, dirt=0)
    t, bsdf = nodes_of(m)
    n = t.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(str(PRINTS / f"{name}.png"), check_existing=True)
    fade = t.nodes.new("ShaderNodeHueSaturation")
    fade.inputs["Saturation"].default_value, fade.inputs["Value"].default_value = .88, .8
    t.links.new(n.outputs[0], fade.inputs["Color"])
    t.links.new(fade.outputs[0], bsdf.inputs["Base Color"])
    return m


def glow(m, color, strength):
    _, bsdf = nodes_of(m)
    bsdf.inputs["Emission Color"].default_value, bsdf.inputs["Emission Strength"].default_value = (*color, 1), strength
    return m


BRICK = surface("brick", "red_brick_03", (.95, .84, .76), 1.15, gain=1.5, dirt=.5)
CEMENT = surface("cement", "worn_plaster_wall", (.78, .74, .68), 2.2, gain=1.1, dirt=.6)
SLAB = surface("slab", "dirty_concrete", (.78, .74, .67), 2, gain=1.2, dirt=.65)
METER_CONCRETE = masonry((.94, .89, .80), scan="dirty_concrete", tile=.8, weather=.28)
AQUA = aged("aqua limewash", (.36, .72, .82), "red_brick_03", .62)
PINK = aged("pink limewash", (.88, .5, .43), "worn_plaster_wall", .5)
OCHRE = aged("ochre limewash", (.95, .7, .3), "red_brick_03", .45)
GREEN = aged("green limewash", (.45, .66, .42), "worn_plaster_wall", .55)
LIME = aged("white limewash", (.9, .87, .78), "red_brick_03", .55)
INDIGO = aged("indigo limewash", (.32, .47, .74), "worn_plaster_wall", .5)
ROOM_HIGH = aged("room limewash", (.95, .92, .82), "worn_plaster_wall", .42, dirt=.4, damp=.1)
ROOM_LOW = aged("room oil paint", (.3, .56, .55), "worn_plaster_wall", .42, dirt=.45, damp=.55)
CEILING = aged("room ceiling", (.86, .83, .74), "dirty_concrete", .55, dirt=.35, damp=.1)
TEAL = surface("old teal enamel", "painted_plaster_wall", (.08, .3, .3), 1.2, rough=.5, dirt=.5, gain=1.2)
WOOD = surface("old wood", tint=(.23, .13, .07), rough=.6, dirt=.5)
IRON = surface("painted iron", tint=(.1, .09, .08), rough=.5, dirt=.4)
STEEL = surface("kitchen steel", tint=(.62, .61, .58), rough=.3, metal=.7, dirt=.15)
PAPER = surface("paper edge", tint=(.78, .72, .58), dirt=.2)
DARK = surface("unlit indoors", tint=(.03, .026, .022), dirt=0)
PANE = surface("dusty pane", tint=(.075, .085, .085), rough=.22, dirt=.3)
CYLINDER = surface("gas red", tint=(.5, .05, .035), rough=.45, dirt=.5)
LEAF = surface("tulsi leaf", tint=(.1, .21, .06), dirt=.2)
CLAY = surface("clay", "clay_plaster", (.72, .34, .2), 1, gain=1.3, dirt=.4)
MARIGOLD = surface("marigold", tint=(.85, .33, .02), rough=.95, dirt=.2)
SWAP = {"Mortar_Rough": BRICK, "Wall_Paint_Green": GREEN, "Wall_Paint_Pink": PINK, "Wall_Paint_Yellow": OCHRE,
        "Wall_Paint_White": LIME, "Wall_Paint_Blue": INDIGO, "Render_Grey": CEMENT, "Concrete_Cast_Boards": SLAB, "Glass_Window_Dusty": PANE,
        "Window_Dark": DARK, "Metal_Gas_Blue": CYLINDER}


# ---------- models ----------
def slum(name, limit=None, drop=(), swap=None):
    """One piece of the Fab pack at its own pivot, sharing materials, with textures a 6 GB card can hold."""
    key = (name, limit, drop, tuple(sorted((swap or {}).items(), key=lambda i: i[0])))
    if key in used:
        return used[key]
    had = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / "slum" / f"SM_F05_{name}.glb"))
    new = [o for o in bpy.data.objects if o not in had]
    o = next(o for o in new if o.type == "MESH")
    me = o.data
    me.transform(o.matrix_world)
    o.parent, o.matrix_world = None, Matrix()
    # its big hollow blocks are not Indian: without them the flat mortar behind carries a scan of real brick
    lost = {i for i, m in enumerate(me.materials) if any(word in m.name for word in (*drop, "Brick_Hollow_Clay"))}
    if lost:
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in lost], context="FACES")
        bm.to_mesh(me)
        bm.free()
    for i, m in enumerate(me.materials):
        base = m.name.split(".")[0].replace("MI_F05_", "")
        me.materials[i] = {**SWAP, **(swap or {})}.get(base) or used.setdefault("material " + base, m)
        if me.materials[i] == m:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image and max(n.image.size) > 512:
                    n.image.scale(512, 512)
                    n.image.pack()
    if limit and tris(o) > limit:
        o.modifiers.new("d", "DECIMATE").ratio = limit / tris(o)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier="d")
    for other in new:
        bpy.data.objects.remove(other)
    used[key] = (me, None)
    return used[key]


def scanned(name, limit=None):
    """The largest mesh of a Poly Haven or Quixel item."""
    if name not in used:
        parts = load(name)
        used[name] = max(parts.values(), key=lambda p: float(p[1][0] * p[1][1] * p[1][2]))
    return used[name]


def donated(name, height, limit):
    if name not in used:
        used[name] = kit.model(name, height=height, limit=limit)
    return used[name]


def place(item, group, at, yaw=0, scale=1, limit=None):
    return part(put(item, at, yaw, scale, limit), group)


def block(group, lo, hi, mat):
    return part(box("block", tuple(map(min, lo, hi)), tuple(map(max, lo, hi)), mat), group)


def stop(x0, x1, y0, y1):
    obstacles.append([round(v, 3) for v in ((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)])


def sheet(name, at, w, h, yaw=0, tilt=0, group="signs", flat=False):
    """A printed quad: on a wall that looks along yaw, or lying flat."""
    key = "print " + name
    if key not in used:
        used[key] = kit.sign_material(name)
        t, _ = nodes_of(used[key])
        next(n for n in t.nodes if n.type == "HUE_SAT").inputs["Value"].default_value = .74
    turn = Matrix.Rotation(yaw, 4, "Z") @ (Matrix() if flat else Matrix.Rotation(math.pi / 2, 4, "X")) @ Matrix.Rotation(tilt, 4, "Z")
    corners = [Vector(at) + turn @ Vector((x * w / 2, y * h / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return part(mesh(name, corners, [(0, 1, 2, 3)], used[key], uv=[(0, 0), (1, 0), (1, 1), (0, 1)]), group)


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


def drape(name, at, w, h, yaw, group, folds=5, depth=.035, tile=(1, 1), cols=19, rows=6, wave=0):
    """Cloth pegged along its top edge, with two sets of folds that never line up."""
    cols = max(cols, folds * 8 + 1)
    mat = used.get("cloth " + name) or used.setdefault("cloth " + name, print_cloth(name))
    turn, phase = Matrix.Rotation(yaw, 4, "Z"), rng.uniform(0, 6)
    points, uvs = [], []
    for j in range(rows):
        v = j / (rows - 1)
        points.append([Vector(at) + turn @ Vector((
            (i / (cols - 1) - .5) * w * (1 + .05 * v), depth * (.35 + .8 * v) * (math.sin(folds * 2 * math.pi * i / (cols - 1) + phase + .5 * v) + .6 * math.sin(folds * 3.3 * math.pi * i / (cols - 1) - 2 * phase + 1.1 * v)) + wave * v * v,
            -h * v * (1 + .025 * math.sin(phase + 5 * i / cols)) - .035 * abs(math.sin(3 * math.pi * i / (cols - 1))) * (1 - .6 * v))) for i in range(cols)])
        uvs.append([(i / (cols - 1) * tile[0], (1 - v) * tile[1]) for i in range(cols)])
    grid(points, mat, group, uvs)


def kurta(at, yaw, group):
    """A long cotton kurta pegged at the shoulders."""
    mat = used.get("cloth kurta") or used.setdefault("cloth kurta", print_cloth("kurta"))
    turn, phase = Matrix.Rotation(yaw, 4, "Z"), rng.uniform(0, 6)
    spot = lambda x, d: Vector(at) + turn @ Vector((x, (.02 + .05 * d) * math.sin(19 * x + phase + d) + .03 * math.sin(7 * x + 3 * d), -d))
    rows = [(0, .12), (.05, .23), (.2, .25), (.45, .25), (.7, .29), (.86, .31), (1.0, .33)]
    grid([[spot(k / 9 * half, d + .04 * (1 - abs(k) / 9) * (d == 0) + .02 * math.sin(k) * (d == 1)) for k in range(-9, 10)] for d, half in rows], mat, group,
         [[(.5 + k / 9 * .48, 1 - d) for k in range(-9, 10)] for d, _ in rows])
    for side in (-1, 1):
        line = [[spot(side * (a + (b - a) * k / 4), d - .1 * (1 - k / 4) * (d < .1)) for k in (range(5) if side > 0 else range(4, -1, -1))]
                for d, a, b in ((.03, .17, .24), (.2, .245, .34), (.38, .29, .4), (.55, .33, .45))]
        grid(line, mat, group, [[(.03 + .05 * k, .3) for k in range(5)]] * 4)


def lathe(profile, at, mat, group, n=14):
    """Turned pots, tumblers and bulbs."""
    verts = [(at[0] + r * math.cos(2 * math.pi * i / n), at[1] + r * math.sin(2 * math.pi * i / n), at[2] + z) for r, z in profile for i in range(n)]
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)]
    o = mesh("turned", verts, faces, mat)
    o.data.polygons.foreach_set("use_smooth", [True] * len(faces))
    return part(o, group)


def tumbler(x, y, z, group):
    lathe(((0, 0), (.028, 0), (.036, .1), (.033, .1), (.027, .012), (0, .012)), (x, y, z), STEEL, group, 12)


def book(kind, x, y, z, yaw, group, thick=.035, size=(.17, .235)):
    tints = ((.09, .3, .55), (.5, .1, .1), (.09, .42, .24), (.72, .48, .1))
    skin = used.get(f"skin {kind}") or used.setdefault(f"skin {kind}", surface(f"skin {kind}", tint=tints[kind], rough=.5, dirt=.2))
    for lo, hi, mat in (((-.5, -.5, 0), (.5, .5, .002), skin), ((-.47, -.48, .002), (.48, .48, thick - .002), PAPER),
                        ((-.5, -.5, thick - .002), (.5, .5, thick), skin), ((-.5, -.5, .002), (-.47, .5, thick - .002), skin)):
        o = block(group, (lo[0] * size[0], lo[1] * size[1], lo[2]), (hi[0] * size[0], hi[1] * size[1], hi[2]), mat)
        o.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z"))
    sheet(f"book-{kind}", (x, y, z + thick + .0015), *size, yaw=yaw, flat=True)
    return z + thick + .001


def lamp(kind, name, at, color, energy, size, aim=None):
    data = bpy.data.lights.new(name, kind)
    data.color, data.energy = color, energy
    if kind == "AREA":
        data.size = size
    else:
        setattr(data, "angle" if kind == "SUN" else "shadow_soft_size", size)
    o = bpy.data.objects.new(name, data)
    o.location = at
    if aim is not None:
        o.rotation_euler = Vector(aim).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)
    return o


def top(obj, x, y):
    """Height of the first surface under a point, so things rest instead of floating."""
    bpy.context.view_layer.update()
    back = obj.matrix_world.inverted()
    hit, at, *_ = obj.ray_cast(back @ Vector((x, y, 5)), back.to_3x3() @ Vector((0, 0, -1)))
    if not hit:
        raise ValueError(f"nothing under {x}, {y}")
    return (obj.matrix_world @ at).z


# ---------- ground: flat quads only ----------
def floor(x0, x1, y0, y1, z, mat, step=3.4):
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    for i in range(nx):
        for j in range(ny):
            a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            c, d = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            part(mesh("floor", [(a, c, z), (b, c, z), (b, d, z), (a, d, z)], [(0, 1, 2, 3)], mat), "ground")


LANE = surface("lane concrete", "concrete_floor_damaged_01", (1, .9, .76), 2.3, gain=3.0, dirt=.3)
t, bsdf = nodes_of(LANE)
patches = noise(t, (.55, .8, 1), 8)
blend(LANE, ramp(t, patches, .55, .6, 0, .85), scan(t, "clay_plaster", 1.1))  # earth trodden over the concrete
blend(LANE, ramp(t, noise(t, (1.3, 1.3, 1), 3), .5, .56, 0, .45), (.42, .4, .38), "MULTIPLY")  # newer repairs
pool = noise(t, (.8, 1.1, 1), 2)
blend(LANE, ramp(t, pool, .55, .64, 0, .6), (.36, .32, .27), "MULTIPLY")  # damp earth
blend(LANE, ramp(t, pool, .634, .652, 0, .92), (.045, .058, .078))  # standing water: dark, and bluer than earth, which is how the game finds it
rough = bsdf.inputs["Roughness"]
shine = t.nodes.new("ShaderNodeMix")
t.links.new(ramp(t, pool, .635, .65), shine.inputs[0])
t.links.new(rough.links[0].from_socket, shine.inputs[2])
shine.inputs[3].default_value = .03
t.links.new(shine.outputs[0], rough)
stencil(LANE, "rangoli", (.08, .82), .95)
stencil(LANE, "stapu", (2.55, 3.35), 2.7, worn=.35)

SLUDGE = surface("drain water", tint=(.045, .05, .035), rough=.08, dirt=.2)
RED_FLOOR = surface("red oxide floor", "concrete_floor_worn_001", (.62, .2, .13), 2.2, gain=2.9, dirt=.25)
t, _ = nodes_of(RED_FLOOR)
blend(RED_FLOOR, ramp(t, noise(t, (1.3, 1.3, 1)), .54, .6, 0, .8), scan(t, "dirty_concrete", 2))  # worn through where people walk
floor(-17.4, 4.12, -1.1, 1.4, 0, LANE)
floor(1, 4.12, 1.4, 9.1, 0, LANE)
floor(-2.96, 1, 1.4, 4.96, .004, RED_FLOOR)
for x0, x1, y0, y1 in ((-17.4, 4.4, -1.4, -1.1), (4.12, 4.4, -1.1, 9.1)):  # open drain
    floor(x0, x1, y0, y1, -.2, SLUDGE)
for i in range(-1, 24):
    x = -16.9 + i * .9
    block("lane", (x, -1.115, -.2), (x + .86, -1.06, rng.uniform(.0, .025)), SLAB)
    if i % 5 not in (2, 3):
        block("lane", (x + .02, -1.4, -.055), (x + .8 + rng.uniform(-.1, .06), -1.09, rng.uniform(.004, .02)), SLAB)
for i in range(12):
    y = -1 + i * .9
    block("lane", (4.08, y, -.2), (4.13, y + .87, rng.uniform(0, .025)), SLAB)
    if i % 4 != 2 or i > 8:
        block("lane", (4.11, y + .02, -.055), (4.4, y + .82, rng.uniform(.004, .02)), SLAB)


# earth under and behind everything, so no daylight comes up through the drains or under the walls
for lo, hi in (((-22, -12, -.5), (14, 28, -.21)), ((-22, -12, -.4), (14, -1.4, -.004)), ((4.4, -1.4, -.4), (14, 28, -.004)),
               ((-22, 1.4, -.4), (-2.96, 28, -.004)), ((-2.96, 4.96, -.4), (1, 28, -.004)), ((1, 9.1, -.4), (4.4, 28, -.004)), ((-22, -1.4, -.4), (-17.4, 1.4, -.004))):
    # inside out: it stops light in the bake, but the export never spends texture on it
    block("lane", lo, (*hi[:2], hi[2] - .004), SLAB).data.flip_normals()
for lo, hi in (((-17.4, -1.7, -.3), (4.4, -1.4, -.003)), ((4.4, -1.4, -.3), (5, 9.1, -.003))):  # what shows through the gaps
    block("lane", lo, hi, SLAB)


# ---------- houses ----------
def house(group, x, y, yaw, walls, depth=3.4, wide=3.0, end=None, back=CEMENT):
    """Stack 3 m storeys: each is a pack wall with a slab, a sunshade and what stands behind it."""
    turn = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(yaw, 4, "Z")

    def bit(lo, hi, mat, atlas):
        o = block(atlas, lo, hi, mat)
        o.data.transform(turn)
    a = turn @ Vector((-wide / 2, 0, 0))
    b = turn @ Vector((wide / 2, 0, 0))
    facade = Panel("Lane facade", a.xy, b.xy, 0, 3 * len(walls), group)
    for storey, name in enumerate(walls):
        # Leave atlas space for the scanned frontage at player height.
        atlas = "east" if storey else group
        facade.group = atlas
        z = 3 * storey
        window = "Window" in name
        put_at = turn @ Vector((0, 0, z))
        place(slum(name, 2000 if window else 1100, ("Cloth_",)), atlas, put_at, yaw, (wide / 3, 1, 1))
        bit((-wide / 2 + .02, .165, z), (wide / 2 - .02, depth, z + 2.88), back, "east")
        bit((-wide / 2 - .03, -.12, z + 2.87), (wide / 2 + .03, depth + .05, z + 3), SLAB, atlas)
        if window or "Door" in name:
            half, z0 = (.72, 2.3) if window else (.62, 2.28)
            bit((-half, -.42, z + z0), (half, .02, z + z0 + .06), SLAB, atlas)
            half *= wide / 3
            bit((-half, .16, z + .92 * window), (half, .164, z + 2.2), DARK, atlas)  # the export drops unseen slivers: no sky through them
            if not window:
                bit((-half, -.06, z - .01), (half, .16, z + .04), SLAB, atlas)
        if name.startswith(H):  # posts close the joints beside bare brick
            for side in (-1, 1):
                bit((side * wide / 2, -.035, z), (side * (wide / 2 - .17), .12, z + 2.87), SLAB, atlas)
        if (round(abs(x) * 10) + storey) % 3 == 0:
            u = wide - .22
            facade.solid("meter backplate", u - .09, u + .09, z + 1.4, z + 1.64, .075, .13, METER_CONCRETE)
            facade.solid("meter lid", u - .067, u + .067, z + 1.43, z + 1.61, .126, .175, IRON)
            facade.solid("meter glass", u - .045, u + .045, z + 1.52, z + 1.574, .172, .178, PANE)
            facade.tube("clipped conduit", [(u, z + 1.64, .136), (u, z + 2.58, .083),
                                           (u - .13, z + 2.7, .077)], .014, IRON, 5)
        if storey and window:  # a clothes rail and a stained sill
            for px in (-.75, .75):
                bit((px - .012, -.5, z + 1.0), (px + .012, .02, z + 1.025), IRON, atlas)
            bit((-.8, -.5, z + 1.0), (.8, -.475, z + 1.025), IRON, atlas)
    roof = 3 * len(walls)
    if end == "parapet":
        place(slum("Parapet_Brick_Laje_3m", 680), "east", turn @ Vector((0, 0, roof)), yaw, (wide / 3, 1, .82))
        for side in (-1, 1):  # bars left standing for the floor they will add one day
            place(slum("Column_Stub_Rebar_Starter_Bars", 520, swap={"Glass_Bottle_Green": PANE}), "east", turn @ Vector((side * (wide / 2 - .12), .07, roof + .5)), yaw, (.55, .55, .55))
    elif end == "wall":
        bit((-wide / 2, 0, roof), (wide / 2, .13, roof + .72), back, "east")
        bit((-wide / 2 - .02, -.03, roof + .72), (wide / 2 + .02, .17, roof + .78), SLAB, "east")
    return turn, roof


def door(turn, leaf, group, x=-.4, swing=0, scale=1.02):
    place(slum(leaf, 550), group, turn @ Vector((x, .09, .02)), turn.to_euler().z + swing, (scale, 1, 1))


def tank(turn, x, y, roof, group, kind="Tank_Water_Black_500L"):
    for px in (-.34, .34):
        o = block(group, (x + px - .11, y - .4, roof), (x + px + .11, y + .4, roof + .5), BRICK)
        o.data.transform(turn)
    o = block(group, (x - .6, y - .5, roof + .5), (x + .6, y + .5, roof + .58), SLAB)
    o.data.transform(turn)
    place(slum(kind, 650), group, turn @ Vector((x, y, roof + .58)), rng.uniform(0, 6))


H, P = "Wall_Brick_Hollow_", "Wall_Rendered_Painted_"
T = "Wall_Rendered_Two_Tone_"
# north side of the lane, looking south; the shop is the open bay at x -7.46
a, roof = house("north", -4.46, 1.4, SOUTH, (P + "Yellow_Door_3m", P + "Yellow_Window_3m"), end="wall")
door(a, "Door_Leaf_Steel_Green", "north")
tank(a, .5, 1.6, roof, "north")
b, roof = house("north", -10.46, 1.4, SOUTH, (T + "Door_3m", T + "Window_3m"), end="parapet")
door(b, "Door_Leaf_Shack_Planks", "north")
house("north", -13.46, 1.4, SOUTH, (P + "Pink_3m", H + "Window_High_3m"), end="wall")
house("east", -16.46, 1.4, SOUTH, (H + "Concrete_Frame_3m", P + "Green_3m"), end="parapet")
# south side
c, _ = house("south", 2.9, -1.4, NORTH, (P + "Green_Door_3m", H + "Window_Basculante_3m"), end="parapet", back=BRICK)
door(c, "Door_Leaf_Steel_Blue", "south")
c, roof = house("south", -.1, -1.4, NORTH, (H + "Window_Basculante_3m", P + "Pink_Window_3m"), end="wall")
tank(c, -.6, 1.3, roof, "south", "Tank_Water_Blue_500L")
c, _ = house("south", -3.1, -1.4, NORTH, (P + "Pink_Door_3m",), end="parapet", back=BRICK)
door(c, "Door_Leaf_Shack_Planks", "south")
c, _ = house("south", -6.1, -1.4, NORTH, (T + "Window_3m",), end="wall")
c, roof = house("south", -9.1, -1.4, NORTH, (H + "Door_Steel_3m",), end="parapet", back=BRICK)
door(c, "Door_Leaf_Steel_Blue", "south")
c, roof = house("south", -12.1, -1.4, NORTH, (P + "Green_3m",), end="wall")
tank(c, 0, 1.2, roof, "south")
house("south", -15.1, -1.4, NORTH, (H + "Window_Basculante_3m", T + "Window_3m"), end="wall")
house("east", -17.4, .3, EAST, (P + "Pink_Window_3m", P + "Green_Door_3m"), wide=4.4, end="parapet")  # closes the far end
# the turn: PG side, then houses climbing with the stair
d, roof = house("things", 1, 6.46, EAST, (T + "Door_3m", H + "Window_Basculante_3m"), depth=3.9, end="parapet", back=BRICK)
door(d, "Door_Leaf_Steel_Green", "east")
tank(d, .7, 1.3, roof, "east")
house("things", 1, 9.46, EAST, (P + "Pink_3m", P + "Pink_Window_3m"), depth=3.9, end="wall")
house("east", 1, 12.46, EAST, (H + "Concrete_Frame_3m", P + "Yellow_Window_3m", H + "Window_High_3m"), depth=3.9, end="parapet")
house("things", 4.4, .1, WEST, (P + "Yellow_Window_3m", T + "Window_3m"), end="wall")
place(slum("Shack_Tin_Wall_Door_3m6", 2600), "room", (4.44, 3.42, 0), WEST)
door(Matrix.Translation((4.44, 3.42, 0)) @ Matrix.Rotation(WEST, 4, "Z"), "Door_Leaf_Shack_Planks", "east", swing=.42)
place(slum("Shack_Tin_Roof_3m6", 2600), "east", (4.44, 3.42, .02), WEST)
block("east", (4.95, 1.65, 0), (7.6, 5.2, 2.05), DARK)
place(slum("Shack_Tin_Wall_Side_Window_3m", 2600), "room", (4.44, 6.72, 0), WEST)
place(slum("Roof_Steel_Corrugated_Rusty_3m", 2100), "east", (4.44, 6.72, 2.3), WEST)
block("east", (4.6, 5.25, 0), (7.6, 8.2, 2.3), CEMENT)
house("east", 7.7, 3.4, WEST, (H + "Concrete_Frame_3m", P + "Pink_Window_3m", H + "Window_Basculante_3m"), wide=3.6, end="parapet", back=BRICK)
house("east", 7.7, 6.9, WEST, (H + "Concrete_Frame_3m", P + "Green_3m"), wide=3.4, end="wall")
house("things", 4.4, 9.75, WEST, (H + "Window_High_3m", T + "Window_3m"), end="parapet", back=BRICK)
house("east", 4.4, 12.75, WEST, (H + "Concrete_Frame_3m", P + "Green_3m", P + "Yellow_Window_3m"), end="wall")
# the stair nobody needs to climb: two flights to the upper lane
for y, z in ((9, 0), (12, 1.63)):
    place(slum("Stair_Concrete_Flight_8_Steps_Landing"), "east", (2.1, y, z), 0, (1.14, 1, 1))
    place(slum("Handrail_Steel_Pipe_Yellow_Stair", 750), "east", (3.12, y, z - .44 + .36), 0)
    block("east", (3.16, y + .1, 0), (4.4, y + 3, z + 1.05), CEMENT)
block("east", (1, 15, 0), (4.4, 18.5, 3.26), SLAB)
turn = Matrix.Translation((2.65, 17.2, 3.26))
place(slum(P + "Pink_Door_3m", 750), "east", turn @ Vector((-.1, 0, 0)), 0, (1.2, 1, 1))
door(turn, "Door_Leaf_Steel_Blue", "east", x=-.55)
block("east", (.9, 17.37, 3.26), (4.5, 20, 6.2), CEMENT)
block("east", (.8, 17.05, 6.2), (4.6, 20, 6.33), SLAB)
place(slum(H + "Window_Basculante_3m", 2100), "east", (2.3, 17.6, 6.33))
block("east", (.8, 17.77, 6.33), (3.8, 20, 9.2), BRICK)
for x, y, w, h, mat in ((-3.6, 21, 4.6, 8.6, GREEN), (6.4, 20, 4.4, 9.6, INDIGO), (1.4, 24, 5, 12, OCHRE), (-9, 9, 5, 7.4, PINK), (-14.5, 9.5, 5.2, 8.2, LIME),
                        (9.6, 13, 4, 8.8, LIME), (-5, -8.4, 5, 5.2, GREEN), (5.6, -8, 5, 8.6, PINK), (-12, -8.8, 5, 7.6, OCHRE), (-20.6, 3, 3, 8.6, INDIGO)):
    group = "east"
    south = y > 0
    corners = [(a, b, z) for a in (x, x + w) for b in (y, y + 3) for z in (0, h)]
    part(mesh("Lane facade / rear building", corners,
              [face for i, face in enumerate(BOX) if i != (2 if south else 3)], mat), group)
    a, b = ((x, y), (x + w, y)) if south else ((x + w, y + 3), (x, y + 3))
    panel = Panel("Lane facade / rear building", a, b, 0, h, group)
    holes = []
    for k in range(int(h // 3)):
        for u in (.27 * w, .71 * w):
            hole = Opening(u - .45, u + .45, 3 * k + .95, 3 * k + 2.15, .23)
            holes.append(hole)
            panel.window(hole, PANE, IRON, SLAB, grille=False, bevel=False)
        panel.solid("floor slab edge", .012, w - .012, 3 * k + 2.84, 3 * k + 2.96, -.05, .12, SLAB)
    panel.render(mat, openings=holes, detail="far")
    panel.solid("parapet coping", .012, w - .012, h - .07, h + .04, -.24, .09, SLAB)


# ---------- the PG: real walls, because the player goes in ----------
def pierced(group, along, a0, a1, z0, z1, holes, t0, t1, mat):
    """A wall slab with rectangular holes, as one skin: separate boxes would bake with visible seams."""
    us = sorted({a0, a1, *(min(max(v, a0), a1) for h in holes for v in h[:2])})
    zs = sorted({z0, z1, *(min(max(v, z0), z1) for h in holes for v in h[2:])})
    n, m = len(us), len(zs)

    def solid(i, k):
        return 0 <= i < n - 1 and 0 <= k < m - 1 and not any(h[0] < us[i + 1] and h[1] > us[i] and h[2] < zs[k + 1] and h[3] > zs[k] for h in holes)

    def at(i, k, side):
        return (i * m + k) * 2 + side
    faces = []
    for i in range(n - 1):
        for k in range(m - 1):
            if solid(i, k):
                a, b, c, d = ([at(i + x, k + z, side) for side in (0, 1)] for x, z in ((0, 0), (1, 0), (1, 1), (0, 1)))
                faces += [(a[0], b[0], c[0], d[0]), (d[1], c[1], b[1], a[1])]
                faces += [(q[0], q[1], p[1], p[0]) for p, q, beside in ((b, a, (i, k - 1)), (c, b, (i + 1, k)), (d, c, (i, k + 1)), (a, d, (i - 1, k))) if not solid(*beside)]
    verts = [(u, t, z) if along == "x" else (t, u, z) for u in us for z in zs for t in (t0, t1)]
    return part(mesh("wall", verts, faces if along == "x" else [f[::-1] for f in faces], mat), group)


DOOR, WINDOW = (-.48, .64, 0, 2.08), (-2.4, -1.25, 1.02, 2.14)
X0, X1, Y0, Y1, TOP = -2.78, .82, 1.58, 4.78, 2.9
pierced("north", "x", -2.96, 1, 0, 3, (DOOR, WINDOW), 1.4, 1.49, AQUA)
pierced("things", "y", 1.4, 4.96, 0, 3, (), .91, 1, AQUA)
# The shell faces remain available to the lane join and room lighting.
pg_front = Panel("PG facade", (-2.96, 1.4), (1, 1.4), 0, 3, "north")
pg_screed = masonry((.58, .69, .65), scan="dirty_concrete", tile=1.24)
pg_front.solid("window shade", .35, 1.91, 2.24, 2.34, -.06, .36, pg_screed)
pg_front.solid("shade drip", .38, 1.88, 2.217, 2.255, .31, .34, pg_screed)
pg_front.tube("rainwater pipe", [(3.77, 2.96, .11), (3.79, 2.8, .09), (3.79, .19, .08),
                                 (3.86, .11, .09)], .025, IRON, 6)
for z in (.42, 1.55, 2.62):
    pg_front.solid("pipe strap", 3.749, 3.831, z, z + .025, .008, .11, IRON)
for z0, z1, mat in ((0, 1.22, ROOM_LOW), (1.22, TOP, ROOM_HIGH)):
    pierced("room", "x", X0 - .09, X1 + .09, z0, z1, (DOOR, WINDOW), 1.49, Y0, mat)
    pierced("room", "x", X0 - .09, X1 + .09, z0, z1, (), Y1, Y1 + .09, mat)
    pierced("room", "y", Y0, Y1, z0, z1, (), X0 - .09, X0, mat)
    pierced("room", "y", Y0, Y1, z0, z1, (), X1, X1 + .09, mat)
for lo, hi in (((X0, Y1 - .006, 1.2), (X1, Y1, 1.235)), ((X0, Y0, 1.2), (X0 + .006, Y1, 1.235)), ((X1 - .006, Y0, 1.2), (X1, Y1, 1.235))):
    block("room", lo, hi, TEAL)  # the painter's border line
for lo, hi in (((X0, Y1 - .012, 0), (X1, Y1, .1)), ((X0, Y0, 0), (X0 + .012, Y1, .1)), ((X1 - .012, Y0, 0), (X1, Y1, .1))):
    block("room", lo, hi, SLAB)
block("room", (X0 - .1, 1.49, TOP), (X1 + .1, Y1 + .1, TOP + .06), CEILING)
block("east", (-2.98, 1.28, 2.96), (1.12, 5, 3.1), SLAB)
for x in (-1.62, -.36):  # iron girders carrying stone slabs
    block("room", (x - .05, Y0, TOP - .11), (x + .05, Y1, TOP - .095), IRON)
    block("room", (x - .012, Y0, TOP - .1), (x + .012, Y1, TOP), IRON)
for y in (2.35, 3.15, 3.95):
    block("room", (X0, y, TOP - .008), (X1, y + .012, TOP + .001), DARK)
block("east", (-2.98, 1.3, 3.1), (-.6, 1.42, 3.62), AQUA)
for x in (-.45, -.05, .35, .75):  # the parapet's unfinished half
    place(slum("Column_Stub_Rebar_Starter_Bars", 520, swap={"Glass_Bottle_Green": PANE}), "north", (x + .12, 1.42, 3.06), 0, (.55, .55, .55))
block("east", (-.62, 1.3, 3.1), (1.1, 1.42, 3.24), BRICK)
place(slum("Tank_Water_Black_500L", 650), "east", (.2, 3.4, 3.1), 1)
place(slum("Antenna_TV_Mast", 680), "east", (-2.2, 3.6, 3.1), .4)

for x0, x1 in ((DOOR[0] - .01, DOOR[0] + .05), (DOOR[1] - .05, DOOR[1] + .01)):
    block("room", (x0, 1.385, 0), (x1, 1.6, 2.09), TEAL)
block("room", (DOOR[0], 1.385, 2.03), (DOOR[1], 1.6, 2.1), TEAL)
part(put(slum("Door_Leaf_Steel_Blue", 800), (-.45, 1.62, .02), math.radians(172), (1.1, 1, 1)), "room")
wx0, wx1, wz0, wz1 = WINDOW
for lo, hi in (((wx0, 1.42, wz0), (wx0 + .05, 1.56, wz1)), ((wx1 - .05, 1.42, wz0), (wx1, 1.56, wz1)), ((wx0, 1.42, wz1 - .05), (wx1, 1.56, wz1)),
               ((wx0 - .06, 1.34, wz0 - .05), (wx1 + .06, 1.62, wz0))):
    block("room", lo, hi, TEAL)
for i in range(1, 9):
    x = wx0 + .05 + (wx1 - wx0 - .1) * i / 9
    block("room", (x - .007, 1.483, wz0), (x + .007, 1.497, wz1), IRON)
for z in (wz0 + .36, wz0 + .74):
    block("room", (wx0, 1.478, z), (wx1, 1.502, z + .02), IRON)
for hinge, side in ((wx0, -1), (wx1, 1)):  # board shutters folded back on the outside wall
    for k in range(4):
        block("north", (hinge + side * (.03 + k * .135), 1.362, wz0 + .02), (hinge + side * (.16 + k * .135), 1.388, wz1 - .02), TEAL)
    for z in (wz0 + .2, wz1 - .3):
        block("north", (hinge + side * .03, 1.345, z), (hinge + side * .57, 1.365, z + .09), TEAL)
for x0, x1, z in ((wx0 - .15, wx1 + .15, 2.3), (-.65, .8, 2.3)):
    block("north", (x0, .98, z), (x1, 1.42, z + .07), SLAB)

# ---------- inside the room ----------
bed = place(donated("charpai", None, None), "things", (-2.27, 3.72, .004), EAST, 1.92 / float(donated("charpai", None, None)[1][0]))
bedding = slum("Mattress_Pallet_Bedding", 2600, drop=("Wood",))
base = min(v.co.z for v in bedding[0].vertices)
rope = top(bed, -2.27, 3.75)
bedding = place(bedding, "things", (-2.27, 3.73, rope - base + .004), EAST, (.95, .84, 1))
place(slum("Blankets_Folded", 750), "things", (-2.3, 2.98, rope + .19), .3)
stop(X0, -1.82, 2.76, Y1)

almirah = place(donated("locker-old", 1.92, 2200), "things", (-1.27, 4.47, .004), 0)
place(scanned("cardboard_box_01"), "things", (-1.4, 4.5, 1.925), .2, .8)
place(slum("Clothes_Folded_Stack", 650), "things", (-1.02, 4.42, 1.925), .4)
stop(-1.76, -.78, 4.18, Y1)

desk = place(scanned("wooden_table_02"), "room" if NIGHT else "things", (.225, 4.4, .004))
desk.name = "Study desk scan"
stop(-.38, X1, 3.98, Y1)
TABLE = top(desk, .2, 4.4)
chair = place(scanned("painted_wooden_chair_01"), "things", (.08, 3.72, .004), math.pi + .22)
stop(-.2, .36, 3.46, 3.98)
reading_mesh, reading_size = scanned("desk_lamp_arm_01")
if NIGHT:
    # The scan has split seams that tear at the arm joints during reduction.
    import bmesh

    reading_mesh = reading_mesh.copy()
    editing = bmesh.new()
    editing.from_mesh(reading_mesh)
    bmesh.ops.remove_doubles(editing, verts=list(editing.verts), dist=.00015)
    editing.to_mesh(reading_mesh)
    editing.free()
    reading_mesh.update()
reading = place((reading_mesh, reading_size), "room" if NIGHT else "things",
                (-.17, 4.6, TABLE), -.6, .8, 3800 if NIGHT else 2200)
reading.name = "Study lamp scan"
z = TABLE
for kind, turn_by, thick in ((0, .05, .05), (2, -.12, .042), (3, .16, .036), (1, -.05, .03)):
    z = book(kind, .64, 4.6, z, turn_by, "things", thick)
z = TABLE
for kind, turn_by, thick in ((1, 1.5, .045), (3, 1.72, .04), (0, 1.4, .03)):
    z = book(kind, .66, 4.2, z, turn_by, "things", thick)
for i, x in enumerate((.055, .245)):  # the notebook he is working in
    block("things", (x - .093, 4.17, TABLE + .003), (x + .093, 4.43, TABLE + .012), PAPER)
    sheet(f"page-{i}", (x, 4.3, TABLE + .0135), .184, .256, flat=True)
part(wires([((.13, 4.2, TABLE + .02), (.27, 4.27, TABLE + .02), 0)], .0045, used["skin 0"] if "skin 0" in used else IRON), "things")
tumbler(.44, 4.47, TABLE, "things")
lathe(((0, 0), (.036, 0), (.038, .1), (.034, .1), (.033, .01), (0, .01)), (.33, 4.66, TABLE), used["skin 1"], "things")
for k in range(5):
    ang = k * 1.26
    part(wires([((.33 + .012 * math.cos(ang), 4.66 + .012 * math.sin(ang), TABLE + .02), (.33 + .034 * math.cos(ang), 4.66 + .034 * math.sin(ang), TABLE + .17), 0)],
               .004, (IRON, used["skin 0"], WOOD, used["skin 3"], used["skin 1"])[k]), "things")
place(scanned("alarm_clock_01"), "things", (.17, 4.68, TABLE), .15, 1, 800)
for x, y, yaw in ((.55, 3.2, .4), (-.62, 4.62, .1)):  # books that no longer fit on the desk
    z = .005
    for k in range(3 if y < 4 else 6):
        z = book((k * 3 + int(y)) % 4, x + rng.uniform(-.015, .015), y, z, yaw + rng.uniform(-.2, .2), "things", rng.uniform(.028, .05))

north = Y1 - .006
for name, x, z, w, tilt in (("note-4", -.36, 1.83, .27, .02), ("note-0", -.05, 1.9, .23, -.035), ("note-5", .22, 1.83, .23, .03), ("note-8", .49, 1.92, .22, -.02),
                            ("note-2", -.09, 1.52, .2, .05), ("note-9", .47, 1.56, .21, -.05), ("note-7", .7, 1.78, .17, .06)):
    sheet(name, (x, north - rng.uniform(0, .004), z), w, w * 1.406, SOUTH, tilt)
side = X1 - .006
for name, y, z, w, tilt in (("note-1", 4.55, 1.78, .24, .03), ("note-3", 4.24, 1.86, .24, -.03), ("note-6", 4.4, 1.44, .21, .04), ("note-2", 3.97, 1.62, .19, -.06)):
    sheet(name, (side - rng.uniform(0, .004), y, z), w, w * 1.406, WEST, tilt)
sheet("calendar", (side, 3.42, 1.72), .36, .54, WEST, .01)
sheet("table", (X0 + .006, 3.75, 1.75), .92, .64, EAST, .012)
sheet("note-9", (X0 + .006, 3.05, 1.62), .22, .31, EAST, -.04)

cooler = place(donated("cooler", 1.02, 3200), "things", (.5, 3.07, .1), WEST)
block("things", (.2, 2.77, .004), (.8, 3.37, .1), WOOD)
lid = top(cooler, .56, 3.24)
place(slum("Clothes_Folded_Stack", 500), "things", (.56, 3.24, lid), 1.2, .8)
lathe(((0, 0), (.036, 0), (.037, .17), (.016, .215), (.016, .24)), (.62, 2.92, top(cooler, .62, 2.92)), STEEL, "things", 12)
lathe(((.018, .235), (.018, .26), (0, .262)), (.62, 2.92, top(cooler, .62, 2.92)), used["skin 0"], "things", 12)
stop(.18, X1, 2.75, 3.4)
place(slum("Mat_Woven_Plaited", 380, swap={"Mat_Woven": print_cloth("dhurrie")}), "things", (-.95, 3.0, .006), .06, (.72, .8, 1))
block("room", (X0 + .02, 1.6, .42), (-1.15, 1.98, .46), WOOD)  # the kitchen: one plank on bricks
for x in (-2.6, -1.35):
    block("room", (x - .11, 1.62, 0), (x + .11, 1.95, .42), BRICK)
stop(X0, -1.12, 1.58, 2.02)
stop(.65, X1, 1.6, 2.2)
place(slum("Stove_Kerosene_Two_Ring", 1000, swap={"Enamel_Blue": surface("stove green", tint=(.1, .22, .14), rough=.45, dirt=.5)}), "things", (-2.3, 1.8, .46), 0)
place(slum("Pot_Aluminium_Lid", 680), "things", (-2.44, 1.8, .665), .3, .8)
place(scanned("brass_pot_01"), "things", (-1.75, 1.8, .46), .4, .62, 900)
for x, y in ((-1.4, 1.74), (-1.31, 1.83), (-1.45, 1.87)):
    tumbler(x, y, .46, "things")
place(slum("Bottle_Gas_13kg", 800), "things", (-2.0, 1.8, .005), .5, .62)
place(slum("Jerrycan_Blue_20L", 680), "things", (-1.68, 1.82, .005), .1, .85)
place(slum("Shelf_Kitchen_Crockery", 2100, swap={"Wood_Paint_Green": TEAL}), "things", (X0, 2.2, 1.45), EAST, .86)
place(slum("Bucket_Turquoise", 520), "things", (.67, 1.86, .005), .4, .8)
place(slum("Broom_Straw", 520), "things", (.72, 2.12, .02), WEST)
place(slum("Sandals_Pair", 520), "things", (-.12, 1.86, .006), 2.7)
place(slum("Laundry_Line_Short_1m8", 1300), "things", (-2.5, 3.85, 2.42), EAST)
part(wires([((-2.5, 2.9, 2.42), (-2.5, Y0, 2.46), .02)], .004, IRON), "things")
kurta((-2.5, 2.55, 2.43), EAST, "things")
backpack = place(donated("backpack-black", .46, 1400), "things", (-.62, Y1 - .16, 1.22), 0)
for x in (-2.0, -1.2):  # pegs and a bare switchboard
    block("room", (x, Y1 - .05, 1.9), (x + .02, Y1, 1.92), IRON)
block("room", (X1 - .02, 1.74, 1.32), (X1, 1.94, 1.52), surface("switchboard", tint=(.5, .42, .3), rough=.5, dirt=.5))
for z in (1.37, 1.43, 1.48):
    block("room", (X1 - .028, 1.78 + .05 * round((z - 1.37) / .055), 1.41), (X1 - .02, 1.8 + .05 * round((z - 1.37) / .055), 1.45), DARK)
for lo, hi in (((X1 - .015, 1.83, 1.52), (X1, 1.85, 2.78)), ((-.57, 3.19, 2.77), (X1, 3.21, 2.785)), ((X1 - .015, 1.83, 2.76), (X1, 3.21, 2.78)), ((X1 - .015, 3.72, .9), (X1, 3.74, TOP - .1))):
    block("room", lo, hi, SLAB)

# a student who works all night: paper everywhere, tea, a phone on charge
for name, x, y, z, yaw in (("page-1", -.62, 3.72, .007, .5), ("note-2", -.42, 3.5, .009, -.7), ("page-0", -.55, 4.12, .008, 1.9), ("note-8", -1.0, 2.36, .007, 2.6),
                           ("note-6", -1.6, 2.32, .007, .3), ("page-1", -.1, 3.3, .008, -.2)):
    sheet(name, (x, y, z), .2, .28, yaw=yaw, flat=True)
for name, x, y, yaw in (("note-3", -.21, 4.24, .35), ("note-9", -.12, 4.2, -.2), ("page-0", .42, 4.2, -.5), ("note-6", .46, 4.62, .2)):
    sheet(name, (x, y, TABLE + .002 + .001 * (yaw > 0)), .185, .26, yaw=yaw, flat=True)


def open_book(x, y, z, yaw, left, right):
    place_at = Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, "Z")
    for side, name in ((-1, left), (1, right)):
        o = block("things", (0, -.125, 0), (side * .178, .125, .004), used["skin 0"])
        o.data.transform(place_at)
        o = block("things", (0, -.12, .004), (side * .172, .12, .022), PAPER)
        o.data.transform(place_at)
        sheet(name, place_at @ Vector((side * .087, 0, .0235)), .166, .236, yaw=yaw, flat=True)


def lie(x, y):
    return max(top(bedding, x + a, y + b) for a in (-.14, 0, .14) for b in (-.1, 0, .1)) + .002


open_book(-2.15, 3.62, lie(-2.15, 3.62), 1.3, "note-3", "note-9")
sheet("page-1", (-2.35, 4.02, lie(-2.35, 4.02)), .19, .27, yaw=.7, flat=True)
book(2, -2.02, 4.05, lie(-2.02, 4.05), .4, "things")
for x, y, r in ((-.5, 3.9, .034), (-.72, 3.98, .028), (-.36, 4.12, .031), (-1.62, 2.55, .03)):  # answers that went wrong
    ball = lathe([(r * math.sin(math.pi * k / 5) * rng.uniform(.8, 1.15), r - r * math.cos(math.pi * k / 5)) for k in range(6)], (x, y, .005), PAPER, "things", 8)
    for v in ball.data.vertices:
        v.co += Vector([rng.uniform(-.005, .005) for _ in range(3)])
    ball.data.polygons.foreach_set("use_smooth", [False] * len(ball.data.polygons))
tumbler(-1.72, 3.25, .005, "things")
TEA = surface("tea", tint=(.33, .14, .045), rough=.12, dirt=0)
lathe(((0, 0), (.024, 0), (.031, .062), (0, .062)), (.05, 4.55, TABLE + .003), TEA, "things", 12)
lathe(((.0315, .06), (.034, .085), (.032, .085), (.0305, .06)), (.05, 4.55, TABLE + .003), PANE, "things", 12)
place(slum("Sandals_Pair", 520, swap={"Plastic_Turquoise": used["skin 1"]}), "things", (-1.62, 3.62, .006), 1.2)
block("things", (.49, 4.03, TABLE + .002), (.565, 4.18, TABLE + .011), DARK)
if NIGHT:  # Manu is asking again
    block("things", (.494, 4.037, TABLE + .011), (.561, 4.173, TABLE + .012), glow(surface("phone screen", tint=(.1, .1, .1), dirt=0), (.55, .75, 1), 3))
part(wires([((.527, 4.03, TABLE + .007), (.79, 3.98, TABLE + .006), 0), ((.79, 3.98, TABLE + .006), (.8, 3.72, .9), .16)], .0035, PAPER), "things")

BULB = glow(surface("bulb glass", tint=(1, .8, .5), dirt=0), (1, .62, .27), 9)
hang = (-.56, 3.2, 2.32)
part(wires([((-.56, 3.2, 2.78), (hang[0], hang[1], hang[2] + .08), 0)], .005, IRON), "room")
lathe(((0, .1), (.02, .1), (.021, .04), (.017, .035)), hang, IRON, "room", 10)
lathe(((.013, .04), (.017, .015), (.03, -.02), (.031, -.045), (.02, -.07), (0, -.076)), hang, PAPER if NIGHT else BULB, "room", 12)
if not NIGHT:  # he studies by the lamp, so the landlord's bulb is off
    lamp("POINT", "Bulb", (hang[0], hang[1], hang[2] - .13), (1, .76, .5), 27, .035)

block("room", (X1 - .022, 3.66, .86), (X1, 3.8, .98), surface("socket", tint=(.62, .57, .46), rough=.45, dirt=.4))
part(wires([((-.15, 4.7, TABLE + .015), (.79, 4.74, TABLE + .015), 0), ((.79, 4.74, TABLE + .015), (.8, 3.74, .92), .12)], .004, IRON), "things")

# ---------- the lane ----------
bay = -7.46  # Ram Bharose's shop: a real recess with real shelves
block("north", (bay - 1.5, 1.4, 0), (bay - 1.32, 3.1, 3), OCHRE)
block("north", (bay + 1.32, 1.4, 0), (bay + 1.5, 3.1, 3), OCHRE)
block("north", (bay - 1.5, 1.4, 2.45), (bay + 1.5, 1.56, 3), OCHRE)
block("east", (bay - 1.4, 2.7, 0), (bay + 1.4, 9, 2.9), GREEN)
block("east", (bay - 1.5, 1.3, 2.95), (bay + 1.5, 6, 3.08), SLAB)
block("north", (bay - 1.35, 1.5, 2.45), (bay + 1.35, 2.75, 2.5), SLAB)
floor(bay - 1.32, bay + 1.32, 1.4, 2.7, .003, RED_FLOOR)
block("north", (bay - 1.25, 1.12, 0), (bay + .62, 1.52, .84), TEAL)
block("north", (bay - 1.3, 1.08, .84), (bay + .66, 1.56, .885), WOOD)
stop(-8.96, -5.96, 1.06, 9)
for z in (.95, 1.35, 1.75, 2.1):
    block("north", (bay - 1.3, 2.4, z), (bay + 1.3, 2.7, z + .025), WOOD)
    x = bay - 1.24
    while x < bay + 1.18:
        w, h = rng.uniform(.1, .2), rng.uniform(.17, .3)
        if rng.random() < .55:
            sheet(f"packets-{rng.randrange(4)}", (x + w / 2, 2.43, z + .025 + h / 2), w, h, SOUTH, group="north")
            block("north", (x, 2.434, z + .025), (x + w, 2.6, z + .025 + h), used[f"skin {rng.randrange(4)}"])
        else:
            lathe(((.06, 0), (.065, .02), (.065, h - .05), (.045, h - .03)), (x + .07, 2.5, z + .025), rng.choice((CLAY, STEEL, PAPER, used["skin 3"])), "north", 10)
            lathe(((.05, h - .03), (.05, h), (0, h)), (x + .07, 2.5, z + .025), used["skin 1"], "north", 10)
            w = .14
        x += w + .02
for name, y, z in (("bill-2", 1.85, 1.75), ("calendar", 2.28, 1.7), ("bill-0", 1.86, 1.2)):  # the wall beside the shelves
    sheet(name, (bay + 1.312, y, z), .34, .48, WEST, rng.uniform(-.04, .04))
for x in (bay - 1.0, bay - .32, bay + .36):  # framed boards on the counter front
    block("north", (x - .3, 1.105, .1), (x + .3, 1.122, .16), WOOD)
    block("north", (x - .3, 1.105, .7), (x + .3, 1.122, .76), WOOD)
    block("north", (x - .32, 1.105, .1), (x - .27, 1.122, .76), WOOD)
sheet("bill-1", (bay - .66, 1.116, .43), .36, .5, SOUTH, .02)
sheet("bill-0", (bay + .02, 1.116, .43), .34, .48, SOUTH, -.03)
for i in range(11):  # sachets hanging in strips across the front
    x = bay - 1.2 + i * .235
    if not .2 < i / 11 < .52:
        sheet(f"packets-{i % 4}", (x, 1.36 + .01 * (i % 2), 2.42 - .36), .13, .66 + .1 * (i % 3), SOUTH, rng.uniform(-.03, .03), group="north")
for i in range(5):
    lathe(((.075, 0), (.08, .02), (.08, .17), (.055, .2)), (bay - 1.12 + i * .19, 1.32, .885), (PAPER, used["skin 3"], CLAY, used["skin 1"], PAPER)[i], "lane", 12)
    lathe(((.062, .2), (.062, .235), (0, .24)), (bay - 1.12 + i * .19, 1.32, .885), used["skin 1"], "lane", 12)
place(slum("Awning_Tin_Shop_3m", 1300), "north", (bay, 1.4, 2.86), SOUTH, (.98, .95, 1))
sheet("shop", (bay, 1.27, 2.72), 2.7, .5, SOUTH)
block("north", (bay - 1.35, 1.275, 2.47), (bay + 1.35, 1.3, 2.97), IRON)
lamp("POINT", "Shop bulb", (bay + .3, 1.95, 2.2), (1, .68, .36), 16, .04)
lathe(((.013, .04), (.03, -.02), (.02, -.07), (0, -.076)), (bay + .3, 1.95, 2.36), BULB, "north", 10)
for name, x, y, size in (("xcxoec2", bay + .95, 1.2, 1), ("xcxoed3", bay + 1.3, 1.2, .9)):
    try:
        place(scanned(name), "lane", (x, y, .004), rng.uniform(0, 6), size, 700)
    except FileNotFoundError:
        pass
place(slum("Crate_Bottles_Red", 750), "lane", (bay - 1.05, .93, .004), .1)
place(slum("Crate_Milk_Blue", 520), "lane", (bay - .62, .9, .004), -.2)
stop(bay - 1.3, bay - .4, .72, 1.1)

sheet("pg", (-1.75, 1.27, 3.42), 1.75, .7, SOUTH)
block("north", (-2.64, 1.275, 3.06), (-.86, 1.3, 3.78), IRON)
sheet("plate-0", (.78, 1.392, 1.72), .24, .155, SOUTH)
sheet("plate-1", (-3.6, 1.36, 1.8), .24, .155, SOUTH)
sheet("plate-2", (-2.35, -1.36, 1.8), .24, .155, NORTH)
sheet("plate-3", (-9.62, 1.36, 1.8), .24, .155, SOUTH)
sheet("tuition", (-13.1, 1.36, 1.62), 1.5, 1.08, SOUTH)
sheet("clean", (-12.1, -1.36, 1.55), 1.7, .65, NORTH)
sheet("fan", (.985 + .02, 8.72, 1.62), 1.25, .72, EAST)
for name, x, y, z, yaw, tilt in (("bill-0", -5.65, 1.36, 1.6, SOUTH, .03), ("bill-1", -5.65, 1.355, 1.12, SOUTH, -.05), ("bill-2", -4.38, -1.36, 1.55, NORTH, .02), ("bill-0", -4.72, -1.355, 1.45, NORTH, -.04),
                                 ("bill-2", 1.01, 2.2, 1.62, EAST, .02), ("bill-0", 1.012, 2.62, 1.55, EAST, -.03), ("bill-1", 1.01, 3.05, 1.66, EAST, .04)):
    sheet(name, (x, y, z), .34, .48, yaw, tilt)

place(slum("Meter_Board_Six", 2600), "north", (-3.28, 1.37, .55), SOUTH, (.72, .8, .9))
wheel_mats = (surface("rubber", tint=(.03, .03, .03), dirt=.25), surface("chrome", tint=(.5, .5, .48), rough=.35, metal=.8, dirt=.3))
cycle = vehicle("cycle", 1.75, wheels=("Bicycle-Back-Tire", "Bicycle-Front-Tire"), wheel_materials=wheel_mats)
o = place(cycle, "lane", (-4.62, .98, .004), .03, 1, 4600)
o.rotation_euler.x = -.13
stop(-5.5, -3.7, .74, 1.4)

# tulsi in its painted pedestal beside the PG door
for half, z0, z1, mat in ((.23, 0, .09, SLAB), (.18, .09, .5, PINK), (.22, .5, .58, LIME), (.17, .58, .6, CLAY)):
    block("lane", (-.92 - half, 1.12 - half, z0), (-.92 + half, 1.12 + half, z1), mat)
stop(-1.16, -.68, .88, 1.4)
verts, faces = [], []
for _ in range(230):
    ang, tall = rng.uniform(0, 6.3), rng.uniform(.06, .55)
    r = rng.uniform(.02, .19) * (1.1 - abs(tall - .3) * 1.4)
    c, n = Vector((-.92 + r * math.cos(ang), 1.12 + r * math.sin(ang), .6 + tall)), Vector((math.cos(ang), math.sin(ang), rng.uniform(.3, 1.4))).normalized()
    u = n.cross(Vector((0, 0, 1))).normalized() * rng.uniform(.013, .021)
    v = n.cross(u).normalized() * rng.uniform(.026, .04)
    k = len(verts)
    front = (c - v, c + u, c + v, c - u)
    verts.extend(front)
    verts.extend(p - n * .002 for p in front)
    faces.extend(((k, k + 1, k + 2, k + 3), (k + 7, k + 6, k + 5, k + 4)))
part(mesh("tulsi", verts, faces, LEAF), "lane")
part(wires([((-.92, 1.12, .58), (-.92 + .12 * math.cos(k), 1.12 + .12 * math.sin(k), 1.05), .02) for k in range(6)], .005, WOOD), "lane")

for x0, x1, y, z in ((DOOR[0], DOOR[1], 1.37, 2.1), (-4.98, -3.94, 1.36, 2.12)):  # marigold and mango-leaf torans
    for i in range(13):
        k = i / 12
        at = (x0 + (x1 - x0) * k, y, z - .13 * math.sin(math.pi * k * 3) ** 2)
        lathe(((0, -.026), (.024, -.012), (.027, .006), (0, .024)), at, MARIGOLD, "lane", 7)
        if i % 2:
            part(mesh("leaf", [(at[0] - .018, y - .012, at[2] - .02), (at[0], y - .016, at[2] - .13), (at[0] + .018, y - .012, at[2] - .02)], [(0, 1, 2)], LEAF), "lane")
drape("curtain", (-.32, 1.52, 2.04), .27, 1.86, 0, "room", folds=3, depth=.045, tile=(.8, 1), cols=22)
part(wires([((DOOR[0], 1.52, 2.045), (DOOR[1], 1.52, 2.045), .01)], .006, STEEL), "room")

# the taps, and the queue of vessels waiting for the six o'clock water
place(slum("Water_Standpipe_Two_Taps", 1800), "lane", (3.52, -.38, .02), EAST, .74)
stop(2.75, 4.4, -1.4, .42)
for i, (kind, x, y) in enumerate((("Blue", 3.0, .62), ("Yellow", 3.32, .66), ("Blue", 3.64, .6), ("Yellow", 3.95, .68), ("Yellow", 4.02, .95))):
    place(slum(f"Jerrycan_{kind}_20L", 550), "lane", (x, y, .004), rng.uniform(-.5, .5), .92)
place(scanned("brass_pot_01"), "lane", (3.42, .95, .004), 1, .95, 600)
place(scanned("brass_pot_02"), "lane", (3.75, 1.0, .004), 2, .9, 600)
place(slum("Bucket_Turquoise", 520), "lane", (3.9, -.55, .1), .4)
place(slum("Basin_Laundry_Pink", 850), "lane", (3.15, -.7, .1), .4)
stop(2.8, 4.4, .42, 1.2)

place(slum("Pole_Utility_Cable_Tangle", 4500), "east", (4.2, 1.52, 0), WEST)
stop(4.02, 4.4, 1.34, 1.7)
place(slum("Bracket_Cable_Wall", 520), "north", (-2.75, 1.4, 4.3 - 1.5), SOUTH)
hub = (4.0, 1.5, 6.4)
part(wires([(hub, (x, y, z), sag) for x, y, z, sag in (
    (-2.75, 1.32, 3.02, .6), (-3.2, 1.35, 5.8, .55), (-6.0, 1.35, 5.4, .8), (-9.4, 1.35, 5.7, 1.0), (-.9, -1.35, 5.7, .4), (1.6, -1.35, 5.8, .25), (-4.6, -1.35, 3.5, .7),
    (1.05, 6.2, 5.6, .3), (1.05, 8.6, 5.5, .45), (4.35, 6.6, 2.7, .3), (4.35, 9.5, 5.7, .4), (2.4, 17.1, 6.1, .9), (-17, .4, 5.9, 1.3), (-15.2, -1.3, 5.6, 1.4))]
    + [((-16.8, .1 + .13 * i, 5.4 + .1 * i), (-2.8, 1.25, 4.9 + .12 * i), .5 + .12 * i) for i in range(5)]
    + [((x, -1.3, 2.78), (x + 2.9, -1.3, 2.74), .09) for x in (-16, -13.1, -10.2, -7.3, -4.4, -1.5, 1.4)]
    + [((x, 1.28, 2.8), (x + 2.9, 1.28, 2.77), .1) for x in (-16, -13, -10.1)], .009), "lane")

# washing: saris over the lane, a kurta, a gamcha, and the pack's everyday clothes
for i, (x, z, name) in enumerate(((-5.3, 3.9, "sari-0"), (-8.95, 4.05, "sari-1"), (-12.6, 4.3, "sari-2"))):
    part(wires([((x, -1.4, z + .06), (x, 1.4, z + .08), .07)], .005, IRON), "lane")
    drape(name, (x, .15 if i % 2 else -.1, z), 1.5, 1.15, EAST, "lane", folds=5, wave=.1, tile=(1.3, 1))
kurta((-5.3, 1.0, 3.93), EAST, "lane")
kurta((-12.6, -.98, 4.3), EAST, "lane")
drape("gamcha", (-8.95, -.98, 4.05), .5, .95, EAST, "lane", folds=2, cols=12)
place(slum("Laundry_Line_Clothes_3m", 1500), "lane", (-2.0, .0, 4.35), EAST, (.94, 1, 1))
place(slum("Laundry_Line_Bedsheet_3m", 1500), "lane", (2.7, 4.6, 4.2), 0, (1.12, 1, 1))
place(slum("Laundry_Line_Short_1m8", 1000), "lane", (2.0, 7.6, 3.9), 0, (1.1, 1, 1))
drape("sari-2", (3.45, 7.6, 3.86), .85, 1.2, 0, "lane", folds=3, wave=.08)
drape("sari-0", (1.09, 6.46, 4.06), 1.4, 1.35, EAST, "lane", folds=5, tile=(1.2, 1))
drape("sari-1", (-9.3, -1.34, 3.86), 1.5, 1.15, NORTH, "lane", folds=5, tile=(1.2, 1))
drape("gamcha", (-.1, -1.88, 4.03), .55, .9, NORTH, "lane", folds=2, cols=12)
drape("curtain", (.45, -1.89, 4.03), .5, .8, NORTH, "lane", folds=2, cols=12)

for x in (-3.1, -9.1, 2.35):
    place(slum("Step_Door_Concrete"), "lane", (x if x < 0 else 2.9, -1.4, -.02), NORTH, (.9, .8, .9))
    stop((x if x < 0 else 2.9) - .54, (x if x < 0 else 2.9) + .54, -1.4, -1.04)
for name, x, y, size, yaw in (("Plant_Tin_Sword", -2.35, -1.2, .8, 0), ("Plant_Bucket_Tropical", -.95, -1.15, .75, 1), ("Plant_Tin_Sword", 1.2, 4.7, .85, 2), ("Planter_Tyre_Flowers", 1.38, 7.6, .85, 0),
                             ("Plant_Bucket_Tropical", 1.32, 8.45, .9, 2), ("Plant_Tin_Sword", -10.0, 1.2, .8, 1)):
    place(slum(name, 1300, swap={"Metal_White_Aged": CLAY}), "lane", (x, y, .01), yaw, size)
for name, x, y, yaw, size in (("Sandals_Pair", -.78, .62, 1.9, 1), ("Sandals_Pair", -2.78, -1.0, .3, 1), ("Ball_Rubber_Red", 2.0, 3.6, 0, .8), ("Bucket_White_Lidded", -5.4, -1.18, 0, 1),
                             ("Bag_Trash_Tied", -11.3, -1.15, 1, .8), ("Bags_Cement_Stack", 1.45, 6.0 - .7, EAST, 1), ("Broom_Straw", 1.1, 7.25 - 1.85, EAST, 1), ("Bucket_Turquoise", 3.95, 5.4, 0, 1),
                             ("Pot_Aluminium_Lid", 3.98, 5.0, 0, .9), ("Weed_Broadleaf", 1.1, 3.6, 0, .9), ("Grass_Tuft_B", -3.0, 1.3, 0, 1), ("Grass_Tuft_B", 4.05, 8.6, 0, 1.2),
                             ("Weed_Broadleaf", -7.7, -1.12, 2, .8), ("Grass_Tuft_A", 3.98, 2.0, 2, .9), ("Sand_Pile_Shovel", -14.2, .75, .4, .9), ("Chair_Monobloc_Blue", 3.72, 7.95, WEST + .3, 1)):
    place(slum(name, 750), "lane", (x, y, .006), yaw, size)
stop(1, 1.7, 7.2, 8.9)
stop(1, 1.72, 4.55, 5.75)
stop(3.4, 4.4, 7.6, 8.3)
stop(3.75, 4.4, 4.8, 5.62)
bench = place(donated("charpai", None, None), "lane", (-6.35, -.93, .004), .02, 1.75 / float(donated("charpai", None, None)[1][0]))  # neighbours sit here
drape("dhurrie", (-6.75, -1.285, top(bench, -6.35, -.93) + .03), .5, .3, NORTH, "lane", folds=2, cols=10, rows=4)
tumbler(-6.05, -.95, top(bench, -6.05, -.95), "lane")
stop(-7.25, -5.45, -1.4, -.5)
place(slum("Satellite_Dish_60cm", 680), "south", (-7.0, -1.42, 3.75), NORTH)
place(slum("Satellite_Dish_60cm", 680), "east", (1.0, 7.6, 5.3), EAST)
place(slum("Wall_Party_Strip_Downpipe_3m", 380), "north", (-5.96, 1.39, 0), SOUTH)
place(slum("Wall_Party_Strip_Downpipe_3m", 380), "south", (-7.6, -1.39, 0), NORTH)
place(slum("Wall_Party_Strip_Downpipe_3m", 380), "east", (1.01, 4.98, 0), EAST)
place(slum("Ladder_Timber_Lashed_3m", 680), "east", (4.2, 7.0 - 1.6, .01), WEST).rotation_euler.x = -.09
for _ in range(110):  # wrappers, leaves and grit collect at the edges
    if rng.random() < .65:
        x, y = rng.uniform(-14, 4), rng.choice((rng.uniform(1.12, 1.36), rng.uniform(-1.05, -.7), rng.uniform(-.8, 1.2)))
    else:
        x, y = rng.choice((rng.uniform(1.04, 1.3), rng.uniform(3.7, 4.05))), rng.uniform(1.6, 8.8)
    if DOOR[0] < x < DOOR[1] and y > .2:
        continue
    s, ang = rng.uniform(.018, .05), rng.uniform(0, 6)
    ring = [(x + s * math.cos(ang + k * 1.57) * (1 if k % 2 else .6), y + s * math.sin(ang + k * 1.57), .006 + rng.uniform(0, .018)) for k in range(4)]
    part(mesh("litter", ring, [(0, 1, 2, 3)], rng.choice((PAPER, CLAY, LEAF, used["skin 0"], used["skin 1"], SLAB, SLAB))), "lane")

# ---------- light ----------
TUBE = surface("tube light", tint=(.8, .82, .84), dirt=.1)
block("south", (-2.55, -1.285, 2.9), (-1.65, -1.25, 2.96), PAPER)
part(wires([((-2.5, -1.235, 2.93), (-1.7, -1.235, 2.93), 0)], .014, TUBE), "south")
if NIGHT:
    glow(TUBE, (.78, .9, 1), 14)
    lamp("POINT", "Lane tube", (-2.1, -1.19, 2.9), (.78, .9, 1), 30, .2)
    # Soft spill from the tube-lit lane, through the PG window and along the bend.
    lamp("AREA", "PG window bounce", (-1.47, 1.96, 1.68), (.72, .84, 1), 5, 1.25, (.22, 1, -.44))
    lamp("AREA", "Lane tube bounce", (-.9, -.35, 1.65), (.78, .9, 1), 12, 1.5, (1, .3, -.24))
    lamp("SUN", "Moon", (0, 0, 12), (.5, .66, 1), .12, .03, (.3, .62, -.72))
else:
    lamp("SUN", "Late sun from the south-west", (0, 0, 12), (1, .74, .47), 9, .012, (.695, .486, -.53))
head = Vector((.02, 4.42, TABLE + .4))
lamp("SPOT", "Study lamp", head, (1, .78, .52), 46, .03, (.16, -.12, -.6)).data.spot_size = 1.9
world = bpy.data.worlds.new("Hazy late afternoon")
world.use_nodes = True
scene.world = world
t = world.node_tree
back = next(n for n in t.nodes if n.type == "BACKGROUND")
height = t.nodes.new("ShaderNodeSeparateXYZ")
t.links.new(t.nodes.new("ShaderNodeTexCoord").outputs["Generated"], height.inputs[0])
sky = t.nodes.new("ShaderNodeValToRGB")
sky.color_ramp.elements[0].color, sky.color_ramp.elements[1].color = (.95, .72, .48, 1), (.3, .46, .72, 1)
sky.color_ramp.elements[1].position = .6
t.links.new(height.outputs[2], sky.inputs[0])
t.links.new(sky.outputs[0], back.inputs[0])
back.inputs[1].default_value = .012 if NIGHT else 2.3
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = .8

# solid footprints the player cannot enter
stop(-12.2, -2.96, 1.4, 9.2)
stop(-2.96, 1, Y1, 9.2)
stop(-2.96, X0, 1.4, 5)
stop(X1, 1, 1.4, 5)
stop(-2.96, DOOR[0], 1.4, Y0)
stop(DOOR[1], 1, 1.4, Y0)


def provenance():
    sources = []

    def credit(name, author, license, url, files, change):
        sources.append(dict(name=name, author=author, license=license, url=url, modifications=change,
                            sha256={f.name: sha256(f.read_bytes()).hexdigest() for f in files}))
    pack = sorted({key[0] for key in used if isinstance(key, tuple)})
    credit("Slum Alley", "AtlasKits", "Fab Standard License", "https://www.fab.com/listings/56c35579-348b-41f1-bfe5-a8e738a4e25c",
           [ASSETS / "slum" / f"SM_F05_{name}.glb" for name in pack], "Repainted, simplified, rearranged and baked into lighting atlases")
    for name in ("cooler", "locker-old", "cycle", "charpai", "backpack-black"):
        folder = ASSETS / name
        info = json.loads((folder / "source.json").read_text(encoding="utf-8"))
        credit(info["name"], info["author"], "CC-BY-4.0", info["url"], [folder / f"{name}.glb"], "Simplified, scaled and baked into lighting atlases")
    for folder in sorted((ASSETS / "polyhaven").iterdir()):
        name = folder.name
        scans = [f for f in folder.glob(f"{name}_*.jpg") if any(Path(bpy.path.abspath(i.filepath)).name == f.name for i in bpy.data.images)]
        if name in used:
            scans = sorted(folder.glob("*.gltf"))
        if scans:
            info = json.loads((folder / "source.json").read_text(encoding="utf-8"))
            credit(info["name"], info["author"], "CC0-1.0", info["url"], scans, "Tinted or simplified and baked into lighting atlases")
    for name in ("xcxoec2", "xcxoed3"):
        if name in used:
            credit(f"Bazaar {name}", "Quixel Megascans", "Fab Standard License", "https://www.fab.com/listings/ccde8d34-48fc-4876-b1cd-1658af34ffbb",
                   sorted((ASSETS / "bazaar" / name).glob("*.fbx")), "Simplified and baked into lighting atlases")
    return sources


bpy.context.view_layer.update()
for o in [o for o in scene.objects if o.type == "MESH" and o.matrix_world != Matrix()]:
    o.data = o.data.copy()  # scans project along object axes, so turned pieces need their turn baked in, as the export does
    o.data.transform(o.matrix_basis)
    o.matrix_basis = Matrix()


def reach(start, margin, step=.05):
    """Every spot a body can walk to when it must keep this far from walls: half the width of the path."""
    x0, x1, y0, y1 = WALK
    free = lambda x, y: x0 + margin <= x <= x1 - margin and y0 + margin <= y <= y1 - margin and not any(
        abs(x - a) < w / 2 + margin and abs(y - b) < d / 2 + margin for a, b, w, d in obstacles)
    key = lambda x, y: (round(x / step), round(y / step))
    seen, todo = {key(*start)}, [key(*start)]
    while todo:
        i, k = todo.pop()
        for spot in ((i + 1, k), (i - 1, k), (i, k + 1), (i, k - 1)):
            if spot not in seen and free(spot[0] * step, spot[1] * step):
                seen.add(spot)
                todo.append(spot)
    return lambda x, y, near=.1: any(math.hypot(i * step - x, k * step - y) <= near for i, k in seen)


WALK = [-11.7, 4.4, -1.4, 8.9]
wide, body = reach((-10.6, -.1), .5), reach((-10.6, -.1), .22)
for name, x, y in (("lane exit", -11.15, 0), ("bend", 2.3, 1.8), ("stair foot", 2.5, 8.35), ("doorway", .075, 1.5), ("room", -.5, 2.7)):
    assert wide(x, y), f"no 1 m path to the {name}"
for name, x, y in (("almirah", -1.27, 3.9), ("desk", -.6, 3.9), ("bed", -1.55, 3.4), ("shop", -7.2, .75), ("taps", 2.5, -.4)):
    assert body(x, y), f"the player cannot stand at the {name}"
print("PATHS clear: 1 m wide to exit, bend, stair, doorway and room; almirah, desk, bed, shop and taps reachable", flush=True)
bpy.ops.outliner.orphans_purge(do_recursive=True)
print("TRIANGLES", sum(tris(o) for o in scene.objects if o.type == "MESH"), "objects", len(scene.objects), flush=True)
kit.finish("basti-night" if NIGHT else "basti", WALK, obstacles, [-10.6, 1.6, -.1, math.pi / 2], [-11.5, 0],
           {"top": [.01, .015, .035], "horizon": [.03, .036, .055]} if NIGHT else {"top": [.34, .47, .68], "horizon": [.93, .74, .52]},
           sources=provenance(), chapter="07" if NIGHT else "01,07")
