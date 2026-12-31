"""Draws the City Guide map from the built city's own metres, so the player arrow lands true.

python tools/city_map.py writes docs/reference/karm-kaand-city-map-drawn.png and public/guide/city-map.webp.
The road rectangles are the connected city's (src/world-layout.js and the walk checks).
MAP must match src/map-position.js.
"""
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
LEFT, RIGHT, BOTTOM, TOP = -58, 170, -67, 85  # MAP
SIZE, SHARP = (1536, 1024), 2
K = SIZE[0] * SHARP / (RIGHT - LEFT)

# x0, x1, z0, z1
ROADS = [(-46, 22, -30, -12), (21.2, 32.36, -25.4, -16.6), (23.6, 32.4, -16.6, -13.4), (23.6, 34.7, -13.4, -4.6),
         (32, 118, -13.4, -4.6), (71.6, 80.4, -36, 38.4), (-48, 80.4, 29.6, 38.4), (-46, -41.4, -13, 30),
         (-29, -25, -13, 9.6), (-43, -27, 7, 9.6), (48.41, 49.59, -4.6, 1.75), (-15, -9, 38, 40.5), (18, 24, 38, 40.5), (2.45, 6.1, 43.46, 44.94)]
# name, x0, x1, z0, z1, roof
PLACES = [("Junkyard", -26, 2.45, 40.5, 58, "#8d7a63"), ("Unfinished Building", 6.1, 36, 40.5, 58, "#b8b0a2"),
          ("Margin Coaching Centre", -20, 12, -11, 13, "#2f7d63"), ("Kabir's Room", -40, -30, 2, 12, "#c96f4a"),
          ("Vijay Nagar", -40, -30, -11, 1, "#d99a5b"), ("Ira's House", 48, 62.1, 1.75, 8.95, "#c65b62"),
          ("Exam Office", 87, 105, -3.6, 15, "#d8b45a"), ("Exam Hall", 46, 67, -32, -14.4, "#b5533c"),
          ("News Studio", 93, 113, -32, -14.4, "#5b7fa6"), ("Rail Station", 118, 130, -19, 2, "#a8392e")]
# The side lane from Station Road and walled court behind the study.
HOUSE_LANE = (62.30, 65.30, -4.6, 12.00)
HOUSE_COURT = (57.65, 62.30, 8.96, 12.00)
STREETS = [("Coaching Street", -13, -21, 0), ("Station Road", 56, -9, 0), ("Kabadi Road", 16, 34, 0),
           ("Upper Lane", -43.7, 19, 90)]


def point(x, z):
    return (x - LEFT) * K, (TOP - z) * K


def box(x0, x1, z0, z1, grow=0):
    return [*point(x0 - grow, z1 + grow), *point(x1 + grow, z0 - grow)]


def font(name, size):
    return ImageFont.truetype(str(ROOT / "public/fonts" / name), size * SHARP)


def label(sheet, text, x, z, face, fill, back, turn=0):
    face_box = face.getbbox(text)
    w, h = face_box[2] - face_box[0] + 18 * SHARP, face.size + 14 * SHARP
    tag = Image.new("RGBA", (int(w), int(h)))
    draw = ImageDraw.Draw(tag)
    draw.rounded_rectangle([0, 0, w - 1, h - 1], 7 * SHARP, fill=back, outline="#3a1a12", width=2 * SHARP)
    draw.text((w / 2, h / 2), text, font=face, fill=fill, anchor="mm")
    tag = tag.rotate(turn, expand=True)
    cx, cy = point(x, z)
    sheet.paste(tag, (int(cx - tag.width / 2), int(cy - tag.height / 2)), tag)


