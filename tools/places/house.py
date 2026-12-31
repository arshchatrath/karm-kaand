"""Chapter 02 family flat. Shape the artwork with --signs, then build through tools/place.py."""
from collections import deque
import json
import math
import os
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
DOWNLOADS = ASSETS / "house-sources" / "polyhaven"
ART = ASSETS / "places" / "house-signs"
LEVEL = Path(__file__).with_name("house-level.json")
WALK = (-3.94, 10.09, -3.44, 3.60)
EXIT = (-2.95, -3.08)
HEIGHT, SOFFIT = 3.05, 2.72
SUN = (.32, -.88, -.36)
EXPOSURE = 1.8  # the same number as in house-effects.json, so the look pictures predict the game
VIEWS = {
    "living": ((-3.35, -2.9, 1.62), (.25, 1.9, 1.12), 19),
    "sitting": ((1.05, -.95, 1.62), (-3.1, 1.55, 1.05), 19),
    "entry": ((1.0, -.55, 1.62), (-2.2, -3.4, 1.12), 19),
    "dining": ((.75, -.35, 1.62), (3.1, -2.75, 1.12), 19),
    "showcase": ((1.55, .35, 1.62), (2.05, 3.4, 1.18), 19),
    "hall": ((1.15, 1.32, 1.64), (6.7, 1.60, 1.40), 24),
    "study": ((6.0, 1.10, 1.63), (8.75, 2.73, 1.21), 19),
    "almirah": ((9.3, 2.0, 1.64), (6.9, -.2, 1.15), 19),
    "window": ((-1.2, 2.3, 1.62), (-1.25, 9, 1.9), 19),
}
VIEWS = {name: VIEWS[name] for name in os.environ.get("HOUSE_VIEWS", ",".join(VIEWS)).split(",")}


