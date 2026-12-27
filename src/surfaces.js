import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial'
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture'
import { MirrorTexture } from '@babylonjs/core/Materials/Textures/mirrorTexture'
import { Constants } from '@babylonjs/core/Engines/constants'
import { Mesh } from '@babylonjs/core/Meshes/mesh'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData'
import { Plane } from '@babylonjs/core/Maths/math.plane'
import { Vector3 as V } from '@babylonjs/core/Maths/math.vector'
import { Color3 as C } from '@babylonjs/core/Maths/math.color'

const TAU = Math.PI * 2
const FLOOR_TILE = 4.1 // metres per repeat, same as the floor slab in room.js
const HALF_W = 4.89, HALF_D = 5.89 // painted dado faces
const SEAM = 2.36 // lathe seams face the room corner
const PLANT = { x: -4.42, z: 5.3 }

// Own seed: room.js layout must not shift when this file changes.
let seed
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647
const spread = n => (rnd() - .5) * 2 * n
const mix = (a, b, t) => a + (b - a) * t
const smooth = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t) }

function lattice(x, y) {
  const h = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0
  const k = Math.imul(h ^ h >>> 13, 1274126177)
  return ((k ^ k >>> 16) >>> 0) / 4294967295
}
function noise(x, y) {
  const i = Math.floor(x), j = Math.floor(y), u = smooth(0, 1, x - i), v = smooth(0, 1, y - j)
  return mix(mix(lattice(i, j), lattice(i + 1, j), u), mix(lattice(i, j + 1), lattice(i + 1, j + 1), u), v)
}
const fbm = (x, y) => noise(x, y) * .53 + noise(x * 2.1 + 9, y * 2.1) * .27 + noise(x * 4.3, y * 4.3 + 5) * .13 + noise(x * 9, y * 9) * .07

/* ---------- geometry ---------- */

const bucket = () => ({ positions: [], uvs: [], colors: [], indices: [] })

// Every curved piece is one grid: at(u, v) returns a position, u and v run 0..1.
function sheet(out, nu, nv, at, tint, uv = (u, v) => [u, v]) {
  const first = out.positions.length / 3
  for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) {
    const u = i / nu, v = j / nv, p = at(u, v), shade = typeof tint === 'function' ? tint(u, v, p) : tint
    out.positions.push(p.x, p.y, p.z)
    out.uvs.push(...uv(u, v))
    out.colors.push(shade.r, shade.g, shade.b, 1)
    if (i < nu && j < nv) {
      const a = first + j * (nu + 1) + i, b = a + nu + 1
      out.indices.push(a, a + 1, b, a + 1, b + 1, b)
    }
  }
}

function lathe(out, centre, profile, tint, sides = 40) {
  sheet(out, sides, profile.length - 1, (u, v) => {
    const [r, y] = profile[Math.round(v * (profile.length - 1))], a = SEAM + u * TAU
    return new V(centre.x + Math.cos(a) * r, centre.y + y, centre.z + Math.sin(a) * r)
  }, tint, (u, v) => [u * .5, v * .25])
}

function tube(out, path, radius, tint, sides = 6) {
  sheet(out, sides, path.length - 1, (u, v) => {
    const i = Math.round(v * (path.length - 1))
    const along = path[Math.min(i + 1, path.length - 1)].subtract(path[Math.max(i - 1, 0)]).normalize()
    const side = V.Cross(along, Math.abs(along.y) > .9 ? V.Right() : V.Up()).normalize()
    const up = V.Cross(side, along), a = u * TAU
    return path[i].add(side.scale(Math.cos(a) * radius)).add(up.scale(Math.sin(a) * radius))
  }, tint, (u, v) => [u * .05, v * .3])
}

function build(scene, name, out, material) {
  const mesh = new Mesh(name, scene), data = new VertexData()
  data.normals = []
  VertexData.ComputeNormals(out.positions, out.indices, data.normals)
  Object.assign(data, out)
  data.applyToMesh(mesh)
  mesh.material = material
  mesh.isPickable = false
  mesh.freezeWorldMatrix()
  return mesh
}

/* ---------- painted maps ---------- */

