// Two baked places in one world. The guest place is turned and set down against an opening in the host.
// turn    quarter turns: 1 sends the guest's x along the host's z.
// at      where the guest's own origin lands, in host metres.
// arrive  where the guest is entered from elsewhere: x, z and yaw in its own metres.
// open    boxes of the host that are not drawn: the closed shutter and whatever stood where the guest is.
// trim    boxes of the guest that are not drawn, in host metres.
// walk    bounds of the joined floor. blocks are the solid boxes [x, z, width, depth] that shape it.
// cameraWalls are [x0, z0, x1, z1] lines that stop the shoulder boom at a facade with openings.
// lit     the part of the host's floor that lights people, the opening included.
// frame   boxes [x0, y0, z0, x1, y1, z1] that cover the cut edges, dressed in a patch of a host wall.
// until   once this mission is done the place changes with the story, so the old door is used instead.
import station from './joins/station.js'
import outskirts from './joins/outskirts.js'

export const joins = {
  street: {
    to: 'basti',
    until: 'office',
    turn: 1,
    arrive: [-10.6, -.1, Math.PI / 2],
    at: [-27.15, .15, 6.18],
    // One shutter of the pink building, then the ground floor behind it. The bookshop next door keeps its room.
    open: [[-28.86, .2, -8.2, -25.44, 2.9, 40], [-28.86, .1, -7.91, -25.44, 2.9, 40], [-41.1, .1, -6.5, -22.6, 3.2, 40]],
    trim: [[-90, -9, -60, 90, 60, -7.91], [-90, -9, -60, -28.75, 60, -6.55]],
    walk: [-44.05, 22, -32.35, 10.58],
    blocks: [
      [-32.3, -15.9, 7.5, 20.2], [-1.85, -.08, 47.7, 21.34],
      [-25.65, 5.9, .36, 9.8], // Keep feet on the paved side of the drain across from Ghar.
      [-40.4, -12.5, 8.7, 39.7], // Houses below the blue-chair stair.
      [-39.1, 9.855, 6.1, 1.45], // Yellow handrail and the drop beside the flights.
      [-43.2, 10.52, 2.2, .48] // Return wall at the pink door.
    ],
    cameraWalls: [
      [-25.75, 1, -25.75, 10.8], // Open grilles across from Ghar.
      [-36.15, 7.3, -44.4, 7.3],
      [-36.15, 10.45, -44.4, 10.45],
      [-44.35, 7.3, -44.35, 10.45]
    ],
    lit: [-28.6, 22, -32.35, 8],
    frame: [[-28.9, .1, -8.14, -28.44, 2.95, -7.7], [-25.86, .1, -8.14, -25.4, 2.95, -7.7], [-28.9, 2.6, -8.14, -25.4, 2.95, -7.7]],
    patch: { part: 'rows', wall: [-23, 0, -7.92, -21.9, 7.4, -7.92] },
    inside: (x, z) => x < -22 && z > -7.95
  },
  ...(station && { road: station }),
  ...(outskirts && { junkyard: outskirts })
}

/** The join in force for a scene, whichever of its two places was asked for. open: whether the story lets the player into a place yet. */
export function joinFor(name, done, open = () => true, registry = joins) {
  for (const [host, join] of Object.entries(registry))
    if ((host === name || join.to === name) && !(join.until && done(join.until)) && open(host) && open(join.to)) return { host, ...join }
  return null
}

const turnXZ = [(x, z) => [x, z], (x, z) => [-z, x], (x, z) => [-x, -z], (x, z) => [z, -x]]

export function mover({ turn, at: [dx, dy, dz] }) {
  const spin = turnXZ[turn]
  const unspin = turnXZ[(4 - turn) % 4]
  const flat = (x, z) => { const [a, b] = spin(x, z); return [a + dx, b + dz] }
  const local = (x, z) => unspin(x - dx, z - dz)
  const point = ([x, y, z]) => { const [a, b] = flat(x, z); return [a, y + dy, b] }
  const box = ([x, z, w, d]) => [...flat(x, z), ...(turn % 2 ? [d, w] : [w, d])]
  const size = ([w, h, d]) => turn % 2 ? [d, h, w] : [w, h, d]
  return {
    flat, local, point, box, size,
    localPoint: ([x, y, z]) => { const [a, b] = local(x, z); return [a, y - dy, b] },
    aim: ([x, y, z]) => { const [a, b] = spin(x, z); return [a, y, b] },
    yaw: angle => angle - turn * Math.PI / 2,
    positions(from) {
      const out = new Float32Array(from.length)
      for (let i = 0; i < from.length; i += 3) out.set(point([from[i], from[i + 1], from[i + 2]]), i)
      return out
    }
  }
}

