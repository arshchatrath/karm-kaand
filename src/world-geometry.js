import { framePart, mover } from './joins.js'
import { bendRoute, eastApproach, eastLink, houseWall, interiors, moveBounds, openPassage, roadDoors, sections, yardPassage } from './world-layout.js'

const road = mover(sections.road)
const patch = { part: 'fronts', wall: [43.08, .12, -5.6, 46.45, 6.6, -5.6] }
const housePlaster = {
  part: 'overhead', wall: [-29.575, .12, 8.85, -24.425, 6.15, 8.85], sample: [.34, .86, .66, .98]
}
const low = -2, high = 22

function trim(parts, volumes) {
  for (const part of parts) part.cuts = [...part.cuts ?? [], ...volumes]
}

function pavement(source, [x0, x1, z0, z1], y, name) {
  const { positions, indices, uvs } = source
  // Use the middle of a lit road panel, away from the shadow at the old gateway.
  let chosen, distance = Infinity
  const nearZ = y ? 5.45 : 0
  for (let i = 0; i < indices.length; i += 3) {
    const verts = [...indices.subarray(i, i + 3)]
    if (!verts.every(v => Math.abs(positions[v * 3 + 1] - y) < .015)) continue
    const x = verts.reduce((sum, v) => sum + positions[v * 3], 0) / 3
    const z = verts.reduce((sum, v) => sum + positions[v * 3 + 2], 0) / 3
    const gap = Math.hypot(x + 27, z - nearZ)
    if (gap >= distance) continue
    chosen = verts.map(n => [uvs[n * 2], uvs[n * 2 + 1]])
    distance = gap
  }
  if (!chosen) return null
  const centre = [0, 1].map(axis => chosen.reduce((sum, v) => sum + v[axis], 0) / 3)
  const sample = (a, b) => centre.map((v, i) =>
    v + .14 * a * (chosen[1][i] - chosen[0][i]) + .14 * b * (chosen[2][i] - chosen[0][i]))
  const positionsOut = [], uvsOut = [], triangles = []
  const nx = Math.ceil((x1 - x0) / 3.2), nz = Math.ceil((z1 - z0) / 2.2)
  for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) {
    const offset = positionsOut.length / 3
    for (const [a, b] of [[0, 0], [1, 0], [1, 1], [0, 1]]) {
      positionsOut.push(x0 + (x1 - x0) * (i + a) / nx, y, z0 + (z1 - z0) * (j + b) / nz)
      uvsOut.push(...sample((i + a) % 2 ? 1 : -1, (j + b) % 2 ? 1 : -1))
    }
    triangles.push(...[0, 1, 2, 0, 2, 3].map(index => index + offset))
  }
  return {
    name, texture: source.texture, scale: source.scale,
    positions: Float32Array.from(positionsOut), uvs: Float32Array.from(uvsOut),
    indices: Uint32Array.from(triangles)
  }
}

export const openKabadi = access => ['upper', ...['junkyard', 'site'].filter(id => access[id] === true)]

export function openWorldStreet(data) {
  const [west, , south, north] = data.walk
  const [left, , back, front] = eastApproach
  // Remove the scenery beyond the old boundary, including the shops across
  // the northbound leg. The return walls below close either side of the turn.
  trim(data.parts, [[22.4, low, -50, 90, high, 27]])
  data.obstacles = openPassage(data.obstacles, [left, 22.4, back, front])
  data.walk = [west, 22.4, south, north + .03]
  if (data.floors) data.floors[0] = { ...data.floors[0], walk: data.walk, obstacles: data.obstacles }
}