function painted(scene, name, w, h, draw, srgb = true) {
  const texture = new DynamicTexture(name, { width: w, height: h }, scene, true)
  const g = texture.getContext()
  g.clearRect(0, 0, w, h)
  draw(g, w, h)
  texture.update()
  texture.gammaSpace = srgb
  texture.anisotropicFilteringLevel = 8
  texture.wrapU = texture.wrapV = Constants.TEXTURE_CLAMP_ADDRESSMODE
  return texture
}

// Black pixels, alpha from f(0..1, 0..1).
function alphaField(g, x0, y0, w, h, f) {
  const image = g.createImageData(w, h)
  for (let y = 0, k = 3; y < h; y++) for (let x = 0; x < w; x++, k += 4)
    image.data[k] = 255 * Math.max(0, Math.min(1, f(x / w, y / h)))
  g.putImageData(image, x0, y0)
}

const WEAR = 1024, WALL_ROW = 128
function drawWear(g) {
  alphaField(g, 0, 0, WEAR, WEAR, (u, v) => {
    const x = (u - .5) * HALF_W * 2, z = (.5 - v) * HALF_D * 2
    const edge = Math.min(HALF_W - Math.abs(x), HALF_D - Math.abs(z)), n = fbm(x * 1.7 + 40, z * 1.7 + 40)
    const grime = (1 - smooth(0, .15 + n * .55, edge)) * (.25 + n * .4)
    const stain = smooth(.56, .74, n) * .22
    return grime + stain + (noise(x * 60 + 900, z * 60 + 900) > .93 ? .1 : 0)
  })
  // Bench legs dragged back and forth, always about the same way.
  g.lineCap = 'round'
  for (let i = 0; i < 150; i++) {
    const x = rnd() * WEAR, y = (.12 + rnd() * .72) * WEAR, len = 8 + rnd() * 34
    g.strokeStyle = `rgba(0,0,0,${.08 + rnd() * .2})`
    g.lineWidth = .6 + rnd() * 1.1
    g.beginPath()
    g.moveTo(x, y)
    g.quadraticCurveTo(x + spread(7), y + len / 2, x + spread(10), y + len)
    g.stroke()
  }
  // Wall strip: hand and bag height smudges, mop splash along the bottom.
  alphaField(g, 0, WEAR, WEAR, WALL_ROW, (u, v) => {
    const n = fbm(u * 26 + 7, v * 3 + 7), streak = noise(u * 210, v * 2.5)
    const fade = smooth(0, .12, v) * smooth(0, .01, u) * smooth(0, .01, 1 - u)
    return fade * (smooth(.5, 1.05, v + n * .35) * (.1 + streak * .22) + smooth(.56, .76, n) * .12)
  })
}

// Where shoes keep the cement burnished: the aisle and the strip before the board.
function drawPolish(g, w, h) {
  alphaField(g, 0, 0, w, h, (u, v) => {
    const x = (u - .5) * HALF_W * 2, z = (.5 - v) * HALF_D * 2
    const lane = Math.max(1 - smooth(.5, 1.5, Math.abs(x)), smooth(2.5, 3.2, z))
    const edge = smooth(0, .5, Math.min(HALF_W - Math.abs(x), HALF_D - Math.abs(z)))
    return edge * mix(.3, 1, lane) * mix(.35, 1, smooth(.32, .62, fbm(x * 2.3 + 80, z * 2.3 + 80)))
  })
}

function veins(g, w, h, colour, scale) {
  g.strokeStyle = colour
  g.lineCap = 'round'
  const line = (width, ...p) => { g.lineWidth = width * scale; g.beginPath(); g.moveTo(p[0], p[1]); g.quadraticCurveTo(...p.slice(2)); g.stroke() }
  line(5, w / 2, h, w / 2, h / 2, w / 2, 0)
  for (let i = 0; i < 8; i++) for (const s of [-1, 1]) {
    const y = h * (.97 - i * .115)
    line(2.2, w / 2, y, w / 2 + s * w * .25, y - h * .035, w / 2 + s * w * .5, y - h * .15)
  }
}
function drawLeaf(g, w, h) {
  g.fillStyle = '#4f8a32'
  g.fillRect(0, 0, w, h)
  // Golden pothos: cream-lime splashes that run along the side veins.
  for (let i = 0; i < 46; i++) {
    const s = rnd() < .5 ? -1 : 1, y = rnd() * h, x = w / 2 + s * rnd() * w * .45
    g.strokeStyle = `rgba(${200 + rnd() * 30},${205 + rnd() * 20},${95 + rnd() * 40},${.1 + rnd() * .35})`
    g.lineWidth = 2 + rnd() * 9
    g.beginPath()
    g.moveTo(x, y)
    g.lineTo(x + s * w * .14, y - h * .06)
    g.stroke()
  }
  veins(g, w, h, 'rgba(176,205,112,.6)', .8)
}
// White is thick: midrib and veins stay dark when the sun is behind the blade.
function drawThickness(g, w, h) {
  g.fillStyle = '#383838'
  g.fillRect(0, 0, w, h)
  veins(g, w, h, 'rgba(255,255,255,.25)', 2.4)
  veins(g, w, h, 'rgba(255,255,255,.8)', 1)
}

