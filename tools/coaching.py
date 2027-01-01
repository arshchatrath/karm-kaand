"""Build the coaching centre exterior. Usage: python tools/coaching.py look|full|ship [size samples]

Needs coaching-building/residential_building.blend and the Poly Haven items (tools/polyhaven_models.py) in KARM_ASSETS.
Draws the signs in a browser (Devanagari needs real text shaping), then runs coaching_blender.py. Pictures: qa/coaching/.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np

from place import ROOT, blender, file_lock, ship as ship_place

SRC = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
FONT = (ROOT / "public" / "fonts").as_uri()
BAZAAR_SCAN_GROUPS = {
    4096: "xdwkber xdyibgr",
    2048: (
        "rlctbdhqx ueihbhefa vlrjcdc xd0pbbt xdghefg xdhhdfp xdhlbde xdhlccu "
        "xdjkbcy xdjlfbl xdjlfcw xdjmdc1 xdwkbin xdwlcar xdyjaex xelvejo xemmcdc "
        "xemmcdz xemnbiu xesjeay xetncfm xetodbs xfpkdhe xfthfgf xftjbbv xfxibbe xhllfcq "
        "xhllfjb xhtobeb xihlde1 xiihday xj0kbig xj1iehq yccqdcq yexjfhk"
    ),
    1024: (
        "riiveayqx tgmsdc0fa tlwlachjw tlzleaihw ukqpfhsaw vd4kbcljw vdsicd0jw "
        "veujfawjw vewlad1iw vhnmbdcs"
    ),
}
BAZAAR_CHANNELS = ("BaseColor", "Normal", "Roughness", "AO")


def prepare_bazaar(source):
    """Add maps beside the original scans. Other scenes still see the old root-level JPGs."""
    from PIL import Image

    library = source / "bazaar"
    with ZipFile(source / "fab" / "bazaar_high.zip") as archive:
        members = {name.lower(): name for name in archive.namelist()}
        for size, ids in BAZAAR_SCAN_GROUPS.items():
            for asset in ids.split():
                maps = library / asset / "pbr"
                maps.mkdir(parents=True, exist_ok=True)
                for channel in ("FBX", *BAZAAR_CHANNELS):
                    stem = f"{asset}.fbx" if channel == "FBX" else f"{asset}_4K_{channel}.jpg"
                    name = members.get(f"{asset}/{stem}".lower())
                    if name is None and channel == "AO" and asset in {"xdghefg", "xdhhdfp"}:
                        name = members[f"{asset}/{asset}_4k_cavity.jpg"]
                        stem = f"{asset}_4K_Cavity.jpg"
                    old = library / asset / stem
                    original = maps / stem
                    if channel == "FBX":
                        original = old
                    if not original.exists():
                        with original.open("xb") as file:
                            file.write(archive.read(name))
                    if channel != "FBX" and size < 4096:
                        target = maps / stem.replace("4K", f"{size // 1024}K")
                        if not target.exists():
                            with Image.open(original) as image:
                                image.thumbnail((size, size), Image.Resampling.LANCZOS)
                                with target.open("xb") as file:
                                    image.save(file, format="JPEG", quality=95, subsampling=0)


CSS = f"""<style>
@font-face{{font-family:H;src:url({FONT}/Hind-Regular.ttf)}}@font-face{{font-family:H;font-weight:700;src:url({FONT}/Hind-SemiBold.ttf)}}
@font-face{{font-family:Y;src:url({FONT}/YatraOne-Regular.ttf)}}@font-face{{font-family:K;src:url({FONT}/Kalam-Regular.ttf)}}
*{{box-sizing:border-box;margin:0}}body{{font-family:H;overflow:hidden;color:#fff}}b{{font-weight:700}}
.s{{width:100vw;height:100vh;display:flex;align-items:center;justify-content:space-between;line-height:1}}
.v{{flex-direction:column;justify-content:space-around;text-align:center}}</style>"""
WALLS = (  # painted wall adverts: background, text, accent, small line, big line, last line. Every name is invented.
    ("#e9dfc4", "#b3231c", "#1d3f8f", "मार्जिन कोचिंग", "संजीवनी 2026", "214 चयन* · फ़ोन करें"),
    ("#e3b52c", "#8c1414", "#17336b", "डबल भैंसा छाप", "सीमेंट", "दीवार टूटेगी, वादा नहीं"),
    ("#dfe4dc", "#1d4f9a", "#b3231c", "30 दिन में सीखें", "फर्राटेदार इंग्लिश", "ENGLISH GUARANTEE*"),
    ("#ded3bb", "#a51d1d", "#a51d1d", "यहाँ पोस्टर लगाना", "सख़्त मना है", "आज्ञा से: मकान मालिक"),
    ("#2f6f9f", "#fff6d8", "#ffd23c", "चाचा जी की", "असली नमकीन", "एक बार खाओगे, फिर आओगे"),
    ("#cfd8cf", "#14532d", "#14532d", "घोड़ा छाप", "सरिया", "मुड़ेगा नहीं, सीधा टूटेगा"),
    ("#e7d9c0", "#7a1f5c", "#b3231c", "आराम हड्डी", "तेल", "दर्द जाए न जाए, ख़ुशबू रहेगी"),
    ("#d9e0e2", "#17336b", "#17336b", "रजाई गद्दे", "भरवा लो", "नींद की गारंटी, चैन की नहीं"),
)
PACKS = (  # shop stock, two rows each on one sheet: books, groceries, medicine, phone parts. Every name is invented.
    ("भौतिकी", "रसायन", "गणित", "PHYSICS", "MOCK 40", "NOTES", "हल सहित", "BIOLOGY"),
    ("चायपत्ती", "नमकीन", "साबुन", "बिस्कुट", "मसाला", "SOAP", "आटा", "TEA"),
    ("टॉनिक", "बाम", "PAIN GEL", "चूर्ण", "SYRUP", "मरहम", "TABS", "तेल"),
    ("CHARGER", "केबल", "COVER", "ईयरफ़ोन", "GLASS", "BATTERY", "SIM", "कवर"))
SHOPS = (  # name boards over the shops: background, text, Hindi, English, what is sold (a row of PACKS, or cloth)
    ("#1d5fa8", "#fff", "शर्मा मेडिकल", "24 HRS", 2), ("#e8e0cc", "#8c1414", "न्यू टेलर्स", "SUITS", 4), ("#b3261e", "#ffe25a", "मोबाइल रिपेयर", "₹99", 3),
    ("#1f6b46", "#fff", "किराना स्टोर", "GENERAL", 1), ("#e9b824", "#17336b", "टिफ़िन सर्विस", "₹60", 1), ("#2a2a32", "#ffd23c", "स्टेशनरी", "PENS", 0),
    ("#f1ead6", "#17336b", "पुरानी किताबें", "OLD BOOKS", 0), ("#c9461a", "#fff6d8", "जूस कॉर्नर", "JUICE", 1), ("#5a2a6b", "#fff", "चश्मा घर", "OPTICALS", 2),
    ("#d8e4ea", "#b3261e", "साइबर कैफ़े", "FORMS", 3), ("#0f6d78", "#ffe9a8", "मोमो पॉइंट", "₹40", 1), ("#8c1414", "#fff", "साड़ी सेंटर", "SALE", 4))
INKS = (("#b3261e", "#ffe9a8"), ("#1d4f9a", "#fff"), ("#e9b824", "#7a1010"), ("#1f6b46", "#fff6d8"), ("#efe6cf", "#17336b"), ("#7a3b12", "#ffd23c"),
        ("#d8dcd6", "#a51d1d"), ("#5a2a6b", "#ffe25a"), ("#c9601a", "#fff"), ("#2a2a32", "#e9e2cc"), ("#7fa8b8", "#16283a"))
def spines(k):
    """A cell of book spines, no two the same height."""
    return '<div style="float:left;width:128px;height:128px;background:#120d09;display:flex;align-items:flex-end;overflow:hidden">' + "".join(
        f'<div style="flex:{3 + (k * 7 + j * 5) % 5};height:{84 + (k * 13 + j * 29) % 40}px;background:{bg};border-right:1px solid #0008;border-top:3px solid #cfc6b0">'
        f'<div style="margin:{10 + (j * 7 + k) % 22}px auto 0;width:62%;height:{22 + (j * 11 + k * 3) % 34}px;background:{fg};opacity:.8"></div></div>'
        for j, (bg, fg) in enumerate(INKS[(k * 3 + j * (2 + k % 3)) % 11] for j in range(8 + k % 4))) + "</div>"


def cloth(k):
    """A cell of folded cloth, piled."""
    return '<div style="float:left;width:128px;height:128px;background:#120d09;padding:0 5px;overflow:hidden">' + "".join(
        f'<div style="height:{13 + (k * 5 + j * 7) % 9}px;margin:{j % 2}px {(j * 5 + k) % 6}px 0 {(j * 3 + k) % 7}px;border-radius:7px;background:linear-gradient({INKS[(k * 5 + j * 3) % 11][j % 3 == 2]} 55%,#0009)"></div>'
        for j in range(8)) + "</div>"


GOODS = "".join(
    spines(k) if k < 12 else cloth(k) if k >= 64 else
    f'<div style="float:left;width:128px;height:128px;background:{bg};color:{fg};text-align:center;border-left:10px solid {bg};border-top:9px solid {fg}">'
    f'<b style="display:block;font-size:{27 if len(word) < 7 else 21}px;padding-top:14px">{word}</b><i style="display:block;margin:8px auto;width:{40 + k % 3 * 16}px;height:{26 + k % 2 * 14}px;'
    f'background:{INKS[(k * 3 + 1) % 11][0]};border-radius:{k % 4 * 9}px"></i><span style="font-size:15px">₹{10 + k * 7 % 90}</span></div>'
    for k, word, (bg, fg) in ((r * 8 + c, PACKS[r // 2 % 4][(c + r % 2 * 3) % 8], INKS[(r * 5 + c * 4) % 11]) for r in range(10) for c in range(8)))

def portrait(k, w):
    """A passport photograph of nobody in particular, for the toppers' boards."""
    skin, hair, shirt = ("#a06a45", "#7d4e33", "#b98358", "#8f5d3d")[k % 4], "#17110e", ("#e9e6dc", "#2b3f6b", "#8e2626", "#d9c48a", "#31553e")[k * 3 % 5]
    shapes = ((22, 10, 56, 74, hair, "46% 46% 12% 12%") if k % 3 == 1 else (28, 10, 44, 40, hair, "48% 48% 30% 30%"), (8, 74, 84, 50, shirt, "46% 46% 0 0"), (41, 60, 18, 20, skin, "0"),
              (31, 19, 38, 48, skin, "42% 42% 50% 50%"), (30, 12, 40, 15, hair, "50% 50% 20% 60%"), (38, 39, 7, 4, hair, "50%"), (55, 39, 7, 4, hair, "50%"), (43, 56, 14, 3, "#5e2f22", "50%"))
    return (f'<div style="flex:none;position:relative;width:{w}px;height:{w * 1.22:.0f}px;overflow:hidden;border:{max(3, w // 40)}px solid #fff;background:{("#8fb9d6", "#c3cfd4", "#b9483a", "#6f97bd")[k * 5 % 4]}">'
            + "".join(f'<i style="position:absolute;left:{x}%;top:{y}%;width:{a}%;height:{b}%;background:{c};border-radius:{r}"></i>' for x, y, a, b, c, r in shapes) + "</div>")


def toppers(n, first, w, ink):
    return '<div style="display:flex;justify-content:space-around;width:100%">' + "".join(
        f'<div style="text-align:center;font:700 {w * .3:.0f}px H;line-height:1.25;color:{ink}">{portrait(first + i, w)}AIR {(first * 7 + i * i * 3 + i) % 97 + 2}</div>' for i in range(n)) + "</div>"


BOARDS = (  # flex boards for the upper floors. Every institute is invented.
    f'<div class="s v" style="background:linear-gradient(#ffd21f,#f6a90c);color:#8c1414"><b style="background:#a51d1d;color:#fff;width:100%;font-size:98px;padding:24px 0 4px;letter-spacing:3px">TOPPERS FACTORY</b>'
    f'<span style="font:100px Y">टॉपर बनाने की मशीन</span>{toppers(7, 0, 116, "#17336b")}<b style="background:#17336b;color:#ffe25a;width:100%;font-size:60px;padding:18px 0 4px">2ND FLOOR · लिफ़्ट ख़राब है</b></div>',
    f'<div class=s style="background:radial-gradient(circle at 80% 50%,#3f86d8,#123a86);padding:0 34px"><div style="width:67%"><span style="font:142px Y;color:#ffe25a;line-height:1.05">पापा का सपना</span>'
    f'<b style="display:block;font-size:72px;background:#c9211e;padding:20px 20px 2px;margin:16px 0">CLASSES · 11TH 12TH</b><span style="font-size:62px;line-height:1.3">फ़ीस किस्तों में,<br>सपने एकमुश्त</span></div>{portrait(4, 300)}</div>',
    '<div class="s v" style="background:#f4f1ea;color:#b01c1c;border:16px solid #b01c1c;padding:22px"><b style="font-size:132px;letter-spacing:-2px">LAST ATTEMPT</b><b style="font-size:84px;background:#17336b;color:#fff;padding:22px 40px 2px">ACADEMY</b>'
    '<span style="font:112px Y;color:#17336b">आख़िरी प्रयास</span><span style="font-size:56px;color:#222">(पाँचवाँ साल) · DROPPERS · RE-DROPPERS</span></div>',
    '<div class="s v" style="background:linear-gradient(90deg,#0d5a34,#1c8a4e);padding:20px"><b style="font-size:160px;color:#ffe25a;line-height:.95;padding-top:14px">24×7</b><b style="font-size:108px">SILENT LIBRARY</b>'
    '<b style="background:#fff;color:#0d5a34;font-size:62px;padding:18px 26px 2px">AC · WIFI · RO · लॉकर</b><span style="font:88px Y">खर्राटे लेना मना है</span></div>',
    '<div class="s v" style="background:linear-gradient(#e8541c,#c43a10);padding:18px"><span style="font:190px Y;color:#ffe9a8;line-height:1.05">मम्मी मेस</span><b style="font-size:78px;background:#ffe9a8;color:#8c2a0a;padding:22px 30px 2px">घर जैसा खाना*</b>'
    '<b style="font-size:70px">VEG THALI ₹70 · TIFFIN ₹60</b><span style="font-size:42px">*किसके घर जैसा, यह न पूछें</span></div>',
    '<div class=s style="background:linear-gradient(90deg,#8e1f6b,#c9378f);padding:0 36px"><b style="font-size:176px;line-height:.98;padding-top:20px">GIRLS<br>P.G.</b><div style="text-align:right"><span style="font:112px Y;color:#ffe25a">लक्ष्मी सदन</span>'
    '<span style="display:block;font-size:58px;line-height:1.35">WIFI · CCTV · RO<br>2 / 3 SHARING<br>गेट रात 9 बजे बंद</span></div></div>',
    '<div class="s v" style="background:repeating-linear-gradient(110deg,#17171c 0 60px,#2a2a34 60px 120px);padding:24px;color:#ffd21f"><span style="font:166px Y;transform:skewX(-10deg);line-height:1.1">रट्टा एक्सप्रेस</span>'
    '<b style="font-size:88px;background:#d8231c;color:#fff;padding:24px 34px 2px;transform:skewX(-10deg)">45 DAYS CRASH COURSE</b><span style="font-size:70px;color:#fff">समझना बाद में, रटना अभी</span></div>',
    f'<div class=s style="background:linear-gradient(#fdfdfb,#b9d3e6);color:#17336b;padding:0 34px 0 0">{portrait(7, 500)}<div style="text-align:right"><span style="font:150px Y;color:#c9211e;line-height:1.1">ज़ीरो सर</span>'
    f'<b style="display:block;font-size:128px;line-height:1.1">MATHS</b><span style="font-size:58px;line-height:1.3">हल हो या न हो,<br>फ़ीस पूरी</span></div></div>',
    '<div class="s v" style="background:repeating-linear-gradient(90deg,#c9211e 0 88px,#e9dfc4 88px 176px);padding:44px 60px"><div style="background:#fff3cf;color:#8c1414;border:10px solid #8c1414;padding:40px 20px 14px;width:100%">'
    '<span style="font:172px Y;line-height:1.05">डाउट भंडार</span><b style="display:block;font-size:80px;color:#17336b;padding-top:26px">थोक एवं फुटकर</b><b style="display:block;font-size:58px;color:#222;padding:20px 0 6px">PHYSICS · CHEMISTRY · LIFE</b></div></div>',
    '<div class="s v" style="background:#1d5fa8;padding:18px"><b style="font-size:122px;color:#ffe25a;padding-top:12px">ONLINE FORM</b><b style="background:#fff;color:#17336b;width:94%;font-size:66px;line-height:1.3;padding:22px 20px 0;columns:2">ADMIT CARD<br>RESULT<br>PRINT ₹2<br>फ़ोटो खींचें<br>लेमिनेशन<br>सलाह मुफ़्त</b>'
    '<span style="font-size:64px">सर्वर डाउन हो तो चाय पिएँ</span></div>',
)
BLADES = (  # narrow boards that stick out over the footpath
    '<div class="s v" style="background:#1d4f9a;border:8px solid #fff"><b style="font-size:96px;line-height:1">BOYS<br>P.G.</b><span style="font:88px Y;color:#ffe25a;line-height:1.15">कमरा<br>ख़ाली<br>है</span><b style="font-size:50px;background:#c9211e;width:100%;padding:16px 0 2px">2ND FLR ↑</b></div>',
    '<div class="s v" style="background:#0d5a34;border:8px solid #ffe25a;color:#ffe25a"><b style="font-size:92px;line-height:.98;padding-top:12px">L<br>I<br>B<br>R<br>A<br>R<br>Y</b><b style="font-size:60px;color:#fff">24×7</b></div>',
    '<div class=s style="background:linear-gradient(#ffd21f,#f09a08);color:#a51d1d;justify-content:center;border:8px solid #a51d1d"><b style="font-size:112px;writing-mode:vertical-rl;padding-left:34px">TOPPERS</b><b style="font-size:62px;writing-mode:vertical-rl;color:#17336b;padding-left:18px">FACTORY</b></div>',
    '<div class="s v" style="background:#c9461a;color:#fff6d8"><b style="font-size:96px;line-height:.98;padding-top:12px">T<br>I<br>F<br>F<br>I<br>N</b><span style="font:80px Y">₹60</span></div>',
    '<div class="s v" style="background:#f1ead6;color:#8c1414;border:8px solid #8c1414"><b style="font-size:92px;line-height:.98;padding-top:12px">H<br>O<br>S<br>T<br>E<br>L</b><span style="font:58px Y;color:#17336b">आशियाना</span></div>',
    f'<div class="s v" style="background:linear-gradient(#fdfdfb,#b9d3e6);color:#c9211e;border:8px solid #17336b">{portrait(7, 236)}<span style="font:80px Y;line-height:1.1">ज़ीरो<br>सर</span><b style="font-size:62px;color:#17336b">MATHS</b><b style="font-size:46px;background:#17336b;color:#fff;width:100%;padding:14px 0 0">ऊपर ↑</b></div>',
)
BANNERS = (  # strung across the road
    '<div class=s style="background:#b01c1c;padding:0 50px;border-top:14px solid #ffd21f;border-bottom:14px solid #ffd21f"><span style="font:150px Y;color:#ffe9a8;padding-top:20px">नया बैच हर सोमवार</span><b style="font-size:88px;text-align:right;line-height:1.02;padding-top:14px">TOPPERS<br>FACTORY</b></div>',
    f'<div class=s style="background:linear-gradient(90deg,#17336b,#2f66c4);padding:0 40px"><div><span style="font:112px Y;color:#ffd21f">बधाई हो!</span><b style="display:block;font-size:64px;padding-top:10px">संजीवनी 2026 · 214 चयन*</b></div><div style="width:44%">{toppers(5, 11, 116, "#fff")}</div></div>',
)
POSTERS = (  # twelve handbills on one sheet
    f'<div class="s v" style="background:#ffd21f;color:#a51d1d">{portrait(7, 210)}<span style="font:92px Y">ज़ीरो सर</span><b style="font-size:58px;background:#a51d1d;color:#fff;width:100%;padding:14px 0 0">DEMO FREE</b></div>',
    '<div class="s v" style="background:#f7f5ee;color:#17171c;border:6px solid #17171c"><b style="font-size:124px">TO-LET</b><span style="font-size:58px;line-height:1.2">1 कमरा<br>4 सपने</span><b style="font-size:70px;color:#c9211e">₹4500</b><span style="font-size:36px">सिर्फ़ शांत लड़के</span></div>',
    '<div class="s v" style="background:#17336b;color:#ffe25a"><b style="font-size:84px;line-height:1">TEST<br>SERIES</b><span style="font:104px Y;color:#fff">₹99</span><b style="font-size:46px;background:#c9211e;color:#fff;width:100%;padding:12px 0 0">संजीवनी 2026</b></div>',
    '<div class="s v" style="background:#f2e6c8;color:#8c1414;font-family:K"><b style="font-size:88px">गुमशुदा</b><span style="font:150px Y;color:#222">नींद</span><span style="font-size:46px;line-height:1.3">पिछली बार परीक्षा<br>से पहले देखी गई</span></div>',
    '<div class="s v" style="background:#1c8a4e"><b style="font-size:74px;color:#ffe25a;line-height:1.05">HOME<br>TUITION</b><span style="font-size:52px;line-height:1.25">कक्षा 1 से 12<br>सभी विषय</span><span style="font-size:44px;background:#fff;color:#222;width:100%;padding:12px 0">घर आकर डाँटें</span></div>',
    '<div class="s v" style="background:linear-gradient(#e8541c,#c43a10)"><span style="font:116px Y;color:#ffe9a8;line-height:1.1">मम्मी<br>मेस</span><b style="font-size:54px;background:#ffe9a8;color:#8c2a0a;width:100%;padding:16px 0 2px">महीना ₹2400</b><span style="font-size:42px">रविवार को पूड़ी</span></div>',
    '<div class="s v" style="background:#f7f5ee;color:#17336b"><b style="font-size:62px;background:#c9211e;color:#fff;width:100%;padding:16px 0 2px">CASH ₹₹₹</b><span style="font:88px Y;line-height:1.15">पुरानी<br>किताबें</span><b style="font-size:54px">ख़रीदें · बेचें</b></div>',
    f'<div class="s v" style="background:#8c1414;color:#ffe25a"><b style="font-size:62px;padding-top:14px">बधाई हो!</b>{toppers(3, 20, 112, "#fff")}{toppers(3, 25, 112, "#fff")}</div>',
    '<div class="s v" style="background:#c9378f"><b style="font-size:78px;line-height:1.05">GIRLS<br>P.G.</b><span style="font-size:50px;line-height:1.3">खाना + WIFI<br>+ RO + CCTV</span><b style="font-size:52px;background:#fff;color:#8e1f6b;width:100%;padding:14px 0 0">₹5500</b></div>',
    '<div class="s v" style="background:#eee9da;color:#222"><b style="font-size:60px;padding-top:12px">रद्दी · कबाड़</b><span style="font-size:44px;line-height:1.35">नोट्स तौल के भाव<br>₹12 किलो</span><span style="font:90px Y;color:#14532d">पप्पू भाई</span></div>',
    '<div class="s v" style="background:#ffe25a;color:#17171c"><b style="font-size:66px;line-height:1.05">SPOKEN<br>ENGLISH</b><span style="font-size:54px;line-height:1.2">30 दिन में<br>THANK YOU,<br>SORRY</span><b style="font-size:48px;background:#17171c;color:#ffe25a;width:100%;padding:12px 0 0">₹499</b></div>',
    '<div class="s v" style="background:#123a86"><span style="font:88px Y;color:#ffe25a;line-height:1.1">रट्टा<br>एक्सप्रेस</span><b style="font-size:58px;background:#d8231c;width:100%;padding:16px 0 2px">45 DAYS</b><span style="font-size:46px">सीटें हमेशा सीमित</span></div>',
)


def sheet(cells, across, w, h):
    """Several pictures on one page, each keeping its own full-size layout."""
    return "".join(f'<div style="float:left;width:{w}px;height:{h}px;overflow:hidden">{c.replace("class=" + chr(34) + "s v" + chr(34) + " style=" + chr(34), "class=" + chr(34) + "s v" + chr(34) + f" style={chr(34)}width:{w}px;height:{h}px;")}</div>' for c in cells)


def inside(kind):
    """The back wall of a small shop seen from across the road: shelves crammed to the ceiling."""
    def item(k):
        bg, fg = INKS[(k * 7 + kind * 3) % 11]
        w, h = 22 + k * 13 % 27, 58 + k * 29 % 46
        if kind == 0:
            w, h = 9 + k * 5 % 11, 70 + k * 17 % 34
        if kind == 4:
            return f'<div style="width:{70 + k * 31 % 40}px;height:104px;background:repeating-linear-gradient({bg} 0 9px,#0007 9px 11px,{INKS[(k * 3 + 2) % 11][0]} 11px 20px,#0007 20px 22px)"></div>'
        return f'<div style="width:{w}px;height:{h}px;background:linear-gradient(90deg,{bg},{bg} 80%,#0006);border-top:4px solid #fff5"><div style="margin:{h // 4}px 15% 0;height:{h // 3}px;background:{fg};opacity:.75"></div></div>'
    rows = "".join('<div style="height:122px;display:flex;align-items:flex-end;gap:1px;overflow:hidden;border-bottom:9px solid #4a3320;background:linear-gradient(#0c0906,#241a12 60%)">'
                   + "".join(item(r * 97 + j + kind * 31) for j in range(150)) + "</div>" for r in range(6))
    return f'<div style="background:#0c0906;height:100vh;padding:18px 14px 0">{rows}</div>'


SACHETS = "".join('<div style="float:left;width:128px;height:512px;padding:0 6px;background:#15100c">' + "".join(
    f'<div style="height:{98 + k % 3 * 26}px;margin-bottom:3px;background:linear-gradient(90deg,#fff6,#fff0 30% 70%,#0005),{bg};color:{fg};text-align:center;font:700 {25 + k % 2 * 5}px H;padding-top:18px;border-bottom:7px solid {fg}">{("चटर", "मसाला", "मिंट", "आलू", "SOAP", "TEA", "नमकीन", "टॉफ़ी")[k]}<br>₹{5 * (k % 4 + 1)}</div>'
    for _ in range(5)) + "</div>" for k, (bg, fg) in enumerate(INKS[:8]))
SIGNS = {  # name: (width, height, html)
    "goods": (1024, 1280, GOODS),
    "posters": (1600, 1599, sheet(POSTERS, 4, 400, 533)),
    "sachets": (1024, 512, SACHETS),
    **{f"inside-{i}": (1024, 768, inside(i)) for i in range(5)},
    **{f"board-{i}": (1056, 640, html) for i, html in enumerate(BOARDS)},
    **{f"blade-{i}": (288, 832, html) for i, html in enumerate(BLADES)},
    **{f"across-{i}": (1600, 320, html) for i, html in enumerate(BANNERS)},
    **{f"wall-{i}": (1024, 736, f'<div class="s v" style="background:{bg};color:{fg};padding:44px 30px 26px;border:14px solid {ac};font-family:Y">'
                     f'<span style="font-size:92px;color:{ac}">{a}</span><span style="font-size:{min(190, 1500 // len(b))}px">{b}</span>'
                     f'<span style="font:700 62px H">{c}</span></div>') for i, (bg, fg, ac, a, b, c) in enumerate(WALLS)},
    "main": (4096, 264, '<div class=s style="background:#17336b;padding:0 60px;border:10px solid #e9b824">'
             '<span style="font:190px Y;color:#ffd23c;padding-top:26px">मार्जिन कोचिंग सेंटर</span>'
             '<b style="font-size:176px;letter-spacing:2px;padding-top:26px">MARGIN COACHING CENTRE</b></div>'),
    "roof": (2048, 614, '<div class="s v" style="background:linear-gradient(#f4c21d,#eda512);color:#8c1414;padding:14px 40px">'
             '<b style="font-size:150px">SANJEEVANI 2026</b>'
             '<div style="background:#8c1414;color:#fff;width:100%;padding:26px 0 8px;font-size:118px"><b>214 SELECTIONS*</b></div>'
             '<span style="font:104px Y;color:#17336b">सपना आपका, मेहनत हमारी</span>'
             '<span style="font-size:34px;color:#3a2a10">*including students who visited once for a demo class</span></div>'),
    "banner-a": (384, 1920, '<div class="s v" style="background:#a51d1d;padding:40px 16px"><span style="font:120px Y;color:#ffd23c;line-height:1.15">नया<br>बैच<br>शुरू</span>'
                 '<b style="font-size:88px;line-height:1.1">NEW<br>BATCH</b><b style="font-size:62px;background:#ffd23c;color:#7a1010;padding:22px 14px 8px;line-height:1.1">DROPPERS<br>WELCOME</b>'
                 '<span style="font-size:52px;line-height:1.2">Morning<br>6 AM<br>Evening<br>5 PM</span></div>'),
    "banner-b": (384, 1920, '<div class="s v" style="background:#f2ead8;color:#17336b;padding:40px 16px"><b style="font-size:92px;line-height:1.05">AIR 1<br>HERE?</b>'
                 '<span style="font:96px Y;color:#a51d1d;line-height:1.2">इस बार<br>पक्का</span><b style="font-size:60px;line-height:1.25">PHYSICS<br>CHEMISTRY<br>BIOLOGY</b>'
                 '<b style="font-size:56px;background:#17336b;color:#fff;padding:22px 16px 8px;line-height:1.15">AC HALLS<br>(4TH FLOOR)</b></div>'),
    "shop-1": (1536, 232, '<div class=s style="background:#0c6b3c;padding:0 44px"><span style="font:128px Y;color:#fff;padding-top:20px">गुप्ता बुक डिपो</span><b style="font-size:72px;color:#ffe25a;text-align:right">BOOKS<br>& GUIDES</b></div>'),
    "shop-2": (1536, 232, '<div class=s style="background:#f3efe4;color:#b01c1c;padding:0 44px"><b style="font-size:134px;padding-top:20px">COPY ₹1</b><span style="font:84px Y;color:#17336b">फोटोकॉपी · प्रिंट</span></div>'),
    "shop-3": (1536, 232, '<div class=s style="background:#c9461a;padding:0 44px"><span style="font:122px Y;color:#ffe9a8;padding-top:20px">चाय नाश्ता पॉइंट</span><b style="font-size:80px;text-align:right">CHAI<br>POINT</b></div>'),
    "shop-4": (1536, 232, '<div class=s style="background:#40206b;padding:0 44px"><b style="font-size:106px;padding-top:16px">BOYS HOSTEL / PG</b><span style="font:78px Y;color:#ffd23c">कमरा खाली है</span></div>'),
    "vijay-nagar": (1024, 216, '<div class=s style="background:#b3261e;color:#ffe25a;padding:0 34px"><span style="font:98px Y;padding-top:18px">विजय नगर</span>'
                    '<b style="font-size:54px;text-align:right">VIJAY NAGAR</b></div>'),
    **{f"side-{i}": (1024, 216, f'<div class=s style="background:{bg};color:{fg};padding:0 34px"><span style="font:98px Y;padding-top:18px">{hi}</span>'
                     f'<b style="font-size:54px;text-align:right">{en}</b></div>') for i, (bg, fg, hi, en, _) in enumerate(SHOPS)},
}


PRICES = {
    "market-masala": ("हल्दी ₹32 / 100 ग्राम", "लाल मिर्च ₹45 / 100 ग्राम"),
    "market-dal": ("मसूर ₹98 / किलो", "चना ₹86 / किलो"),
    "market-baskets": ("बाँस की टोकरी", "₹120 से"),
    "market-cloth": ("दरी ₹240", "गद्दी ₹160"),
    "market-sabzi": ("लहसुन ₹120 / किलो", "तोरी ₹48 / किलो"),
    "market-fruit": ("बही ₹90 / किलो", "आज का भाव"),
}


def price_slate(lines):
    return '<div class="s v" style="background:linear-gradient(163deg,#303837,#1f2725);color:#e6e4d1;padding:9px;border:4px solid #827461">' + "".join(
        f'<span style="font:36px K;transform:rotate({i * 2 - 1}deg);border-bottom:1px solid #b5b9a763">{line}</span>'
        for i, line in enumerate(lines)
    ) + "</div>"


def signs(folder, *, market=False):
    from playwright.sync_api import sync_playwright

    folder.mkdir(parents=True, exist_ok=True)
    edited = Path(__file__).stat().st_mtime
    art = {name: (440, 240, price_slate(lines)) for name, lines in PRICES.items()} if market else SIGNS
    stale = {name: sign for name, sign in art.items() if not (folder / f"{name}.png").exists() or (folder / f"{name}.png").stat().st_mtime < edited}
    if not stale:
        return
    page_file = folder / "sign.html"  # a file page, so the local fonts load
    with file_lock("browser"), sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        for name, (w, h, html) in stale.items():
            page_file.write_text("<!doctype html><meta charset=utf-8>" + CSS + html, encoding="utf-8")
            page = browser.new_page(viewport={"width": w, "height": h})
            page.goto(page_file.as_uri())
            page.evaluate("document.fonts.ready")
            page.screenshot(path=str(folder / f"{name}.png"))
            page.close()
        browser.close()
    page_file.unlink()


GROUND = (-28, 28, -33.4, -7)  # what the painted ground covers, in metres; it repeats beyond
PPM = 110  # its pixels per metre


def ground(folder):
    """Paint the road and footpaths: scanned CC0 surfaces blended through drawn masks.

    Writes ground.png (colour) and ground-data.png (red roughness, green height, blue standing water).
    """
    from PIL import Image, ImageDraw, ImageFilter
    from scipy.spatial import cKDTree

    rng = np.random.default_rng(1729)
    x0, x1, y0, y1 = GROUND
    w, h = round((x1 - x0) * PPM), round((y1 - y0) * PPM)
    X = (x0 + (np.arange(w) + .5) / PPM)[None, :].astype(np.float32)
    Y = (y1 - (np.arange(h) + .5) / PPM)[:, None].astype(np.float32)
    clip = lambda a: np.clip(a, 0, 1)
    step = lambda a, lo, hi: clip((a - lo) / (hi - lo))

    def noise(size, octaves=4):
        """Soft noise from 0 to 1, with blobs about `size` metres wide."""
        out, weight = np.zeros((h, w), np.float32), 0
        for k in range(octaves):
            gw, gh = max(3, int((x1 - x0) / size * 2 ** k) + 3), max(3, int((y1 - y0) / size * 2 ** k) + 3)
            grid = Image.fromarray(rng.random((gh, gw), np.float32))
            out += np.asarray(grid.resize((w, h), Image.BICUBIC)) * .5 ** k
            weight += .5 ** k
        return clip((out / weight - .5) * 1.7 + .5)

    def scan(name, metres, colour, contrast=1.0, shift=(0, 0)):
        """A scanned surface at true size, moved to a chosen mean colour."""
        side = round(metres * PPM)
        tile = np.asarray(Image.open(SRC / "polyhaven" / name / f"{name}_Diffuse.jpg").convert("RGB").resize((side, side), Image.LANCZOS), np.float32)
        tile = (tile / tile.mean((0, 1)) - 1) * contrast + 1
        rows, cols = (np.arange(h) + shift[1]) % side, (np.arange(w) + shift[0]) % side
        return tile[rows][:, cols] * np.array(colour, np.float32)

    def draw(paint, blur=0.0):
        """A mask drawn in metres. paint gets the pen and a metres-to-pixels function."""
        image = Image.new("L", (w, h))
        paint(ImageDraw.Draw(image), lambda x, y: ((x - x0) * PPM, (y1 - y) * PPM))
        if blur:
            image = image.filter(ImageFilter.GaussianBlur(blur * PPM))
        return np.asarray(image, np.float32) / 255

    fine, mid, wide = noise(.12, 3), noise(.7), noise(5)
    colour = scan("asphalt_01", 2.1, (118, 112, 103), .95)
    height = np.full((h, w), .5, np.float32)
    rough = np.full((h, w), .86, np.float32)

    def over(mask, layer, r=None, z=0.0):
        nonlocal colour, rough, height
        m = mask[..., None]
        colour = colour * (1 - m) + (layer if isinstance(layer, np.ndarray) else np.array(layer, np.float32)) * m
        if r is not None:
            rough = rough * (1 - mask) + r * mask
        height = height + z * mask

    over(step(noise(3), .42, .62), scan("tarred_gravel", 2.2, (104, 100, 95), .9, (70, 31)))
    over(step(noise(4), .56, .7) * .9, scan("asphalt_01", 2.1, (134, 127, 116), 1.05, (97, 141)))
    colour *= (.84 + .32 * wide)[..., None]

    # repairs: every one a different age
    def patch(x, y, dx, dy, tone, name="tarred_gravel", metres=2.2, turn=0.0, lift=.12):
        c, s = math.cos(turn), math.sin(turn)
        a, b = (X - x) * c + (Y - y) * s, (Y - y) * c - (X - x) * s
        gap = np.minimum(dx / 2 - abs(a), dy / 2 - abs(b)) + (mid - .5) * .32 + (fine - .5) * .10
        inside = step(gap, -.08, .09)
        over(inside, scan(name, metres, tone, 1.15, tuple(rng.integers(0, 200, 2))) * (.86 + .28 * mid[..., None]), z=lift)
        seal = clip(1 - abs(gap) / .045) * step(fine, .35, .65)
        over(seal * .45, (58, 55, 52), .7, -.05)
    patch(-15.2, -15.2, 9.5, .85, (74, 73, 71), turn=.012)
    patch(2.4, -21.4, .95, 18.4, (128, 121, 109), "concrete_floor_worn_001", 3, .03, .05)
    patch(-3.2, -17.6, 1.5, 1.35, (84, 82, 79), turn=.05)
    patch(-8.6, -22.6, 3.6, 2.3, (92, 89, 85), "asphalt_01", 2.1, -.04)
    patch(12.4, -20.2, 4.8, 1.9, (68, 67, 66), turn=.03)
    patch(10.6, -16.2, 2.2, 1.6, (100, 96, 91), "asphalt_01", 2.1, .1)
    patch(-20.5, -24.6, 5.2, 1.2, (80, 78, 75), turn=-.02)
    patch(19.5, -25.2, 1.1, 9, (88, 85, 81), turn=-.05)
    patch(6.4, -27.6, 3.2, 1.7, (76, 75, 73), turn=.02)
    for x, y, dx, dy, tone, turn in (  # the middle of the road, dug up again and again
            (-5.4, -19.7, 2.6, 1.1, 70, .06), (5.9, -19.4, 1.7, 2.4, 88, -.08), (-16.8, -21.9, 3.3, 1.5, 79, .03), (-1.2, -22.6, 1.3, 1.9, 98, .12), (7.8, -21.9, 3.9, .7, 66, -.03),
            (17.6, -21.7, 2.4, 1.6, 74, .07), (-11.6, -25.4, 2.9, 1.2, 86, -.05), (.2, -18.9, 1.1, .9, 80, -.15), (-22.6, -17.8, 2.2, 1.7, 92, .04), (22.8, -18.2, 3, 1.3, 78, -.04)):
        patch(x, y, dx, dy, (tone, tone - 2, tone - 6), turn=turn)

    # wheels have polished four bands and left a few skids
    lanes = sum(np.exp(-((Y - y - .12 * np.sin(X * .21 + k)) / .24) ** 2) for k, y in enumerate((-15.9, -17.6, -24.4, -26.1)))
    over(clip(lanes) * (.12 + .22 * mid), (66, 63, 60), .7)

    def skids(pen, at):
        for x, y, length, bend in ((-19, -18.6, 6, .5), (7.5, -23.6, 7, -.7), (-6, -25.6, 4.5, .3), (-9, -21.4, 8, 2.6), (3, -20.6, 9, -2.2), (-2.5, -19.8, 5, .9), (11, -19.4, 6, 1.3), (-22, -23.4, 7, -1.4)):
            for off in (0, 1.35):
                pen.line([at(x + length * t, y + off + bend * t * t) for t in np.linspace(0, 1, 24)], fill=190, width=round(.13 * PPM))
    over(draw(skids, .02) * step(fine + mid, .7, 1.2) * .55, (44, 42, 41), .7)

    # cracks: wandering lines, and crazed areas where the base has failed
    def cracks(pen, at):
        def walk(x, y, a, length, width):
            points, heading = [at(x, y)], a
            while length > 0:
                a += rng.normal(0, .34) + (heading - a) * .12
                x, y, length = x + .11 * math.cos(a), y + .11 * math.sin(a), length - .11
                points.append(at(x, y))
                if rng.random() < .035 and length > .6:
                    walk(x, y, a + rng.choice((-1, 1)) * rng.uniform(.6, 1.3), length * .5, 1)
            pen.line(points, fill=int(rng.uniform(150, 255)), width=width)
        for _ in range(64):
            walk(rng.uniform(x0, x1), rng.uniform(-30, -12.4), rng.choice((0, 1.57, 3.14)) + rng.normal(0, .4), rng.uniform(1.5, 8), int(rng.integers(1, 4)))
    crack = draw(cracks, .003)
    seeds = rng.uniform((x0, -30.2), (x1, -12.2), (int((x1 - x0) * 18 * 60), 2))
    spread = noise(1.6, 3)  # plates from hand size to half a metre, never one even net
    keep = spread[((y1 - seeds[:, 1]) * PPM).astype(int).clip(0, h - 1), ((seeds[:, 0] - x0) * PPM).astype(int).clip(0, w - 1)]
    seeds = seeds[rng.random(len(seeds)) < .04 + .96 * step(keep, .35, .8) ** 2]
    gy, gx = np.mgrid[0:h // 2, 0:w // 2]
    points = np.stack([x0 + gx * 2 / PPM, y1 - gy * 2 / PPM], -1) + ((np.asarray(Image.fromarray(spread * .6 + mid * .14).resize((w // 2, h // 2))) - .37) * 1.0)[..., None]
    near = cKDTree(seeds).query(points, k=2, workers=2)[0]
    web = np.asarray(Image.fromarray(clip(1 - (near[..., 1] - near[..., 0]) / (.013 + .024 * np.asarray(Image.fromarray(fine).resize((w // 2, h // 2))))).astype(np.float32)).resize((w, h), Image.BICUBIC))
    crazed = sum(clip(1.5 - np.hypot((X - x) / a, (Y - y) / b) - (mid - .5) * 1.6) for x, y, a, b in (
        (-12.4, -18.6, 2.6, 1.6), (9.2, -24.2, 2.9, 1.5), (14.8, -15, 1.9, 1.1), (-1, -24.5, 2.4, 1), (-20, -20.5, 2, 1.4), (4.6, -16.6, 1.8, .9)))
    crack = clip(np.maximum(crack, web * clip(crazed) * (.35 + .65 * step(noise(.8), .2, .45))))
    over(crack * .85, (36, 33, 30), .95, -.45)

    # broken tar: the gravel base shows, darker and lower, with crumbs round it
    hole = np.full((h, w), -9, np.float32)
    for x, y, a, b in ((-12.4, -18.6, 1.25, .75), (9.2, -24.2, 1.6, .7), (14.8, -15, .85, .5), (-.9, -24.6, .6, .35), (-20.2, -20.6, .7, .55)):
        hole = np.maximum(hole, 1 - np.hypot((X - x) / a, (Y - y) / b) + (mid - .5) * .9 + (fine - .5) * .25)
    over(step(hole, -.35, .0) * step(fine, .5, .7) * .6, scan("gravel_floor_02", 2, (138, 127, 111), 1.3))
    over(step(hole, -.03, .0), (42, 39, 36), .95)
    over(step(hole, .02, .05), scan("gravel_floor_02", 2, (132, 118, 100), 1.45) * (.72 + .4 * mid[..., None]), .95, -.7)

    # centre line, mostly gone
    line = (abs(Y + 21.2 + .02 * np.sin(X)) < .065) * ((X - x0) % 7 < 3) * step(fine * .6 + mid * .7, .46, .74) * (hole < 0)
    over(clip(line) * .8, (196, 190, 174), .8)

    # manhole covers in concrete collars
    for x, y in ((-3.2, -17.6), (15.4, -18.3)):
        r = np.hypot(X - x, Y - y)
        over(step(.56 - r + (fine - .5) * .04, 0, .02), scan("concrete_floor_worn_001", 3, (150, 142, 129), 1.2))
        lid = step(.335 - r, 0, .01)
        bars = ((np.sin((X - x) * 78) * np.sin((Y - y) * 78)) > .1).astype(np.float32)
        over(lid, np.array((74, 66, 58), np.float32) * (.75 + .5 * bars * (r < .28) + .3 * (mid - .5))[..., None], .55, .15)
        over(clip(1 - abs(r - .34) / .014), (22, 20, 19), .9, -.5)

    # oil where things park, damp and grime near the drain
    def oil(pen, at):
        for x, y, dx, dy, n in ((-8.2, -13.7, 1.6, .4, 26), (6.6, -13.7, .6, .3, 24), (-4.7, -13.4, .15, .5, 12), (-3.7, -13.3, .12, .4, 9), (-13.5, -29.2, .6, .3, 12), (9.5, -29.3, .3, .4, 9), (18, -14, 1.4, .5, 20)):
            for _ in range(n):
                (a, b), r = at(rng.normal(x, dx), rng.normal(y, dy)), rng.choice((.02, .03, .05, .09, .17)) * PPM
                pen.ellipse((a - r, b - r * rng.uniform(.6, 1), a + r, b + r), fill=int(rng.uniform(110, 235)))
    over(draw(oil, .018) * .72, (34, 31, 29), .45)

    # dust and sand: thick at the kerbs, thin in the lanes
    edge = np.minimum(-12.2 - Y, Y + 30.2)
    dust = clip(np.exp(-clip(edge) / .16) * .75 + np.exp(-np.maximum(edge, 0) / .8) * .75 * step(mid, .3, .75) + .3 * step(wide * .6 + mid * .5, .55, .85)
                + .62 * np.exp(-((Y + 21.2 + .5 * (wide - .5)) / .75) ** 2) * step(mid, .38, .72))  # and between the wheel paths
    over(dust * .8, scan("sandy_gravel", 2.1, (163, 144, 117), 1.2), .97, .08)

    # footpath: every shopkeeper laid his own
    path = ((Y > -12.2) | (Y < -30.2)).astype(np.float32)
    kinds = (("concrete_pavement", 1.8, (156, 143, 124)), ("concrete_pavers_02", 2, (150, 128, 108)), ("patterned_concrete_pavers", 1.8, (146, 137, 122)),
             ("concrete_floor_worn_001", 3, (150, 142, 129)), ("concrete_pavement", 1.8, (139, 116, 98)), ("concrete_pavers_02", 2, (138, 134, 126)))
    for side in (Y > -12.2, Y < -30.2):
        x, last = x0, -1
        while x < x1:
            size, kind = rng.uniform(3.2, 8), int(rng.integers(len(kinds)))
            kind = (kind + 1) % len(kinds) if kind == last else kind
            name, metres, tone = kinds[kind]
            span = side * (X >= x) * (X < x + size) * 1.0
            over(span, scan(name, metres, tone, 1.1), .85)
            over(side * clip(1 - abs(X - x) / .02) * 1.0, (70, 62, 54), .9, -.2)
            x, last = x + size, kind
    broken = path * step(noise(1.3) + (fine - .5) * .2, .72, .74)
    over(broken, scan("cracked_concrete", 2, (147, 136, 119), 1.3), .9, -.1)
    over(path * step(noise(1.1) + (fine - .5) * .25, .8, .82), scan("gravel_floor_02", 2, (142, 124, 102), 1.4), .95, -.5)
    for _ in range(22):  # cement skims where a pipe was dug up
        x, y, dx, dy = rng.uniform(-27, 27), rng.choice((-9.8, -10.8, -11.4, -31)), rng.uniform(.5, 2.4), rng.uniform(.5, 1.5)
        gap = np.minimum(dx / 2 - abs(X - x), dy / 2 - abs(Y - y)) + (mid - .5) * .3 + (fine - .5) * .08
        over(path * step(gap, 0, .03), scan("concrete_floor_worn_001", 3, tuple(np.array((158, 151, 139)) * rng.uniform(.82, 1.08)), 1.2, tuple(rng.integers(0, 200, 2))), .8, .1)
    over(path * .55 * step(mid * .7 + wide * .5, .5, .85), scan("sandy_gravel", 2.1, (150, 130, 104), 1.2), .95)
    over(path * .42 * step(noise(1.8, 6), .45, 1), (74, 64, 54), .8)

    # paan stains, spat from about hip height
    def paan(pen, at):
        for _ in range(46):
            near_side = rng.random() < .75
            x, y, lean = rng.uniform(-26, 26), rng.uniform(-12.6, -8.6) if near_side else rng.uniform(-31, -30), rng.uniform(0, 6.3)
            for k in range(int(rng.integers(6, 26))):
                d = abs(rng.normal(0, .13))
                (a, b), r = at(x + d * math.cos(lean + rng.normal(0, .5)), y + d * math.sin(lean + rng.normal(0, .5))), rng.uniform(.006, .035) * PPM * (1 if k else 2)
                pen.ellipse((a - r, b - r, a + r, b + r), fill=int(rng.uniform(120, 230)))
    over(draw(paan, .004) * .8, (104, 34, 24), .75)

    # litter: blank scraps, foil and leaves, each with a small shadow
    scraps = []
    for _ in range(190):
        side = rng.random()
        y = -12.2 - abs(rng.normal(0, .35)) if side < .45 else -30.2 + abs(rng.normal(0, .4)) if side < .6 else rng.uniform(-12, -8.6) if side < .85 else rng.uniform(-30, -13)
        a, r, q = rng.uniform(0, 6.3), rng.uniform(.018, .07), rng.uniform(.35, 1)
        x = rng.uniform(-27.5, 27.5)
        scraps.append(([(x + r * k * math.cos(a) - r * q * m * math.sin(a), y + r * k * math.sin(a) + r * q * m * math.cos(a))
                        for k, m in ((-1, -1), (rng.uniform(.6, 1), -1), (1, rng.uniform(.5, 1)), (-1, 1))], int(rng.integers(8))))
    tones = ((206, 200, 186), (190, 176, 150), (128, 104, 66), (92, 84, 44), (150, 52, 40), (60, 84, 120), (186, 156, 70), (214, 210, 202))
    over(draw(lambda pen, at: [pen.polygon([at(a + .012, b - .012) for a, b in p], fill=170) for p, _ in scraps], .008), (38, 34, 30))
    for k, tone in enumerate(tones):
        over(draw(lambda pen, at: [pen.polygon([at(*q) for q in p], fill=235) for p, t in scraps if t == k]), np.array(tone, np.float32) * (.75 + .4 * fine[..., None]), .7, .1)

    # thin water: in the holes and along the blocked drain
    pool = np.full((h, w), -9, np.float32)
    for x, y, a, b in ((-12.2, -18.75, .85, .42), (9.6, -24.3, 1, .4), (1.1, -12.75, 2.3, .3), (-18.6, -12.7, 1.5, .24), (16.6, -12.8, 1.7, .3), (-6.5, -20.4, .9, .3)):
        pool = np.maximum(pool, 1 - np.hypot((X - x) / a, (Y - y) / b) + (mid - .5) * .9)
    pool = np.where((Y < -12.21) & (Y > -30.2), pool, -9)
    damp, water = step(pool, -.4, .12), step(pool, .1, .16)
    colour = colour * (1 - .5 * damp[..., None])
    rough = rough * (1 - .3 * damp) * (1 - water) + .04 * water
    height = height * (1 - water) + .2 * water
    colour = colour * (1 - .45 * water[..., None])

    Image.fromarray(np.clip(colour, 0, 255).astype(np.uint8)).save(folder / "ground.png")
    Image.fromarray((np.stack([clip(rough), clip(height), water], -1) * 255).astype(np.uint8)).save(folder / "ground-data.png")


def ship(size, samples):
    """Bake the saved scene into public/exterior.* and record it."""
    ship_place("exterior", size, samples, blend=SRC / "coaching-building" / "coaching.blend",
               source="tools/coaching.py", chapter="01")
    from fix_front_steps import fix
    fix("exterior")


def test_bake(folder, size, samples, market_size):
    """Run the real exporter with small surroundings and a separate market resolution."""
    from PIL import Image

    folder = folder.resolve()
    if not folder.is_relative_to(ROOT / "qa" / "bazaar"):
        raise ValueError("Private bake output must be inside qa/bazaar")
    folder.mkdir(parents=True, exist_ok=True)
    blender(ROOT / "tools" / "coaching_export.py", folder, size, samples, "exterior", market_size,
            blend=SRC / "coaching-building" / "coaching.blend")
    info = json.loads((folder / "exterior.json").read_text(encoding="utf-8"))
    total = sum((folder / f"exterior.{ext}").stat().st_size for ext in ("json", "bin"))
    for entry in info["parts"]:
        with Image.open(folder / f"{entry['name']}.png") as image:
            out = folder / entry["texture"]
            image.convert("RGB").save(out, quality=90, method=5)
            total += out.stat().st_size
            print("PACKED", entry["name"], image.width, out.stat().st_size, flush=True)
    print("PACKED TOTAL", total, "bytes", flush=True)


def market_credits(source):
    library = source / "bazaar"
    pack = json.loads((library / "source.json").read_text(encoding="utf-8"))
    records = []
    with ZipFile(source / "fab" / "bazaar_high.zip") as archive:
        members = {name.lower(): name for name in archive.namelist()}
        for size, ids in BAZAAR_SCAN_GROUPS.items():
            for asset in ids.split():
                names = [f"{asset}.fbx", *(f"{asset}_4K_{channel}.jpg" for channel in BAZAAR_CHANNELS)]
                if asset in {"xdghefg", "xdhhdfp"}:
                    names[-1] = f"{asset}_4K_Cavity.jpg"
                hashes = {}
                for name in names:
                    member = members[f"{asset}/{name}".lower()]
                    hashes[member] = hashlib.sha256(archive.read(member)).hexdigest()
                records.append(dict(
                    **(pack | {"name": f"Bazaar {asset}"}),
                    id=asset, source=pack["url"], sha256=hashes, redistribution=False,
                    modifications=f"LOD0 reduced per instance, resized and tinted, {size}px maps; baked into Coaching Street.",
                ))
    return records


if __name__ == "__main__":
    if sys.argv[1:2] == ["ship"]:
        ship(*(int(n) for n in (sys.argv[2:] + ["4096", "128"][len(sys.argv) - 2:])))
        raise SystemExit
    if sys.argv[1:2] == ["bazaar-credits"]:
        fragment = ROOT / "qa" / "bazaar" / "assets-fragment.json"
        fragment.write_text(json.dumps({"underlyingSources": market_credits(SRC)}, indent=2) + "\n", encoding="utf-8")
        raise SystemExit
    if sys.argv[1:2] == ["bazaar-test"]:
        folder, size, samples, market_size = sys.argv[2:]
        test_bake(Path(folder), int(size), int(samples), int(market_size))
        raise SystemExit
    mode = sys.argv[1] if len(sys.argv) > 1 else "look"
    out = ROOT / "qa" / "coaching" / "realism"
    if mode == "bazaar":
        out = ROOT / "qa" / "bazaar" / (sys.argv[2] if len(sys.argv) > 2 else "look")
        if not out.resolve().is_relative_to(ROOT / "qa" / "bazaar"):
            raise ValueError("Bazaar looks belong in qa/bazaar")
    prepare_bazaar(SRC)
    out.mkdir(parents=True, exist_ok=True)
    signs(SRC / "coaching-building" / "signs", market=True)
    if mode != "bazaar":
        signs(SRC / "coaching-building" / "signs")
    painted = SRC / "coaching-building" / "signs" / "ground-data.png"
    if not painted.exists() or mode != "bazaar" and painted.stat().st_mtime < Path(__file__).stat().st_mtime:  # two minutes, so only after an edit
        ground(painted.parent)
    views = sys.argv[3:] if mode == "bazaar" else []
    blender(ROOT / "tools" / "coaching_blender.py", SRC, out, mode, *views,
            blend=SRC / "coaching-building" / "residential_building.blend")
