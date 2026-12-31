"""public/coaching-wall.webp: the paint of Kabir's room (tools/places/basti.py ROOM_HIGH, ROOM_LOW)
on the same Poly Haven scan. Left half cream limewash, right half teal oil paint; bottom row is the floor."""
from pathlib import Path
import numpy as np
from PIL import Image

SCAN = Path('C:/dev/karm-assets/polyhaven/painted_plaster_wall/painted_plaster_wall_Diffuse.jpg')
W, H = 1024, 512  # one half: 8 m by 3 m
rng = np.random.default_rng(7)
WARM = np.array((1, .93, .8))  # the game's grade turns bare limewash cold grey


def srgb(linear):
    return np.where(linear <= .0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - .055)


def stains(cells_x, cells_y):
    small = (rng.random((cells_y, cells_x)) * 255).astype(np.uint8)
    return np.asarray(Image.fromarray(small).resize((W, H), Image.BICUBIC), float) / 255


scan = np.asarray(Image.open(SCAN).convert('L').resize((384, 384), Image.LANCZOS), float)
grain = np.tile(scan / scan.mean(), (2, 3))[:H, :W]  # 3 m per scan tile
height = np.linspace(3, 0, H)[:, None]  # metres above the floor
halves = []
for tint, damp in (((.95, .92, .82), 0), ((.3, .56, .55), 1)):
    shade = 1 - .22 * np.clip(stains(14, 6) - .45, 0, 1) - .06 * stains(60, 24)
    shade = shade * (1 - damp * .45 * np.clip(1 - height / .45, 0, 1) * (.5 + stains(40, 8)))
    halves.append(srgb(np.clip(np.array(tint) * WARM * (grain * shade)[..., None], 0, 1)))
picture = (np.concatenate(halves, axis=1) * 255).round().astype(np.uint8)
Image.fromarray(picture).save(Path(__file__).parents[1] / 'public/coaching-wall.webp', quality=92, method=6)