/* ---------- money plant ---------- */

function leaf(out, base, forward, up, length, tint) {
  const side = V.Cross(up, forward).normalize(), normal = V.Cross(forward, side)
  const fold = .16 + rnd() * .28, droop = .18 + rnd() * .3, twist = spread(.16), phase = rnd() * TAU
  sheet(out, 8, 10, (u, v) => {
    const s = u * 2 - 1, a = Math.abs(s)
    const x = s * .36 * (1 - v) ** .75 * (1 + 2.2 * v)
    const z = v - .24 * a ** 1.3 * (1 - v) ** 4 // lobes reach back past the stalk
    const y = Math.abs(x) * fold - droop * v * v + x * twist * v + Math.sin(v * 9 + phase) * a * a * .018
    return base.add(side.scale(x * length)).add(normal.scale(y * length)).add(forward.scale(z * length))
  }, tint)
}

function moneyPlant(scene, solid) {
  const leaves = bucket()
  const at = (r, y, a) => new V(PLANT.x + Math.cos(a) * r, y, PLANT.z + Math.sin(a) * r)
  const shade = (hex, lo, hi) => { const c = C.FromHexString(hex).toLinearSpace(); return () => c.scale(mix(lo, hi, rnd())) }
  const clay = shade('#b5623c', .82, 1.06), ground = new V(PLANT.x, 0, PLANT.z)
  // Salt bloom creeps up terracotta from the saucer.
  const pot = (u, v, p) => C.Lerp(clay(), new C(.62, .55, .46), .55 * smooth(.2, .02, p.y - fbm(u * 14, 3) * .13))
  lathe(solid, ground, [[0, .006], [.205, .006], [.222, .034], [.21, .036], [.196, .018], [0, .018]], clay)
  lathe(solid, ground, [[.13, .02], [.139, .04], [.168, .18], [.19, .3], [.194, .31], [.213, .314], [.217, .322], [.219, .372], [.213, .382], [.197, .382], [.192, .37], [.186, .335]], pot)
  lathe(solid, ground, [[.19, .338], [.14, .347], [.07, .354], [0, .357]], shade('#35261b', .6, 1.2))

  const top = 1.42, coir = shade('#6d4a2c', .55, 1.15)
  sheet(solid, 14, 44, (u, v) => at(.024 + rnd() * .006, mix(.34, top, v), u === 1 ? 0 : u * TAU), coir, (u, v) => [u * .1, v])
  lathe(solid, new V(PLANT.x, top, PLANT.z), [[.028, 0], [.016, .006], [0, .008]], coir, 14)

  const stem = C.FromHexString('#6f8f3e').toLinearSpace()
  const grow = (node, a, length, sag) => {
    const out = new V(Math.cos(a), 0, Math.sin(a)), reach = length * (.45 + rnd() * .35)
    const tip = node.add(out.scale(reach)).add(new V(0, reach * (.55 - sag), 0))
    const elbow = node.add(out.scale(reach * .45)).add(new V(0, reach * (.5 - sag * .4), 0))
    tube(solid, [0, .25, .5, .75, 1].map(t => V.Lerp(V.Lerp(node, elbow, t), V.Lerp(elbow, tip, t), t)), .0028, stem, 5)
    const yaw = a + spread(.45), pitch = .45 + rnd() * .55
    const flat = new V(Math.cos(yaw), 0, Math.sin(yaw))
    const forward = flat.scale(Math.cos(pitch)).add(new V(0, -Math.sin(pitch), 0))
    const up = flat.scale(Math.sin(pitch)).add(new V(spread(.25), Math.cos(pitch), spread(.25))).normalize()
    const fresh = rnd()
    leaf(leaves, tip, forward, up, length, new C(mix(.72, 1.15, fresh), mix(.78, 1.08, fresh), mix(.6, .85, rnd())))
  }
  // Two vines wind up the coir pole; leaves get bigger as pothos climbs.
  for (const start of [0, Math.PI]) {
    const path = Array.from({ length: 60 }, (_, i) => at(.033, mix(.35, top - .02, i / 59), start + i / 59 * TAU * 1.7))
    tube(solid, path, .0052, stem)
    for (let i = 3; i < 60; i += 2) grow(path[i], start + i * 2.4 + spread(.3), mix(.115, .175, i / 59) * (.85 + rnd() * .3), 0)
  }
  // Young crown leaves hide the cut end of the pole.
  for (let i = 0; i < 5; i++) grow(at(.02, top, i * TAU / 5), i * TAU / 5 + .5, .1 + rnd() * .035, -.5)
  // Three runners spill over the rim.
  for (const a of [-2.2, -.75, .35]) {
    const drop = .16 + rnd() * .12
    const path = Array.from({ length: 16 }, (_, i) => {
      const t = i / 15
      return at(mix(.06, .245, smooth(0, .55, t)), .36 + Math.sin(Math.min(1, t * 1.8) * Math.PI) * .05 - drop * smooth(.45, 1, t), a + t * .35)
    })
    tube(solid, path, .004, stem)
    for (let i = 4; i < 16; i += 3) grow(path[i], a + spread(.8), .085 + rnd() * .04, .5)
  }

  const m = new PBRMaterial('money-leaf', scene)
  m.metallic = 0
  m.roughness = .42
  m.albedoTexture = painted(scene, 'money-leaf', 256, 256, drawLeaf)
  m.backFaceCulling = false
  m.twoSidedLighting = true
  m.clearCoat.isEnabled = true // waxy cuticle
  m.clearCoat.intensity = .35
  m.clearCoat.roughness = .28
  // Light transport through the blade happens in the material, so no screen-space pass is needed.
  const ss = m.subSurface
  ss.isTranslucencyEnabled = true
  ss.translucencyIntensity = .62
  ss.thicknessTexture = painted(scene, 'money-leaf-thickness', 256, 256, drawThickness, false)
  ss.minimumThickness = .1
  ss.maximumThickness = 1.6
  ss.diffusionDistance = new C(.55, .95, .16)
  ss.tintColor = new C(.86, 1, .42)
  return build(scene, 'plant-leaves', leaves, m)
}

