// The sunset seat: the west end of the tank slab (top 1.06 m) on the coaching roof.
// The shipped tanks stand where two people would, so both slide east along the slab
// and a patch of clean slab covers the contact shadow baked where the west one stood.
// Game axes: x east, y up, z north. Yaw is atan2(dx, dz). See qa/rooftop-landing/README.md.
import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData.js'

const TOP = 1.06
const SLAB = { first: 2442, end: 2450 } // triangle ranges in the fixtures bake
// Each tank with its fittings. `box` is where the unmoved piece has to be.
export const TANKS = [
  { first: 2450, end: 3565, by: [1.02, 0, 0], box: [-2.57, -1.07, TOP - .02, 2.45, 4.99, 6.3] },
  { first: 3565, end: 4678, by: [.25, 0, 0], box: [-.34, .85, TOP - .02, 2.45, 4.92, 6.3] }
]
// The 7 mm cable strung round the roof passes a hand's width behind a head on the slab.
// The shoulder camera stopped at it as if at a wall, and Kabir was hidden for being too close.
export const CABLE = { first: 5773, end: 6083, box: [-8.9, 5.05, 2.1, 3.12, -6.4, 5] }
// The pigeon (roofs bake) hovers 5 cm over the lid of the tank that slid under it.
export const PIGEON = [{ first: 12225, end: 12296, by: [0, -.05, 0], box: [-1.08, -.92, 2.45, 2.64, 5.58, 5.88] }]
const PATCH = { x0: -2.6, x1: -1.15, z0: 4.95, z1: 6.45 } // the old west footprint
const CLEAN = { x0: -2.48, x1: -1.98, z0: 6.15, z1: 6.45 } // sunlit, unmarked slab
const SLAB_PATCH = { from: SLAB, fromY: TOP, clean: CLEAN, to: PATCH, y: TOP + .002, columns: 3, rows: 5 }
// The next house starts at y -2.3 with nothing under it, so the sky showed beyond the north
// parapet. A lower roof closes it, in the baked shade of the neighbouring one (roofs bake).
export const ALLEY = {
  from: { first: 1638, end: 1640 }, fromY: -1.3, clean: { x0: -20.8, x1: -17.2, z0: 8.2, z1: 10.6 },
  to: { x0: -14, x1: .6, z0: 6.75, z1: 9.22 }, y: -2.3, columns: 4, rows: 1
}

const WEST_SUN = Math.atan2(-.92, -.27) // towards the low sun
export const LANDING = {
  y: TOP,
  // Strict rectangle for the player's centre. The south edge is the slab's own, so hands meet it.
  walk: [-2.45, -1.35, 4.96, 6.32],
  // [x, z, width, depth] of the moved tanks. canWalk adds .22 of player around them.
  obstacles: [[-.73, 5.7, 1.17, 1.17], [.5, 5.7, 1.17, 1.17]],
  stand: { kabir: [-1.95, 5.48], ira: [-1.95, 6.1] },
  facing: WEST_SUN,
  foot: [-1.95, 4.34], // on the roof floor, facing north (yaw 0)
  top: [-1.95, 5.48], // where a climb ends
  // Not installed: the only shipped climb clip (freehang) hangs 2 m below its ledge.
  climb: { from: 0, to: 1, foot: [-1.95, 4.34], top: [-1.95, 5.48], yaw: 0 },
  // `edge` sits south of the slab so that only the front, not the west side, is within reach.
  drop: { from: 1, to: 0, edge: [-1.9, 4.5], land: [-1.95, 4.34] }
}

// Where each stands or sits, and the shots: `two` holds both and the sun, `near` closes in on her.
export const ROOF = {
  floor: {
    clip: 'idle', y: 0, turn: .75, ira: [-6.6, -4.5], kabir: [-6.35, -3.35], eyes: 1.5,
    two: { at: [-3.7, 1.75, -2.9], to: [-3.95, 1.7, -3], look: [-11.31, 1.61, -5.37], fov: .8, seconds: 16 },
    near: { at: [-4.9, 1.7, -3.5], to: [-5.05, 1.68, -3.55], look: [-12.21, 1.7, -6.75], fov: .74, seconds: 10 }
  },
  slab: {
    clip: 'sit', y: LANDING.y - .45, turn: .2, ira: [-2.45, 6.05], kabir: [-2.45, 5.35], eyes: 1.17,
    two: { at: [-0.5, 1.98, 7.5], to: [-0.75, 1.95, 7.3], look: [-7.43, 1.98, 3.5], fov: .8, seconds: 24 },
    near: { at: [-1.35, 1.92, 7], to: [-1.42, 1.9, 6.92], look: [-8.35, 1.92, 3.12], fov: .76, seconds: 12 }
  }
}

