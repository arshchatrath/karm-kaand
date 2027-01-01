import { framePart, mover } from './joins.js'
import { bendRoute, eastApproach, eastLink, houseNight, houseYardWalls, interiors, moveBounds, openPassage, roadDoors, sections, yardPassage } from './world-layout.js'

const road = mover(sections.road)
const patch = { part: 'fronts', wall: [43.08, .12, -5.6, 46.45, 6.6, -5.6] }
const housePlaster = {
  part: 'overhead', wall: [-29.575, .12, 8.85, -24.425, 6.15, 8.85], sample: [.34, .86, .66, .98]
}
const courtBrick = { ...patch, repeat: 1.55 }
const brickTint = [1.06, 1.04, .70]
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
      // Up past the tallest room's walls (the exam hall, 5.16 m), or the road's skyline hangs inside them.
      volumes.push([left, .13, far, right, 5.3, near])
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
    const boxes = [houseNight.lane, houseNight.court, ...houseYardWalls.map(box => box.slice(0, 4))]
    for (const box of boxes) {
      const [a, b, c, d] = moveBounds(box, road.local)
      volumes.push([a - .015, .106, c - .015, b + .015, high, d + .015])
    }
    for (const [name, box] of [['lane', houseNight.lane], ['court', houseNight.court]]) {
      const local = moveBounds(box, road.local)
      data.obstacles = openPassage(data.obstacles, local)
      const paving = pavement(data.parts.find(part => part.name === 'sidewalk'), local, .107, 'house-side-' + name)
      if (paving) constructions.push({ ...paving, scale: paving.scale * (name === 'court' ? 1.18 : .92) })
    }
    const fence = houseYardWalls.map(([a, b, c, d, top]) => {
      const [x0, x1, z0, z1] = moveBounds([a, b, c, d], road.local)
      data.obstacles.push([(x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0])
      return [x0, .105, z0, x1, .105 + top, z1]
    })
    const [climb, ...returns] = fence
    const masonry = framePart(data.parts, { frame: fence, patch: courtBrick })
    if (masonry) constructions.push({ ...masonry, name: 'house-court-brick', tint: brickTint, scale: masonry.scale * 1.15 })
    const cap = ([x0, , z0, x1, y, z1]) => [x0 - .018, y - .065, z0, x1 + .018, y, z1]
    const stone = framePart(data.parts, { frame: [cap(climb), ...returns.map(cap)],
      patch: { ...housePlaster, sample: [.34, .72, .66, .89] } })
    if (stone) constructions.push({ ...stone, name: 'house-court-coping', scale: stone.scale * 1.7 })

    // The baked apartment is faced from inside. Give the study a courtyard
    // facade with the same jambs, knee wall and lintel as its authored sash.
    const [x, , z] = sections.house.at
    const facade = [
      [5.59, 0, 7.24, 3.10],
      [7.24, 0, 9.72, .91],
      [9.72, 0, 10.25, 3.10],
      [7.24, 2.47, 9.72, 3.10]
    ].map(([a, bottom, b, top]) => {
      const [u, v] = road.local(x + a, z + 3.807)
      return [u, .105 + bottom, v, u + b - a, .105 + top, v + .012]
    })
    const study = framePart(data.parts, { frame: facade, patch: courtBrick })
    if (study) constructions.push({ ...study, name: 'house-study-facade', tint: brickTint, scale: study.scale * 1.1 })
  }
  trim(data.parts.filter(part => !part.name.startsWith('kabadi-')), volumes)
  const filler = framePart(data.parts, { frame: walls, patch })
  const approach = houseWalls.length && framePart(data.parts, { frame: houseWalls, patch: housePlaster })
  if (approach) constructions.push({ ...approach, name: 'house-entry-walls', scale: approach.scale * houseLight })
  data.parts.push(...constructions, ...filler ? [{ ...filler, name: 'city-entry-walls' }] : [])
}