def main():
    sheet = Image.new("RGB", (SIZE[0] * SHARP, SIZE[1] * SHARP), "#e3c48f")
    draw = ImageDraw.Draw(sheet)
    taken = [r for r in ROADS] + [p[1:5] for p in PLACES] + [(128, 170, -19, 2)]

    def free(a, b, c, d):
        return all(b + 1.5 < x0 or a - 1.5 > x1 or d + 1.5 < z0 or c - 1.5 > z1 for x0, x1, z0, z1 in taken)

    random.seed(7)  # the same neighbourhood every time
    for _ in range(2600):
        x, z = random.uniform(LEFT, RIGHT), random.uniform(BOTTOM, TOP)
        w, d = random.uniform(4, 10), random.uniform(4, 9)
        if free(x, x + w, z, z + d):
            taken.append((x, x + w, z, z + d))
            draw.rectangle(box(x + .7, x + w + .7, z - .7, z + d - .7), fill="#b99a6c")
            draw.rectangle(box(x, x + w, z, z + d), fill=random.choice(["#efd9ae", "#e8b98a", "#d9c3a0", "#c9a47c", "#e6cf9a"]),
                           outline="#7a5a3a", width=SHARP)
    for _ in range(1500):
        x, z, r = random.uniform(LEFT, RIGHT), random.uniform(BOTTOM, TOP), random.uniform(1, 2.2)
        if free(x - r, x + r, z - r, z + r):
            draw.ellipse(box(x - r, x + r, z - r, z + r), fill=random.choice(["#5f8a3c", "#74a04a", "#4f7a35"]), outline="#35542a", width=SHARP)
    for road in ROADS:
        draw.rectangle(box(*road, grow=1), fill="#fff1d2")
    for road in ROADS:
        draw.rectangle(box(*road), fill="#2f6b6a")
    # Railway and platform east of the station.
    for z in (3, 7):
        for x in range(120, 171, 2):
            draw.rectangle(box(x, x + .8, z - 1.4, z + 1.4), fill="#6b4a36")
        for rail in (z - .8, z + .8):
            draw.line([point(120, rail), point(170, rail)], fill="#3d3a38", width=2 * SHARP)
    draw.rectangle(box(128, 165, -13, -3), fill="#cfc6b4", outline="#5a4a3a", width=2 * SHARP)
    draw.rectangle(box(132, 160, -11, -5), fill="#3f8f86", outline="#245b56", width=2 * SHARP)
    for name, x0, x1, z0, z1, roof in PLACES:
        draw.rectangle(box(x0 + 1, x1 + 1, z0 - 1, z1 - 1), fill="#8a6a48")
        draw.rectangle(box(x0, x1, z0, z1), fill=roof, outline="#3a1a12", width=2 * SHARP)
        draw.rectangle(box(x0 + 1.4, x1 - 1.4, z0 + 1.4, z1 - 1.4), outline="#fff1d2", width=SHARP)
    draw.rectangle(box(*HOUSE_LANE), fill='#2f6b6a', outline='#fff1d2', width=SHARP)
    draw.rectangle(box(*HOUSE_COURT), fill='#d6c295', outline='#774b36', width=SHARP)
    for x in range(72, 81, 2):  # south barricade
        draw.rectangle(box(x, x + 1.2, -37.6, -36), fill="#f2b32c", outline="#3a1a12", width=SHARP)
    for gate in (-12, 21):
        draw.line([point(gate - 3, 40.5), point(gate + 3, 40.5)], fill="#3a1a12", width=4 * SHARP)

    road_face, place_face = font("Kalam-Regular.ttf", 22), font("Hind-SemiBold.ttf", 18)
    for name, x, z, turn in STREETS:
        label(sheet, name, x, z, road_face, "#fff6e0", "#24504f", turn)
    for name, x0, x1, z0, z1, _ in PLACES:
        label(sheet, name, (x0 + x1) / 2, (z0 + z1) / 2, place_face, "#3a1a12", "#fff3d6")
    label(sheet, "Platform", 146, -8, place_face, "#3a1a12", "#fff3d6")
    draw.text(point(162, 76), "N", font=font("YatraOne-Regular.ttf", 40), fill="#3a1a12", anchor="mm")
    draw.polygon([point(162, 84), point(159, 79), point(165, 79)], fill="#3a1a12")

    picture = sheet.resize(SIZE, Image.LANCZOS)
    picture.save(ROOT / "docs/reference/karm-kaand-city-map-drawn.png")
    picture.save(ROOT / "public/guide/city-map.webp", quality=90)


if __name__ == "__main__":
    main()
