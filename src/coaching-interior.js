import { paintedBoxes } from './coaching-walls.js'
import { framePart } from './joins.js'

// Replace the solid coaching block while retaining the lane's own street cutoff.
// Rectangles below are measured at the wall faces. canWalk adds player clearance.
export function coachingBounds(data) {
  const [west, east, south, north] = data.walk
  const blocks = data.obstacles.filter(([x, z, w, d]) =>
    !(x === -1.85 && z === -.08 && w === 47.7 && d === 21.34))
  const left = Math.max(west, -25.7)
  const back = Math.max(north, 6)
  function wall(x0, z0, x1, z1) {
    if (x1 > x0 && z1 > z0) blocks.push([(x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0])
  }
  wall(left, -10.75, -5.65, back)
  wall(-.35, -10.75, east, 3)
  wall(9, 3, east, back)
  wall(-5.65, 6, 9, back + .1)
  wall(5.2, 5.62, 8.98, 6)
  wall(-5.65, -7.58, -4, -7.25)
  wall(-2, -7.58, -.35, -7.25)
  wall(-5.65, -6.65, -4.45, 2.85)
  wall(-1.55, -6.65, -.35, 2.85)
  data.obstacles = blocks
  data.walk = [west, east, south, back]
}

// Keep the baked shop's UVs and lighting. The source furniture is in Gupta
// Book Depot, facing down -z. Rotate complete triangles into the two walls.
function copies(part, name, selections) {
  const { positions, indices, uvs } = part
  const out = { positions: [], indices: [], uvs: [] }
  for (const { bounds, placements } of selections) {
    const [x0, y0, z0, x1, y1, z1] = bounds
    const inside = i => positions[3*i] >= x0 && positions[3*i] <= x1 &&
      positions[3*i+1] >= y0 && positions[3*i+1] <= y1 &&
      positions[3*i+2] >= z0 && positions[3*i+2] <= z1
    const source = []
    for (let i = 0; i < indices.length; i += 3) {
      if (inside(indices[i]) && inside(indices[i+1]) && inside(indices[i+2])) {
        source.push(indices[i], indices[i+1], indices[i+2])
      }
    }
    for (const place of placements) {
      const remap = new Map()
      for (const i of source) {
        if (!remap.has(i)) {
          remap.set(i, out.positions.length / 3)
          out.positions.push(...place(positions[3*i], positions[3*i+1], positions[3*i+2]))
          out.uvs.push(uvs[2*i], uvs[2*i+1])
        }
        out.indices.push(remap.get(i))
      }
    }
  }
  return { name, texture: part.texture, scale: part.scale, positions: Float32Array.from(out.positions),
    indices: Uint32Array.from(out.indices), uvs: Float32Array.from(out.uvs) }
}

export function extendCoachingStreet(data) {
  const rows = data.parts.find(({ name }) => name === 'rows')
  const shop = data.parts.find(({ name }) => name === 'shopfront')
  const signs = data.parts.find(({ name }) => name === 'signs')
  if (!rows || !shop || !signs) return // The standalone ground-only test fixture has no facade.

  // Lift only the Copy shutter and open the centre leaves of its glass doors.
  // Preserve the transom, the two sidelights and the sign above the entrance.
  rows.cuts = [[-5.86, .60, -7.82, -.14, 3.18, -7.7], [-4, .59, -7.65, -2, 3.102, -7.25]]

  const walls = [
    [-5.82, .59, -7.37, -5.65, 3.95, 6.1],
    [-.35, .59, -7.37, -.18, 3.95, 3],
    [-.35, .59, 2.83, 9.1, 3.95, 3],
    [-5.65, .59, 6, 5.2, 3.95, 6.12],
    [9, .59, 3, 9.16, 3.95, 9.28],
    [5.06, .59, 6, 5.2, 3.95, 9.28],
    [5.2, .59, 9.18, 9, 3.95, 9.28],
    [-5.65, 3.8, -7.37, -.35, 3.95, 6],
    [-.35, 3.8, 3, 9, 3.95, 9.18],
    [-5.65, .6, -7.35, -4, 3.8, -7.25],
    [-2, .6, -7.35, -.35, 3.8, -7.25],
    [-4, 3.102, -7.35, -2, 3.8, -7.25]
  ]
  const dado = [
    [-5.65, .61, 5.95, 5.2, 1.48, 6],
    [-.35, .61, 3, 8.99, 1.48, 3.05],
    [8.95, .61, 3.05, 9, 1.48, 5.62],
    [-5.65, .61, -7.25, -5.6, 1.48, 5.95],
    [-.4, .61, -7.25, -.35, 1.48, 3]
  ]
  const trim = [
    [-4.07, .61, -7.42, -4, 3.15, -7.22],
    [-2, .61, -7.42, -1.93, 3.15, -7.22],
    [-4, 3.1, -7.42, -2, 3.15, -7.22]
  ]
  const masonry = [
    [-5.65, .56, -7.56, -.35, .606, 6],
    [-.35, .56, 3, 9, .606, 6]
  ]
  const edging = [
    [-5.65, 1.46, 5.91, 5.2, 1.53, 6],
    [-.35, 1.46, 3, 9, 1.53, 3.09],
    [8.91, 1.46, 3.02, 9, 1.53, 5.62],
    [-5.65, .605, 5.93, 5.2, .75, 6],
    [-.35, .605, 3, 9, .75, 3.07],
    [8.93, .605, 3.02, 9, .75, 5.62]
  ]
  const shelves = []
  for (const side of [-1, 1]) {
    const wall = -3 + side * 2.65
    const across = (depth, y, z, width, h, length) => {
      const x = wall - side * depth
      return [x - width/2, y, z - length/2, x + width/2, y + h, z + length/2]
    }
    for (const centre of [-4.4, .25]) {
      shelves.push((x, y, z) => [wall + side * (z + 7.78), y, centre - side * (x + 9) * .84])
      // A low counter and upright shelf dividers face each other across the aisle.
      trim.push(across(.99, .61, centre, .35, .8, 3.65))
      masonry.push(across(.99, 1.41, centre, .42, .055, 3.75))
      edging.push(across(1.17, 1.34, centre, .04, .07, 3.68))
      edging.push(across(1.17, .61, centre, .04, .13, 3.68))
      for (const gap of [-1.78, -.89, 0, .89, 1.78]) edging.push(across(1.17, .74, centre + gap, .04, .6, .04))
      for (const offset of [-2.16, 0, 2.16]) trim.push(across(.19, .61, centre + offset, .38, 2.38, .045))
    }
    edging.push(across(1.1, 2.96, -4.4, .08, .57, 4.24))
    for (const z of [-6.65, -2.08, 2.68]) walls.push(across(.6, .6, z, 1.2, 3.2, .18))
  }
  // First flight behind the transfer points for the classroom and the roof.
  for (let i = 0; i < 10; i++) {
    const z = 5.62 + i * .3, top = .606 + (i + 1) * .18
    masonry.push([5.2, .6, z, 8.98, top, z + .3])
    edging.push([7.05, top, z, 7.12, top + .82, z + .075])
  }
  masonry.push([5.2, .6, 8.62, 8.98, 2.406, 9.18])
  for (const z of [-6.6, -2.08, 2.68, 5.74]) walls.push([-5.65, 3.53, z, -.35, 3.8, z + .15])
  for (const x of [1, 4, 8.78]) walls.push([x, 3.53, 3, x + .15, 3.8, 6])

  // Walls take the paint of Kabir's room. The rest reuses the street baker's
  // patches on the existing exterior atlas.
  const pieces = [
    ['arcade-timber', trim, [-18.942, 5.124, -8, -16.172, 6.542], .66],
    ['arcade-stone', masonry, [-23.7, 15.2, -32.97, -9.3, 16.25], .72],
    ['arcade-trim', edging, [-7.2, 8.1, -36, -4.8, 10.5], .65]
  ]
  for (const [name, frame, wall, dim] of pieces) {
    const fitted = framePart(data.parts, { frame, patch: { part: 'rows', wall } })
    data.parts.push({ ...fitted, name, scale: fitted.scale * dim,
      ...(name === 'arcade-stone' && { floorY: .606 }) })
  }
  data.parts.push(paintedBoxes('cream', 'arcade-plaster', walls), paintedBoxes('teal', 'arcade-dado', dado))
  const stock = [{ bounds: [-11.78, .6, -8.16, -6.24, 3, -7.76], placements: shelves }]
  // Reuse the long front lip of a shelf as the sloping rail, following the
  // same 18 cm rise and 30 cm run as the posts on the flight.
  stock.push({ bounds: [-11.58, .712, -8.145, -6.42, .755, -7.808],
    placements: [(x, y, z) => [7.08 - (z + 7.975) * .32, 1.55 + (x + 11.57) * .34 + (y - .72) * 2.2, 5.62 + (x + 11.57) * .567]] })
  data.parts.push(copies(rows, 'arcade-shelves', stock), copies(shop, 'arcade-books', stock))

  const lamps = [[-3, -5.3], [-3, -.7], [-3, 3.9], [1.2, 4.5], [6.5, 4.5]]
  data.parts.push(copies(signs, 'arcade-signs', [
    { bounds: [-9.61, 3.13, -8.28, -8.39, 3.2, -8.21],
      placements: lamps.map(([cx, cz]) => (x, y, z) => [cx + x + 9, y + .55, cz + z + 8.25]) },
    { bounds: [-11.91, 4.61, -9.21, 11.91, 6.16, -9.19],
      placements: [(x, y) => [-2.8 + x * .22, 2.81 + (y - 4.62) * .27, 5.98]] },
    { bounds: [-4.91, 20.69, -7.91, 4.91, 23.65, -7.89],
      placements: [(x, y) => [-2.8 + x * .38, 1.56 + (y - 20.7) * .38, 5.98]] },
    { bounds: [-11.66, 3.31, -8.96, -6.34, 4.03, -8.94],
      placements: [(x, y) => [-4.50, 3 + (y - 3.32) * .7, -4.4 + (x + 9) * .78]] },
    { bounds: [-5.66, 3.31, -8.96, -.34, 4.03, -8.94],
      placements: [(x, y) => [-1.50, 3 + (y - 3.32) * .7, -4.4 - (x + 3) * .78]] },
    { bounds: [20.79, .34, -8.02, 24.11, 2.73, -8.01],
      placements: [(x, y) => [8.98, 1.63 + (y - .35) * .58, 4.43 - (x - 22.45) * .58]] },
    { bounds: [-1.96, 9.29, -7.79, -.49, 16.56, -7.77],
      placements: [(x, y) => [1.35 + (x + 1.225) * .38, 1.04 + (y - 9.3) * .33, 5.9]] },
    { bounds: [.49, 9.29, -7.79, 1.96, 16.56, -7.77],
      placements: [(x, y) => [2.46 + (x - 1.225) * .38, 1.04 + (y - 9.3) * .33, 5.9]] }
  ]))
}
