"""Take the ghost of an ear off each of Kabir's cheeks. Close-ups show it as a scar.

    python tools/kabir_cheeks.py
Fills two patches of public/people/kabir-colour.webp from the skin round them, puts the skin's own grain
back, and updates its record in docs/assets.json. Runs only on the texture it was drawn for.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / 'public/people/kabir-colour.webp'
BEFORE = 'a94a163b56ed60c93999351e7ddc217a261bf384528e9f7fdc759660216e2e6d'
# Outlines on the 2048 px sheet: the face lies on its side, crown to the left.
LEFT = [(352, 1262), (352, 1222), (420, 1212), (480, 1222), (556, 1262), (562, 1292), (500, 1304), (455, 1296), (400, 1292), (368, 1290)]
RIGHT = [(336, 1548), (372, 1540), (440, 1544), (500, 1534), (556, 1552), (562, 1588), (490, 1600), (460, 1622), (380, 1622), (340, 1590)]


def clean(image):
    sheet = np.array(image)
    rgb = sheet[..., :3].copy()
    mask = np.zeros(rgb.shape[:2], np.uint8)
    for outline in (LEFT, RIGHT):
        cv2.fillPoly(mask, [np.array(outline)], 255)
    x0, y0, x1, y1 = 260, 1140, 660, 1700
    part, hole = rgb[y0:y1, x0:x1], cv2.dilate(mask, np.ones((9, 9)))[y0:y1, x0:x1]
    small = cv2.resize(part, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    gap = (cv2.resize(hole, small.shape[1::-1], interpolation=cv2.INTER_AREA) > 0).astype(np.uint8)
    fill = cv2.inpaint(small, gap, 6, cv2.INPAINT_TELEA)
    fill = cv2.GaussianBlur(cv2.resize(fill, part.shape[1::-1], interpolation=cv2.INTER_CUBIC), (0, 0), 6).astype(np.float32)
    # The jaw under the left cheek is plain skin. Its fine grain is laid over both patches.
    skin = rgb[1320:1384, 520:584].astype(np.float32)
    grain = skin - cv2.GaussianBlur(skin, (0, 0), 5)
    grain = np.concatenate([np.concatenate([grain, grain[:, ::-1]], 1), np.concatenate([grain[::-1], grain[::-1, ::-1]], 1)], 0)
    tiled = np.tile(grain, (6, 4, 1))[:part.shape[0], :part.shape[1]]
    soft = cv2.GaussianBlur(hole, (0, 0), 7).astype(np.float32)[..., None] / 255
    part[:] = np.clip(part * (1 - soft) + (fill + tiled * .6) * soft, 0, 255).astype(np.uint8)
    sheet[..., :3] = rgb
    return Image.fromarray(sheet, image.mode)


def main():
    data = FILE.read_bytes()
    if hashlib.sha256(data).hexdigest() != BEFORE:
        sys.exit('This is not the texture the outlines were drawn for. Nothing changed.')
    clean(Image.open(FILE)).save(FILE, 'WEBP', quality=92, method=6)
    old, data = len(data), FILE.read_bytes()
    manifest = ROOT / 'docs/assets.json'
    text = manifest.read_bytes().decode('utf-8').replace('\r\n', '\n')
    if BEFORE not in text:
        sys.exit('The old hash is not in docs/assets.json')
    at = text.index('"path": "public/people/kabir-colour.webp"')
    size = text.rindex(f'"shippedBytes": {old}', 0, at)
    text = text[:size] + f'"shippedBytes": {len(data)}' + text[size + len(f'"shippedBytes": {old}'):]
    text = text.replace(BEFORE, hashlib.sha256(data).hexdigest())
    text = text.replace('"Garments and skins recoloured, reduced and combined on one baked atlas.",\n      "sha256": "' + hashlib.sha256(data).hexdigest(),
                        '"Garments and skins recoloured, reduced and combined on one baked atlas. Ear ghosts painted off both cheeks.",\n      "sha256": "' + hashlib.sha256(data).hexdigest())
    json.loads(text)
    manifest.write_text(text, encoding='utf-8', newline='\r\n')
    print(len(data), 'bytes')


if __name__ == '__main__':
    main()
