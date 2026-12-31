import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { RawTexture } from '@babylonjs/core/Materials/Textures/rawTexture.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'

const CELL = .5
const DIM = .25 // the share of a place's brightest floor below which the eye starts to open
const toLinear = c => c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4

/** Reads the light level off the baked floor, so nothing that moves glows in a dark corner.
 * parts: decoded parts. pictures: texture name -> { data, width, height } bytes, first row at v = 0. */
export function floorLight(parts, pictures, [minX, maxX, minZ, maxZ]) {
  const columns = Math.ceil((maxX - minX) / CELL) + 1, rows = Math.ceil((maxZ - minZ) / CELL) + 1
  const sum = new Float32Array(columns * rows * 3), hits = new Float32Array(columns * rows)
  const floor = new Float32Array(columns * rows).fill(-Infinity)
  for (const { positions: p, uvs, indices, texture, scale, floorY = 0 } of parts) {
    const picture = pictures.get(texture)
    if (!picture) continue
    for (let i = 0; i < indices.length; i += 3) {
      const [a, b, c] = [indices[i], indices[i + 1], indices[i + 2]]
      const ax = p[a * 3], az = p[a * 3 + 2], ay = p[a * 3 + 1]
      const ux = p[b * 3] - ax, uz = p[b * 3 + 2] - az, vx = p[c * 3] - ax, vz = p[c * 3 + 2] - az
      const uy = p[b * 3 + 1] - ay, vy = p[c * 3 + 1] - ay
      const area = ux * vz - uz * vx
      // Only big, level triangles at floor height count, so props standing on the floor do not.
      if (Math.abs(area) < .04 || Math.abs(ay - floorY) > .35 || Math.abs(uy) > .1 || Math.abs(vy) > .1) continue
      const loX = Math.max(0, Math.ceil((Math.min(ax, ax + ux, ax + vx) - minX) / CELL)), hiX = Math.min(columns - 1, Math.floor((Math.max(ax, ax + ux, ax + vx) - minX) / CELL))
      const loZ = Math.max(0, Math.ceil((Math.min(az, az + uz, az + vz) - minZ) / CELL)), hiZ = Math.min(rows - 1, Math.floor((Math.max(az, az + uz, az + vz) - minZ) / CELL))
      for (let row = loZ; row <= hiZ; row++) for (let column = loX; column <= hiX; column++) {
        const x = minX + column * CELL - ax, z = minZ + row * CELL - az
        const s = (x * vz - z * vx) / area, t = (z * ux - x * uz) / area
        if (s < -.001 || t < -.001 || s + t > 1.001) continue
        const y = ay + uy * s + vy * t, cell = row * columns + column
        if (y < floor[cell] - .001) continue
        const u = uvs[a * 2] + (uvs[b * 2] - uvs[a * 2]) * s + (uvs[c * 2] - uvs[a * 2]) * t
        const v = uvs[a * 2 + 1] + (uvs[b * 2 + 1] - uvs[a * 2 + 1]) * s + (uvs[c * 2 + 1] - uvs[a * 2 + 1]) * t
        const px = Math.min(picture.width - 1, Math.max(0, Math.floor(u * picture.width)))
        const py = Math.min(picture.height - 1, Math.max(0, Math.floor(v * picture.height)))
        const at = (py * picture.width + px) * 4
        for (let k = 0; k < 3; k++) sum[cell * 3 + k] = toLinear(picture.data[at + k] / 255) * scale
        hits[cell] = 1
        floor[cell] = y
      }
    }
  }
  const brightness = cell => sum[cell * 3] * .2126 + sum[cell * 3 + 1] * .7152 + sum[cell * 3 + 2] * .0722
  const lit = []
  for (let cell = 0; cell < hits.length; cell++) if (hits[cell]) lit.push(brightness(cell))
  if (!lit.length) return () => ({ level: 1, height: 0 })
  lit.sort((a, b) => a - b)
  const full = Math.max(1e-4, lit[Math.floor(lit.length * .95)])

  // Weighted over the nearest cells: a hard shadow edge on the floor is a soft change on a body.
  return (x, z) => {
    const u = (x - minX) / CELL, v = (z - minZ) / CELL
    let total = 0, weight = 0, height = 0, nearest = Infinity
    for (let row = Math.floor(v) - 1; row <= Math.floor(v) + 2; row++) for (let column = Math.floor(u) - 1; column <= Math.floor(u) + 2; column++) {
      const cell = row * columns + column
      if (row < 0 || column < 0 || row >= rows || column >= columns || !hits[cell]) continue
      const gap = Math.hypot(column - u, row - v), w = Math.max(0, 2 - gap)
      total += brightness(cell) * w
      weight += w
      if (gap < nearest) { nearest = gap; height = floor[cell] }
    }
    return { level: weight ? Math.min(1, total / weight / full) : 1, height }
  }
}

