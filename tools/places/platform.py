"""Chandreep Road. Run --signs with Python, then build and ship via tools/place.py."""
from hashlib import sha256
import math
import os
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[2]
ASSETS = Path(os.environ.get("KARM_ASSETS", "C:/dev/karm-assets"))
ART = ASSETS / "places" / "platform-signs"
FONT = ROOT / "public" / "fonts" / "Hind-SemiBold.ttf"
WALK = (-5.65, 3.62, -22.2, 23.6)
SPAWN = (.55, 1.6, -18.6, .10)
EXIT = (.55, -21.35)
TOP = (.24, .42, .66)
HORIZON = (.79, .71, .59)
EXPOSURE = 1.3
VIEWS = {
    "arrival": ((.55, -18.6, 1.7), (1, 12, 2.5), 25),
    "tracks": ((2.8, -5.5, 1.7), (6.7, 12, 1.7), 28),
    "departure": ((2.1, 15, 1.75), (3.8, -5, 2.0), 24),
    "exit": ((.7, -10, 1.7), (0, -21, 1.8), 25),
    "board": ((.4, -13, 1.75), (-.25, -7.0, 2.4), 36),
    "booking-wall": ((-4.03, -13.65, 1.68), (-5.88, -14.20, 1.92), 22),
    "neighbourhood": ((3.08, -12.5, 1.72), (23.3, 4, 3.4), 28),
}


def signs():
    """Shape the game’s Hind font with RAQM, including Hindi vowel marks and ligatures."""
    from PIL import Image, ImageDraw, ImageFont

    ART.mkdir(parents=True, exist_ok=True)
    yellow, ink, paper, navy, amber = "#e8b839", "#2a2118", "#eee6d1", "#263c49", "#fad083"

    def text(draw, at, value, size, colour, anchor="mm"):
        draw.text(at, value, font=ImageFont.truetype(str(FONT), size, layout_engine=ImageFont.Layout.RAQM),
                  fill=colour, anchor=anchor)

    def plaque(name, size, background, foreground, hindi, english, sizes):
        w, h = size
        image = Image.new("RGB", size, background)
        draw = ImageDraw.Draw(image)
        draw.rectangle((11, 11, w - 12, h - 12), outline=foreground, width=4)
        text(draw, (w / 2, h * .37), hindi, sizes[0], foreground)
        text(draw, (w / 2, h * .73), english, sizes[1], foreground)
        image.save(ART / f"{name}.png")

    plaque("station", (1200, 380), yellow, ink, "चन्द्रदीप रोड", "CHANDREEP ROAD", (166, 103))
    plaque("exit", (870, 245), navy, paper, "सड़क की ओर निकास", "EXIT TO ROAD  •  सीधे / STRAIGHT", (94, 47))
    plaque("platform", (540, 245), navy, paper, "प्लेटफ़ॉर्म १", "PLATFORM 1", (92, 58))
    plaque("coach", (960, 173), "#f0c975", ink, "चन्द्रदीप रोड  •  किरणबेला", "CHANDREEP ROAD  –  KIRANBELA", (61, 46))
    plaque("ticket", (550, 190), "#ded4b6", "#684234", "टिकट खिड़की", "TICKETS", (72, 42))
    plaque("water", (515, 190), navy, paper, "पेयजल", "DRINKING WATER", (76, 41))
    plaque("edge", (640, 175), yellow, ink, "पीली पट्टी के पीछे रहें", "KEEP BEHIND THE YELLOW LINE", (60, 35))
    plaque("parcels", (560, 185), "#764732", paper, "पार्सल कार्यालय", "PARCEL OFFICE", (73, 43))
    plaque("tea", (540, 190), "#8a3c2a", paper, "चाय और नाश्ता", "TEA & SNACKS", (76, 45))

    notice = Image.new("RGB", (480, 610), "#ac8d69")
    draw = ImageDraw.Draw(notice)
    draw.rectangle((24, 23, 455, 586), fill="#e6dabe", outline="#473d31", width=5)
    text(draw, (54, 80), "यात्री सूचना", 60, ink, "lm")
    text(draw, (54, 145), "PASSENGER NOTICE", 34, ink, "lm")
    draw.line((53, 183, 426, 183), fill="#855346", width=4)
    for y, heading, body in ((242, "टिकट अपने पास रखें", "Keep your ticket handy"),
                             (377, "सामान की देखभाल करें", "Keep your bags with you")):
        text(draw, (54, y), heading, 38, ink, "lm")
        text(draw, (54, y + 52), body, 29, ink, "lm")
    text(draw, (54, 528), "CHANDREEP ROAD", 27, "#764732", "lm")
    notice.save(ART / "notice.png")

    image = Image.new("RGB", (1400, 585), "#232725")
    draw = ImageDraw.Draw(image)
    draw.rectangle((12, 12, 1387, 572), outline="#4f5651", width=8)
    text(draw, (49, 70), "प्रस्थान  /  DEPARTURES", 68, paper, "lm")
    draw.line((45, 120, 1355, 120), fill="#736f61", width=3)
    columns = (56, 270, 978, 1235)
    for x, heading in zip(columns, ("गाड़ी / TRAIN", "गंतव्य / DESTINATION", "समय / TIME", "प्ले. / PF")):
        text(draw, (x, 155), heading, 35, paper, "lm")
    rows = (
        ("CD 042", "किरणबेला  /  KIRANBELA", "17:42", "1"),
        ("CD 118", "पीपलसेरा  /  PIPALSERA", "18:16", "2"),
        ("CD 064", "नवलखेड़ी  /  NAVALKHERI", "18:51", "1"),
    )
    for i, row in enumerate(rows):
        y = 232 + i * 113
        draw.rectangle((46, y - 41, 1354, y + 41), fill="#30342e")
        for x, value in zip(columns, row):
            text(draw, (x, y), value, 50, amber, "lm")
    text(draw, (55, 534), "चन्द्रदीप रोड   /   CHANDREEP ROAD", 33, paper, "lm")
    image.save(ART / "departures.png")


