"""Offline artwork and fit-out for the existing Darpan Samachar set."""
import math
from pathlib import Path
import sys

ART = Path(__file__).resolve().parents[1] / "qa" / "detail" / "studio-art"


def graphics():
    import os
    import random

    from PIL import Image, ImageDraw, ImageFont

    ART.mkdir(parents=True, exist_ok=True)
    nirmala = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "Nirmala.ttc"
    for name, title, rows, first, last in (
        ("bulletin", "आज का प्रसारण", ("०७:३०   शहर आज", "०८:००   मौसम", "०८:१५   बाज़ार", "०८:४५   दोपहर की तैयारी"), "संपादन कक्ष", "DARPAN  /  NEWS DESK"),
        ("call-sheet", "स्टूडियो ०२", ("कैमरा १   /   मुख्य", "कैमरा २   /   अतिथि", "ध्वनि   /   जाँच", "टेक से पहले शांति"), "प्रसारण सूची", "DARPAN  /  FLOOR COPY"),
        ("notes", "शहर आज", ("स्थानीय खबरें", "सुबह की तैयारी", "मौसम की पर्ची", "अगला प्रसारण"), "संपादकीय", "DARPAN  /  COPY DESK"),
    ):
        image = Image.new("RGB", (544, 680), "#e3ddca")
        draw = ImageDraw.Draw(image)
        rng = random.Random(name)
        for _ in range(4200):
            x, y = rng.randrange(544), rng.randrange(680)
            light = rng.randrange(206, 226)
            draw.point((x, y), fill=(light+4, light, light-11))

        def label(x, y, value, size, *, bold=False, color="#292f30"):
            font = ImageFont.truetype(nirmala, size, index=int(bold), layout_engine=ImageFont.Layout.RAQM)
            draw.text((x, y), value, font=font, fill=color)

        draw.rectangle((0, 0, 544, 16), fill="#97574e")
        label(45, 47, first, 36, color="#7d433e")
        label(40, 105, title, 66, bold=True)
        draw.line((43, 219, 499, 219), fill="#6e6c63", width=2)
        for index, line in enumerate(rows):
            y = 252 + index * 66
            label(45, y, line, 35)
            draw.line((45, y+49, 496, y+49), fill="#b8ad97", width=2)
        draw.line((43, 563, 499, 563), fill="#6e6c63", width=3)
        label(45, 596, last, 26, bold=True, color="#60584d")
        image.save(ART / f"{name}.png")


