// public/guide/city-map.webp is the city drawn from the built city (tools/city_map.py),
// north up, showing exactly this rectangle of world metres.
export const MAP = { left: -58, right: 170, bottom: -67, top: 85 }

/** Percentages of the picture. */
export function mapPosition(x, z) {
  return { x: (x - MAP.left) / (MAP.right - MAP.left) * 100, y: (MAP.top - z) / (MAP.top - MAP.bottom) * 100 }
}
