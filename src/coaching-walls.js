import { framePart } from './joins.js'

// The wall finish of Kabir's room on plain boxes: cream limewash, teal oil paint below.
// coaching-wall.webp (tools/coaching_wall.py) holds cream in its left half and teal in its right.
const SCALE = .2 // indoor brightness of the paint; tune by eye
const quad = (from, to) => {
  // framePart reads x 1..9, y 5..8 of this 10 m square; put exactly the half picture there.
  const u = x => from + (x - 1) / 8 * (to - from), v = y => (y - 5) / 3
  return { name: 'paint', texture: 'coaching-wall.webp', scale: SCALE,
    positions: [0, 0, 0, 10, 0, 0, 10, 10, 0, 0, 10, 0], indices: [0, 1, 2, 0, 2, 3],
    uvs: [u(0), v(0), u(10), v(0), u(10), v(10), u(0), v(10)] }
}
const halves = { cream: quad(.002, .498), teal: quad(.502, .998) }

export const paintedBoxes = (paint, name, frame) =>
  ({ ...framePart([halves[paint]], { frame, patch: { part: 'paint', wall: [0, 0, 0, 10, 10] } }), name })