def fit_out(block, cable, graphic, prop, stationery, finishes):
    """Attach fixtures to existing walls or put them inside existing furniture footprints."""
    from interior_detail import painted_surface

    iron, rubber, wood, cream, red = finishes
    ink_blue = painted_surface("Blue powder-coated equipment", "green_metal_rust", (.18, .26, .34), .42)
    cork = painted_surface("Fine cork on planning board", "plywood", (.65, .43, .22), .36, rough=.91)
    tape = painted_surface("Old ash-coloured gaffer tape", "cotton_jersey", (.43, .43, .39), .18, dirt=.18)
    tape_red = painted_surface("Oxide camera mark tape", "cotton_jersey", (.56, .22, .18), .18, dirt=.24)
    group = "interior-detail"

    def fixture(name, at, size, finish, edge=.007, angle=0):
        return block(name, at, size, finish, group, bevel=edge, turn=angle)

    def outlet(x, y, z, inward):
        fixture("Surface mounted ivory socket", (x, y, z), (.036, .1, .112), cream, .007)
        fixture("Plug switch", (x+inward*.021, y+.033, z+.018), (.013, .022, .033), iron, .003)
        for offset_y, offset_z in ((-.022, .019), (-.044, -.017), (-.019, -.017)):
            fixture("Recessed socket aperture", (x+inward*.019, y+offset_y, z+offset_z), (.002, .008, .012), rubber, .001)

    # Corridor. The casing, backing and trim live along the existing walls.
    fixture("Breaker box cover inset", (-1.225, -10.77, 1.74), (.021, .553, .618), cream, .011)
    fixture("Breaker box inspection label", (-1.212, -10.69, 1.911), (.009, .125, .056), ink_blue, .004)
    for y in (-10.985, -10.545):
        fixture("Breaker box cover fastener", (-1.211, y, 1.977), (.009, .019, .02), iron, .004)
    fixture("Painted steel door-stop tab", (-1.245, -8.19, .87), (.03, .075, .109), iron)
    fixture("Painted steel door-stop tab", (-1.245, -8.19, 1.87), (.03, .075, .109), iron)
    outlet(-1.41, -8.48, 1.20, 1)
    fixture("Vertical trunking to socket", (-1.417, -8.49, 1.92), (.03, .036, 1.33), cream, .003)
    fixture("Staff sheet backing", (1.411, -9.44, 1.77), (.039, .60, .75), wood, .013)
    graphic("call-sheet", (1.388, -9.48, 1.77), (.49, .61), group, .03, -math.pi/2)
    for y in (-9.69, -9.27):
        fixture("Notice holder top clip", (1.383, y, 2.06), (.024, .069, .034), iron, .006)

    # The existing equipment rack has a 1.88 m top and occupies this footprint.
    fixture("Flight case on production rack", (-7.31, -.95, 2.035), (.405, .60, .31), ink_blue, .029)
    for z in (1.926, 2.138):
        fixture("Flight case edge extrusion", (-7.31, -.95, z), (.419, .619, .025), cream, .008)
    for y in (-1.16, -.75):
        fixture("Flight case draw latch", (-7.10, y, 2.065), (.028, .043, .096), iron, .011)
    fixture("Rack mount conversion panel", (-7.19, -.81, 1.474), (.31, .861, .155), iron, .013)
    fixture("Patch bay face", (-7.015, -.81, 1.485), (.045, .91, .135), ink_blue, .011)
    for index in range(15):
        y = -1.192 + index*.054
        fixture("Recessed jack bushing", (-6.987, y, 1.464), (.016, .027, .033), rubber, .008)
    for y, end, material in ((-1.14, -.93, red), (-.98, -.71, rubber), (-.76, -.52, rubber)):
        cable("Short patch bay jumper", [(-6.98, y, 1.467), (-6.92, y, 1.408), (-6.94, (y+end)/2, 1.344),
                                         (-6.92, end, 1.427), (-6.98, end, 1.468)], material, .008)
    bend = []
    for index in range(28):
        angle = math.tau * index / 13
        bend.append((-7.34 + (.082 + index*.0006)*math.cos(angle),
                     -.53 + (.166 + index*.0005)*math.sin(angle), .920 + index*.00042))
    cable("Coiled spare lead set on rack shelf", bend, rubber, .011)
    fixture("Labelled drawer in the production shelf", (-7.38, -1.06, .982), (.36, .32, .139), ink_blue, .014)
    fixture("Spare lead drawer handle", (-7.196, -1.06, .996), (.027, .133, .039), iron, .011)
    fixture("Drawer inventory label", (-7.194, -1.06, .945), (.023, .117, .029), tape, .003)
    for y in (-2.49, 1.41, 3.37):
        fixture("Absorber mounting cleat", (-7.773, y, .57), (.036, .15, .072), iron, .007)
    for y in (-1.76, .35):
        fixture("Acoustic cover repair strip", (-7.774, y, 1.16), (.006, .044, .21), tape, .002)

    # Newsroom end of the cable raceway, and editorial paperwork above the desks.
    for y in (-2.58, .84, 3.73, 5.86):
        outlet(7.975, y, 1.031, -1)
        fixture("Short vertical conduit drop", (7.984, y, 1.173), (.027, .032, .186), cream, .003)
    fixture("Editorial cork-board surround", (7.956, .08, 2.075), (.088, 3.26, 1.32), wood, .018)
    fixture("Editorial cork-board surface", (7.905, .08, 2.076), (.034, 3.17, 1.23), cork, .013)
    for index, (y, z, key, width, height) in enumerate(((-.97, 2.12, "bulletin", .60, .77),
                                                        (-.20, 2.21, "notes", .50, .64),
                                                        (.49, 1.95, "call-sheet", .45, .57),
                                                        (1.12, 2.14, "notes", .41, .52))):
        graphic(key, (7.88, y, z), (width, height), group, .02, -math.pi/2)
        fixture("Push pin head", (7.869, y-.072+index*.011, z+height*.443), (.022, .02, .02), red, .005)
    for pad, (x, y, angle, size) in zip(stationery, ((7.18, -3.05, .15, (.19, .26, .012)),
                                                    (4.20, 1.17, -.30, (.155, .09, .014)),
                                                    (7.18, 3.55, .31, (.19, .26, .014)),
                                                    (-6.16, -5.38, -.45, (.075, .075, .017)))):
        prop("Notepads and marked script", pad, (x, y, .752), size, angle, 650, group)
    for x, y, color, angle in ((-3.98, .09, tape_red, -.09), (-.18, -.91, tape, .07),
                               (-3.93, 2.61, tape, -.28), (-2.46, 2.51, tape_red, -.17)):
        fixture("First strip of camera mark", (x, y, .002), (.17, .024, .003), color, .001, angle)
        dx, dy = -.073, .071
        tip = (x + dx*math.cos(angle) - dy*math.sin(angle), y + dx*math.sin(angle) + dy*math.cos(angle), .002)
        fixture("Second strip of camera mark", tip, (.024, .11, .003), color, .001, angle)
    fixture("Worn tape end at cable rack", (-6.99, -1.51, .002), (.042, .18, .003), tape, .001, .33)


if __name__ == "__main__" and sys.argv[1:] == ["--graphics"]:
    graphics()