/** A place's effects, moved with it. The host's sky is the only one, so the guest's is left out. */
export function moveEffects({ sky, ...effects }, move, lift) {
  const each = (list, change) => list?.map(change)
  const out = { ...effects }
  if (effects.sun) out.sun = { ...effects.sun, to: move.aim(effects.sun.to) }
  if (effects.haze) out.haze = { ...effects.haze, base: (effects.haze.base ?? 0) + lift, ...(effects.haze.room && { room: move.box(effects.haze.room) }) }
  if (effects.lamps) out.lamps = each(effects.lamps, lamp => ({ ...lamp, at: move.point(lamp.at), ...(lamp.room && { room: move.box(lamp.room) }) }))
  if (effects.water) out.water = { ...effects.water, height: effects.water.height + lift, pools: each(effects.water.pools, move.box) }
  if (effects.motes) out.motes = each(effects.motes, cloud => ({ ...cloud, at: move.point(cloud.at), box: move.size(cloud.box) }))
  if (effects.sway) out.sway = each(effects.sway, zone => {
    const a = move.point(zone.from), b = move.point(zone.to)
    return { ...zone, from: a.map((n, i) => Math.min(n, b[i])), to: a.map((n, i) => Math.max(n, b[i])) }
  })
  return out
}

export function movePeople(people, move) {
  return people.map(person => ({ ...person,
    ...(person.at && { at: move.flat(...person.at) }),
    ...(person.facing && { facing: move.flat(...person.facing) }),
    ...(person.walk && { walk: person.walk.map(p => move.flat(...p)) }) }))
}

/** Boxes in the host's own paint. The patch is read off one flat wall quad, so light and dirt match what is beside them. */
export function framePart(parts, { frame, patch }) {
  const source = parts.find(part => part.name === patch.part), { positions: p, uvs, indices } = source
  const near = (a, b) => Math.abs(a - b) < .03
  const [x0, y0, z0, x1, y1] = patch.wall
  let map
  for (let i = 0; i < indices.length && !map; i += 3) {
    const t = [0, 1, 2].map(k => indices[i + k])
    if (!t.every(v => near(p[v * 3 + 2], z0) && (near(p[v * 3], x0) || near(p[v * 3], x1)) && (near(p[v * 3 + 1], y0) || near(p[v * 3 + 1], y1)))) continue
    const [a, b, c] = t.map(v => [p[v * 3], p[v * 3 + 1], uvs[v * 2], uvs[v * 2 + 1]])
    const area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if (Math.abs(area) < .01) continue
    map = (x, y) => {
      const s = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / area
      const r = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / area
      return [a[2] + (b[2] - a[2]) * s + (c[2] - a[2]) * r, a[3] + (b[3] - a[3]) * s + (c[3] - a[3]) * r]
    }
  }
  if (!map) return null
  const out = { positions: [], uvs: [], indices: [] }
  const wide = x1 - x0, tall = y1 - y0
  const [u0, v0, u1, v1] = patch.sample ?? [.1, .5, .9, .8]
  for (const [a, b, c, d, e, f] of frame) {
    const lo = [a, b, c], hi = [d, e, f]
    for (let axis = 0; axis < 3; axis++) for (const side of [0, 1]) {
      const u = axis === 0 ? 2 : 0, v = axis === 1 ? 2 : 1
      const width = hi[u] - lo[u], height = hi[v] - lo[v]
      const sampleW = wide * (u1 - u0), sampleH = tall * (v1 - v0)
      const density = patch.repeat ?? 1
      const columns = patch.repeat ? Math.max(1, Math.ceil(width * density / sampleW)) : 1
      const rows = patch.repeat ? Math.max(1, Math.ceil(height * density / sampleH)) : 1
      for (let column = 0; column < columns; column++) for (let row = 0; row < rows; row++) {
        const first = out.positions.length / 3
        for (const [s, t] of [[0, 0], [1, 0], [1, 1], [0, 1]]) {
          const point = []
          point[axis] = side ? hi[axis] : lo[axis]
          point[u] = lo[u] + (column + s) * width / columns
          point[v] = lo[v] + (row + t) * height / rows
          out.positions.push(...point)
          const du = Math.min(sampleW, width * density / columns) * s
          const dv = Math.min(sampleH, height * density / rows) * t
          out.uvs.push(...map(x0 + wide * u0 + du, y0 + tall * v0 + dv))
        }
        out.indices.push(first, first + 1, first + 2, first, first + 2, first + 3, first, first + 2, first + 1, first, first + 3, first + 2)
      }
    }
  }
  return { name: 'gateway', positions: Float32Array.from(out.positions), uvs: Float32Array.from(out.uvs), indices: Uint32Array.from(out.indices), texture: source.texture, scale: source.scale }
}