/** The eye opens in the dark: exposure climbs to at most `most` times the place's own while the player stands there. */
export function openEyes(scene, camera, lightAt, most) {
  const image = scene.imageProcessingConfiguration, normal = image.exposure
  const wanted = () => 1 + (most - 1) * (1 - Math.min(1, lightAt(camera.position.x, camera.position.z).level / DIM))
  let open = wanted()
  image.exposure = normal * open
  scene.onBeforeRenderObservable.add(() => {
    open += (wanted() - open) * Math.min(1, scene.getEngine().getDeltaTime() / 900)
    // Every change makes the materials check themselves, so only steps that can be seen are passed on.
    if (Math.abs(normal * open / image.exposure - 1) > .01) image.exposure = normal * open
  })
}

/** Makes node take the place's light, with a soft contact shadow under it. Returns a stop function.
 * fill: { least, colour }: ambient colour and a minimum level of light for people.
 * joinedEffects selects the guest's brightness and minimum when the actor crosses the join. */
export function liveLight(scene, lightAt, brightness = 1, fill = null, joinedEffects = null) {
  let blob
  const shadowMaterial = () => {
    if (blob) return blob
    const size = 64, pixels = new Uint8Array(size * size * 4)
    for (let i = 0; i < size * size; i++) {
      const r = Math.min(1, Math.hypot(i % size - 31.5, Math.floor(i / size) - 31.5) / 31)
      pixels[i * 4 + 3] = 170 * (1 - r * r) ** 2
    }
    blob = new StandardMaterial('contact shadow', scene)
    blob.disableLighting = true
    blob.emissiveColor = Color3.Black()
    blob.opacityTexture = RawTexture.CreateRGBATexture(pixels, size, size, scene)
    return blob
  }
  return function follow(node, { width = .8, depth = .6, shadow = true } = {}) {
    const materials = new Map()
    for (const mesh of node.getChildMeshes()) {
      const m = mesh.material
      if (m && 'directIntensity' in m) materials.set(m, [m.directIntensity, m.environmentIntensity])
    }
    let ground
    if (shadow) {
      ground = CreateGround('contact shadow', { width, height: depth }, scene)
      ground.material = shadowMaterial()
      ground.isPickable = false
    }
    if (fill) for (const light of scene.lights) {
      if (light.name !== 'people sky') continue
      light.diffuse = Color3.FromArray(fill.colour)
      light.groundColor = light.diffuse.scale(.7)
    }
    let level
    const tick = scene.onBeforeRenderObservable.add(() => {
      const { x, z } = node.getAbsolutePosition(), here = lightAt(x, z)
      const step = Math.min(1, scene.getEngine().getDeltaTime() / 180)
      const guest = joinedEffects?.(x, z)
      const least = (guest ? guest.fill : fill)?.least ?? 0
      const target = (least + (1 - least) * here.level) * (guest ? guest.people ?? 1 : brightness)
      level = level === undefined ? target : level + (target - level) * step
      for (const [m, [direct, around]] of materials) {
        m.directIntensity = direct * level
        m.environmentIntensity = around * level
      }
      if (ground) {
        ground.position.set(x, here.height + .008, z)
        ground.rotation.y = node.rotation?.y ?? 0
        ground.setEnabled(node.isEnabled())
      }
    })
    return () => {
      scene.onBeforeRenderObservable.remove(tick)
      ground?.dispose()
      for (const [m, [direct, around]] of materials) Object.assign(m, { directIntensity: direct, environmentIntensity: around })
    }
  }
}

/** Apply switches at the baked shader's existing glow and local dimming uniforms.
 * Match in world metres so joined places can each keep their own lamp list. */
export function controlBakedLamps(scene, controls) {
  if (!controls.length) return
  for (const material of scene.materials) {
    if (!material.options?.uniforms?.includes('lampAt')) continue
    const setArray4 = material.setArray4, setFloats = material.setFloats
    let circuits
    material.setArray4 = function (name, values) {
      if (name !== 'lampAt') return setArray4.call(this, name, values)
      circuits ??= Array.from({ length: values.length / 4 }, (_, i) => controls.find(({ at }) =>
        at.every((n, k) => Math.abs(n - values[4 * i + k]) < .001)))
      if (circuits.some(circuit => circuit && !circuit.isOn())) {
        values = values.slice()
        circuits.forEach((circuit, i) => { if (circuit && !circuit.isOn()) values[4 * i + 3] = 0 })
      }
      return setArray4.call(this, name, values)
    }
    material.setFloats = function (name, values) {
      if (name === 'lampDim' && circuits?.some(circuit => circuit && !circuit.isOn())) {
        values = values.map((dim, i) => circuits[i] && !circuits[i].isOn() ? .56 : dim)
      }
      return setFloats.call(this, name, values)
    }
  }
}