def render_art():
    """Draw every print in a browser, because Devanagari needs real text shaping. All names are invented."""
    sys.path.insert(0, str(ROOT / "tools"))
    import coaching

    rng = random.Random(26)
    turn = lambda x, y, a, body: f'<g transform="translate({x:.1f} {y:.1f}) rotate({a:.1f})">{body}</g>'
    svg = lambda w, h, body: (w, h, f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="display:block">{body}</svg>')
    grain = lambda w, h, much=.22, fx=.9, fy=.9: (
        f'<filter id="g"><feTurbulence type="fractalNoise" baseFrequency="{fx} {fy}" numOctaves="3"/>'
        f'<feColorMatrix values="0 0 0 0 .1  0 0 0 0 .07  0 0 0 0 .04  0 0 0 {much*4:.2f} {-much*1.3:.2f}"/></filter>'
        f'<rect width="{w}" height="{h}" filter="url(#g)"/>')

    def lettering(title, caption, ground, ink):
        return (768, 220,
                f'<div class="s v" style="background:{ground};color:{ink};border:12px double {ink};'
                f'padding:15px"><b style="font-size:82px">{title}</b>'
                f'<span style="font-size:45px">{caption}</span></div>')

    # ---------- a knotted wool rug ----------
    def flower(r, petals, a, b, core):
        return "".join(turn(0, 0, i*360/petals, f'<ellipse cy="{-r*.6:.1f}" rx="{r*.25:.1f}" ry="{r*.42:.1f}" fill="{(a, b)[i % 2]}"/>')
                       for i in range(petals)) + f'<circle r="{r*.3:.1f}" fill="{core}"/>'

    def leaf(w, h, colour):
        return f'<path d="M0 0Q{w} {-h*.4:.1f} 0 {-h}Q{-w} {-h*.4:.1f} 0 0" fill="{colour}"/>'

    boteh = ('<path d="M0 15C-15 11-15-8-2-16 6-21 15-17 12-10 7-14 1-9 4-3 11 3 9 14 0 15Z" fill="#c79a5b"/>'
             '<path d="M0 10C-9 7-9-5-2-10 1-4 6 4 0 10Z" fill="#24375a"/><circle cx="-2" cy="2" r="2.6" fill="#e8d6b0"/>')
    W, H = 1500, 1200
    rug = f'<rect width="{W}" height="{H}" fill="#6d211d"/>'
    for y in range(230, H-190, 62):
        for x in range(230, W-190, 62):
            rug += turn(x + (31 if y//62 % 2 else 0), y, 0 if (x//62 + y//62) % 2 else 180, boteh)
    for lobe, reach, ink in ((16, 262, "#24375a"), (16, 244, "#c79a5b"), (16, 232, "#6d211d"), (16, 196, "#dcc79c"), (16, 184, "#31466b"), (8, 118, "#8d3128")):
        rug += f'<g transform="translate({W/2} {H/2}) scale(1.28 1)">' + "".join(
            f'<circle cx="{reach*.86*math.cos(i*math.tau/lobe):.1f}" cy="{reach*.86*math.sin(i*math.tau/lobe):.1f}" r="{reach*.2:.1f}" fill="{ink}"/>'
            for i in range(lobe)) + f'<circle r="{reach*.9:.1f}" fill="{ink}"/></g>'
    for i in range(24):
        a = i*math.tau/24
        rug += turn(W/2+1.28*158*math.cos(a), H/2+158*math.sin(a), 0, flower(19 if i % 2 else 13, 8, "#dcc79c", "#b8694f", "#6d211d"))
        rug += turn(W/2+1.28*213*math.cos(a+.13), H/2+213*math.sin(a+.13), math.degrees(a)+90, leaf(9, 26, "#5f7050"))
    rug += turn(W/2, H/2, 0, flower(104, 16, "#dcc79c", "#c79a5b", "#24375a")) + turn(W/2, H/2, 0, flower(46, 8, "#b8694f", "#dcc79c", "#6d211d"))
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):  # quarter medallions fill the corners of the field
        corner = "".join(f'<path d="M0 0H{r}Q{r*.92} {r*.5} {r*.62} {r*.62} {r*.5} {r*.92} 0 {r}Z" fill="{ink}"/>'
                         for r, ink in ((262, "#c79a5b"), (250, "#24375a"), (196, "#dcc79c"), (186, "#7d2a23")))
        corner += turn(76, 76, 0, flower(52, 8, "#dcc79c", "#c79a5b", "#24375a")) + turn(196, 60, 100, leaf(20, 62, "#5f7050")) + turn(60, 196, 170, leaf(20, 62, "#5f7050"))
        rug += f'<g transform="translate({W/2-sx*(W/2-186)} {H/2-sy*(H/2-186)}) scale({sx} {sy})">{corner}</g>'
    for inset, line, ink in ((9, 18, "#24375a"), (24, 8, "#c79a5b"), (34, 9, "#6d211d"), (102, 124, "#24375a"), (42, 5, "#dcc79c"), (163, 5, "#dcc79c"),
                             (173, 14, "#6d211d"), (184, 6, "#c79a5b")):
        rug += f'<rect x="{inset}" y="{inset}" width="{W-2*inset}" height="{H-2*inset}" fill="none" stroke="{ink}" stroke-width="{line}"/>'
    for length, place in ((W, lambda t, far: (t, H-102 if far else 102)), (H, lambda t, far: (W-102 if far else 102, t))):
        count = round((length-204)/88)
        for i in range(count+1):
            for far in (0, 1):
                x, y = place(102 + (length-204)*i/count, far)
                rug += turn(x, y, 0, flower(40, 8, "#dcc79c", "#b8694f", "#6d211d") if i % 2 else flower(30, 6, "#c79a5b", "#5f7050", "#dcc79c"))
                if i < count:
                    x, y = place(102 + (length-204)*(i+.5)/count, far)
                    rug += turn(x, y, 0 if length == H else 90, leaf(11, 34, "#5f7050") + turn(0, 0, 180, leaf(11, 34, "#8a9a6a")))
    rug += "".join(f'<rect y="{y}" width="{W}" height="{rng.randint(8, 42)}" fill="{rng.choice(("#fff3d8", "#1c0b08"))}" opacity="{rng.uniform(.02, .07):.3f}"/>' for y in range(0, H, 24))
    rug += f'<pattern id="k" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 0H4M0 2H4" stroke="#1a0906" stroke-width=".9" opacity=".34"/><path d="M1 0V4" stroke="#fff0d0" stroke-width=".5" opacity=".16"/></pattern><rect width="{W}" height="{H}" fill="url(#k)"/>' + grain(W, H, .2, .5, .06)

    # ---------- Warli: white rice-paste figures on red earth, a folk style without faces ----------
    def dancer(s, lift):
        return (f'<g transform="scale({s})" stroke="#f3e9d6" stroke-width="2.6" fill="#f3e9d6" stroke-linecap="round" stroke-linejoin="round">'
                f'<circle cy="-39" r="5.4"/><path d="M0-33L-11-20H11ZM0-4L-9-20H9Z"/>'
                f'<path d="M-10-20L-20-{12+lift} -27-{24-lift}M10-20L20-{12+lift} 27-{24-lift}M-3-6L-9 6-6 17-11 18M3-6L8 5 13 14 8 17" fill="none"/></g>')

    def tree(h):
        twigs = "".join(f'<path d="M0 {-h*t:.0f}L{side*h*(.52-.32*t):.0f} {-h*(t+.2):.0f}" />' + "".join(
            f'<path d="M{side*h*(.52-.32*t)*k:.1f} {-h*(t+.2*k):.1f}l{side*5} -9m{-side*5} 9l{side*10} -2"/>' for k in (.3, .45, .6, .75, .9))
            for t in (.3, .42, .54, .66, .78, .88) for side in (-1, 1))
        return f'<g stroke="#f3e9d6" stroke-width="2.4" fill="none" stroke-linecap="round"><path d="M-4 0L0 {-h}L4 0" fill="#f3e9d6"/>{twigs}</g>'

    W, H = 1280, 800
    warli = f'<rect width="{W}" height="{H}" fill="#7b3420"/>'
    for i in range(34):
        a, r = i*.36+.4, 96 + i*7.4
        warli += turn(640+1.35*r*math.cos(a), 430+.86*r*math.sin(a), math.degrees(a)+90, dancer(1.0, i % 3*3))
    warli += turn(640, 462, 0, dancer(1.5, 5)) + '<path d="M664 414q34-30 58-12l-8 16q-26-8-44 10z" fill="#f3e9d6"/>'
    for x, y, h in ((118, 610, 250), (1166, 560, 270), (1010, 214, 120), (262, 228, 130)):
        warli += turn(x, y, 0, tree(h))
    for x, y in ((106, 726), (1130, 712), (244, 744)):
        warli += (f'<g transform="translate({x} {y})" stroke="#f3e9d6" stroke-width="3" fill="none"><path d="M-54 0V-44H54V0ZM-68-42L0-92 68-42Z"/>'
                  + "".join(f'<path d="M{-50+i*10}-42L{-6+i*1.3}-88"/>' for i in range(11)) + "".join(f'<path d="M{-50+i*9} 0V-42"/>' for i in range(4)) + '<path d="M-6 0V-28H14V0"/></g>')
    warli += '<circle cx="1120" cy="142" r="40" fill="#f3e9d6"/>' + "".join(turn(1120, 142, i*15, '<path d="M0-48V-66" stroke="#f3e9d6" stroke-width="4"/>') for i in range(24))
    for i in range(9):
        warli += turn(420+i*48, 96+18*math.sin(i*1.7), 0, '<path d="M-14 0Q-7-12 0 0 7-12 14 0" stroke="#f3e9d6" stroke-width="3" fill="none"/>')
    for inset, step in ((26, 26), (44, 26)):
        warli += f'<rect x="{inset}" y="{inset}" width="{W-2*inset}" height="{H-2*inset}" fill="none" stroke="#f3e9d6" stroke-width="3"/>'
    warli += "".join(f'<path d="M{x} 29l9 13 9-13zM{x} {H-29}l9-13 9 13z" fill="#f3e9d6"/>' for x in range(34, W-40, 22))
    warli += "".join(f'<path d="M29 {y}l13 9-13 9zM{W-29} {y}l-13 9 13 9z" fill="#f3e9d6"/>' for y in range(50, H-60, 22)) + grain(W, H, .26)

    # ---------- a garden pavilion in the manner of court miniatures, and a hill station print ----------
    arch = lambda x, w, top, ink: f'<path d="M{x} 640V{top+60}q0-22 {w*.18:.0f}-30 {w*.12:.0f}-24 {w*.32:.0f}-40 {w*.2:.0f} 16 {w*.32:.0f} 40 {w*.18:.0f} 8 {w*.18:.0f} 30V640Z" fill="{ink}"/>'
    garden = ('<rect width="640" height="800" fill="#e8cf97"/><rect y="330" width="640" height="470" fill="#738a55"/><path d="M0 330q90-60 170-22 120-80 230-10 110-66 240 6V360H0Z" fill="#a8b184"/>'
              '<circle cx="512" cy="118" r="44" fill="#d8683a"/><rect x="104" y="246" width="432" height="396" fill="#efe3cb"/><path d="M84 246H556L530 214H110Z" fill="#a5402c"/>'
              '<path d="M250 214q0-74 70-104 70 30 70 104Z" fill="#efe3cb"/><path d="M316 112h8v-34h-8z" fill="#c8963e"/>' + "".join(f'<path d="M{x} 214q0-34 26-46 26 12 26 46Z" fill="#efe3cb"/>' for x in (126, 462))
              + "".join(arch(x, 112, 330, "#27476a") for x in (128, 264, 400)) + "".join(f'<rect x="{x}" y="262" width="80" height="34" fill="{c}"/>' for x, c in ((144, "#b0583c"), (280, "#5a7a5c"), (416, "#b0583c")))
              + "".join(turn(x, 470, 0, flower(17, 8, "#e6b7a0", "#d98a66", "#c8963e")) for x in (184, 320, 456))
              + '<rect x="70" y="640" width="500" height="22" fill="#d9c39a"/><rect x="236" y="676" width="168" height="124" fill="#7fa3ab"/><path d="M236 676h168l-20 14h-128z" fill="#dccba6"/>'
              + "".join(turn(x, y, 0, leaf(34, 210, "#35523a") + leaf(18, 190, "#476a48")) for x, y in ((66, 660), (574, 660)))
              + "".join(turn(rng.uniform(20, 216) if i % 2 else rng.uniform(424, 620), rng.uniform(690, 786), 0, leaf(4, 20, "#40603c") + turn(0, -20, 0, flower(9, 6, "#d8683a", "#efe3cb", "#c8963e"))) for i in range(34))
              + "".join(f'<rect x="{d}" y="{d}" width="{640-2*d}" height="{800-2*d}" fill="none" stroke="{c}" stroke-width="{w}"/>' for d, w, c in ((14, 28, "#8a2f25"), (34, 9, "#c8963e"), (44, 6, "#27476a")))
              + "".join(turn(x, y, 0, flower(10, 6, "#e8cf97", "#d98a66", "#c8963e")) for x in range(34, 620, 44) for y in (14, 786)) + grain(640, 800, .2))
    hills = ('<defs><linearGradient id="s" x2="0" y2="1"><stop stop-color="#8fa9bb"/><stop offset=".7" stop-color="#ecd3b0"/></linearGradient><filter id="b"><feGaussianBlur stdDeviation="1.6"/></filter></defs><g filter="url(#b)"><rect width="900" height="620" fill="url(#s)"/>'
             + "".join(f'<path d="M0 620V{base}' + "".join(f'L{x} {base - tall*abs(math.sin(x*f+p))*(.6+.4*math.sin(x*.031+p)) - rng.uniform(0, 9):.0f}' for x in range(0, 901, 15)) + f'V620Z" fill="{ink}"/>'
                       for base, tall, f, p, ink in ((330, 200, .0062, .6, "#b9c3c8"), (390, 160, .0083, 1.9, "#8ea0a4"), (450, 120, .0101, .2, "#64807a"), (520, 90, .013, 2.6, "#3f5b4c"), (590, 60, .017, 1.1, "#2a4033")))
             + "".join(turn(rng.uniform(0, 900), rng.uniform(540, 640), 0, f'<path d="M0 0L-11 0 0-{rng.randint(44, 92)} 11 0Z" fill="#1d3026"/>') for _ in range(60)) + '</g>' + grain(900, 620, .16))

    # ---------- a training batch, too far away and too faded to tell who is who ----------
    batch = '<defs><filter id="b"><feGaussianBlur stdDeviation="2.3"/></filter></defs><rect width="900" height="560" fill="#b9a583"/><g filter="url(#b)"><rect y="60" width="900" height="250" fill="#8d7a5e"/>' + "".join(
        f'<rect x="{x}" y="96" width="62" height="150" fill="#5e4e3a"/>' for x in range(30, 900, 112)) + '<rect y="410" width="900" height="150" fill="#a08c69"/>'
    for row, (y, n) in enumerate(((262, 15), (302, 14), (346, 13))):
        for i in range(n):
            x, coat = 450 + (i-(n-1)/2)*56, rng.choice(("#2f271e", "#3a3125", "#4a3e2e", "#8a7859"))
            batch += f'<path d="M{x-21} {y+94}V{y+27}q0-15 21-15t21 15V{y+94}Z" fill="{coat}"/><path d="M{x-5} {y+13}h10l-5 24z" fill="#d8c8a6"/><ellipse cx="{x}" cy="{y-1}" rx="10" ry="13" fill="#7b6449"/><path d="M{x-11} {y-3}q1-14 11-14t11 14q-10-7-22 0z" fill="#2a2119"/>'
    batch += ('</g><rect x="0" y="470" width="900" height="90" fill="#dccdaa"/><text x="450" y="512" font-family="H" font-size="31" font-weight="700" fill="#3b2f20" text-anchor="middle">लोक परीक्षा प्रशिक्षण संस्थान</text>'
              '<text x="450" y="545" font-family="H" font-size="22" fill="#3b2f20" text-anchor="middle">सत्र 1996 · स्मृति चित्र</text>' + grain(900, 560, .3))

    # ---------- a lotus pond and river steps for the walls, and the flats across the road ----------
    petal = lambda a, l, c: turn(0, 0, a, f'<path d="M0 0Q{l*.42} {-l*.5} 0 {-l}Q{-l*.42} {-l*.5} 0 0Z" fill="{c}" stroke="#7d2f45" stroke-width="1.5"/>')
    def lotus_flower(s):
        return "".join(petal(a, 46*s, "#d98a9b") for a in (-78, 78, -52, 52)) + "".join(petal(a, 52*s, "#eab9bd") for a in (-26, 26, 0))
    pond = '<rect width="700" height="900" fill="#17382f"/>'
    for i in range(46):
        x, y, r = rng.uniform(20, 680), rng.uniform(190, 880), rng.uniform(24, 52)
        pond += turn(x, y, rng.uniform(-40, 40), f'<ellipse rx="{r}" ry="{r*.55}" fill="{rng.choice(("#2f6a4b", "#3d7a52", "#24563f"))}" stroke="#88a868" stroke-width="2"/><path d="M0 0L{r} {-r*.1}" stroke="#17382f" stroke-width="5"/>')
    for i in range(17):
        x, y = 60 + (i*157) % 590, 150 + i*42
        pond += f'<path d="M{x} {y}q12 60 -4 130" stroke="#5c8a55" stroke-width="5" fill="none"/>' + turn(x, y, rng.uniform(-12, 12), lotus_flower(rng.uniform(.8, 1.35)))
    pond += '<rect x="10" y="10" width="680" height="880" fill="none" stroke="#c39a4b" stroke-width="12"/><rect x="28" y="28" width="644" height="844" fill="none" stroke="#8d3129" stroke-width="7"/>' + grain(700, 900)

    ghat = '<defs><linearGradient id="d" x2="0" y2="1"><stop stop-color="#e9b98a"/><stop offset="1" stop-color="#f3dcb4"/></linearGradient></defs><rect width="1000" height="640" fill="url(#d)"/><circle cx="760" cy="180" r="52" fill="#e9783f"/>'
    for i in range(11):
        x, h = 30 + i*62, rng.uniform(90, 210)
        c = rng.choice(("#a8553c", "#c58a55", "#8f6a55", "#d3a878"))
        ghat += f'<rect x="{x}" y="{400-h}" width="66" height="{h}" fill="{c}"/>' + "".join(f'<rect x="{x+12+k*22}" y="{415-h+j*42}" width="11" height="20" rx="5" fill="#5b372d"/>' for k in range(2) for j in range(int(h//46)))
        if i % 4 == 1:
            ghat += f'<path d="M{x+5} {400-h}Q{x+12} {330-h} {x+33} {290-h}Q{x+54} {330-h} {x+61} {400-h}Z" fill="#8c3f30"/><path d="M{x+33} {292-h}v-26l22 8-22 8" fill="#d9622e" stroke="#5b372d" stroke-width="2"/>'
    for j in range(6):
        ghat += f'<rect y="{400+j*11}" width="{735+j*22}" height="11" fill="{("#d8b98c", "#b8946c")[j%2]}"/>'
    ghat += '<path d="M0 466H1000V640H0Z" fill="#6f8f93"/><path d="M735 400L845 466H1000V430Z" fill="#8ea6a0" opacity=".6"/>' + "".join(f'<path d="M{rng.uniform(0,940):.0f} {rng.uniform(478,632):.0f}h{rng.uniform(20,90):.0f}" stroke="#cfd6c4" stroke-width="2.5" opacity=".7"/>' for _ in range(80))
    for x, y, s in ((300, 548, 1.2), (640, 520, .8), (820, 585, 1.5)):
        ghat += turn(x, y, 0, f'<path d="M{-70*s} 0Q0 {34*s} {70*s} {-6*s}L{52*s} {18*s}H{-50*s}Z" fill="#4b2f26"/>')
    ghat += grain(1000, 640, .14)

    def facade(wall, trimmer, seed):
        r = random.Random(seed)
        out = f'<rect width="1600" height="1200" fill="{wall}"/>'
        for f in range(4):
            y = f*300
            out += f'<rect y="{y}" width="1600" height="26" fill="{trimmer}"/><rect y="{y+26}" width="1600" height="16" fill="#000" opacity=".2"/>'
            for b in range(5):
                x = b*320
                lit = r.random() < .16
                pane = "#ffd88f" if lit else r.choice(("#3a4348", "#4a5254", "#59564d", "#2f383d"))
                if b in (1, 3):
                    out += f'<rect x="{x+20}" y="{y+42}" width="280" height="258" fill="#000" opacity=".36"/><rect x="{x+48}" y="{y+72}" width="104" height="228" fill="{pane}"/><rect x="{x+182}" y="{y+90}" width="84" height="100" fill="{pane}"/>'
                    if r.random() < .75:
                        out += f'<path d="M{x+30} {y+110}H{x+290}" stroke="#eee" stroke-width="3"/>' + "".join(f'<rect x="{x+36+k*42}" y="{y+110}" width="34" height="{r.uniform(46,92):.0f}" fill="{r.choice(("#b8473a","#e6ddc8","#3e6b8f","#d8a13a","#6c8a5c","#e3b7b0"))}"/>' for k in range(r.randint(2, 6)))
                    out += f'<rect x="{x+12}" y="{y+214}" width="296" height="86" fill="{trimmer}"/>' + "".join(f'<rect x="{x+22+k*20}" y="{y+224}" width="8" height="66" fill="#000" opacity=".28"/>' for k in range(14))
                    if r.random() < .6:
                        out += "".join(f'<ellipse cx="{x+40+k*30}" cy="{y+208}" rx="17" ry="20" fill="{r.choice(("#4f7044","#64834d","#3d5b3a"))}"/>' for k in range(r.randint(2, 7)))
                else:
                    out += f'<rect x="{x+70}" y="{y+76}" width="180" height="20" fill="{trimmer}"/><rect x="{x+70}" y="{y+96}" width="180" height="12" fill="#000" opacity=".35"/><rect x="{x+84}" y="{y+100}" width="152" height="126" fill="{pane}"/><path d="M{x+135} {y+100}v126M{x+185} {y+100}v126M{x+84} {y+150}h152" stroke="#ded6c4" stroke-width="6"/>'
                    if r.random() < .55:
                        out += f'<rect x="{x+96}" y="{y+240}" width="86" height="50" fill="#d9d7cc"/><circle cx="{x+134}" cy="{y+265}" r="20" fill="#6f726c"/>'
                if r.random() < .6:
                    out += f'<path d="M{x+r.uniform(5,60):.0f} {y+30}v{r.uniform(80,250):.0f}" stroke="#2b241c" stroke-width="{r.uniform(6,26):.0f}" opacity=".13"/>'
            out += f'<rect x="8" y="{y}" width="9" height="300" fill="#6b5a4a"/>'
        return svg(1600, 1200, out + grain(1600, 1200, .16, .35, .02))

    # ---------- print and paper ----------
    words = "दिनांक परीक्षा परिषद आदेश कार्यालय सूची केंद्र प्रभारी समिति बैठक विवरण संशोधन प्रस्ताव अनुमोदन शाखा अधीक्षक प्रश्नपत्र वितरण निरीक्षण रिपोर्ट सत्यापन".split()
    prose = lambda n: " ".join(rng.choices(words, k=n)) + "।"
    paper = (760, 560, '<div style="position:absolute;inset:0;background:#d8d0bb;color:#2a2622;padding:16px 26px;overflow:hidden">'
             '<div style="display:flex;justify-content:space-between;font-size:13px;border-bottom:2px solid #333"><span>नगर संस्करण</span><span>सोमवार</span><span>मूल्य ₹5</span></div>'
             '<div style="font:74px/1.16 Y;text-align:center;color:#8f1d18;border-bottom:4px double #333">नवकिरण संवाद</div>'
             '<b style="display:block;font-size:46px;line-height:1.16;margin:9px 0 2px">परीक्षा की तारीख़ तीसरी बार बदली</b><div style="font-size:21px;margin-bottom:9px">परिषद ने कहा: इस बार पक्का · छात्र बोले: पिछली बार भी यही सुना था</div>'
             '<div style="columns:3;column-gap:18px;font-size:14px;line-height:1.42;text-align:justify"><div style="height:118px;background:linear-gradient(#a9aca6 45%,#77715f 45%);margin-bottom:6px;display:flex;align-items:flex-end;justify-content:center">'
             '<div style="width:64%;height:74px;background:#8d8673;border-top:9px solid #5e5848"></div></div>' + "".join(f"<p>{prose(22)}</p>" for _ in range(3))
             + '<b style="font-size:21px;line-height:1.2;display:block;margin:6px 0">पेपर पूरी तरह सुरक्षित: अधिकारी</b>' + "".join(f"<p>{prose(20)}</p>" for _ in range(5)) + "</div></div>")
    days = "".join(f'<td style="padding:5px 0;color:{"#b3231c" if (d+1) % 7 == 6 else "#27231d"}">{d if d > 0 else ""}</td>' + ("</tr><tr>" if (d+1) % 7 == 5 else "") for d in range(-1, 32))
    calendar = (440, 660, '<div style="position:absolute;inset:0;background:#ece3cd;color:#27231d;text-align:center"><div style="height:252px;background:#e0b04a;position:relative;overflow:hidden">'
                f'<svg width="440" height="252"><circle cx="220" cy="150" r="112" fill="#c9502e"/>{turn(220, 150, 0, flower(104, 16, "#f0d58d", "#e08a4a", "#8a2a20"))}{turn(220, 150, 0, flower(48, 12, "#f6e6b8", "#e0b04a", "#c9502e"))}</svg></div>'
                '<div style="background:#8a2a20;color:#f6e6b8;font:40px/1.3 Y;padding-top:5px">मंगलदीप मसाले</div><div style="font-size:17px;background:#8a2a20;color:#f6e6b8;padding-bottom:7px">हर घर की शान, हर दाल की जान</div>'
                '<b style="display:block;font-size:42px;line-height:1.3;color:#b3231c">दिसंबर</b><table style="width:92%;margin:0 4%;font:700 25px H;border-collapse:collapse"><tr style="font-size:17px;color:#6b5a40">'
                + "".join(f"<td>{d}</td>" for d in "रवि सोम मंगल बुध गुरु शुक्र शनि".split()) + f"</tr><tr>{days}</tr></table></div>")
    honour = lambda title, line, ink, ground: (640, 460, f'<div class="s v" style="background:{ground};color:#2e2a22;padding:34px 46px;border:16px solid {ink};outline:3px solid #c8963e;outline-offset:-27px">'
                                               f'<span style="font:52px Y;color:{ink}">{title}</span><span style="font-size:22px">समता परीक्षा परिषद की ओर से</span><b style="font-size:36px">श्री विराज अवस्थी</b>'
                                               f'<span style="font-size:20px;line-height:1.45">{line}</span><div style="display:flex;justify-content:space-between;width:100%;font-size:17px;align-items:flex-end"><span>दिनांक 14 मार्च</span>'
                                               f'<i style="width:62px;height:62px;border-radius:50%;background:radial-gradient(#e2b95c 40%,#b07b26 42%,#e2b95c 60%,#a06c1f)"></i><span>अध्यक्ष</span></div></div>')
    note = lambda title, lines, tint: (420, 594, f'<div style="position:absolute;inset:0;background:{tint};color:#26303f;padding:34px 34px 20px 62px;border-left:46px solid #0000;box-shadow:inset 54px 0 0 -52px #b0453a;overflow:hidden">'
                                       f'<div style="text-align:center;font-size:18px">समता परीक्षा परिषद</div><h1 style="font-size:31px;text-align:center;border-bottom:2px solid #555;margin:2px 0 14px">{title}</h1>'
                                       + "".join(f'<p style="font-size:18px;line-height:1.55;margin-bottom:9px">{i+1}. {prose(rng.randint(8, 15))}</p>' for i in range(lines)) + '<p style="text-align:right;font-size:21px;color:#23408c;margin-top:16px"><i>वि. अवस्थी</i></p></div>')
    news = (1280, 720, '<div style="position:absolute;inset:0;background:radial-gradient(circle at 70% 34%,#315e9e,#0d1a3a 62%);overflow:hidden">'
            '<svg style="position:absolute" width="1280" height="720"><g fill="none" stroke="#7fb0e6" opacity=".34" stroke-width="3">' + "".join(f'<ellipse cx="900" cy="250" rx="{r}" ry="196"/><path d="M704 {54+r*1.9}H1096"/>' for r in (34, 88, 138, 178, 196)) + '</g>'
            '<rect x="96" y="96" width="470" height="330" rx="10" fill="#e8e2d2"/><path d="M150 380V226H512V380ZM130 226L331 142 532 226Z" fill="#a08a63"/><path d="M176 380V250h34V380zM238 380V250h34V380zM300 380V250h62V380zM390 380V250h34V380zM452 380V250h34V380z" fill="#5a4a34"/>'
            '<path d="M270 312l122-30 10 40-122 30z" fill="#b3231c"/><text x="338" y="331" font-family="H" font-weight="700" font-size="29" fill="#fff" text-anchor="middle" transform="rotate(-14 338 326)">स्थगित</text></svg>'
            '<b style="position:absolute;left:52px;top:448px;background:#c8201a;font-size:44px;padding:9px 24px 3px">ब्रेकिंग न्यूज़</b><b style="position:absolute;left:52px;right:52px;top:512px;background:#f4f0e4;color:#14203c;font-size:71px;line-height:1.12;padding:14px 24px 2px">परीक्षा की तारीख़ फिर बदली</b>'
            '<div style="position:absolute;left:0;right:0;bottom:0;background:#e9b824;color:#241505;font-size:37px;padding:12px 30px 5px;white-space:nowrap">पेपर सुरक्षित है, हमने ख़ुद ताला देखा: परिषद &nbsp;●&nbsp; कोचिंग ने घोषित किए 214 टॉपर</div>'
            '<div style="position:absolute;right:42px;top:34px;background:#c8201a;font:46px Y;padding:12px 22px 2px">तड़का न्यूज़ <span style="font:700 24px H">24×7</span></div></div>')
    mat = svg(900, 540, '<rect width="900" height="540" fill="#7a5530"/><rect x="26" y="26" width="848" height="488" fill="none" stroke="#2c1c10" stroke-width="16"/>'
              '<text x="450" y="322" font-family="Y" font-size="150" fill="#2c1c10" text-anchor="middle">स्वागतम्</text>' + "".join(turn(x, y, 0, flower(36, 8, "#2c1c10", "#5b3a1e", "#7a5530")) for x in (100, 800) for y in (104, 436)) + grain(900, 540, .5))
    bloom = "".join(turn(x, y, a, f'<path d="M0 0Q26-70 0-150T14-262" stroke="#7d2530" stroke-width="5" fill="none"/>' + "".join(turn(sx, sy, b, leaf(15, 48, "#7a2430")) for sx, sy, b in ((7, -48, 60), (4, -96, -58), (-4, -160, 54), (3, -210, -50)))
                         + turn(14, -270, 0, flower(48, 8, "#c98a86", "#a94f55", "#e6c79a"))) for x, y, a in ((180, 760, 4), (330, 730, 22), (70, 700, -16)))
    fridge = svg(480, 800, '<defs><linearGradient id="w" x2="1" y2="1"><stop stop-color="#4a0d16"/><stop offset=".5" stop-color="#6a1521"/><stop offset="1" stop-color="#36070e"/></linearGradient></defs><rect width="480" height="800" fill="url(#w)"/>' + bloom)
    cover = lambda no, subject, tint: (560, 400, f'<div style="position:absolute;inset:0;background:{tint};color:#2b2418;padding:22px 30px"><div style="text-align:center;font-size:24px">समता परीक्षा परिषद</div>'
                                       f'<div style="display:flex;justify-content:space-between;font-size:21px;border-bottom:2px solid #4a3d28;padding:8px 0"><span>फ़ाइल सं. {no}</span><span>गोपनीय</span></div>'
                                       f'<b style="display:block;font-size:42px;line-height:1.3;margin-top:44px;text-align:center">{subject}</b></div>')

    coaching.SIGNS = {
        "name": lettering("विराज अवस्थी", "परीक्षा प्रशासन", "#c19b57", "#33271e"),
        "award": lettering("समता परीक्षा परिषद", "दीर्घ सेवा सम्मान", "#d9bd72", "#4a331f"),
        "award2": lettering("उत्कृष्ट प्रशासक", "राज्य स्तरीय समारोह", "#c9ccc8", "#26334a"),
        "law": lettering("सेवा नियम", "संकलन", "#537364", "#f1dfb7"),
        "manual": lettering("परीक्षा संचालन", "कार्य पुस्तिका", "#874f39", "#f1e1c2"),
        "shrine": (560, 560, '<div class="s v" style="background:radial-gradient(#d9582e,#8a1c16 78%);color:#f5d089;border:16px double #e3b04b;padding:30px"><span style="font:210px/1 Y;padding-top:40px">ॐ</span><span style="font:62px Y">शुभ लाभ</span></div>'),
        "rug": svg(1500, 1200, rug), "warli": svg(1280, 800, warli), "garden": svg(640, 800, garden), "hills": svg(900, 620, hills), "lotus": svg(700, 900, pond), "ghat": svg(1000, 640, ghat),
        "flats1": facade("#cdb48e", "#e4d6b8", 5), "flats2": facade("#b98a72", "#d9c6ab", 9), "batch": svg(900, 560, batch),
        "paper": paper, "calendar": calendar, "news": news, "mat": mat, "fridge": fridge,
        "honour1": honour("प्रशस्ति पत्र", "निष्पक्ष एवं शांतिपूर्ण परीक्षा संचालन में<br>उल्लेखनीय योगदान के लिए", "#7a2a22", "#ece2c9"),
        "honour2": honour("सम्मान पत्र", "पच्चीस वर्ष की निष्ठापूर्ण सेवा<br>पूर्ण करने के उपलक्ष्य में", "#27476a", "#e9e4d4"),
        "note1": note("कार्यालय टिप्पणी", 5, "#e4ead7"), "note2": note("बैठक का कार्यवृत्त", 6, "#efe9da"),
        "file1": cover("214/परीक्षा", "प्रश्नपत्र मुद्रण", "#c9a86a"), "file2": cover("96/केंद्र", "केंद्र आवंटन सूची", "#b98f86"),
    }
    coaching.signs(ART)


def check_paths(obstacles, level):
    """Flood the game's obstacle rectangles at character radius and at 1 m clearance."""
    x0, x1, y0, y1 = WALK

    def clear(x, y, gap):
        return all(abs(x-a) > w/2 + gap or abs(y-b) > d/2 + gap for a, b, w, d in obstacles)

    def flood(gap):
        free = {(i, j) for i in range(math.ceil(x0*10), math.ceil(x1*10))
                for j in range(math.ceil(y0*10), math.ceil(y1*10)) if clear(i/10, j/10, gap)}
        first = min(free, key=lambda c: math.dist((c[0]/10, c[1]/10), level["spawn"][:2]))
        seen, queue = {first}, deque([first])
        while queue:
            i, j = queue.popleft()
            for cell in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                if cell in free and cell not in seen:
                    seen.add(cell)
                    queue.append(cell)
        return [(x/10, y/10) for x, y in seen]

    wide, narrow = flood(.49), flood(.22)

    def near(cells, at):
        return min(math.dist(point, at[:2]) for point in cells)

    faults = [goal["id"] for goal in level["objectives"] if near(wide, goal["at"]) >= goal["radius"]]
    faults += [hide["name"] for hide in level["hides"] if near(narrow, hide["at"]) > .16]
    faults += [str(at) for at in [*level["checkpoints"], EXIT] if near(narrow, at) > .16]
    patrol = []
    for route in level["routes"]:
        for start, end in zip(route, route[1:]):
            for t in range(21):
                x, y = (a+(b-a)*t/20 for a, b in zip(start, end))
                patrol.append((x, y))
                if not clear(x, y, .3):
                    faults.append(f"patrol at {x:.2f}, {y:.2f}")
                    break
    for hide in level["hides"]:
        at = hide["at"]
        cover = sum(any(not clear(*(a+(b-a)*t/40 for a, b in zip(eye, at)), 0)
                        for t in range(1, 40)) for eye in patrol)
        print(f"HIDE {hide['name']}: blocked sightline from {cover}/{len(patrol)} patrol samples", flush=True)
        if cover < len(patrol)/2:
            faults.append(f"exposed hide: {hide['name']}")
    if faults:
        raise ValueError("House path or cover blocked: " + ", ".join(faults))
    print(f"PATHS clear: {len(level['objectives'])} objectives, {len(level['hides'])} hides, "
          f"{len(level['checkpoints'])} checkpoints and exit", flush=True)


def build():
    import bmesh
    import bpy
    from mathutils import Matrix, Vector, geometry

    from interior_detail import separate_height
    import place_kit as kit

    level = json.loads(LEVEL.read_text(encoding="utf-8"))
    rng = random.Random(2202)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = math.log2(EXPOSURE)
    obstacles = []

    def shader(mat):
        return mat.node_tree, next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

    def tone(name, colour, rough=.63, metal=0, dirt=.14):
        return kit.surface(name, tint=colour, rough=rough, metal=metal, dirt=dirt)

    def surface(name, src, color, metres, dirt=.12, local=False):
        library = kit.PH
        if local:
            kit.PH = DOWNLOADS
        try:
            return kit.surface(name, src, color, metres, dirt=dirt)
        finally:
            kit.PH = library

    def roughen(mat, roughness, bump):
        t, bsdf = shader(mat)
        for link in list(bsdf.inputs["Roughness"].links):
            t.links.remove(link)
        bsdf.inputs["Roughness"].default_value = roughness
        for node in t.nodes:
            if node.type == "BUMP":
                node.inputs["Distance"].default_value = bump

    # Mean linear colour of each scan. Dividing by it makes the second argument the real wall colour.
    means = {"painted_plaster_wall": (.407, .366, .35), "cotton_jersey": (.54, .405, .337),
             "Marble020": (.446, .367, .305), "oak_veneer_01": (.359, .21, .097), "fabric_leather_02": (.22, .077, .011)}

    def scan(name, src, albedo, metres, rough=.6, bump=.003, dirt=.05, clean=0):
        """clean fades the scan's stains towards the plain paint colour."""
        tint = tuple(a/m for a, m in zip(albedo, means[src]))
        mat = surface(name, src, tint, metres, dirt, (DOWNLOADS / src).is_dir())
        roughen(mat, rough, bump)
        if clean:
            t, bsdf = shader(mat)
            socket = bsdf.inputs["Base Color"]
            t.links.new(kit.blend(t, clean, socket.links[0].from_socket, albedo), socket)
        return mat

    ivory = scan("Warm ivory paint", "painted_plaster_wall", (.75, .72, .66), 3.6, .6, .0015, 0, .84)
    sage = scan("Study sage paint", "painted_plaster_wall", (.40, .45, .34), 3.6, .6, .0015, 0, .84)
    rose = scan("Dining wall, muted terracotta rose", "painted_plaster_wall", (.62, .39, .28), 3.6, .6, .0015, 0, .84)
    ceiling = scan("Off-white ceiling paint", "painted_plaster_wall", (.83, .82, .80), 5.1, .7, .0006, 0, .92)
    wood = scan("Polished teak", "oak_veneer_01", (.31, .155, .066), 2.1, .3, .001)
    trim = scan("Dark stained wood", "oak_veneer_01", (.15, .072, .034), 1.7, .32, .001)
    marble = scan("Polished cream marble tile", "Marble020", (.62, .58, .52), 2.85, .16, .0004, .03, .45)

    # Sample a different section of the scan in each .8 m tile to break repeated veins.
    tree, bsdf = shader(marble)
    mapping = next(n for n in tree.nodes if n.type == "MAPPING")
    geo = next(n for n in tree.nodes if n.type == "NEW_GEOMETRY").outputs["Position"]

    def vector(op, left, right=None):
        node = tree.nodes.new("ShaderNodeVectorMath")
        node.operation = op
        tree.links.new(left, node.inputs[0])
        if hasattr(right, "links"):
            tree.links.new(right, node.inputs[1])
        elif right is not None:
            node.inputs[1].default_value = right
        return node.outputs["Vector"]

    tiles = vector("FLOOR", vector("MULTIPLY", geo, (1.25, 1.25, 0)))
    scramble = tree.nodes.new("ShaderNodeTexWhiteNoise")
    tree.links.new(tiles, scramble.inputs["Vector"])
    tree.links.new(vector("ADD", geo, vector("MULTIPLY", scramble.outputs["Color"], (3.8, 3.8, 0))), mapping.inputs["Vector"])

    # Thin grout lines on the same .8 m grid, painted so they stay flat and never flicker.
    split = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(geo, split.inputs[0])
    lines = []
    for axis in ("X", "Y"):
        across = kit.calc(tree, "FRACT", kit.calc(tree, "MULTIPLY", split.outputs[axis], 1.25, clamp=False), clamp=False)
        lines.append(kit.calc(tree, "LESS_THAN", kit.calc(tree, "MINIMUM", across, kit.calc(tree, "SUBTRACT", 1, across)), .0042))
    grout = kit.calc(tree, "MAXIMUM", *lines)
    tile_tone = kit.calc(tree, "ADD", kit.calc(tree, "MULTIPLY", scramble.outputs["Value"], .13), .90, clamp=False)
    base = bsdf.inputs["Base Color"]
    varied = tree.nodes.new("ShaderNodeVectorMath")
    varied.operation = "SCALE"
    tree.links.new(base.links[0].from_socket, varied.inputs[0])
    tree.links.new(tile_tone, varied.inputs["Scale"])
    tree.links.new(kit.blend(tree, grout, varied.outputs[0], (.27, .22, .165)), base)
    tree.links.new(kit.calc(tree, "ADD", kit.calc(tree, "MULTIPLY", grout, .5), .16), bsdf.inputs["Roughness"])

    def fabric(name, albedo, metres, back_colour, through, clear=0):
        """Curtain cloth: part of the daylight comes through it, and a sheer also shows what is behind."""
        mat = scan(name, "cotton_jersey", albedo, metres, .85, .002, .01)
        t, bsdf = shader(mat)
        back = t.nodes.new("ShaderNodeBsdfTranslucent")
        back.inputs["Color"].default_value = (*back_colour, 1)
        out = bsdf.outputs[0]
        layers = [(back, through)]
        if clear:
            layers.append((t.nodes.new("ShaderNodeBsdfTransparent"), clear))
        for node, much in layers:
            layer = t.nodes.new("ShaderNodeMixShader")
            layer.inputs[0].default_value = much
            t.links.new(out, layer.inputs[1])
            t.links.new(node.outputs[0], layer.inputs[2])
            out = layer.outputs[0]
        t.links.new(out, next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
        return mat

    linen = fabric("Ivory cotton voile", (.84, .83, .80), .41, (.80, .75, .66), .5, .22)
    drape = fabric("Old gold curtain cloth", (.50, .38, .21), .41, (.50, .33, .16), .25)
    maroon = scan("Maroon upholstery cotton", "cotton_jersey", (.30, .05, .045), .25, .9, .003)
    mustard = scan("Mustard cushion cotton", "cotton_jersey", (.62, .36, .08), .25, .9, .003)
    basalt = tone("Stone borders", (.113, .088, .062), .36)
    steel = tone("Brushed stainless steel", (.50, .52, .51), .28, .68)
    bronze = tone("Antiqued brass", (.61, .35, .104), .3, .65)
    black = tone("Black enamel and ebonite", (.027, .031, .025), .37)
    ceramic = tone("Warm white enamel", (.73, .69, .59), .32)
    paper = tone("Uncoated ivory paper", (.72, .67, .55), .8)
    seal = tone("Wine ledger cloth", (.243, .063, .048), .8)
    glass_edge = tone("Glass edges and shelf reflections", (.27, .41, .39), .20, .3)
    glow = tone("Warm lamp filament", (.89, .48, .15), .29)
    _, emitter = shader(glow)
    emitter.inputs["Emission Color"].default_value = (1.0, .61, .29, 1)
    emitter.inputs["Emission Strength"].default_value = 2.0
    opal = tone("Warm milk glass", (.80, .73, .59), .27)
    _, diffuser = shader(opal)
    diffuser.inputs["Emission Color"].default_value = (1.0, .78, .55, 1)
    diffuser.inputs["Emission Strength"].default_value = .78

    teal = tone("Deep teal ledger cloth", (.065, .141, .128), .75)
    cotton = tone("Buff file card", (.60, .46, .27), .85)
    greens = tone("Cut stems", (.17, .24, .067), .65)
    leaf = tone("Glossy leaves", (.075, .17, .045), .38)
    soil = tone("Potting soil", (.07, .042, .025), .95)
    tea = tone("Milk tea", (.45, .21, .075), .2)
    saffron = tone("Marigold, orange", (.85, .24, .015), .8)
    turmeric = tone("Marigold, yellow", (.88, .50, .03), .8)
    silver = tone("Silver plate", (.72, .72, .70), .25, .6)
    stone = tone("White marble top", (.78, .75, .69), .15)
    pickle = tone("Mango pickle", (.42, .11, .015), .25)
    wine = tone("Wine red refrigerator", (.23, .022, .028), .22)
    water_blue = tone("Water behind plastic", (.30, .48, .55), .15)
    enamel = tone("Grey-green almirah enamel", (.31, .36, .31), .36)
    carton = tone("Corrugated carton", (.42, .28, .15), .85)

    def lit(name, colour, strength):
        mat = tone(name, colour, .5, dirt=0)
        _, bsdf = shader(mat)
        bsdf.inputs["Emission Color"].default_value = (*colour, 1)
        bsdf.inputs["Emission Strength"].default_value = strength
        return mat

    flame = lit("Lamp flame", (1, .62, .22), 2)
    frosted = lit("Frosted glass, kitchen light on", (.95, .76, .48), .24)
    shade_cloth = lit("Lampshade cloth", (.95, .70, .42), .75)

    def block(name, at, size, mat, part="shell", bevel=0):
        lo = tuple(a - b/2 for a, b in zip(at, size))
        hi = tuple(a + b/2 for a, b in zip(at, size))
        obj = kit.part(kit.box(name, lo, hi, mat), part)
        if bevel:
            mod = obj.modifiers.new("Soft edges", "BEVEL")
            mod.width, mod.segments = bevel, 2 if max(size) > .7 else 1
            obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
        return obj

    def quad(name, verts, mat, group):
        return kit.part(kit.mesh(name, verts, [(0, 1, 2, 3)], mat,
                                 [(0, 0), (1, 0), (1, 1), (0, 1)]), group)

    def floor(name, area, z, mat, group="ground"):
        x0, x1, y0, y1 = area
        return quad(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mat, group)

    def wall(name, axis, fixed, lo, hi, mat=ivory, bottom=0, top=HEIGHT, collide=True, thick=.16):
        middle = (lo+hi)/2
        at = (middle, fixed) if axis == "x" else (fixed, middle)
        size = (hi-lo, thick) if axis == "x" else (thick, hi-lo)
        block(name, (*at, (top+bottom)/2), (*size, top-bottom), mat)
        if collide:
            obstacles.append((*at, *size))
        if bottom == 0:
            base = (hi-lo, thick+.021) if axis == "x" else (thick+.021, hi-lo)
            block("Dark stone skirting", (*at, .05), (*base, .10), basalt)
        if top == HEIGHT:
            crown = (hi-lo, thick+.065) if axis == "x" else (thick+.065, hi-lo)
            block("Cove trim", (*at, HEIGHT-.052), (*crown, .065), ceiling)

    def rod(name, start, end, radius, mat, group="objects", sides=12):
        direction = Vector(end) - Vector(start)
        bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=direction.length,
                                           location=Vector(start) + direction/2,
                                           rotation=direction.to_track_quat("Z", "Y").to_euler())
        obj = bpy.context.object
        obj.name = name
        obj.data.materials.append(mat)
        for polygon in obj.data.polygons:
            polygon.use_smooth = len(polygon.vertices) == 4
        return kit.part(obj, group)

    def oval(name, at, radii, mat, group="objects", segments=14):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=segments//2+1, location=at)
        obj = bpy.context.object
        obj.name, obj.scale = name, radii
        obj.data.materials.append(mat)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        return kit.part(obj, group)

    def photo_material(name):
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        mat = tone(name, (.45, .37, .24), .67, dirt=0)
        t, bsdf = shader(mat)
        im = t.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(str(ART / f"{name}.png"), check_existing=True)
        t.links.new(im.outputs["Color"], bsdf.inputs["Base Color"])
        if name == "news":
            t.links.new(im.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = .55
        return mat

    def print_on_wall(name, x, y, bottom, width, height, axis="x", flip=False, frame=True):
        frame_mat = bronze if name in ("lotus", "garden", "warli") else trim
        sign = -1 if flip else 1
        if axis == "x":
            verts = [(x-width/2*sign, y, bottom), (x+width/2*sign, y, bottom),
                     (x+width/2*sign, y, bottom+height), (x-width/2*sign, y, bottom+height)]
            mount = (x, y)
        else:
            verts = [(x, y-width/2*sign, bottom), (x, y+width/2*sign, bottom),
                     (x, y+width/2*sign, bottom+height), (x, y-width/2*sign, bottom+height)]
            mount = (x, y)
        if frame:
            edge = lambda along, z, w, h: block(
                "Frame of " + name, (mount[0]+(along if axis == "x" else 0), mount[1]+(along if axis == "y" else 0), z),
                (w, .036, h) if axis == "x" else (.036, w, h), frame_mat, "objects")
            for side in (-1, 1):
                edge(side*(width/2+.014), bottom+height/2, .034, height+.062)
                edge(0, bottom+height/2+side*(height/2+.014), width+.01, .034)
        return quad(name, verts, photo_material(name), "signs")

    def asset(name, limit=None, drop=(), only=(), tint=None):
        """Preserve the placements of compound glTF components when centring a prop."""
        folder = DOWNLOADS / name if (DOWNLOADS / name / f"{name}.gltf").is_file() else kit.PH / name
        kit.credit(folder, name)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(folder / f"{name}.gltf"))
        imported = set(bpy.data.objects) - before
        meshes = sorted((obj for obj in imported if obj.type == "MESH" and (not only or obj.name.startswith(only))
                         and not any(key in obj.name for key in drop)), key=lambda obj: obj.name)
        for obj in meshes:
            transform = obj.matrix_world.copy()
            obj.parent = None
            obj.matrix_world = transform
        bpy.ops.object.select_all(action="DESELECT")
        for obj in meshes:
            obj.select_set(True)
        obj = meshes[0]
        bpy.context.view_layer.objects.active = obj
        if len(meshes) > 1:
            bpy.ops.object.join()
        obj.data.transform(obj.matrix_world)
        if drop:
            gone = {i for i, m in enumerate(obj.data.materials) if any(key in m.name for key in drop)}
            shape = bmesh.new()
            shape.from_mesh(obj.data)
            bmesh.ops.delete(shape, geom=[f for f in shape.faces if f.material_index in gone], context="FACES")
            shape.to_mesh(obj.data)
            shape.free()
        for mat in obj.data.materials if tint else ():
            t, bsdf = shader(mat)
            socket = bsdf.inputs["Base Color"]
            t.links.new(kit.blend(t, 1, socket.links[0].from_socket, tint, "MULTIPLY"), socket)
        coords = [v.co for v in obj.data.vertices]
        lo = Vector(tuple(min(p[i] for p in coords) for i in range(3)))
        hi = Vector(tuple(max(p[i] for p in coords) for i in range(3)))
        obj.data.transform(Matrix.Translation((-(hi.x+lo.x)/2, -(hi.y+lo.y)/2, -lo.z)))
        obj.matrix_world = Matrix.Identity(4)
        if obj.data.shape_keys:
            obj.shape_key_clear()
        if limit and kit.tris(obj) > limit:
            simplify = obj.modifiers.new("Asset triangle budget", "DECIMATE")
            simplify.ratio = limit / kit.tris(obj)
            bpy.ops.object.modifier_apply(modifier=simplify.name)
        data = obj.data
        for item in list(bpy.data.objects):
            if item in imported:
                bpy.data.objects.remove(item, do_unlink=True)
        return data, tuple(hi-lo)

    def prop(name, item, at, size, yaw=0, group="furniture", limit=None, collision=False):
        dims = item[1]
        if isinstance(size, (int, float)):
            size = tuple(d*size/dims[2] for d in dims)
        obj = kit.part(kit.put(item, at, yaw, tuple(t/d for t, d in zip(size, dims)), limit), group)
        obj.name = name
        if collision:
            width, depth = size[:2]
            c, s = abs(math.cos(yaw)), abs(math.sin(yaw))
            obstacles.append((*at[:2], width*c+depth*s, width*s+depth*c))
        return obj

    def light(name, kind, at, colour, energy, size, to=None):
        data = bpy.data.lights.new(name, kind)
        data.energy, data.color = energy, colour
        if kind == "SUN":
            data.angle = size
        elif kind == "AREA":
            data.shape, data.size = "DISK", size
        else:
            data.shadow_soft_size = size
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = at
        obj.visible_camera = False
        if to is not None:
            obj.rotation_euler = Vector(to).to_track_quat("-Z", "Y").to_euler()
        return obj

    def lathe(name, at, profile, mat, group="objects", n=16):
        verts = [(at[0]+r*math.cos(i*math.tau/n), at[1]+r*math.sin(i*math.tau/n), at[2]+h) for r, h in profile for i in range(n)]
        faces = [(j*n+i, j*n+(i+1)%n, (j+1)*n+(i+1)%n, (j+1)*n+i) for j in range(len(profile)-1) for i in range(n)]
        obj = kit.part(kit.mesh(name, verts, faces, mat), group)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        return obj

    def cup(name, x, y, z, scale=1, mat=steel):
        profile = [(.001, 0), (.033, 0), (.039, .105), (.035, .105), (.030, .013), (.001, .013)]
        lathe(name, (x, y, z), [(r*scale, h*scale) for r, h in profile], mat)

    def trophy(x, y, z, h, mat):
        block("Trophy base", (x, y, z+.025), (.10, .10, .05), black, "objects")
        lathe("Service trophy", (x, y, z+.05), [(r*h, t*h) for r, t in ((.14, 0), (.05, .08), (.035, .28), (.07, .34),
              (.17, .52), (.2, .78), (.19, .78), (.10, .5), (.001, .46))], mat)
        for side in (-1, 1):
            for a, b in (((.19, .74), (.30, .68)), ((.30, .68), (.27, .54)), ((.27, .54), (.15, .5))):
                rod("Trophy handle", (x+side*a[0]*h, y, z+.05+a[1]*h), (x+side*b[0]*h, y, z+.05+b[1]*h), .012*h/.25, mat, sides=6)

    def switchboard(x, y, z, axis="x", flip=False, group="objects"):
        """axis and flip as in print_on_wall; x or y is the face of the wall."""
        out = (0, 1 if flip else -1) if axis == "x" else (-1 if flip else 1, 0)
        across = (0, 1) if out[0] else (1, 0)
        put = lambda name, off, up, w, h, deep, mat: block(
            name, (x+out[0]*deep/2+across[0]*off, y+out[1]*deep/2+across[1]*off, z+up),
            (w*across[0]+deep*abs(out[0]), w*across[1]+deep*abs(out[1]), h), mat, group)
        put("Switchboard plate", 0, 0, .21, .11, .014, ceramic)
        for i in range(4):
            put("Switch", -.075+i*.038, 0, .026, .048, .021, paper if i % 3 else cotton)
        put("Socket", .078, 0, .042, .055, .017, basalt)

    def stack(x, y, z, n, covers, size=(.25, .34), cover=None):
        """Tied office files, slightly crooked. cover prints the top one."""
        for i in range(n):
            thick = rng.uniform(.018, .042)
            dx, dy = rng.uniform(-.012, .012), rng.uniform(-.012, .012)
            block("File cover", (x+dx, y+dy, z+thick/2), (*size, thick), covers[i % len(covers)], "objects")
            block("File pages", (x+dx+.004, y+dy, z+thick/2), (size[0]+.004, size[1]-.02, thick-.008), paper, "objects")
            z += thick
        block("Red file tape", (x, y, z+.001), (size[0]+.02, .014, .003), seal, "objects")
        if cover:
            quad(cover, [(x-size[0]/2, y+size[1]/2, z+.003), (x-size[0]/2, y-size[1]/2, z+.003),
                         (x+size[0]/2, y-size[1]/2, z+.003), (x+size[0]/2, y+size[1]/2, z+.003)], photo_material(cover), "signs")
        return z

    def foliage(name, points, faces):
        front = [Vector(point) for point in points]
        normals = [Vector((0, 0, 0)) for point in front]
        for face in faces:
            normal = geometry.normal([front[i] for i in face])
            for i in face:
                normals[i] += normal
        offset = len(front)
        back = [point - normal.normalized() * .002 for point, normal in zip(front, normals)]
        back_faces = [tuple(offset + i for i in reversed(face)) for face in faces]
        return kit.part(kit.mesh(name, front + back, faces + back_faces, leaf), "objects")

    def blades(x, y, z, n, height):
        """Snake plant: stiff upright leaves, folded along the middle."""
        verts, faces = [], []
        for i in range(n):
            a, h = i*2.4, height*rng.uniform(.55, 1)
            r, lean = .015+.07*(i/n)**.5, rng.uniform(.03, .16)
            ux, uy = math.cos(a), math.sin(a)
            for t, w in ((0, .014), (.35, .023), (.7, .019), (1, .001)):
                out = r + lean*h*t*t
                k = len(verts)
                verts += [(x+ux*out-uy*w, y+uy*out+ux*w, z+h*t), (x+ux*(out-.012), y+uy*(out-.012), z+h*t),
                          (x+ux*out+uy*w, y+uy*out-ux*w, z+h*t)]
                if t:
                    for p in (0, 1):
                        q = (k-3+p, k-2+p, k+1+p, k+p)
                        faces.append(q)
        return foliage("Snake plant", verts, faces)

    def palm(x, y, z, n, height, reach=.62):
        """Areca palm: arching stems with paired narrow leaflets."""
        verts, faces = [], []
        for i in range(n):
            a, h, far = i*2.4+rng.uniform(-.3, .3), height*rng.uniform(.62, 1), reach*rng.uniform(.6, 1)
            ux, uy = math.cos(a), math.sin(a)
            stem = [Vector((x+ux*far*t**1.7, y+uy*far*t**1.7, z+h*(1.32*t-.42*t*t*t))) for t in (s/13 for s in range(14))]
            for a0, a1 in zip(stem[::3], stem[3::3]):
                rod("Palm stem", a0, a1, .006, greens, sides=5)
            for s in range(5, 14):
                for side in (-1, 1):
                    size = .30*math.sin((s-3)/11*math.pi)+.07
                    tip = stem[s]+Vector((-uy*side*size+ux*size*.55, ux*side*size+uy*size*.55, -size*.33))
                    mid = stem[s].lerp(tip, .45)+Vector((0, 0, .02))
                    wide = Vector((ux, uy, .15))*.017
                    k = len(verts)
                    verts += [stem[s], mid-wide, tip, mid+wide]
                    faces.append((k, k+1, k+2, k+3))
        return foliage("Areca palm", verts, faces)

    def planter(x, y, r, h, mat):
        lathe("Glazed planter", (x, y, 0), [(.001, 0), (r*.72, 0), (r*.95, h*.55), (r, h), (r*.9, h), (r*.88, h*.9), (.001, h*.9)], mat, "furniture", 20)
        return h*.9

    def garland(points, mats, radius=.018):
        for i, at in enumerate(points):
            oval("Marigold", at, (radius, radius, radius*.8), mats[i % len(mats)], segments=6)

    # Shell: 8 x 7 m reception and dining, offset corridor and 4.5 x 4 m study.
    areas = ((-4, 4, -3.5, 3.5), (4, 5.65, .43, 2.53), (5.65, 10.15, -.35, 3.65))
    for x0, x1, y0, y1 in areas:
        floor("Polished tile floor", (x0, x1, y0, y1), 0, marble)
        block("Ceiling slab", ((x0+x1)/2, (y0+y1)/2, HEIGHT+.08), (x1-x0, y1-y0, .16), ceiling)

    # Keep the authored boundary while giving the door a real opening in the mesh.
    door_left, door_right, door_head = -3.51, -2.33, 2.34
    entry_paint = scan("Entry wall ivory", "painted_plaster_wall", (.75, .72, .66), 2.25, .61, .0015, .05, .72)
    separate_height(entry_paint)
    wall("Entry wall west jamb", "x", -3.54, -4.08, door_left, entry_paint, collide=False)
    wall("Entry wall east jamb", "x", -3.54, door_right, 4.08, entry_paint, collide=False)
    wall("Entry wall head", "x", -3.54, door_left, door_right, entry_paint, bottom=door_head, collide=False)
    obstacles.append((0, -3.54, 8.16, .16))
    wall("West wall", "y", -4.04, -3.54, 3.58)
    wall("Dining side wall", "y", 4.04, -3.54, .54, rose)
    wall("Showcase return", "y", 4.04, 2.47, 3.58)
    wall("Living window pier", "x", 3.54, -4.04, -3.28)
    wall("Pooja wall", "x", 3.54, .64, 4.04)
    wall("Balcony door head", "x", 3.54, -3.28, .64, bottom=2.46, collide=False)
    obstacles.append((-1.32, 3.55, 3.92, .14))
    wall("Passage south", "x", .45, 4.04, 5.70)
    wall("Passage north", "x", 2.56, 4.04, 5.70)
    wall("Study entrance south pier", "y", 5.67, -.40, 1.00, sage)
    wall("Study entrance north pier", "y", 5.67, 2.20, 3.70, sage)
    wall("Study doorway head", "y", 5.67, 1, 2.20, sage, 2.27, collide=False)
    wall("Study east", "y", 10.17, -.41, 3.70, sage)
    wall("Study south", "x", -.39, 5.67, 10.17, sage)
    wall("Study window west", "x", 3.69, 5.67, 7.24, sage)
    wall("Study window east", "x", 3.69, 9.72, 10.17, sage)
    wall("Study window knee", "x", 3.69, 7.24, 9.72, sage, top=.91)
    wall("Study window head", "x", 3.69, 7.24, 9.72, sage, bottom=2.47, collide=False)

    def casement(x0, x1, y, z0, z1):
        for x in (x0, x1):
            block("Sliding door jamb", (x, y, (z0+z1)/2), (.063, .104, z1-z0), wood, bevel=.006)
        for z in (z0, z1):
            block("Sliding door track", ((x0+x1)/2, y, z), (x1-x0, .103, .058), wood, bevel=.006)
        # The open leaf's edges suggest glazing without occluding the view in the opaque bake.
        x = x0 + (x1-x0)*.32
        for u in (x0+.07, x):
            block("Glazed panel stile", (u, y+.045, (z0+z1)/2), (.035, .041, z1-z0-.071), trim, bevel=.005)
            block("Pane highlight", (u+.021, y+.021, (z0+z1)/2), (.008, .009, z1-z0-.09), glass_edge)
        block("Window latch", (x-.025, y-.017, z0+(z1-z0)*.46), (.045, .074, .09), bronze, bevel=.008)

    casement(-3.265, .625, 3.52, .03, 2.45)
    casement(7.26, 9.70, 3.66, .95, 2.46)
    block("Study window sill", (8.48, 3.63, .925), (2.59, .31, .065), marble, bevel=.015)
    for x in (-3.5, .89):
        block("Balcony return", (x, 4.05, .14), (.15, 1.18, .36), ceiling)
    block("Balcony deck", (-1.31, 4.05, -.112), (4.54, 1.16, .20), basalt)
    block("Balcony parapet", (-1.31, 4.61, .37), (4.54, .14, .79), ivory)
    for x in (-3.42, -2.55, -1.68, -.81, .06, .87):
        rod("Balcony rail spindle", (x, 4.61, .74), (x, 4.61, 1.09), .014, black, "shell")
    rod("Balcony railing", (-3.46, 4.61, 1.09), (.94, 4.61, 1.09), .031, black, "shell")
    block("Balcony awning above", (-1.31, 4.05, 3.11), (4.54, 1.16, .12), ceiling)

    def curtain(x0, x1, y, top, bottom, cloth=linen, folds=7, deep=.052):
        verts, uvs, faces = [], [], []
        nx, nz = 52, 10
        for j in range(nz+1):
            v = j/nz
            for i in range(nx+1):
                u = i/nx
                fold = math.sin(u*math.tau*folds + v*.26)
                verts.append((x0+(x1-x0)*u + .026*math.sin(v*3)*u,
                              y + (deep + v*.012)*fold + .026*v*v,
                              top-(top-bottom)*v + .011*fold*v*v*v))
                uvs.append((u, 1-v))
        for j in range(nz):
            for i in range(nx):
                a = j*(nx+1) + i
                faces.append((a, a+nx+1, a+nx+2, a+1))
        obj = kit.part(kit.mesh("Pleated cotton voile", verts, faces, cloth, uvs), "curtains")
        for poly in obj.data.polygons:
            poly.use_smooth = True
        for i in range(8):
            x = x0+(x1-x0)*i/7
            rod("Curtain tab", (x, y, top-.025), (x, y, top+.03), .010, bronze, sides=8)

    for x0, x1, y, top, bottom, cloth, folds, deep in (
            (-3.24, -1.95, 3.37, 2.62, .03, linen, 9, .030), (-.85, .50, 3.37, 2.62, .03, linen, 9, .030),
            (-3.80, -3.26, 3.27, 2.62, .03, drape, 5, .045), (.46, .98, 3.27, 2.62, .03, drape, 5, .045),
            (7.20, 7.98, 3.52, 2.62, .78, linen, 6, .032), (9.02, 9.78, 3.52, 2.62, .78, linen, 6, .032)):
        curtain(x0, x1, y, top, bottom, cloth, folds, deep)
    for a, b, y, z in ((-3.88, 1.05, 3.32, 2.66), (7.09, 9.89, 3.52, 2.66)):
        rod("Brass curtain rod", (a, y, z), (b, y, z), .017, bronze, "shell")
        for x in (a, b):
            oval("Curtain rod finial", (x, y, z), (.033, .032, .032), bronze)
            rod("Curtain rod wall bracket", (x, y, z), (x, 3.46 if b < 5 else 3.61, z), .012, bronze, "shell")
    for x, h in ((-2.9, .50), (.2, .62)):
        base = planter(x, 4.25, .17, .34, carton)
        blades(x, 4.25, base, 20, h)

    entry_wood = scan("Entrance door teak", "oak_veneer_01", (.31, .155, .066), .78, .32, .0016, .08)
    separate_height(entry_wood)
    entry_trim = trim.copy()
    entry_trim.name = "Entrance casing teak"
    separate_height(entry_trim)
    entrance_leaf = block("Front door slab", (-2.92, -3.42, 1.16), (1.15, .098, 2.32), entry_wood, bevel=.015)
    hinge = Vector((-3.476, -3.363, 0))
    for vertex in entrance_leaf.data.vertices:
        vertex.co -= hinge
    entrance_leaf.location = hinge
    for x in (-3.52, -2.32):
        block("Door casing", (x, -3.421, 1.19), (.105, .16, 2.42), entry_trim, bevel=.008)
    block("Door lintel casing", (-2.92, -3.421, 2.38), (1.29, .16, .10), entry_trim, bevel=.008)
    hardware = []
    for z, height in ((.56, .74), (1.56, .97)):
        hardware.append(block("Raised entrance panel", (-2.94, -3.358, z), (.83, .034, height),
                              entry_wood, bevel=.014))
    hardware.append(rod("Front lock plate", (-2.45, -3.35, .89), (-2.45, -3.35, 1.15), .025, bronze, "shell"))
    hardware.append(rod("Front lever", (-2.45, -3.35, 1.08), (-2.62, -3.29, 1.08), .018, bronze, "shell"))
    for z in (.28, 1.17, 2.04):
        hardware.append(rod("Front door hinge", (-3.476, -3.363, z-.045), (-3.476, -3.363, z+.045),
                            .012, bronze, "shell"))
    for piece in hardware:
        piece.parent = entrance_leaf
        piece.location -= hinge
    for y in (1.015, 2.185):
        block("Study jamb", (5.67, y, 1.13), (.22, .084, 2.26), trim, bevel=.009)
    block("Study lintel trim", (5.67, 1.60, 2.245), (.22, 1.24, .084), trim, bevel=.009)
    block("Study door stowed open", (6.12, 2.155, 1.115), (.89, .064, 2.23), wood, bevel=.014)
    block("Study door stile", (6.52, 2.154, 1.12), (.085, .083, 2.08), trim, bevel=.008)
    obstacles.append((6.12, 2.155, .89, .083))

    # A gypsum false ceiling with two lit trays, as in most newer flats.
    trays = ((-3.15, .25, -1.1, 2.6), (1.47, 3.27, -2.75, -.95))
    xs = sorted({-3.96, 4.02, *(v for t in trays for v in t[:2])})
    ys = sorted({-3.46, 3.46, *(v for t in trays for v in t[2:])})
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            if not any(a <= (x0+x1)/2 <= b and c <= (y0+y1)/2 <= d for a, b, c, d in trays):
                quad("False ceiling", [(x0, y0, SOFFIT), (x0, y1, SOFFIT), (x1, y1, SOFFIT), (x1, y0, SOFFIT)], ceiling, "shell")
    for (x0, x1, y0, y1), watts in zip(trays, (17, 8)):
        cx, cy, w, d = (x0+x1)/2, (y0+y1)/2, x1-x0, y1-y0
        for at, size in (((cx, y0-.02), (w+.08, .04)), ((cx, y1+.02), (w+.08, .04)),
                         ((x0-.02, cy), (.04, d)), ((x1+.02, cy), (.04, d))):
            block("Tray lip", (*at, SOFFIT+.035), (*size, .07), ceiling)
        for x, y, to, length in ((cx, y0-.10, (0, 1, .8), w), (cx, y1+.10, (0, -1, .8), w),
                                 (x0-.10, cy, (1, 0, .8), d), (x1+.10, cy, (-1, 0, .8), d)):
            strip = light("Cove strip", "AREA", (x, y, SOFFIT+.11), (1, .90, .76), watts/4, .05, to)
            strip.data.shape, strip.data.size, strip.data.size_y = "RECTANGLE", length, .05
    for x, y in ((-1.45, -2.35), (.55, -2.35), (3.58, -2.6), (3.58, -.1), (2.62, 2.45), (.9, 2.9), (-3.55, .3)):
        rod("Downlight ring", (x, y, SOFFIT-.012), (x, y, SOFFIT+.01), .058, ceramic, "shell", 16)
        rod("Downlight", (x, y, SOFFIT-.016), (x, y, SOFFIT), .043, glow, "shell", 14)
        spot = light("Downlight pool", "SPOT", (x, y, SOFFIT-.05), (1, .90, .77), 17, .04, (0, 0, -1))
        spot.data.spot_size, spot.data.spot_blend = 1.75, .8

    sofa = asset("Sofa_01", tint=(1.05, .86, .62))
    arm = asset("ArmChair_01", limit=3000, tint=(1.05, .90, .68))
    dining = asset("wooden_table_02")
    chair = asset("dining_chair_02", limit=1800, tint=(2.4, 1.6, 1.05))
    console = asset("ClassicConsole_01", limit=3000, tint=(2.6, 1.7, 1.05))
    cushion = asset("throw_pillows_01", limit=1300)
    vine = asset("potted_plant_02", limit=9500, drop=("dirt",))
    succulent = asset("potted_plant_04", limit=1500)
    urn = asset("brass_vase_01", limit=1300)
    tall_vase = asset("brass_vase_03", limit=900)
    jar = asset("ceramic_vase_02", limit=800)
    standing = asset("standing_picture_frame_01", limit=350, drop=("glass", "artwork"))

    # ---------- sitting area: carved sofa set round a rug, television opposite ----------
    prop("Carved wood sofa", sofa, (.12, .75, 0), (2.06, .86, 1.0), -math.pi/2, collision=True)
    prop("Carved armchair", arm, (-1.92, -1.05, 0), (.84, .77, 1.05), math.pi+.10, collision=True)
    prop("Carved armchair", arm, (-2.95, -.98, 0), (.84, .77, 1.05), math.pi-.16, collision=True)
    prop("Printed cushions", cushion, (.16, 1.38, .50), (.74, .40, .36), -math.pi/2+.2, group="objects")
    prop("Printed cushions", cushion, (.20, .10, .50), (.70, .38, .34), -math.pi/2-.25, group="objects")
    floor("Hand-knotted rug", (-3.0, -.25, -.35, 1.85), .007, photo_material("rug"), "furniture")
    for x, side in ((-3.0, -1), (-.25, 1)):
        for i in range(42):
            y = -.33+i*.0525
            floor("Rug fringe", (min(x, x+side*.07), max(x, x+side*.07), y, y+.017), .005, cotton, "furniture")

    tx, ty = -1.73, .72
    obstacles.append((tx, ty, .66, 1.1))
    block("Coffee table top", (tx, ty, .425), (.66, 1.10, .045), wood, "furniture", .012)
    block("Coffee table shelf", (tx, ty, .15), (.54, .94, .025), wood, "furniture", .006)
    for x in (tx-.27, tx+.27):
        for y in (ty-.48, ty+.48):
            lathe("Turned leg", (x, y, 0), [(.022, 0), (.034, .05), (.024, .12), (.036, .24), (.026, .34), (.04, .41)], trim, "furniture", 10)
        block("Coffee table apron", (x, ty, .375), (.025, .94, .06), trim, "furniture")
    stack(tx-.02, ty+.25, .1625, 5, (cotton, seal, paper, teal), (.23, .31))
    x, y, z = tx-.10, ty-.26, .4525
    for i, turn in enumerate((.09, -.05, 0)):
        block("Folded newspaper", (x, y, z+.003), (.29, .40, .006), paper, "objects").rotation_euler[2] = 0
        z += .006
    quad("Newspaper", [(x+.145, y+.20, z+.001), (x-.145, y+.20, z+.001), (x-.145, y-.20, z+.001), (x+.145, y-.20, z+.001)],
         photo_material("paper"), "signs")
    lathe("Reading glasses case", (tx+.2, ty-.38, .449), [(.001, 0), (.03, .004), (.034, .015), (.026, .03), (.001, .034)], black, n=12)
    for dx, dy in ((.17, -.02), (-.12, .12)):
        lathe("Saucer", (tx+dx, ty+dy, .448), [(.001, 0), (.045, 0), (.072, .012), (.066, .013), (.03, .005), (.001, .005)], ceramic, n=20)
        lathe("Tea cup", (tx+dx, ty+dy, .456), [(.001, 0), (.024, 0), (.036, .03), (.041, .062), (.037, .062), (.033, .046)], ceramic, n=18)
        lathe("Tea", (tx+dx, ty+dy, .456), [(.034, .046), (.001, .046)], tea, n=18)
        rod("Cup handle", (tx+dx+.038, ty+dy, .505), (tx+dx+.058, ty+dy, .482), .004, ceramic, sides=6)
    block("Remote control", (tx+.19, ty+.27, .459), (.046, .17, .018), black, "objects", .006)
    for i in range(6):
        block("Remote key row", (tx+.19, ty+.21+i*.022, .47), (.028, .010, .004), steel, "objects")
    lathe("Brass flower bowl", (tx-.02, ty+.42, .448), [(.001, 0), (.06, 0), (.115, .05), (.125, .075), (.118, .075), (.10, .05), (.001, .045)], bronze, n=22)
    garland([(tx-.02+.085*math.sqrt(i/20)*math.cos(i*2.4), ty+.42+.085*math.sqrt(i/20)*math.sin(i*2.4), .518) for i in range(20)], (saffron, turmeric), .021)

    # Television wall
    ty = .75
    block("Slatted panel back", (-3.948, ty, 1.36), (.024, 2.5, 2.02), trim, "furniture")
    for i in range(25):
        block("Teak slat", (-3.925, ty-1.2+i*.1, 1.36), (.03, .058, 2.02), wood, "furniture")
    block("Television", (-3.868, ty, 1.40), (.045, 1.25, .72), black, "furniture", .006)
    print_on_wall("news", -3.844, ty, 1.058, 1.21, .68, "y", frame=False)
    tv = asset("modern_wooden_cabinet", limit=3400)
    prop("Television cabinet", tv, (-3.70, ty, 0), (2.1, .44, .50), math.pi/2, collision=True)
    block("Set-top box", (-3.72, ty-.05, .525), (.17, .27, .04), black, "objects", .004)
    oval("Set-top light", (-3.632, ty+.05, .525), (.003, .005, .005), glow, segments=6)
    block("Soundbar", (-3.60, ty, .53), (.07, .78, .055), basalt, "objects", .012)
    prop("Blue and white jar", jar, (-3.72, ty+.80, .50), .30, group="objects")
    prop("Brass vase", tall_vase, (-3.75, ty-.72, .50), .30, group="objects")
    prop("Succulent", succulent, (-3.68, ty-.92, .50), .19, group="objects")
    prop("Standing frame", standing, (-3.70, ty+.55, .50), .21, group="objects")
    print_on_wall("ghat", -3.944, -1.72, 1.28, 1.12, .717, "y")
    switchboard(-3.958, -.72, 1.25, "y")
    bin_ = planter(-3.52, 2.78, .24, .42, ceramic)
    lathe("Potting soil", (-3.52, 2.78, bin_-.015), [(.21, 0), (.001, .02)], soil, n=18)
    palm(-3.52, 2.78, bin_, 15, 1.55)
    obstacles.append((-3.52, 2.78, .5, .5))
    side = asset("side_table_tall_01", limit=900)
    prop("Side table", side, (.22, 2.04, 0), (.38, .38, .60), collision=True)
    prop("Telephone table vase", urn, (.22, 2.04, .60), .46, group="objects")
    prop("Money plant", vine, (.55, 2.83, 0), .80, group="objects", collision=False)
    obstacles.append((.55, 2.83, .48, .48))
    lathe("Potting soil", (.55, 2.83, .28), [(.21, 0), (.001, .02)], soil, n=18)

    # ---------- pooja corner and the glass-front showcase ----------
    px, py = 1.33, 3.24
    obstacles.append((px, py, .60, .44))
    block("Pooja cabinet", (px, py, .40), (.56, .40, .74), wood, "furniture", .008)
    block("Pooja plinth", (px, py, .035), (.60, .44, .07), trim, "furniture", .006)
    block("Pooja marble top", (px, py, .785), (.62, .46, .03), stone, "furniture", .006)
    for x in (px-.135, px+.135):
        block("Pooja door", (x, py-.205, .42), (.25, .018, .62), trim, "furniture", .006)
        block("Pooja door panel", (x, py-.217, .42), (.17, .014, .50), wood, "furniture", .006)
        oval("Brass knob", (px+(x-px)*.22, py-.235, .46), (.012, .012, .012), bronze, segments=8)
    for x in (px-.24, px+.24):
        for y in (py-.14, py+.16):
            lathe("Temple column", (x, y, .80), [(.03, 0), (.03, .03), (.017, .05), (.024, .22), (.017, .42), (.03, .46), (.03, .49)], wood, "furniture", 10)
    block("Temple back", (px, py+.19, 1.05), (.50, .02, .50), trim, "furniture")
    for i, (w, d) in enumerate(((.58, .42), (.46, .33), (.34, .24), (.20, .15))):
        block("Temple roof", (px, py, 1.315+i*.065), (w, d, .035), wood, "furniture", .006)
        block("Temple roof step", (px, py, 1.348+i*.065), (w-.07, d-.06, .03), trim, "furniture")
    lathe("Kalash finial", (px, py, 1.575), [(.03, 0), (.045, .03), (.02, .06), (.03, .075), (.004, .13)], bronze, n=12)
    print_on_wall("shrine", px, py+.178, .85, .36, .36, frame=False)
    garland([(px+.21*math.cos(a), py+.165, 1.25+.20*math.sin(a)*1.35) for a in (math.pi+math.pi*i/22 for i in range(23))], (saffron, turmeric, saffron), .017)
    for x in (px-.17, px+.17):
        rod("Bell cord", (x, py-.16, 1.23), (x, py-.16, 1.30), .003, bronze, sides=5)
        lathe("Brass bell", (x, py-.16, 1.16), [(.034, 0), (.028, .012), (.021, .05), (.012, .068), (.001, .072)], bronze, n=12)
    lathe("Brass thali", (px, py-.05, .802), [(.001, 0), (.125, 0), (.14, .015), (.134, .015), (.12, .005), (.001, .005)], bronze, n=24)
    lathe("Brass diya", (px, py-.07, .808), [(.001, 0), (.03, 0), (.018, .012), (.045, .03), (.05, .042), (.043, .040), (.001, .032)], bronze, n=16)
    oval("Diya flame", (px, py-.10, .872), (.008, .008, .024), flame, segments=10)
    garland([(px+.09*math.cos(i*1.05), py-.05+.09*math.sin(i*1.05), .825) for i in range(6)], (turmeric, saffron), .016)
    for i in range(3):
        rod("Incense stick", (px+.19, py-.10, .80), (px+.185+i*.012, py-.11+i*.008, 1.0), .0018, trim, sides=4)
    lathe("Steel water pot", (px-.18, py-.08, .80), [(.001, 0), (.025, 0), (.04, .035), (.022, .065), (.032, .08), (.027, .08)], bronze, n=14)
    light("Diya pool", "POINT", (px, py-.13, .93), (1, .46, .17), 3.5, .025)
    light("Temple lamp", "POINT", (px, py-.02, 1.27), (1, .66, .36), 4, .03)

    cx, cy = 2.62, 3.19
    cabinet = asset("vintage_cabinet_01", limit=7000, drop=("glass",), tint=(1.35, 1.12, .95))
    prop("Glass-front showcase", cabinet, (cx, cy, 0), (1.75, .50, 2.05), collision=True)
    for x, h, mat in ((-.62, .30, bronze), (-.47, .22, silver), (.63, .27, bronze)):
        trophy(cx+x, cy+.07, 1.262, h, mat)
    for x, name in ((-.42, "award"), (.42, "award2")):
        block("Award plinth", (cx+x, cy+.02, 1.27), (.20, .05, .018), black, "objects")
        print_on_wall(name, cx+x, cy+.02, 1.283, .19, .055, frame=False)
        block("Award plaque", (cx+x, cy+.028, 1.31), (.20, .012, .062), trim, "objects")
    lathe("Crystal globe", (cx, cy+.09, 1.262), [(.03, 0), (.03, .02), (.012, .03), (.045, .06), (.055, .09), (.045, .12), (.001, .14)], glass_edge, n=16)
    goblets = asset("brass_goblets", limit=1500)
    prop("Brass goblets", goblets, (cx-.38, cy+.05, .838), .24, .2, group="objects")
    elephant = asset("carved_wooden_elephant", limit=1100)
    prop("Carved elephant", elephant, (cx+.05, cy+.02, .838), .20, .35, group="objects")
    prop("Carved elephant, small", elephant, (cx+.24, cy-.03, .838), .13, .2, group="objects")
    horse = asset("horse_statue_01", limit=1100, tint=(.50, .30, .12))
    prop("Bronze horse", horse, (cx+.55, cy+.02, .838), .27, .5, group="objects")
    light("Showcase strip", "AREA", (cx, cy+.02, 1.66), (1, .84, .62), 15, .5, (0, .1, -1))
    light("Showcase counter strip", "AREA", (cx, cy-.02, 1.19), (1, .84, .62), 11, .5, (0, .1, -1))
    rod("Floor lamp foot", (3.73, 3.18, 0), (3.73, 3.18, .025), .14, bronze, "furniture", 20)
    rod("Floor lamp stem", (3.73, 3.18, 0), (3.73, 3.18, 1.45), .012, bronze, "furniture")
    lathe("Floor lamp shade", (3.73, 3.18, 1.36), [(.19, 0), (.13, .29), (.125, .29), (.185, 0)], shade_cloth, "furniture", 24)
    light("Floor lamp", "POINT", (3.73, 3.18, 1.31), (1, .70, .42), 12, .08)
    obstacles.append((3.73, 3.18, .28, .28))

    # ---------- dining corner ----------
    dx, dy = 2.37, -1.85
    prop("Dining table", dining, (dx, dy, 0), (1.60, .90, .765), collision=True)
    for x, y, yaw in ((dx-.42, -2.52, math.pi), (dx+.42, -2.56, math.pi), (dx-.42, -1.13, .06), (dx+.43, -1.07, -.09)):
        prop("Dining chair", chair, (x, y, 0), (.46, .56, 1.0), yaw, collision=True)
    floor("Dining runner", (dx-.74, dx+.74, dy-.17, dy+.17), .768, maroon, "furniture")
    for side in (-.74, .74):
        floor("Runner end", (dx+side-.03, dx+side+.03, dy-.17, dy+.17), .769, mustard, "furniture")
    bowl = asset("wooden_bowl_02", limit=900)
    prop("Fruit bowl", bowl, (dx, dy, .77), (.34, .34, .13), group="objects")
    apple, pomegranate = asset("food_apple_01", limit=420), asset("food_pomegranate_01", limit=520)
    for i, item in enumerate((apple, pomegranate, apple, pomegranate, apple)):
        a = i*1.26
        prop("Fruit", item, (dx+.075*math.cos(a), dy+.075*math.sin(a), .825+.01*(i % 2)), .085, a, group="objects")
    prop("Bananas", asset("bananas", limit=1300, only=("bananas_a", "bananas_b", "bananas_c")), (dx+.02, dy, .905), (.26, .19, .045), .5, group="objects")
    for x, y in ((dx-.55, dy-.26), (dx+.33, dy-.28), (dx-.42, dy+.27), (dx+.52, dy+.25)):
        cup("Steel water glass", x, y, .766)
        lathe("Steel plate", (x+.21 if x < dx else x-.21, y, .766), [(.001, 0), (.10, 0), (.13, .016), (.124, .017), (.098, .004), (.001, .004)], steel, n=24)
    lathe("Steel water jug", (dx-.32, dy+.02, .769), [(.001, 0), (.05, 0), (.066, .06), (.045, .14), (.052, .19), (.047, .19), (.04, .14)], steel, n=20)
    lathe("Pickle jar", (dx+.36, dy+.03, .769), [(.001, 0), (.034, 0), (.036, .075), (.028, .085)], pickle, n=14)
    lathe("Pickle jar lid", (dx+.36, dy+.03, .854), [(.032, 0), (.032, .02), (.001, .02)], bronze, n=14)
    prop("Dining console", console, (1.93, -3.21, 0), (1.5, .42, .86), math.pi, collision=True)
    print_on_wall("lotus", 1.93, -3.445, 1.22, .74, .95, flip=True)
    prop("Brass urn", urn, (1.40, -3.24, .86), .44, group="objects")
    prop("Standing frame", standing, (2.42, -3.22, .86), .23, math.pi/2-.3, group="objects")
    lathe("Glass sweets jar", (2.17, -3.24, .86), [(.001, 0), (.05, 0), (.062, .05), (.05, .13), (.058, .15), (.02, .18), (.001, .20)], glass_edge, n=18)
    lathe("Katori stack", (1.72, -3.22, .86), [(.001, 0), (.04, 0), (.055, .03), (.045, .031), (.055, .06), (.045, .061), (.055, .09), (.05, .09), (.03, .07)], steel, n=18)

    block("Refrigerator", (3.63, -3.11, .86), (.64, .62, 1.60), wine, "furniture", .018)
    block("Refrigerator feet", (3.63, -3.10, .035), (.60, .58, .07), black, "furniture")
    block("Refrigerator door gap", (3.63, -2.798, 1.16), (.63, .012, .014), black, "furniture")
    print_on_wall("fridge", 3.63, -2.796, .10, .60, 1.02, flip=True, frame=False)
    block("Freezer handle", (3.375, -2.772, 1.32), (.024, .036, .24), steel, "furniture", .006)
    block("Fridge handle", (3.375, -2.772, .93), (.024, .036, .34), steel, "furniture", .006)
    print_on_wall("note2", 3.70, -2.794, 1.29, .13, .18, flip=True, frame=False)
    for x, mat in ((3.55, saffron), (3.70, teal)):
        oval("Magnet", (x, -2.792, 1.47), (.018, .008, .018), mat, segments=8)
    block("Casserole box on the fridge", (3.65, -3.13, 1.74), (.34, .30, .16), cotton, "objects", .03)
    obstacles.append((3.63, -3.11, .64, .66))
    rx, ry = 2.98, -3.34
    block("Water purifier", (rx, ry, 1.42), (.30, .21, .50), ceramic, "furniture", .018)
    block("Purifier window", (rx, ry+.108, 1.50), (.23, .012, .22), glass_edge, "furniture", .004)
    block("Purifier water", (rx, ry+.112, 1.46), (.215, .010, .13), water_blue, "furniture")
    block("Purifier tap niche", (rx, ry+.108, 1.26), (.23, .012, .13), black, "furniture")
    rod("Purifier tap", (rx, ry+.10, 1.285), (rx, ry+.17, 1.275), .010, steel, sides=8)
    rod("Purifier pipe", (rx-.10, ry-.05, 1.67), (rx-.10, ry-.05, 2.1), .006, ceramic, "shell", 6)
    block("Purifier shelf", (rx, ry, 1.02), (.34, .22, .025), wood, "furniture", .004)
    cup("Steel water glass", rx+.02, ry+.04, 1.033)
    cup("Steel water glass", rx-.09, ry+.03, 1.033)
    oval("Purifier light", (rx+.10, ry+.114, 1.635), (.005, .003, .005), glow, segments=6)

    # Kitchen door in the terracotta wall, light on inside
    ky = -.72
    block("Kitchen door", (3.945, ky, 1.02), (.05, .80, 2.04), wood, bevel=.006)
    for y in (ky-.44, ky+.44):
        block("Kitchen door casing", (3.94, y, 1.05), (.085, .085, 2.10), trim, bevel=.008)
    block("Kitchen door head", (3.94, ky, 2.09), (.085, .965, .085), trim, bevel=.008)
    block("Frosted pane", (3.914, ky, 1.42), (.014, .50, .86), frosted)
    for y in (ky-.27, ky, ky+.27):
        block("Pane bar", (3.908, y, 1.42), (.026, .035, .93), trim)
    for z in (.97, 1.42, 1.87):
        block("Pane bar", (3.908, ky, z), (.026, .57, .035), trim)
    rod("Kitchen door pull", (3.89, ky-.34, .92), (3.89, ky-.34, 1.10), .011, bronze)
    print_on_wall("warli", 3.944, -2.02, 1.58, .96, .60, "y", True)
    block("Dining wall ledge", (3.851, -2.02, 1.30), (.22, .79, .045), wood, "furniture", .011)
    for y in (-2.27, -1.77):
        block("Dining ledge bracket", (3.898, y, 1.229), (.124, .047, .12), trim, "furniture", .006)
    prop("Family brass vase", tall_vase, (3.85, -2.27, 1.3225), .23, group="objects")
    prop("Trailing succulent", succulent, (3.85, -1.80, 1.3225), .18, group="objects")
    switchboard(3.958, .22, 1.25, "y", True)

    # ---------- entrance ----------
    sx = -1.45
    block("Shoe cupboard case", (sx, -3.25, .40), (1.18, .40, .74), wood, "furniture", .012)
    block("Shoe cupboard top", (sx, -3.25, .785), (1.25, .45, .04), trim, "furniture", .01)
    obstacles.append((sx, -3.25, 1.25, .45))
    for x in (sx-.29, sx+.29):
        block("Slatted shoe cupboard door", (x, -3.042, .40), (.54, .026, .64), trim, "furniture", .006)
        for i in range(10):
            block("Teak slat", (x, -3.025, .15+i*.056), (.46, .02, .034), wood, "furniture")
        oval("Brass knob", (sx+(x-sx)*.17, -3.02, .52), (.012, .014, .012), bronze, segments=8)
    for x, y, a, mat in ((-.72, -2.98, .15, trim), (-.55, -3.0, -.05, trim), (-.36, -3.05, .3, black), (-.20, -3.0, .22, black)):
        sole = oval("Sandal sole", (x, y, .016), (.052, .132, .016), mat, segments=14)
        strap = oval("Sandal strap", (x, y+.045, .035), (.055, .032, .026), seal if mat is trim else basalt, segments=12)
        sole.rotation_euler[2] = strap.rotation_euler[2] = a
    lathe("Key bowl", (sx+.35, -3.22, .805), [(.001, 0), (.05, 0), (.09, .035), (.084, .035), (.04, .008), (.001, .008)], bronze, n=20)
    for i in range(3):
        block("Key", (sx+.33+i*.02, -3.22+i*.012, .818+i*.003), (.05, .014, .003), steel, "objects")
    prop("Blue and white jar", jar, (sx-.38, -3.26, .805), .28, group="objects")
    prop("Standing frame", standing, (sx, -3.24, .805), .22, math.pi/2+.2, group="objects")
    print_on_wall("hills", sx, -3.445, 1.32, .98, .675, flip=True)
    clock = asset("wall_clock", limit=900, drop=("glass",))
    prop("Wall clock", clock, (-.42, -3.435, 1.84), (.34, .05, .34), math.pi, group="objects")
    print_on_wall("garden", .62, -3.445, 1.30, .60, .75, flip=True)
    soil_at = planter(.60, -3.13, .17, .36, bronze)
    lathe("Potting soil", (.60, -3.13, soil_at-.01), [(.15, 0), (.001, .02)], soil, n=16)
    blades(.60, -3.13, soil_at, 26, .74)
    obstacles.append((.60, -3.13, .36, .36))
    switchboard(-2.13, -3.458, 1.28, flip=True)
    floor("Doormat", (-3.36, -2.46, -3.32, -2.78), .012, photo_material("mat"), "furniture")
    garland([(-3.50+i*.0485, -3.335, 2.30-.05*abs(math.sin(i*math.pi/6))) for i in range(25)], (saffron, turmeric, saffron), .022)
    for i in range(13):
        x = -3.50+i*.097
        quad("Mango leaf", [(x, -3.335, 2.29), (x-.02, -3.333, 2.23), (x, -3.335, 2.14), (x+.02, -3.333, 2.23)][::-1], leaf, "objects")

    block("Split AC casing", (-3.87, -1.72, 2.47), (.19, 1.05, .30), ceramic, bevel=.03)
    block("Air conditioner discharge", (-3.779, -1.72, 2.39), (.019, .94, .06), black, bevel=.006)
    for z in (2.375, 2.395):
        block("Air conditioner louvre", (-3.765, -1.72, z), (.017, .92, .007), ceramic)
    oval("AC status light", (-3.772, -2.12, 2.50), (.004, .007, .006), glow, segments=6)

    fan = kit.load("ceiling_fan")
    fx, fy = -1.47, .72
    prop("Fan canopy and motor", fan["ceiling_fan"], (fx, fy, 2.53), (.30, .30, .52), group="shell", limit=750)
    prop("Fan blades", fan["ceiling_fan_blades"], (fx, fy, 2.617), (1.54, 1.54, .074), group="fan", limit=1000)

    # ---------- passage: a closed bedroom door and two pictures ----------
    hx = 4.84
    block("Bedroom door", (hx, 2.468, 1.04), (.84, .045, 2.08), wood, bevel=.006)
    for x in (hx-.46, hx+.46):
        block("Bedroom door casing", (x, 2.46, 1.07), (.085, .08, 2.14), trim, bevel=.008)
    block("Bedroom door head", (hx, 2.46, 2.13), (1.005, .08, .085), trim, bevel=.008)
    for z, h in ((.52, .66), (1.44, .92)):
        block("Bedroom door panel", (hx, 2.44, z), (.58, .026, h), trim, bevel=.008)
        block("Bedroom door panel", (hx, 2.428, z), (.48, .02, h-.10), wood, bevel=.006)
    rod("Bedroom door handle", (hx+.34, 2.41, 1.0), (hx+.22, 2.41, 1.0), .010, bronze, sides=8)
    print_on_wall("hills", 4.86, .544, 1.38, .82, .565, flip=True)
    switchboard(4.24, 2.478, 1.25)

    # ---------- study: panelled to waist height so no wall is one flat colour ----------
    def wainscot(axis, face, lo, hi, out):
        at = lambda along, off, z: (along, face+out*off, z) if axis == "x" else (face+out*off, along, z)
        size = lambda along, deep, z: (along, deep, z) if axis == "x" else (deep, along, z)
        middle, length = (lo+hi)/2, hi-lo
        block("Study panelling", at(middle, .006, .50), size(length, .012, .84), wood)
        for z, h, deep in ((.93, .06, .036), (.16, .10, .026), (.80, .07, .024)):
            block("Panelling rail", at(middle, deep/2, z), size(length, deep, h), trim)
        n = max(1, round(length/.52))
        for i in range(n+1):
            block("Panelling stile", at(min(max(lo+i*length/n, lo+.035), hi-.035), .012, .48), size(.07, .024, .60), trim)

    wainscot("x", -.31, 5.75, 10.09, 1)
    wainscot("x", 3.61, 5.75, 10.09, -1)
    wainscot("y", 10.09, -.31, 3.61, -1)
    wainscot("y", 5.75, -.31, .93, 1)
    wainscot("y", 5.75, 2.27, 3.61, 1)
    for x0, x1, y0, y1 in ((5.75, 10.09, -.31, -.27), (5.75, 10.09, 3.57, 3.61), (10.05, 10.09, -.31, 3.61), (5.75, 5.79, -.31, 3.61)):
        block("Picture rail", ((x0+x1)/2, (y0+y1)/2, 2.56), (x1-x0, y1-y0, .045), trim)

    # The microphone stays abstract. The finished desk is the interaction landmark.
    dx, dy = 8.43, 2.34
    obstacles.append((dx, dy, 1.93, .84))
    block("Executive desk bookmatched top", (dx, dy, .7625), (1.95, .87, .065), wood, "furniture", .021)
    block("Desk back modesty panel", (dx, dy-.327, .425), (1.79, .055, .54), trim, "furniture", .009)
    for x in (dx-.677, dx+.677):
        block("Desk pedestal", (x, dy, .382), (.43, .73, .72), wood, "furniture", .022)
        block("Desk pedestal plinth", (x, dy, .035), (.47, .77, .07), trim, "furniture", .009)
        for z in (.34, .54, .67):
            block("Desk stacked drawer front", (x, dy+.371, z), (.403, .034, .112), trim, "furniture", .008)
            rod("Desk drawer pull", (x-.056, dy+.396, z), (x+.056, dy+.396, z), .011, bronze)
    leather = scan("Oxblood office leather", "fabric_leather_02", (.20, .045, .025), .49, .38, .003)
    office_arm = arm[0].copy()
    office_arm.materials[0] = leather
    prop("Leather study chair", (office_arm, arm[1]), (8.49, 3.19, 0), (.79, .70, 1.08), collision=True)
    loaded_lamp = asset("desk_lamp_arm_01")
    prop("Anglepoise desk lamp", loaded_lamp, (9.04, 2.29, .795), (.22, .47, .545), math.pi,
         group="objects", limit=1750)
    light("Desk task light", "AREA", (9.04, 2.09, 1.270), (1, .60, .32), 36, .09, (-.34, -.37, -1))
    cup("Pen stand", 8.94, 2.21, .795, 1.24, bronze)
    for i in range(5):
        x, y = 8.94+rng.uniform(-.024, .024), 2.21+rng.uniform(-.026, .026)
        rod("Pen in cup", (x, y, .875), (x+rng.uniform(-.026, .026), y, .95+rng.uniform(0, .045)),
            .005, teal if i % 2 else black, sides=8)
    block("Writing blotter", (8.32, 2.32, .798), (.68, .447, .009), teal, "objects", .006)
    block("Closed office diary", (7.84, 2.35, .816), (.251, .336, .045), seal, "objects", .008)
    block("Brass nameplate holder", (8.54, 1.968, .849), (.423, .085, .108), trim, "objects", .009)
    print_on_wall("name", 8.54, 1.924, .803, .40, .094, frame=False)

    # Desk clutter: this official takes the exam papers home.
    stack(7.72, 2.56, .795, 4, (cotton, seal, teal, cotton), cover="file1")
    stack(7.76, 2.17, .795, 2, (paper, seal), (.24, .31))
    for x, y, a, name in ((8.27, 2.34, .10, "note1"), (8.47, 2.44, -.16, "note2")):
        c, s = math.cos(a), math.sin(a)
        corners = [(x+u*c-v*s, y+u*s+v*c, .8105 if name == "note1" else .8085) for u, v in ((.105, .148), (-.105, .148), (-.105, -.148), (.105, -.148))]
        quad(name, [corners[i] for i in (0, 1, 2, 3)][::1], photo_material(name), "signs")
    lathe("Call bell", (8.98, 2.52, .795), [(.035, 0), (.035, .008), (.03, .012), (.028, .026), (.012, .038), (.001, .04)], steel, n=18)
    block("Telephone", (9.18, 2.56, .825), (.19, .21, .06), cotton, "objects", .014)
    block("Telephone keypad", (9.21, 2.55, .857), (.085, .11, .006), black, "objects")
    block("Telephone receiver", (9.125, 2.56, .872), (.045, .20, .035), cotton, "objects", .012)
    lathe("Tea glass", (8.70, 2.62, .795), [(.001, 0), (.024, 0), (.030, .075), (.027, .075), (.024, .055)], tea, n=14)

    # A grey-green office almirah, made here because the free ones were rusted or wooden.
    ax, ay = 6.51, -.045
    obstacles.append((ax, ay, 1.02, .52))
    block("Steel almirah body", (ax, ay, 1.0), (.98, .46, 1.84), enamel, "furniture", .010)
    for x in (ax-.43, ax+.43):
        for y in (ay-.18, ay+.18):
            block("Almirah foot", (x, y, .04), (.06, .06, .08), black, "furniture")
    for side in (-1, 1):
        x = ax+side*.243
        block("Almirah door", (x, ay+.239, 1.0), (.468, .022, 1.76), enamel, "furniture", .006)
        block("Pressed door panel", (x, ay+.252, 1.42), (.34, .010, .72), enamel, "furniture", .005)
        block("Pressed door panel", (x, ay+.252, .54), (.34, .010, .62), enamel, "furniture", .005)
        for z in (.35, 1.0, 1.65):
            rod("Almirah hinge", (ax+side*.482, ay+.255, z-.045), (ax+side*.482, ay+.255, z+.045), .009, steel, "furniture", 8)
        for i in range(4):
            block("Vent slot", (x, ay+.2535, 1.84-i*.022), (.16, .010, .008), black, "furniture")
    rod("Almirah handle", (ax-.045, ay+.285, .98), (ax-.045, ay+.285, 1.13), .010, steel, "furniture", 10)
    for z in (.98, 1.13):
        rod("Almirah handle post", (ax-.045, ay+.25, z), (ax-.045, ay+.285, z), .007, steel, "furniture", 8)
    block("Almirah lock strike", (ax+.045, ay+.258, 1.06), (.05, .016, .063), steel, "objects", .004)
    oval("Almirah lock cylinder", (ax+.045, ay+.268, 1.056), (.016, .008, .016), bronze)
    block("Almirah keyhole", (ax+.045, ay+.277, 1.053), (.005, .004, .011), black, "objects")
    print_on_wall("file2", ax+.243, ay+.260, 1.52, .20, .13, flip=True, frame=False)
    top = stack(ax-.27, ay-.02, 1.92, 6, (cotton, seal, teal, cotton, trim), (.36, .30))
    stack(ax+.10, ay, 1.92, 4, (seal, cotton, teal), (.34, .28))
    block("Record carton", (ax+.34, ay-.02, 2.05), (.27, .33, .25), carton, "objects", .004)
    block("Carton tape", (ax+.34, ay-.02, 2.176), (.05, .332, .003), cotton, "objects")

    # Low record cabinet with the files that do not fit
    qx, qy = 8.55, -.09
    obstacles.append((qx, qy, 1.36, .42))
    block("Record cabinet", (qx, qy, .40), (1.34, .40, .72), wood, "furniture", .010)
    block("Record cabinet top", (qx, qy, .775), (1.40, .44, .035), trim, "furniture", .008)
    block("Record cabinet plinth", (qx, qy, .03), (1.30, .36, .06), trim, "furniture")
    for i in (-1, 0, 1):
        for z in (.24, .56):
            block("Record drawer", (qx+i*.44, qy+.205, z), (.41, .018, .28), trim, "furniture", .006)
            rod("Record drawer pull", (qx+i*.44-.05, qy+.228, z), (qx+i*.44+.05, qy+.228, z), .007, bronze, sides=8)
            block("Drawer label", (qx+i*.44, qy+.216, z+.07), (.09, .004, .035), paper, "objects")
    stack(qx-.47, qy, .7925, 7, (cotton, seal, teal, cotton), (.25, .33))
    stack(qx-.15, qy, .7925, 4, (seal, cotton), (.25, .33), "file2")
    prop("Bronze horse", horse, (qx+.18, qy, .7925), .25, .9, group="objects")
    trophy(qx+.45, qy, .7925, .27, bronze)
    print_on_wall("batch", 8.42, -.294, 1.40, .98, .61, flip=True)
    print_on_wall("calendar", 7.42, -.294, 1.36, .40, .60, flip=True, frame=False)
    print_on_wall("honour1", 10.074, 1.92, 1.62, .50, .36, "y", True)
    print_on_wall("honour2", 10.074, 2.62, 1.62, .50, .36, "y", True)
    print_on_wall("ghat", 10.074, 3.24, 1.66, .42, .28, "y", True)
    print_on_wall("award", 5.766, .30, 1.74, .56, .16, "y")
    print_on_wall("garden", 5.766, 3.0, 1.36, .52, .65, "y")
    switchboard(5.752, .78, 1.28, "y")
    visitor = asset("GreenChair_01", limit=2600, tint=(1.1, 1.0, .9))
    prop("Visitor chair", visitor, (9.18, 1.30, 0), (.64, .64, .98), math.pi+.25, collision=True)
    spare = planter(9.78, 1.72, .15, .32, ceramic)
    lathe("Potting soil", (9.78, 1.72, spare-.01), [(.13, 0), (.001, .02)], soil, n=16)
    blades(9.78, 1.72, spare, 22, .62)
    obstacles.append((9.78, 1.72, .32, .32))
    lathe("Waste basket", (7.30, 2.72, 0), [(.001, .01), (.10, .01), (.13, .29), (.125, .29), (.10, .02)], bronze, "furniture", 18)
    lathe("Study ceiling light", (7.9, 1.6, HEIGHT-.09), [(.001, 0), (.15, .015), (.20, .05), (.21, .09)], opal, "shell", 26)
    light("Study ceiling pool", "POINT", (7.9, 1.6, HEIGHT-.2), (1, .84, .64), 16, .12)

    shelf = asset("wooden_bookshelf_worn", limit=3600, tint=(1.5, .95, .6))
    prop("Study bookshelf", shelf, (9.89, .586, 0), (1.54, .44, 2.06), -math.pi/2, collision=True)
    register = tone("Red register cloth", (.36, .05, .04), .75)
    navy = tone("Navy box file", (.045, .07, .15), .5)
    for j, z in enumerate((.155, .605, 1.055, 1.51)):
        y, turn = -.14, j
        while y < 1.18:
            kind = ("registers", "books", "files", "box files", "books")[turn % 5]
            turn += 1
            if kind == "files":  # tied bundles lying flat, spine to the room
                top = z
                for i in range(rng.randint(6, 9)):
                    thick = rng.uniform(.026, .044)
                    block("Shelved file", (9.80+rng.uniform(-.02, .02), y+.13, top+thick/2), (.30, .25, thick),
                          (cotton, seal, teal, cotton, carton)[(i+j) % 5], "objects")
                    top += thick
                block("Red file tape", (9.80, y+.13, (z+top)/2), (.345, .016, top-z), register, "objects")
                y += .29
                continue
            for i in range({"registers": 5, "books": 7, "box files": 3}[kind]):
                if kind == "registers":
                    width, height, cover = .044, .325, register if (i+j) % 4 else teal
                elif kind == "box files":
                    width, height, cover = .076, .315, (black, navy)[(turn+j) % 2]
                else:
                    width, height = rng.uniform(.026, .055), rng.uniform(.20, .29)
                    cover = (seal, teal, trim, cotton, navy, paper)[(i*5+j+turn) % 6]
                if y+width > 1.31:
                    break
                x = 9.82+(rng.uniform(-.014, .014) if kind == "books" else 0)
                block("Bound volume", (x, y+width/2, z+height/2), (.22, width-.003, height), cover, "objects")
                if kind == "books":
                    block("Gilt spine line", (x-.111, y+width/2, z+height*.78), (.004, width*.7, .009), bronze, "objects")
                else:
                    block("Spine label", (x-.111, y+width/2, z+height*.68), (.004, width*.72, .075), paper, "objects")
                y += width
            y += .012
    stack(9.86, .10, 2.06, 6, (cotton, seal, carton), (.30, .26))
    stack(9.86, .62, 2.06, 4, (teal, cotton, seal), (.30, .26))
    block("Record carton", (9.86, 1.10, 2.18), (.32, .36, .24), carton, "objects", .004)

    # ---------- the neighbouring flats, fading into warm haze with distance ----------
    HAZE = (.92, .62, .37)

    def far(name, colour, metres):
        """Painted light: the flats stay hazy and bright whatever the room's lamps do."""
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        t = mat.node_tree
        t.nodes.clear()
        glowing, out = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
        if isinstance(colour, str):
            im = t.nodes.new("ShaderNodeTexImage")
            im.image = bpy.data.images.load(str(ART / f"{colour}.png"), check_existing=True)
            colour = kit.blend(t, 1, im.outputs["Color"], (.62, .52, .46), "MULTIPLY")
        t.links.new(kit.blend(t, 1-math.exp(-metres/150), colour, HAZE), glowing.inputs["Color"])
        t.links.new(glowing.outputs[0], out.inputs["Surface"])
        return mat

    def flats(x, y, w, d, top, which, seed):
        r = random.Random(seed)
        face, plain = far("Flats", which, y), far("Flats, roof and sides", (.30, .23, .17), y)
        # Far blocks are drawn smaller and nearer along the same line of sight, so they need less texture.
        k = (68+(y-84)*.15)/y if y > 80 else 1
        x, y, w, d, top, low = x*k, y*k, w*k, d*k, 1.6+(top-1.6)*k, -10*k
        x0, x1, y0 = x-w/2, x+w/2, y-d/2
        off = r.randrange(5)/5
        def front(a, b):
            length = math.dist(a, b)
            u, v = length/16/k, (top-low)/12.8/k
            kit.part(kit.mesh("Flats", [(*a, low), (*b, low), (*b, top), (*a, top)], [(0, 1, 2, 3)], face,
                              [(off, -v), (off+u, -v), (off+u, 0), (off, 0)]), "skyline")
        front((x0, y0), (x1, y0))
        front((x1, y0), (x1, y0+d)) if x < 0 else front((x0, y0+d), (x0, y0))
        block("Roof parapet", (x, y, top+.35), (w+.5*k, d+.5*k, .9*k), plain, "skyline")
        for _ in range(3):
            tank = (x+r.uniform(-.36, .36)*w, y-d*.2, top+.8)
            rod("Water tank", tank, (tank[0], tank[1], top+2.2*k), k*r.uniform(.6, .85), plain, "skyline", 10)
        block("Stair room", (x+r.uniform(-.25, .25)*w, y, top+1.7*k), (3*k, 3*k, 2.6*k), plain, "skyline")
        for f in range(1, int((top-low)/3.2) if k == 1 else 0):
            z = top-f*3.2-.86
            if z > -9:
                for b in (1, 3):
                    for k in range(-1, int(w/16)+1):
                        bx = x0+((b+.5)/5-off+k)*16
                        if x0+1.6 < bx < x1-1.6:
                            block("Neighbour's balcony", (bx, y0-.45, z-1.37), (2.9, .9, .16), plain, "skyline")
                            block("Neighbour's balcony wall", (bx, y0-.88, z-.95), (2.9, .07, .75), plain, "skyline")

    for i, plot in enumerate(((-17, 27, 15, 10, 5.5, "flats1"), (3.5, 38, 17, 11, 3.2, "flats2"), (21, 30, 13, 10, 8.4, "flats1"),
                              (-7.5, 55, 13, 10, 9.6, "flats1"), (-33, 47, 17, 11, 11.0, "flats2"), (17, 63, 16, 10, 12.5, "flats2"),
                              (5, 84, 14, 9, 8.5, "flats1"), (-24, 88, 17, 10, 17, "flats2"), (-10, 118, 20, 10, 15, "flats1"),
                              (34, 95, 22, 10, 18, "flats1"), (15, 130, 26, 10, 17, "flats2"), (-48, 105, 24, 10, 20, "flats1"),
                              (33, 40, 15, 10, 6.5, "flats2"), (52, 56, 17, 10, 10.5, "flats1"), (78, 74, 20, 10, 12, "flats2"))):
        flats(*plot, 40+i)
    for i in range(24):
        x, y = rng.uniform(-22, 22), rng.uniform(12, 34)
        size, shade = rng.uniform(1.6, 2.6), far("Tree", rng.choice(((.10, .16, .05), (.15, .19, .06), (.08, .13, .055))), y+20)
        for _ in range(4):
            r = size*rng.uniform(.35, .75)
            oval("Neighbourhood tree", (x+rng.uniform(-.8, .8)*size, y+rng.uniform(-.8, .8)*size, -14+size*rng.uniform(.8, 2.2)), (r, r, r*.75), shade, "skyline", 8)

    # A far sheet of evening air: peach near the roofs, softer above. It hides the photograph's storm clouds.
    air = bpy.data.materials.new("Evening air")
    air.use_nodes = True
    t = air.node_tree
    t.nodes.clear()
    ramp, glowing, out = (t.nodes.new("ShaderNode"+kind) for kind in ("ValToRGB", "Emission", "OutputMaterial"))
    split = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs["Position"], split.inputs[0])
    t.links.new(kit.calc(t, "DIVIDE", split.outputs["Z"], 62), ramp.inputs[0])
    for at, colour in ((0, HAZE), (.22, (1.0, .74, .50)), (.5, (.80, .70, .60)), (1, (.50, .56, .60))):
        stop = ramp.color_ramp.elements[-at] if at in (0, 1) else ramp.color_ramp.elements.new(at)
        stop.position, stop.color = at, (*colour, 1)
    t.links.new(ramp.outputs[0], glowing.inputs["Color"])
    t.links.new(glowing.outputs[0], out.inputs["Surface"])
    quad("Evening air", [(-110, 80, -12), (125, 80, -12), (125, 80, 58), (-110, 80, 58)], air, "skyline")
    quad("Hazy streets between the blocks", [(-45, 49, -20), (60, 49, -20), (60, 49, -6.5), (-45, 49, -6.5)],
         far("Hazy streets", (.42, .35, .24), 90), "skyline")
    for obj in scene.objects:
        if obj.get("place_part") == "skyline":
            obj.visible_diffuse = obj.visible_glossy = obj.visible_shadow = obj.visible_transmission = False

    world = scene.world = bpy.data.worlds.new("Late-afternoon sky")
    world.use_nodes = True
    tree = world.node_tree
    env = tree.nodes.new("ShaderNodeTexEnvironment")
    sky = "belfast_sunset_puresky"
    kit.credit(kit.PH / sky, sky)
    env.image = bpy.data.images.load(str(kit.PH / sky / f"{sky}.hdr"), check_existing=True)
    # Turn the picture so its bright horizon sits where the sun comes from.
    turned, where = tree.nodes.new("ShaderNodeMapping"), tree.nodes.new("ShaderNodeTexCoord")
    turned.inputs["Rotation"].default_value[2] = math.radians(-37.62) - math.atan2(-SUN[1], -SUN[0])
    tree.links.new(where.outputs["Generated"], turned.inputs["Vector"])
    tree.links.new(turned.outputs[0], env.inputs["Vector"])
    bg = next(n for n in tree.nodes if n.type == "BACKGROUND")
    tree.links.new(kit.blend(tree, 1, env.outputs["Color"], (.72, .95, 1.25), "MULTIPLY"), bg.inputs["Color"])
    bg.inputs["Strength"].default_value = .13
    light("Sun coming in from the balcony", "SUN", (0, 0, 12), (1, .73, .45), 12, .012, SUN)
    light("Balcony skylight bounce", "AREA", (-1.3, 3.12, 1.55), (.70, .85, 1), 58, 2.2, (.05, -1, -.12))
    light("Study window fill", "AREA", (8.48, 3.36, 1.75), (.72, .86, 1), 32, 1.4, (.05, -1, -.12))

    # Practical lamps lift the interior away from the balcony without flattening the study.
    x, y = 2.37, -1.85
    rod("Dining pendant canopy", (x, y, 3.015), (x, y, 3.05), .103, bronze, "shell", 24)
    rod("Dining pendant stem", (x, y, 2.605), (x, y, 3.02), .012, bronze, "shell")
    oval("Dining pendant opal shade", (x, y, 2.527), (.264, .264, .097), opal, "shell", segments=32)
    rod("Dining pendant cap", (x, y, 2.608), (x, y, 2.641), .073, bronze, "shell", 24)
    light("Dining pendant pool", "POINT", (x, y, 2.423), (1, .80, .58), 22, .2)

    for x, y, z, direction, watts in ((-3.94, -.86, 1.92, (1, 0), 9),
                                      (-3.94, 2.34, 1.92, (1, 0), 9),
                                      (4.18, 2.47, 2.10, (0, -1), 24)):
        nx, ny = direction
        stem = (x + .12*nx, y + .12*ny, z)
        rod("Brass wall light arm", (x, y, z), stem, .025, bronze, "shell")
        oval("Opal wall light", (stem[0], stem[1], z+.075), (.105, .105, .13), opal, "shell", segments=18)
        light("Warm wall light pool", "POINT", (x+.26*nx, y+.26*ny, z+.07), (1, .74, .52), watts, .14)

    check_paths(obstacles, level)
    totals, heavy = {}, {}
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.type == "MESH":
            evaluated = obj.evaluated_get(graph)
            mesh = evaluated.to_mesh()
            mesh.calc_loop_triangles()
            part = obj["place_part"]
            totals[part] = totals.get(part, 0) + len(mesh.loop_triangles)
            names = heavy.setdefault(obj.name.split(".")[0], [0, 0])
            names[0] += len(mesh.loop_triangles)
            names[1] += 1
            evaluated.to_mesh_clear()
    print("HEAVIEST", sorted(((n, c, k) for k, (n, c) in heavy.items()), reverse=True)[:45], flush=True)
    print("SCENE TRIS", totals, sum(totals.values()), flush=True)
    x, y, yaw = level["spawn"]
    kit.finish("house", WALK, obstacles, [x, 1.6, y, yaw], EXIT,
               {"top": [.27, .39, .55], "horizon": [.76, .61, .44]}, chapter="02")


if __name__ == "__main__":
    if sys.argv[1:] == ["--signs"]:
        render_art()
    else:
        build()