// Moves whole baked pieces. Null when the bake has changed, so old ranges never tear a new one apart.
export function movedPieces({ positions, indices }, pieces) {
  if (indices.length < pieces.at(-1).end * 3) return null
  const moved = Float32Array.from(positions)
  const owner = new Map()
  for (let i = 0; i < indices.length; i++) {
    const triangle = Math.floor(i / 3)
    const piece = pieces.findIndex(({ first, end }) => triangle >= first && triangle < end)
    const vertex = indices[i]
    if (owner.has(vertex) && owner.get(vertex) !== piece) return null
    owner.set(vertex, piece)
  }
  for (const [vertex, piece] of owner) {
    if (piece < 0) continue
    const { box, by } = pieces[piece]
    for (let axis = 0; axis < 3; axis++) {
      const at = positions[vertex * 3 + axis]
      if (at < box[axis * 2] || at > box[axis * 2 + 1]) return null
      moved[vertex * 3 + axis] += by[axis]
    }
  }
  return moved
}
export const movedTanks = fixture => movedPieces(fixture, TANKS)

// Mirrored tiles of a clean rectangle, textured through a baked flat top's own UVs.
export function bakedPatch({ positions, uvs, indices }, { from, fromY, clean, to, y, columns, rows }) {
  let corners
  for (let t = from.first; t < from.end && !corners; t++) {
    const three = [0, 1, 2].map(k => indices[t * 3 + k])
    if (three.every(i => Math.abs(positions[i * 3 + 1] - fromY) < .002)) corners = three
  }
  if (!corners) return null
  const [a, b, c] = corners.map(i => ({ x: positions[i*3], z: positions[i*3+2], u: uvs[i*2], v: uvs[i*2+1] }))
  const d = (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z)
  if (!d) return null
  const uvAt = (x, z) => {
    const s = ((b.z - c.z) * (x - c.x) + (c.x - b.x) * (z - c.z)) / d
    const t = ((c.z - a.z) * (x - c.x) + (a.x - c.x) * (z - c.z)) / d
    return [s * a.u + t * b.u + (1 - s - t) * c.u, s * a.v + t * b.v + (1 - s - t) * c.v]
  }
  // Same winding as the baked top.
  const up = (b.x - a.x) * (c.z - a.z) - (b.z - a.z) * (c.x - a.x) > 0
  const out = { positions: [], uvs: [], indices: [] }
  const w = (to.x1 - to.x0) / columns, h = (to.z1 - to.z0) / rows
  for (let i = 0; i < columns; i++) for (let j = 0; j < rows; j++) {
    const base = out.positions.length / 3
    for (const [p, q] of [[0, 0], [1, 0], [1, 1], [0, 1]]) {
      out.positions.push(to.x0 + (i + p) * w, y, to.z0 + (j + q) * h)
      out.uvs.push(...uvAt(clean.x0 + ((i + p) % 2) * (clean.x1 - clean.x0), clean.z0 + ((j + q) % 2) * (clean.z1 - clean.z0)))
    }
    for (const k of up ? [0, 1, 2, 0, 2, 3] : [0, 2, 1, 0, 3, 2]) out.indices.push(base + k)
  }
  return out
}
export const slabPatch = fixture => bakedPatch(fixture, SLAB_PATCH)

function addPatch(scene, name, data, material) {
  const mesh = new Mesh(name, scene)
  Object.assign(new VertexData(), data).applyToMesh(mesh)
  mesh.material = material
  mesh.isPickable = false
}

/**
 * Call on the rooftop after installBakedPlace and before installLaundry and createMotor.
 * Leaves floor 0, its obstacles and the meeting corner exactly as they were.
 * Returns false, changing nothing, when the bake no longer matches.
 */
export function installRooftopLanding(scene, place) {
  const fixture = place?.parts?.find(part => part.texture === 'rooftop-fixtures.webp')
  const mesh = fixture && scene.getMeshByName(fixture.name)
  if (!mesh || place.floors) return false
  const moved = movedTanks(fixture), patch = moved && slabPatch(fixture)
  if (!patch) return false

  if (movedPieces(fixture, [{ ...CABLE, by: [0, 0, 0] }])) fixture.cameraSkip = [CABLE.first, CABLE.end]
  fixture.positions = moved // the shoulder camera reads the part, not the mesh
  mesh.setVerticesData('position', moved)
  addPatch(scene, 'rooftop-landing-slab', patch, mesh.material)

  // Scenery only, each skipped on its own if the roofs bake has changed.
  const roofs = place.parts.find(part => part.texture === 'rooftop-roofs.webp')
  const roofMesh = roofs && scene.getMeshByName(roofs.name)
  if (roofMesh) {
    const alley = bakedPatch(roofs, ALLEY), seated = movedPieces(roofs, PIGEON)
    if (alley) addPatch(scene, 'rooftop-alley-roof', alley, roofMesh.material)
    if (seated) {
      roofs.positions = seated
      roofMesh.setVerticesData('position', seated)
    }
  }

  // Floor 0 names no obstacles, so levels3d keeps reading place.obstacles (laundry, Ira).
  place.floors = [
    { y: 0, walk: place.walk },
    { y: LANDING.y, walk: LANDING.walk, obstacles: LANDING.obstacles }
  ]
  place.drops = [LANDING.drop]
  return true
}