def build():
    import bpy
    from mathutils import Vector
    from facades import Opening, Panel, city_block, eased, masonry, paste_ups, wall_box
    from place_kit import PH, USED, blend, box, calc, credit, detailed_vehicle, finish, load, marked_floor, mesh, model, part, put, surface, thick, wires

    scene = bpy.context.scene
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.cycles.texture_limit = "2048"
    rng = random.Random(42)
    obstacles = []
    paving = surface("Weathered warm platform tiles", "concrete_pavers_02", (.98, .83, .70), tile=2.12, dirt=.23)
    gravel = surface("Granite ballast", "gravel_floor_02", (.72, .68, .60), tile=1.6, dirt=.07)
    tar = surface("Station approach asphalt", "asphalt_02", (.76, .71, .64), tile=3.1, dirt=.17)
    walls = surface("Ochre station render", "yellow_plaster", (1.07, .88, .68), tile=2.4, dirt=.48)
    brick = surface("Deep brick plinth", "red_brick_03", (.90, .73, .65), tile=2.7, dirt=.34)
    sheets = surface("Weathered zinc shelter sheets", "worn_corrugated_iron", (.57, .88, 1.10), tile=1.25, dirt=.12)
    cement = surface("Platform coping concrete", tint=(.34, .29, .23), dirt=.31)
    cream = surface("Ivory masonry and edge paint", tint=(.58, .47, .31), dirt=.22)
    oxide = surface("Oxide red paint", tint=(.31, .079, .047), dirt=.29)
    yellow = surface("Ochre tactile pavers", tint=(.63, .39, .063), dirt=.25)
    steel = surface("Blue green enamel steel", tint=(.064, .135, .15), dirt=.25, metal=.20)
    dark = surface("Grimy blackened steel", tint=(.047, .053, .056), dirt=.08)
    grey = surface("Galvanised masts", tint=(.28, .30, .29), dirt=.23, metal=.20)
    rail = surface("Weathered rail web", tint=(.19, .106, .063), dirt=.12, metal=.25)
    railhead = surface("Polished rail head", tint=(.38, .36, .32), rough=.38, dirt=.07, metal=.3)
    clay = surface("Brown porcelain insulators", tint=(.155, .072, .046), rough=.34, dirt=.09)
    door = surface("Teal doors and shutters", tint=(.070, .162, .165), dirt=.35)
    glass = surface("Dark dusty station glazing", tint=(.037, .069, .076), rough=.24, dirt=.11)
    rendered = masonry((.96, .80, .63), scan="painted_plaster_wall", tile=1.4, weather=.37)
    brick_relief = masonry((.80, .69, .62), scan="red_brick_03", tile=1.25, weather=.19)
    paper = surface("Layered scraps on the booking wall", tint=(.46, .40, .31), rough=.92, dirt=.27)
    backing_paper = surface("Old blue paste-up remnants", tint=(.14, .22, .23), rough=.94, dirt=.28)
    pedestal = masonry((.72, .65, .52), scan="painted_plaster_wall", tile=.9, weather=.20)
    marked_floor(paving, (-6.05, 17.11, -24, 35), pixels=12, seed=132,
                 worn=(((-.22, -23.9), (-.61, -6.8), (-.30, 7.5), (.56, 23.5)),),
                 oil=((-5.39, 7.14, .62, .99), (3.61, -13.2, .44, 1.1), (15.62, -3.37, .54, .32)))

    tactile = yellow.node_tree
    paver = next(node for node in tactile.nodes if node.type == "BSDF_PRINCIPLED")
    coordinates = tactile.nodes.new("ShaderNodeNewGeometry")
    dots = tactile.nodes.new("ShaderNodeTexVoronoi")
    dots.voronoi_dimensions = "2D"
    dots.inputs["Scale"].default_value = 9.0
    dots.inputs["Randomness"].default_value = 0.0
    tactile.links.new(coordinates.outputs["Position"], dots.inputs["Vector"])
    raised = calc(tactile, "MULTIPLY", calc(tactile, "SUBTRACT", .31, dots.outputs["Distance"]), 6)
    bump = tactile.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .49, .013
    tactile.links.new(raised, bump.inputs["Height"])
    tactile.links.new(bump.outputs[0], paver.inputs["Normal"])

    def block(group, name, lo, hi, mat):
        return part(box(name, lo, hi, mat), group)

    def beam(group, name, a, b, width, mat):
        start, end = Vector(a), Vector(b)
        length = (end - start).length
        half = width / 2
        obj = block(group, name, (-half, -half, -length / 2), (half, half, length / 2), mat)
        obj.location = (start + end) / 2
        obj.rotation_euler = (end - start).to_track_quat("Z", "Y").to_euler()
        return obj

    def floor(group, name, x0, x1, y0, y1, z, mat):
        return part(mesh(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)],
                         [(0, 1, 2, 3)], mat), group)

    def obstruct(x0, x1, y0, y1):
        obstacles.append([(x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0])

    # The concourse, gate and platform share grade zero. The ballast sits below the platform edge.
    for y0, y1 in ((-24, -16), (-16, -8), (-8, 0), (0, 8), (8, 16), (16, 24.2), (24.2, 33)):
        floor("ground", "Platform tile field", -6.05, 3.66, y0, y1, 0, paving)
        floor("ground", "Tactile warning strip", 3.12, 3.49, y0, y1, .008, yellow)
        floor("ground", "Platform coping", 3.66, 4.05, y0, y1, -.006, cream)
    block("track", "Retaining wall above ballast", (3.70, -24, -1.22), (4.03, 33, -.007), brick)
    for i in range(112):
        y = -23.8 + i * .50
        block("track", "Painted platform edge", (4.032, y, -.23), (4.043, y + .494, -.017), cream if i % 2 else oxide)
    for y in (-20, -3, 16, 24):
        floor("ground", "Red transverse paving at equipment bay", -6.04, -4.95, y - .24, y + .24, .007, oxide)
    floor("ground", "Station approach street", -29, 4.05, -31, -24, -.025, tar)
    floor("ground", "Road shoulder", -29, 4.05, -34, -31, -.03, gravel)
    floor("skyline", "Service yard outside the platform wall", -15, -6.02, -24.0, 36, -.25, gravel)
    for x in range(-26, 3, 4):
        floor("ground", "Worn road stripe", x, x + 1.66, -28.2, -28.09, -.021, cream)
    for y in (-42, -23, -5, 14, 33):
        floor("track", "Ballast bed", 4.03, 15.5, y, y + 19, -1.12, gravel)
    floor("track", "Far service verge", 15.5, 38, -42, 52, -1.15, gravel)
    block("skyline", "Platform two retaining wall", (12.68, -23, -1.13), (13.06, 35, -.035), brick)
    floor("ground", "Platform two paving", 12.70, 17.11, -23, 35, -.031, paving)
    floor("ground", "Platform two coping", 12.66, 12.97, -23, 35, -.025, cream)
    wall_box("Platform two boundary wall", (16.9, -23, -1.15), (17.19, 35, 1.26), walls,
             "skyline", tint=(.82, .68, .51), detail="far", sides=("west",), chip=False, scan="painted_plaster_wall")
    eased(block("skyline", "Platform two boundary wall cap", (16.85, -23, 1.26), (17.25, 35, 1.38), cream))
    for y in range(-22, 34, 4):
        eased(block("skyline", "Boundary pier", (16.80, y - .15, -1.13), (17.22, y + .15, 1.32), walls))
    for y in (-13, -6, 1, 8, 15):
        beam("canopy", "Far shelter post", (16.7, y, -.03), (16.7, y, 3.37), .15, steel)
        beam("canopy", "Far shelter rafter", (16.86, y, 3.40), (13.76, y, 2.80), .092, steel)
        beam("canopy", "Far shelter knee brace", (16.7, y, 2.4), (15.46, y, 3.14), .072, steel)
    far_slope = [(13.72, -14.1, 2.81), (16.92, -14.1, 3.41), (16.92, 16.2, 3.41), (13.72, 16.2, 2.81)]
    part(thick(mesh("Far platform shelter roof", far_slope, [(0, 1, 2, 3)], sheets), .045), "canopy")
    beam("canopy", "Far shelter gutter", (13.73, -14.12, 2.83), (13.73, 16.22, 2.83), .115, steel)

    # Double track with continuous heads, concrete sleepers, and overhead masts and wires.
    lanes = (6.04, 10.45)
    for x in lanes:
        for i in range(131):
            y = -27 + .60 * i
            block("track", "Precast concrete sleeper", (x - 1.31, y, -1.125), (x + 1.31, y + .22, -1.02), cement)
        for side in (-.84, .84):
            for z0, z1, half, mat in ((-1.024, -.991, .063, rail), (-.994, -.899, .023, rail),
                                      (-.906, -.865, .036, railhead)):
                block("track", "Continuous broad gauge rail", (x + side - half, -42, z0),
                      (x + side + half, 52, z1), mat)
    masts = (-27, -9, 9, 27, 45)
    messenger, contact, droppers = [], [], []
    for y in masts:
        for x in (4.45, 12.65):
            block("track", "Catenary footing", (x - .22, y - .24, -1.12), (x + .22, y + .24, -.43), cement)
            for side in (-.105, .105):
                beam("track", "Catenary mast chord", (x + side, y, -.45), (x + side, y, 6.56), .087, grey)
            for i in range(12):
                z = -.35 + i * .55
                direction = (-1) ** i
                beam("track", "Mast lacing", (x + .105 * direction, y, z),
                     (x - .105 * direction, y, z + .55), .046, grey)
        for z in (6.09, 6.51):
            beam("track", "Portal crossbeam", (4.32, y, z), (12.76, y, z), .08, grey)
        for i in range(12):
            x = 4.36 + i * .69
            beam("track", "Portal diagonal", (x, y, 6.09 + .42 * (i % 2)),
                 (x + .69, y, 6.51 - .42 * (i % 2)), .045, grey)
        for x in lanes:
            beam("track", "Drop arm", (x, y, 6.48), (x, y, 5.61), .057, grey)
            for i in range(4):
                block("track", "Porcelain insulator", (x - .074, y - .065, 5.78 + i * .085),
                      (x + .074, y + .065, 5.811 + i * .085), clay)
    for a, b in zip(masts, masts[1:]):
        for x in lanes:
            messenger.append(((x, a, 5.71), (x, b, 5.71), .28))
            contact.append(((x - .08, a, 5.35), (x + .08, b, 5.35), .028))
            for fraction in (.18, .34, .5, .66, .82):
                y = a + (b - a) * fraction
                droppers.append(((x, y, 5.72 - .28 * 4 * fraction * (1 - fraction)), (x, y, 5.34), 0))
    for spans, width in ((messenger, .016), (contact, .013), (droppers, .010)):
        part(wires(spans, width, dark), "track")

    # Platform cover. Profiled roof geometry catches the light across the open gable.
    post_rows = (-15, -8, -1, 6, 13, 20)
    for y in post_rows:
        for x in (-4.55, 1.40):
            foundation = Panel("Column pedestal", (x - .20, y - .20), (x + .20, y - .20), 0, .401, "canopy")
            foundation.solid("masonry", 0, .40, 0, .401, -.40, 0, pedestal, .015)
            eased(block("canopy", "Pedestal coping", (x - .218, y - .218, .386), (x + .218, y + .218, .476), cream), .018)
            eased(block("canopy", "Column shoe", (x - .138, y - .139, .447), (x + .138, y + .139, .519), dark), .008)
            eased(block("canopy", "Painted canopy column", (x - .092, y - .091, .51), (x + .092, y + .091, 3.64), steel), .007)
            for dx in (-.108, .108):
                for dy in (-.106, .106):
                    eased(block("canopy", "Square column anchor nut",
                                (x + dx - .016, y + dy - .016, .517), (x + dx + .016, y + dy + .016, .548), grey), .004)
            obstruct(x - .22, x + .22, y - .22, y + .22)
        for a, b in (((-5.55, y, 3.62), (-1.55, y, 4.74)), ((-1.55, y, 4.74), (2.53, y, 3.62)),
                     ((-5.55, y, 3.62), (2.53, y, 3.62))):
            beam("canopy", "Riveted canopy truss chord", a, b, .095, steel)
        for x in (-4.3, -2.9, -1.55, -.20, 1.18):
            top = 4.71 - abs(x + 1.55) * .271
            beam("canopy", "Roof truss upright", (x, y, 3.62), (x, y, top), .06, steel)
            if x != 1.18:
                beam("canopy", "Roof truss diagonal", (x, y, top), (x + 1.35, y, 3.62), .06, steel)
        for x, side in ((-4.55, 1), (1.4, -1)):
            beam("canopy", "Canopy knee brace", (x, y, 2.97), (x + .64 * side, y, 3.63), .075, steel)
        block("fixtures", "Fluorescent lantern housing", (-1.92, y - .59, 3.46), (-1.70, y + .59, 3.56), grey)
        block("fixtures", "Frosted tube diffuser", (-1.89, y - .54, 3.42), (-1.73, y + .54, 3.463), cream)
    for x in (-5.56, -4.5, -3.1, -1.55, 0, 1.4, 2.53):
        z = 4.72 - abs(x + 1.55) * .271
        beam("canopy", "Longitudinal purlin", (x, -16.5, z), (x, 21.45, z), .081, steel)
    for x0, x1 in ((-5.62, -1.55), (-1.55, 2.60)):
        ys = [-16.5 + i * (38.0 / 280) for i in range(281)]
        verts = [(x, y, 4.78 - abs(x + 1.55) * .271 + (.028 if i % 2 else 0))
                 for i, y in enumerate(ys) for x in (x0, x1)]
        faces = [(i, i + 1, i + 3, i + 2) for i in range(0, len(verts) - 2, 2)]
        part(thick(mesh("Folded corrugated roof panels", verts, faces, sheets), .031), "canopy")
    for x in (-5.65, 2.63):
        beam("canopy", "Shelter gutter", (x, -16.55, 3.64), (x, 21.55, 3.64), .135, steel)
        for y in (-15, 20):
            beam("canopy", "Gutter downpipe", (x, y, 3.64), (-4.83 if x < 0 else 1.65, y, 3.2), .065, grey)
            down = -4.83 if x < 0 else 1.65
            beam("canopy", "Downpipe", (down, y, 3.21), (down, y, .08), .065, grey)

    # A solid booking-office wall borders the wide concourse. The southern gate stays step-free.
    # Replace the window-side quad with a continuous wall with real openings.
    wall_box("Booking office shell", (-10.25, -17.4, -.25), (-6.29, -1.95, 3.55), walls,
             "skyline", tint=(.80, .67, .51), detail="middle", sides=("south", "west", "north"))
    booking = Panel("Booking office trackside wall", (-5.88, -17.4), (-5.88, -1.95), -.25, 3.55, "station")
    holes = tuple(Opening(y + 17.4 - .64, y + 17.4 + .64, 1.26, 2.56, .21) for y in (-14.77, -7.35, -3.97))
    booking.render(rendered, openings=holes, brick=brick_relief)
    for index, opening in enumerate(holes):
        booking.window(opening, glass, door, cream, shade=index != 0)
    for u, v in ((.61, 1.19), (4.28, 1.12), (8.75, .92)):
        paste_ups(booking, (u, v), (paper, backing_paper))
    for a, b in (((-6.29, -17.4), (-5.88, -17.4)), ((-5.88, -1.95), (-6.29, -1.95))):
        Panel("Booking office masonry return", a, b, -.25, 3.55, "station").render(rendered, detail="middle")
    block("station", "Booking office plinth", (-10.30, -17.45, -.18), (-5.81, -1.91, .46), brick)
    block("station", "Masonry cornice", (-10.54, -17.63, 3.38), (-5.63, -1.68, 3.62), cream)
    block("station", "Station parapet", (-10.35, -17.5, 3.62), (-5.79, -1.85, 3.93), walls)
    for y in (-16.6, -12.9, -9.2, -5.5, -2.7):
        block("station", "Booking office pilaster", (-5.96, y - .17, .46), (-5.72, y + .17, 3.43), cream)
    for y in (-11.10, -1.77):
        block("station", "Service door", (-5.93, y - .56, .03), (-5.77, y + .56, 2.35), door)
        block("station", "Door lower panel", (-5.766, y - .43, .15), (-5.735, y + .43, .95), steel)
    for a, b in ((-6.05, -2.30), (2.86, 4.06)):
        block("station", "Forecourt boundary wall", (a, -20.49, -.075), (b, -20.20, .72), brick)
        block("station", "Boundary coping", (a, -20.54, .72), (b, -20.16, .83), cream)
        obstruct(a, b, -20.54, -20.16)
    for x in (-2.30, 2.86):
        wall_box("Gate pillar", (x - .26, -20.62, 0), (x + .26, -20.06, 3.36), walls, "station",
                 tint=(.88, .71, .53), sides=("south", "east", "north", "west"))
        for z in (.68, 3.28):
            block("station", "Pillar sandstone cap", (x - .31, -20.67, z), (x + .31, -20.01, z + .16), cream)
        obstruct(x - .31, x + .31, -20.67, -20.01)
    block("station", "Entry lintel", (-2.59, -20.56, 3.25), (3.15, -20.14, 3.77), brick)
    block("station", "Entry cornice", (-2.73, -20.68, 3.77), (3.29, -20.02, 3.89), cream)
    # Pack the long boundary as construction lengths. The old 33 m strip
    # dictated the entire atlas scale, including the booking-office window wall.
    spans = (-1.55, 5.1, 11.8, 18.4, 24.7, 31)
    for i, (a, b) in enumerate(zip(spans, spans[1:])):
        block("station", "Back boundary wall", (-6.13, a, -.10), (-5.95, b, 1.25), brick)
        block("station", "Back boundary coping", (-6.21, -1.59 if i == 0 else a, 1.25), (-5.87, b, 1.37), cream)
    block("station", "End fence footing", (-6.06, 23.95, -.02), (4.02, 24.16, .23), cement)
    for i in range(28):
        x = -5.97 + i * .366
        beam("station", "Platform end fence", (x, 24.03, .17), (x, 24.03, 1.22), .035, steel)
    for z in (.30, 1.21):
        beam("station", "End fence rail", (-6.03, 24.03, z), (4.01, 24.03, z), .069, steel)

    bench = tuple(load("painted_wooden_bench").values())
    for x, y, heading in ((-3.64, -12.0, 0), (-3.64, -5.1, 0), (-3.74, 2.5, 0),
                          (-3.6, 10.3, 0), (-3.74, 17.3, 0), (-3.55, 17.98, math.pi)):
        for item in bench:
            part(put(item, (x, y, .012), heading, (1.65, 1.07, 1.13)), "fixtures")
        obstruct(x - 1.02, x + 1.02, y - .27, y + .27)
    [bin_body] = load("metal_trash_can", {"metal_trash_can_rust"}).values()
    for x, y in ((-5.37, -12.55), (-5.43, 5.8), (-5.5, 18.9)):
        part(put(bin_body, (x, y, .008), .4, .86, limit=1300), "fixtures")
        obstruct(x - .23, x + .23, y - .23, y + .23)
    block("fixtures", "Drinking water masonry", (-5.91, 6.66, 0), (-4.98, 8.53, .92), walls)
    block("fixtures", "Drinking trough stone lip", (-5.95, 6.61, .9), (-4.91, 8.58, .981), cream)
    block("fixtures", "Recessed dark trough", (-5.76, 6.86, .979), (-5.00, 8.35, .988), glass)
    for y in (7.08, 7.62, 8.16):
        beam("fixtures", "Steel tap", (-5.64, y, .96), (-5.64, y, 1.21), .038, grey)
        beam("fixtures", "Tap spout", (-5.64, y, 1.21), (-5.45, y, 1.21), .038, grey)
    obstruct(-5.95, -4.91, 6.61, 8.58)

    coach = detailed_vehicle("train", "platform", "near")
    far_coach = detailed_vehicle("train", "outer", "far")
    for asset, y in ((coach, 13.10), (far_coach, 36.0)):
        scale = tuple(target / size for target, size in zip((3.20, 22.7, 4.05), asset[1]))
        part(put(asset, (lanes[0], y, -.858), scale=scale, limit=28_000), "coach")

    def sign(name, centre, width, height, yaw=0):
        mat = surface(name, rough=.65, dirt=0)
        tree = mat.node_tree
        shader = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
        image = tree.nodes.new("ShaderNodeTexImage")
        image.image = bpy.data.images.load(str(ART / f"{name}.png"), check_existing=True)
        tree.links.new(image.outputs[0], shader.inputs["Base Color"])
        shader.inputs["Emission Strength"].default_value = .11 if name == "departures" else .022
        tree.links.new(image.outputs[0], shader.inputs["Emission Color"])
        # With yaw zero the writing faces the exit. Face only the readable side.
        x, y, z = centre
        dx, dy = math.cos(yaw) * width / 2, math.sin(yaw) * width / 2
        verts = ((x - dx, y - dy, z - height / 2), (x + dx, y + dy, z - height / 2),
                 (x + dx, y + dy, z + height / 2), (x - dx, y - dy, z + height / 2))
        part(mesh(name, verts, [(0, 1, 2, 3)], mat, [(0, 0), (1, 0), (1, 1), (0, 1)]), "signs")

    def hanging(name, x, y, z, w, h, both=False):
        block("fixtures", f"{name} board housing", (x - w / 2 - .035, y - .047, z - h / 2 - .027),
              (x + w / 2 + .035, y + .047, z + h / 2 + .027), dark)
        for xx in (x - w * .36, x + w * .36):
            beam("fixtures", f"{name} suspension", (xx, y, z + h / 2), (xx, y, 3.64), .043, steel)
        sign(name, (x, y - .049, z), w, h)
        if both:
            sign(name, (x, y + .049, z), w, h, math.pi)

    hanging("departures", -.33, -8.08, 2.90, 3.10, 1.29)
    hanging("platform", 1.57, -1.09, 2.98, 1.25, .56, both=True)
    hanging("platform", 1.57, 12.92, 2.98, 1.25, .56, both=True)
    sign("exit", (.37, -20.126, 3.48), 2.03, .54, math.pi)
    sign("station", (.37, -20.578, 3.50), 2.10, .48)
    sign("ticket", (-5.759, -14.76, 2.63), 1.60, .49, math.pi / 2)
    sign("water", (-5.855, 7.59, 1.43), 1.54, .48, math.pi / 2)
    sign("parcels", (-5.745, -11.10, 2.63), 1.36, .44, math.pi / 2)
    block("fixtures", "Timber passenger notice case", (-5.89, -10.12, 1.16),
          (-5.817, -9.53, 1.94), door)
    sign("notice", (-5.815, -9.825, 1.55), .55, .73, math.pi / 2)
    for y in (-13.47, -4.99):
        block("fixtures", "Painted booking office junction box", (-5.89, y - .16, 2.49),
              (-5.73, y + .16, 2.81), steel)
        beam("fixtures", "Booking office metal conduit", (-5.849, y, 2.80),
             (-5.849, y, 3.32), .033, dark)
    beam("fixtures", "Booking office conduit trunk", (-5.849, -16.4, 3.32),
         (-5.849, -3.1, 3.32), .033, dark)
    for y in (-14.95, -.95, 13.05):
        block("fixtures", "Canopy announcement speaker", (-4.64, y - .18, 2.78),
              (-4.28, y + .18, 3.08), steel)
        block("fixtures", "Loudspeaker grille", (-4.28, y - .139, 2.81),
              (-4.265, y + .139, 3.05), dark)
    block("fixtures", "Tea counter masonry", (15.71, -3.4, -.031), (16.84, -.06, 2.61), walls)
    block("fixtures", "Tea counter shadow box", (15.687, -3.23, .78), (15.72, -.23, 2.05), dark)
    block("fixtures", "Tea counter serving sill", (15.49, -3.27, .78), (15.78, -.19, .88), oxide)
    sign("tea", (15.705, -1.73, 2.32), 2.36, .48, -math.pi / 2)
    for y in (-15.7, 21.55):
        x = -4.74
        for xx in (x - 1.43, x + 1.43):
            beam("fixtures", "Station nameboard pole", (xx, y, .06), (xx, y, 2.47), .094, dark)
            obstruct(xx - .08, xx + .08, y - .085, y + .085)
        block("fixtures", "Station nameboard backing", (x - 1.48, y - .047, 1.42),
              (x + 1.48, y + .047, 2.41), dark)
        sign("station", (x, y - .049, 1.915), 2.89, .93)
        sign("station", (x, y + .049, 1.915), 2.89, .93, math.pi)
    sign("edge", (3.27, 23.91, .94), 1.26, .35)
    sign("coach", (4.433, 13.1, 2.34), 1.65, .286, -math.pi / 2)

    # Keep the imported clock hands in their original positions relative to the dial.
    folder = PH / "wall_clock"
    credit(folder, "wall_clock")
    before = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(folder / "wall_clock.gltf"))
    for obj in set(scene.objects) - before:
        obj.location = (1.85, -8.21, 3.03)
        obj.scale = (1.48,) * 3
        part(obj, "fixtures")
    beam("fixtures", "Station clock suspension", (1.85, -8.21, 3.19), (1.85, -8.21, 3.63), .057, steel)

    [crate] = load("plastic_crate_02").values()
    for x, y, z, yaw, scale in (
        (15.98, -3.67, -.025, .38, .92),
        (15.98, -3.67, -.025 + crate[1][2] * .92, .56, .92),
        (16.44, -3.77, -.025, -.20, 1.0),
        (16.39, 18.1, -.025, .62, 1.0),
    ):
        part(put(crate, (x, y, z), yaw, scale, limit=650), "fixtures")
    for y in (-11, 7, 17.4):
        for item in bench:
            part(put(item, (15.8, y, -.026), math.pi / 2, (1.55, 1.02, 1.05)), "fixtures")

    # Occupied homes at the service lane and quieter masonry forms past them.
    distant = ((.45, .36, .25), (.61, .35, .25), (.33, .46, .40), (.52, .43, .31), (.39, .44, .52))
    for x, y, w, d, h, facade in ((-41, 9, 9, 13, 12, "east"), (39, -13, 10, 15, 14, "west"),
                                    (41, 34, 8, 11, 11, "west"), (-9, 62, 12, 9, 13, "south"),
                                    (-23, 67, 10, 10, 16, "south"), (-16, -55, 10, 8, 12, "north")):
        city_block("Distant railway flats", (x, y, -1.7), (x + w, y + d, h),
                   tint=distant[round(h) % len(distant)], detail=False, facing=(facade,))
    floor("skyline", "Neighbourhood ground at the end of the railway", -56, 56, 52, 89, -1.44, gravel)
    floor("skyline", "Neighbourhood ground beyond the station road", -49, 34, -66, -34, -1.42, gravel)
    floor("skyline", "West neighbourhood ground", -49, -15, -34, 52, -1.13, gravel)
    floor("skyline", "East neighbourhood ground", 38, 56, -42, 52, -1.14, gravel)
    floor("skyline", "Trackside service lane", 17.21, 20.75, -28, 49, -1.08, tar)
    floor("skyline", "Walkway below the flats", 20.75, 23.2, -25, 49, -1.02, cement)

    banana = model("Plant_Banana_Clump", limit=625)
    for side in (-1, 1):
        x_base = -19 if side < 0 else 25.5
        for i in range(12):
            x = x_base + rng.uniform(-1.25, 1.25)
            y = -33 + i * 7.1 + rng.uniform(-.48, .48)
            depth = rng.uniform(4.6, 6.7)
            floors = rng.choice((2, 2, 3, 3, 4))
            height = 1.43 + floors * 2.31
            tint = rng.choice(distant)
            face = x - side * 3.5
            frontage = "east" if side < 0 else "west"
            return_wall = "south" if y > 1 else "north"
            city_block("Railway colony flats", (x - 3.5, y, -1.14), (x + 3.5, y + depth, height - .32),
                       tint=tint, levels=floors + 1, facing=(frontage, return_wall))
            city_block("Roof access room", (x - 1.25, y + .33, height - .326),
                       (x + .84, y + 2.13, height + .62 + .23 * (i % 3)),
                       tint=tint, detail=False, facing=(frontage,), levels=1)
            if i % 2 == 0:
                part(put(banana, (face - side * 1.05, y - .54, -1.04),
                         rng.uniform(-math.pi, math.pi), rng.uniform(.86, 1.26)), "skyline")
            if i % 3 == 1:
                pole_y = y + depth - .75
                beam("skyline", "Roof aerial mast", (x, pole_y, height - .32),
                     (x, pole_y, height + 1.7), .057, grey)
                for dz in (.98, 1.43):
                    beam("skyline", "Roof aerial crosspiece", (x - .66, pole_y, height + dz),
                         (x + .66, pole_y, height + dz), .046, grey)

    for x, y, z, yaw, size in ((-7.26, -.3, -.24, .4, .92), (-7.5, 9.5, -.24, 1.4, 1.24),
                               (-7.6, 20.3, -.24, 2.3, 1.22), (-4.3, 26.55, 0, .38, 1.24),
                               (-1.55, 29.9, 0, 1.2, .95), (18.4, 1, -1.07, .5, 1.27),
                               (18.56, 11.1, -1.07, 1.5, 1.4), (18.38, 20, -1.07, 2.2, 1.1)):
        part(put(banana, (x, y, z), yaw, size), "skyline")

    world = scene.world = bpy.data.worlds.new("Hazy late afternoon")
    world.use_nodes = True
    tree = world.node_tree
    tex = tree.nodes.new("ShaderNodeTexCoord")
    height = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(tex.outputs["Normal"], height.inputs[0])
    rise = calc(tree, "MULTIPLY", height.outputs["Z"], -2.05)
    background = tree.nodes.get("Background")
    tree.links.new(blend(tree, rise, HORIZON, TOP), background.inputs["Color"])
    background.inputs["Strength"].default_value = .54
    light = bpy.data.lights.new("Warm late afternoon sun", "SUN")
    light.energy, light.color, light.angle = 2.4, (1, .86, .68), math.radians(4)
    sun = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(sun)
    sun.rotation_euler = Vector((-.76, .38, -.52)).to_track_quat("-Z", "Y").to_euler()
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = EXPOSURE
    scene["fit_light"] = True

    def digest(path):
        return sha256(path.read_bytes()).hexdigest()

    for key, item in USED.items():
        if key in {"skyline", "Plant_Banana_Clump", "Laundry_Line_Clothes_3m"}:
            if key == "skyline":
                files = [ASSETS / key / f"{key}.glb"]
                item.update(author="Jungle Jim (models and textures), Julio Siletto (textures)",
                            license="CC-BY-4.0", licenseUrl="https://creativecommons.org/licenses/by/4.0/",
                            url="https://sketchfab.com/3d-models/super-low-poly-background-buildings-6525f2a9d4a84ab6817e78e50b7b21e5",
                            modifications="Removed alpha-blended building, rescaled, staged behind foreground buildings and baked into lighting")
            else:
                files = [ASSETS / "slum" / f"SM_F05_{key}.glb"]
                item.update(author="AtlasKits", licenseUrl="https://www.fab.com/eula",
                            modifications="Simplified, rescaled and baked into platform lighting")
        elif key in {"train-platform-near", "train-outer-far"}:
            files = [ASSETS / "train" / "train.glb"]
            item.update(author="Prabhu Ram (virtualmakes)", license="CC-BY-4.0", licenseUrl="https://creativecommons.org/licenses/by/4.0/",
                        modifications="Decimated mesh, scaled to track gauge, duplicated, replaced source livery with fictional paint, baked lighting and geometry")
        else:
            folder = ASSETS / "polyhaven" / key
            files = sorted((*folder.glob("*.jpg"), *folder.glob("*.gltf"),
                            *folder.glob("*.bin"), *folder.glob("textures/*.jpg")))
            scanned = any(path.suffix == ".gltf" for path in files)
            item.update(license="CC0-1.0", licenseUrl="https://creativecommons.org/publicdomain/zero/1.0/",
                        modifications=("Placed, scaled and baked into platform lighting" if scanned else
                                       "Tiled, tinted and baked into platform surface lighting"))
        item["sha256"] = {str(path.relative_to(ASSETS)).replace(os.sep, "/"): digest(path) for path in files}
    USED["Hind"] = dict(name="Hind SemiBold", author="Indian Type Foundry", license="OFL-1.1",
                        licenseUrl="https://openfontlicense.org/open-font-license-official-text/",
                        url="https://github.com/itfoundry/hind", modifications="Rasterized as original bilingual sign artwork",
                        sha256={"public/fonts/Hind-SemiBold.ttf": digest(FONT)})
    finish("platform", WALK, obstacles, SPAWN, EXIT, {"top": TOP, "horizon": HORIZON}, chapter="08")


if __name__ == "__main__":
    if "--signs" in sys.argv:
        signs()
    else:
        build()