/* ---------- floor and wall wear ---------- */

function crumbs(solid) {
  const crumb = (x, z, size, tint) => {
    const turn = rnd() * TAU, flat = .25 + rnd() * .35, r = Array.from({ length: 6 }, () => size * (.55 + rnd() * .45))
    sheet(solid, 6, 2, (u, v) => {
      const i = Math.round(u * 6) % 6, a = turn + i / 6 * TAU, k = [1, .7, 0][Math.round(v * 2)]
      return new V(x + Math.cos(a) * r[i] * k, .003 + size * flat * Math.min(1, v * 2), z + Math.sin(a) * r[i] * k)
    }, tint, (u, v) => [x + u * .02, z + v * .02])
  }
  const flake = ['#e4d6b6', '#8fb3a0', '#cfc3a8'].map(h => C.FromHexString(h).toLinearSpace())
  for (let i = 0; i < 90; i++) {
    const along = spread(1), off = .03 + rnd() ** 2 * .22, size = .004 + rnd() ** 3 * .014, tint = flake[i % 3]
    if (i % 3 === 0) crumb(-HALF_W + off, along * 5.7, size, tint)
    else if (i % 3 === 1) crumb(HALF_W - off, mix(-5.7, 4, (along + 1) / 2), size, tint)
    else crumb(along * 4.7, HALF_D - off, size, tint)
  }
  const chalk = new C(.86, .85, .8)
  for (let i = 0; i < 40; i++) crumb(-.1 + spread(2.2), 5.8 - rnd() ** 2 * .5, .003 + rnd() * .005, chalk)
}

