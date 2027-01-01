// The scanned surface tiles (Poly Haven, CC0; sources in src/detail/surface-tiles.json), for the baked places and for loose models.
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { RawTexture } from '@babylonjs/core/Materials/Textures/rawTexture.js'
import { Texture } from '@babylonjs/core/Materials/Textures/texture.js'
import { VertexBuffer } from '@babylonjs/core/Buffers/buffer.js'
import { surfaceKinds } from './place.js'

const packUrl = new URL('./detail/surface-tiles.bin', import.meta.url).href
export const tileSize = 256
const layerBytes = tileSize ** 2 * 4
let loading

/** All tiles in one file, or null when it cannot be read. */
export function loadTiles() {
  return loading ??= fetch(packUrl).then(async response => {
    if (!response.ok) throw new Error(response.status)
    const data = new Uint8Array(await response.arrayBuffer())
    if (data.length !== (surfaceKinds.length + Math.ceil(surfaceKinds.length / 4)) * layerBytes) throw new Error('unexpected byte count')
    return data
  }).catch(error => {
    console.warn('Could not load surface tiles:', error)
    loading = undefined
    return null
  })
}

export function tile(scene, pixels, size) {
  const texture = RawTexture.CreateRGBATexture(pixels, size, size, scene, true, false, Texture.TRILINEAR_SAMPLINGMODE)
  texture.wrapU = texture.wrapV = Texture.WRAP_ADDRESSMODE
  texture.anisotropicFilteringLevel = 8
  return texture
}

/** slopes: normal XY, roughness, cavity. height: one byte a pixel. */
export function readTile(data, kind) {
  const index = surfaceKinds.indexOf(kind), start = index * layerBytes
  const at = (surfaceKinds.length + Math.floor(index / 4)) * layerBytes + index % 4
  return { slopes: data.subarray(start, start + layerBytes), height: Uint8Array.from({ length: tileSize ** 2 }, (_, i) => data[at + i * 4]) }
}

// The same tile as the three pictures a PBR material reads: bumps, occlusion with roughness, and light and dark grain.
const kits = new WeakMap()
async function kitFor(scene, kind) {
  const data = await loadTiles()
  if (!data || scene.isDisposed) return null
  if (!kits.has(scene)) kits.set(scene, new Map())
  const kit = kits.get(scene)
  if (kit.has(kind)) return kit.get(kind)
  const { slopes, height } = readTile(data, kind)
  const normal = new Uint8Array(layerBytes), finish = new Uint8Array(layerBytes), tone = new Uint8Array(layerBytes)
  let mean = 0
  const soft = kind === 'cloth' ? .3 : 1 // woven cloth is one colour, the weave shows in the bumps
  for (const h of height) mean += h / height.length
  for (let i = 0; i < height.length; i++) {
    const at = i * 4, x = slopes[at] / 127.5 - 1, y = slopes[at + 1] / 127.5 - 1
    normal.set([slopes[at], slopes[at + 1], 127.5 + 127.5 * Math.sqrt(Math.max(0, 1 - x * x - y * y)), 255], at)
    finish.set([slopes[at + 3], slopes[at + 2], 0, 255], at)
    const grain = Math.max(95, Math.min(255, (212 + (height[i] - mean) * .75 * soft) * (1 - .45 * soft * (1 - slopes[at + 3] / 255))))
    tone.set([grain, grain, grain, 255], at)
  }
  const made = { normal: tile(scene, normal, tileSize), finish: tile(scene, finish, tileSize), tone: tile(scene, tone, tileSize) }
  made.normal.gammaSpace = made.finish.gammaSpace = false
  kit.set(kind, made)
  return made
}

/** Lays texture coordinates over a mesh from the side each triangle faces, so many metres to a repeat. */
function project(mesh, metres) {
  mesh.convertToUnIndexedMesh()
  const p = mesh.getVerticesData(VertexBuffer.PositionKind), scale = mesh.absoluteScaling, uv = new Float32Array(p.length / 3 * 2)
  const size = [Math.abs(scale.x), Math.abs(scale.y), Math.abs(scale.z)]
  for (let i = 0; i < p.length; i += 9) {
    const v = [0, 1, 2].map(k => size.map((s, n) => p[i + k * 3 + n] * s / metres))
    const [a, b] = [1, 2].map(k => v[k].map((n, j) => n - v[0][j]))
    const face = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]].map(Math.abs)
    const axis = face.indexOf(Math.max(...face)), [u, w] = axis === 0 ? [2, 1] : axis === 1 ? [0, 2] : [0, 1]
    for (let k = 0; k < 3; k++) uv.set([v[k][u], v[k][w]], (i / 3 + k) * 2)
  }
  mesh.setVerticesData(VertexBuffer.UVKind, uv)
}

const kinds = [[/timber|wood|plank/i, 'wood', .55], [/iron|alloy|metal|frame|steel/i, 'metal', .3], [/canvas|webbing|cloth/i, 'cloth', .11], [/rubber|tyre/i, 'tar', .2]]

/** Gives a flat-coloured loose model the grain, bumps and roughness of what it is made of. Models with pictures of their own stay as they are. */
export async function textureProp(node) {
  await Promise.all(node.getChildMeshes().map(async mesh => {
    const material = mesh.material
    if (!(material instanceof PBRMaterial) || material.albedoTexture || material.bumpTexture) return
    const [, kind, metres] = kinds.find(([name]) => name.test(material.name)) ?? [0, 'plaster', .4]
    const kit = await kitFor(node.getScene(), kind)
    if (!kit || mesh.isDisposed()) return
    project(mesh, metres)
    material.albedoTexture = kit.tone
    material.bumpTexture = kit.normal
    material.metallicTexture = kit.finish
    material.metallic = 0
    material.roughness = 1
    material.useRoughnessFromMetallicTextureAlpha = false
    material.useRoughnessFromMetallicTextureGreen = true
    material.useAmbientOcclusionFromMetallicTextureRed = true
  }))
  return node
}

/** The same for a plain material on a mesh that already has coordinates; repeat is how often the tile fits. */
export async function textureMaterial(material, kind, repeat = 1, depth = .6) {
  const kit = await kitFor(material.getScene(), kind)
  if (!kit) return
  const copy = texture => { const own = texture.clone(); own.uScale = own.vScale = repeat; return own }
  material.bumpTexture = copy(kit.normal)
  material.bumpTexture.level = depth
  material.diffuseTexture = copy(kit.tone)
}