// Reuse the house's baked pots and basket with their original UVs.
function courtProp(source, name, [x,z,r,h], [a,b], scale, turn) {
  const { positions:p, uvs, indices }=source
  const points=[], mapped=[]
  const cos=Math.cos(turn), sin=Math.sin(turn)
  for (let i=0; i<indices.length; i+=3) {
    const face=[indices[i],indices[i+1],indices[i+2]]
    if (!face.every(v=>Math.abs(p[v*3]-x)<r && p[v*3+1]>-.015 && p[v*3+1]<h && Math.abs(p[v*3+2]-z)<r)) continue
    for (const v of face) {
      const dx=(p[v*3]-x)*scale, dz=(p[v*3+2]-z)*scale
      points.push(a+dx*cos-dz*sin,p[v*3+1]*scale,b+dx*sin+dz*cos)
      mapped.push(uvs[v*2],uvs[v*2+1])
    }
  }
  if (!points.length) return null
  return { name,texture:source.texture,scale:source.scale*.82,
    positions:Float32Array.from(points),uvs:Float32Array.from(mapped),
    indices:Uint32Array.from({length:points.length/3},(_,i)=>i) }
}

export function trimWorldGuest(data, id, access, phase) {
  const section = sections[id]
  // Ira's house carries a flat skyline for the view from its windows. In the joined city the real streets are
  // outside, and that backdrop would stand across Kabadi Road and by the junkyard gate.
  if (id === 'house') data.parts = data.parts.filter(part => part.name !== 'skyline')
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
  if (id === 'house' && phase === 'night') {
    data.obstacles.push(houseNight.door)
    const court=mover(section)
    for (const [name,part,from,at,scale,turn] of [
      ['court planter','furniture',[.60,-3.13,.24,.40],[58.07,11.47],.72,2.76],
      ['court leaves','objects',[.60,-3.13,.24,1.2],[58.07,11.47],.72,2.76],
      ['court spare pot','furniture',[9.78,1.72,.20,.38],[58.53,11.62],1,2],
      ['court utility basket','furniture',[7.30,2.72,.16,.33],[61.75,11.62],1,0]
    ]) {
      const source=data.parts.find(piece=>piece.name===part)
      const prop=source && courtProp(source,name,from,court.local(...at),scale,turn)
      if (prop) data.parts.push(prop)
    }
    // Reuse the baked leaf's teak on its lane-facing side and give that side
    // a visible lock and handle. The leaf stays in the original door casing.
    const teak = { part: 'shell', wall: [-3.48, .015, -3.371, -2.36, 2.305, -3.371] }
    const leaf = framePart(data.parts, { patch: teak, frame: [
      [-3.495, .015, -3.488, -2.345, 2.305, -3.467],
      [-3.35, .19, -3.505, -2.53, .93, -3.487],
      [-3.35, 1.08, -3.505, -2.53, 2.045, -3.487]
    ] })
    const lock = framePart(data.parts, { patch: teak, frame: [
      [-2.51, .91, -3.507, -2.447, 1.15, -3.487],
      [-2.62, 1.065, -3.557, -2.45, 1.102, -3.504]
    ] })
    if (leaf) data.parts.push({ ...leaf, name: 'house-front-door', scale: leaf.scale * 1.15 })
    if (lock) data.parts.push({ ...lock, name: 'house-front-lock', scale: lock.scale * .40 })
    // The left curtain is drawn back from the usable part of the existing sash.
    trim(data.parts.filter(part => part.name === 'curtains'), [[7.34, .73, 3.43, 8.04, 2.66, 3.63]])
    return
  }
  if (!section.bore) return
  const move = mover(section)
  const [x0, x1, z0, z1] = moveBounds(moveBounds(section.bore, road.flat), move.local)
  const inside = [x0 + .1, x1 - .1, z0 + .1, z1 - .1]
  data.obstacles = openPassage(data.obstacles, inside)
  trim(data.parts, [[inside[0], .13, inside[2], inside[1], id === 'house' ? 2.335 : 2.48, inside[3]]])
}