function wear(scene) {
  const out = bucket(), ink = C.White(), rows = WEAR + WALL_ROW
  const cut = WALL_ROW / rows
  sheet(out, 1, 1, (u, v) => new V((u * 2 - 1) * HALF_W, .0016, (v * 2 - 1) * HALF_D), ink, (u, v) => [u, mix(cut, 1, v)])
  const wall = (from, to) => sheet(out, 1, 1, (u, v) => new V(mix(from[0], to[0], u), mix(.125, .94, v), mix(from[1], to[1], u)),
    ink, (u, v) => [u, mix(.004, cut - .004, v)])
  wall([-HALF_W, -HALF_D], [-HALF_W, HALF_D])
  wall([-HALF_W, HALF_D], [HALF_W, HALF_D])
  wall([HALF_W, 4.1], [HALF_W, -HALF_D]) // stops at the door
  wall([HALF_W, -HALF_D], [-HALF_W, -HALF_D])
  const m = new PBRMaterial('wear', scene)
  m.unlit = true
  m.albedoColor = C.Black()
  m.opacityTexture = painted(scene, 'wear', WEAR, rows, drawWear)
  m.backFaceCulling = false
  build(scene, 'surface-wear', out, m).alphaIndex = 0
}

/* ---------- burnished cement ---------- */

// A black additive skin over the slab: only the mirrored room adds light, so the scanned floor
// keeps its own albedo, normal, roughness and environment light.
function reflection(scene, extra) {
  // Fixed size: it is blurred anyway, and cost must not grow with the window.
  const mirror = new MirrorTexture('floor-mirror', { width: 768, height: 432 }, scene, true, Constants.TEXTURETYPE_HALF_FLOAT)
  mirror.mirrorPlane = new Plane(0, -1, 0, 0)
  // Named allow-list. The floor, its overlays, sky and particles can never feed back into it.
  mirror.renderList = scene.meshes.filter(m => /^(room|fan)-(?!floor|contact)/.test(m.name)).concat(extra)
  mirror.renderParticles = false
  mirror.blurKernelX = 14
  mirror.blurKernelY = 30 // rough floors smear reflections towards the viewer

  const m = new PBRMaterial('floor-polish', scene)
  m.albedoColor = C.Black()
  m.metallic = 0
  m.roughness = .36
  m.metallicTexture = scene.getMaterialByName('floor').metallicTexture
  m.useRoughnessFromMetallicTextureAlpha = false
  m.useRoughnessFromMetallicTextureGreen = true
  m.reflectionTexture = mirror
  mirror.level = 2 // look-dev knob: 0 is dry cement, past 3 reads as wet
  m.directIntensity = 0
  m.disableLighting = true
  m.useRadianceOverAlpha = m.useSpecularOverAlpha = false
  m.alphaMode = Constants.ALPHA_ADD
  m.opacityTexture = painted(scene, 'floor-polish', 512, 512, drawPolish)
  // Mesh UVs follow the slab's scan; the mask is stretched back to 0..1 (scale pivots on .5).
  m.opacityTexture.uScale = FLOOR_TILE / (HALF_W * 2)
  m.opacityTexture.vScale = FLOOR_TILE / (HALF_D * 2)
  m.opacityTexture.uOffset = m.opacityTexture.uScale / 2
  m.opacityTexture.vOffset = m.opacityTexture.vScale / 2
  m.backFaceCulling = false

  const out = bucket()
  const at = (u, v) => new V((u * 2 - 1) * HALF_W, .0028, (v * 2 - 1) * HALF_D)
  sheet(out, 1, 1, at, C.White(), (u, v) => { const p = at(u, v); return [p.x / FLOOR_TILE, p.z / FLOOR_TILE] })
  build(scene, 'surface-polish', out, m).alphaIndex = 1
  return mirror
}

// Call after classroom(). `obstacle` is the planter as [x, z, width, depth], the format main.js collides with.
export function installSurfaces(scene) {
  seed = 4021
  const solid = bucket()
  const leaves = moneyPlant(scene, solid)
  crumbs(solid)
  // Reuses the scanned plaster: its normal and roughness maps read as terracotta, soil and coir once tinted.
  const props = build(scene, 'plant-solid', solid, scene.getMaterialByName('plaster'))
  const shadows = scene.getLightByName('sun')?.getShadowGenerator()
  for (const mesh of [leaves, props]) {
    mesh.receiveShadows = true
    shadows?.addShadowCaster(mesh, false)
  }
  wear(scene)
  return { mirror: reflection(scene, [leaves, props]), obstacle: [PLANT.x, PLANT.z, .46, .46] }
}