export function openWorldRoad(data, access, phase, bend) {
  const legs = eastLink.map(box => moveBounds(box, road.local))
  const [[, right, bottom, inside], , [left, , outside, top]] = legs
  // Also cut the old west skyline. Its unlit backs hang over both approaches.
  const volumes = [[-100, low, -80, -41.35, 80, 26]]
  const source = data.parts.find(part => part.name === 'ground')
  const [x, z] = road.local(bendRoute[0][0], (bendRoute[0][1] + bendRoute[1][1]) / 2)
  data.bendOrigin = [x, 0, z]
  const shift = mover({ turn: 0, at: data.bendOrigin })
  const west = road.local(22.4, 0)[0], east = -41.85
  const constructions = bend.parts.map(part => ({ ...part, name: 'bend-' + part.name,
    positions: shift.positions(part.positions),
    // Crop the shadowed backs of the side shops at the Coaching Street boundary.
    cuts: part.name === 'shops' ? [[-100, low, -60, west + .02, high, 30]] : undefined }))
  data.bendObstacles = bend.obstacles.map(shift.box)
  if (access.junkyard === true && access.site === true) {
    const floor = pavement(source, moveBounds(yardPassage, road.local), 0, 'yard-passage')
    if (floor) {
      for (let i = 1; i < floor.positions.length; i += 3) floor.positions[i] += .105
      constructions.push(floor)
    }
  }
  const walls = [], houseWalls = []
  const houseLight = phase === 'night' ? 2 : 1
  // Short panels keep the original brick size on long runs.
  function wall(x0, x1, z0, z1, height = 3.4) {
    for (let x = x0; x < x1; x += 2.5) for (let z = z0; z < z1; z += 2.5)
      for (let y = -.17; y < height; y += 2)
        walls.push([x, y, z, Math.min(x + 2.5, x1), Math.min(y + 2, height), Math.min(z + 2.5, z1)])
  }
  // Fill the cut ends up to the adjoining parapet, including the upper floor.
  wall(west, west + .22, -33 - sections.road.at[2], bottom, 6.4)
  wall(west, west + .22, inside, -7.9 - sections.road.at[2], 6.4)
  wall(west + .22, left, inside, inside + .22, 6.4)
  wall(right, east, outside - .22, outside)
  wall(east - .22, east, -8.2, outside)
  wall(east - .22, east, top, 8.2)
  if (access.junkyard === true && access.site === true) {
    const [a, b, c, d] = moveBounds(yardPassage, road.local)
    wall(a, b, c - .13, c)
    wall(a, b, d, d + .13)
  }
  for (const [x0, x1, z0, z1] of legs)
    data.obstacles = openPassage(data.obstacles, [x0 - .06, x1 + .4, z0, z1])
  data.obstacles.push(...data.bendObstacles)
  for (const [id, section] of roadDoors(access)) {
    const [x0, x1, z0, z1] = section.bore
    const [, front] = road.local(...section.mouth)
    const inner = Math.sign(front) * 6.72
    const back = front > 0 ? z1 : z0
    const passage = [x0, x1, Math.min(inner, back), Math.max(inner, back)]
    volumes.push([x0, .107, passage[2], x1, 2.72, passage[3]])
    const [left, right, far, near] = interiors[id]
    if (id === 'house') {
      // Clear the full room behind the front wall, including the overhead road shell.
      volumes.push([left - .14, .09, far - .08, right + .14, high, near + .14])
    } else {
      volumes.push([left, .13, far, right, 4.2, near])
      const outer = Math.sign(front) * 13.7
      volumes.push([x0 - .14, low, Math.min(outer, back), x1 + .14, high, Math.max(outer, back)])
    }
    data.obstacles = openPassage(data.obstacles, passage)
    const paving = id === 'house' ? [x0, x1, passage[2], far] : passage
    const path = pavement(data.parts.find(part => part.name === 'sidewalk'), paving, .105, id + '-entry')
    if (path) constructions.push(path)
    if (id === 'house') {
      for (const x of [x0, x1]) houseWalls.push([x - .095, .104, 7.86, x + .095, 2.72, far - .08])
      // Close the sight line between the entrance facade and the adjacent shop.
      houseWalls.push([-24.48, .104, 8.85, -22.62, 3.25, 9.03])
      data.obstacles.push([-23.55, 8.94, 1.86, .18])
    } else {
      for (const x of [x0, x1]) walls.push([x - .095, .104, passage[2], x + .095, 2.72, passage[3]])
      walls.push([x0, 2.62, passage[2], x1, 2.75, passage[3]])
    }
  }
  if (phase === 'night' && access.house === true) {
    const [left, right, near, far] = moveBounds(houseWall.bounds, road.local)
    const wall = framePart(data.parts, { frame: [[left, .105, near, right, houseWall.y, far]], patch: housePlaster })
    if (wall) constructions.push({ ...wall, name: 'house-climb-wall', scale: wall.scale * houseLight })
    data.obstacles.push([(left + right) / 2, (near + far) / 2, right - left, far - near])
  }
  trim(data.parts.filter(part => !part.name.startsWith('kabadi-')), volumes)
  const filler = framePart(data.parts, { frame: walls, patch })
  const approach = houseWalls.length && framePart(data.parts, { frame: houseWalls, patch: housePlaster })
  if (approach) constructions.push({ ...approach, name: 'house-entry-walls', scale: approach.scale * houseLight })
  data.parts.push(...constructions, ...filler ? [{ ...filler, name: 'city-entry-walls' }] : [])
}

export function trimWorldGuest(data, id, access) {
  const section = sections[id]
  if (section.trim) {
    const move = mover(section)
    trim(data.parts, section.trim.map(([x0, y0, z0, x1, y1, z1]) => {
      const [a, b, c, d] = moveBounds([x0, x1, z0, z1], move.local)
      return [a, y0 - section.at[1], c, b, y1 - section.at[1], d]
    }))
  }
  if (['junkyard', 'site'].includes(id) && access.junkyard === true && access.site === true) {
    const [a, b, c, d] = moveBounds(yardPassage, mover(section).local)
    data.obstacles = openPassage(data.obstacles, [a, b, c, d])
    trim(data.parts, [[a, .03, c, b, 2.28, d]])
  }
  if (!section.bore) return
  const move = mover(section)
  const [x0, x1, z0, z1] = moveBounds(moveBounds(section.bore, road.flat), move.local)
  const inside = [x0 + .1, x1 - .1, z0 + .1, z1 - .1]
  data.obstacles = openPassage(data.obstacles, inside)
  trim(data.parts, [[inside[0], .13, inside[2], inside[1], id === 'house' ? 2.335 : 2.48, inside[3]]])
}
