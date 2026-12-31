import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight.js'
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight.js'
import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode.js'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData.js'
import { Texture } from '@babylonjs/core/Materials/Textures/texture.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'

const sizes = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }
const arrays = { 5121: Uint8Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }

/** Reads the plain GLB our own Blender scripts write: one level of nodes, flat colours, no textures or compression.
 * ponytail: anything richer should bring in @babylonjs/loaders instead of growing this. */
export function readGlb(buffer) {
  const view = new DataView(buffer)
  if (buffer.byteLength < 28 || view.getUint32(0, true) !== 0x46546C67) throw new Error('Not a GLB file')
  const length = view.getUint32(12, true)
  const json = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 20, length)))
  if (json.extensionsRequired?.length || json.nodes.some(n => n.matrix || n.translation || n.rotation || n.scale || n.children)) throw new Error('GLB needs a full loader')
  const start = 20 + length + 8
  const read = index => {
    const { bufferView, byteOffset = 0, componentType, count, type } = json.accessors[index]
    const { byteOffset: offset = 0, byteStride } = json.bufferViews[bufferView]
    if (byteStride && byteStride !== sizes[type] * arrays[componentType].BYTES_PER_ELEMENT) throw new Error('GLB needs a full loader')
    return new arrays[componentType](buffer.slice(start + offset + byteOffset, start + offset + byteOffset + count * sizes[type] * arrays[componentType].BYTES_PER_ELEMENT))
  }
  const image = index => {
    if (index === undefined) return null
    const source = json.images[json.textures[index].source]
    const { byteOffset = 0, byteLength } = json.bufferViews[source.bufferView]
    return { data: buffer.slice(start + byteOffset, start + byteOffset + byteLength), type: source.mimeType }
  }
  // glTF looks down +z with x to the left of ours, so z changes sign.
  const mirror = values => values.map((value, i) => i % 3 === 2 ? -value : value)
  return json.nodes.flatMap(node => json.meshes[node.mesh].primitives.map(({ attributes, indices, material }) => {
    const { name, normalTexture, pbrMetallicRoughness: { baseColorFactor = [1, 1, 1, 1], metallicFactor = 1, roughnessFactor = 1, baseColorTexture, metallicRoughnessTexture } = {} } = json.materials[material]
    return { name, colour: baseColorFactor.slice(0, 3), metallic: metallicFactor, roughness: roughnessFactor,
      positions: mirror(read(attributes.POSITION)), normals: mirror(read(attributes.NORMAL)), indices: read(indices),
      ...(attributes.TEXCOORD_0 !== undefined && {
        uvs: read(attributes.TEXCOORD_0), albedo: image(baseColorTexture?.index),
        finish: image(metallicRoughnessTexture?.index), normal: image(normalTexture?.index)
      }) }
  }))
}

/** A loose model as a node called name, ready for a mission to move, parent or hide. */
export async function loadProp(scene, { name, file, at, yaw = 0 }) {
  const response = await fetch(import.meta.env.BASE_URL + file)
  if (!response.ok) throw new Error('Could not load ' + file)
  const pieces = readGlb(await response.arrayBuffer())
  const node = new TransformNode(name, scene)
  node.position.fromArray(at)
  node.rotation.y = yaw
  for (const piece of pieces) {
    const mesh = new Mesh(name + ' ' + piece.name, scene)
    const vertices = new VertexData()
    Object.assign(vertices, { positions: piece.positions, normals: piece.normals, indices: piece.indices, ...(piece.uvs && { uvs: piece.uvs }) })
    vertices.applyToMesh(mesh)
    const material = new PBRMaterial(mesh.name, scene)
    material.albedoColor = Color3.FromArray(piece.colour)
    material.metallic = piece.metallic
    material.roughness = piece.roughness
    material.backFaceCulling = false
    const embedded = (asset, gammaSpace) => {
      if (!asset) return null
      const url = URL.createObjectURL(new Blob([asset.data], { type: asset.type }))
      const release = () => URL.revokeObjectURL(url)
      const texture = new Texture(url, scene, false, false, Texture.TRILINEAR_SAMPLINGMODE, release, release)
      texture.gammaSpace = gammaSpace
      texture.onDisposeObservable.addOnce(release)
      return texture
    }
    if (piece.albedo) material.albedoTexture = embedded(piece.albedo, true)
    if (piece.normal) material.bumpTexture = embedded(piece.normal, false)
    if (piece.finish) {
      material.metallicTexture = embedded(piece.finish, false)
      material.useRoughnessFromMetallicTextureAlpha = false
      material.useRoughnessFromMetallicTextureGreen = true
      material.useMetallnessFromMetallicTextureBlue = true
    }
    mesh.material = material
    mesh.parent = node
    mesh.isPickable = false
  }
  return node
}

/** Loose models of a place, standing in its light. One that is missing is only a warning. */
export async function installProps(scene, props, live, sun) {
  const nodes = {}
  await Promise.all(props.map(async prop => {
    try {
      const node = nodes[prop.name] = await loadProp(scene, prop)
      live?.follow(node, { width: prop.shadow?.[0], depth: prop.shadow?.[1] })
    } catch (error) { console.warn(prop.file + ' left out:', error.message) }
  }))
  // Two lights that touch nothing else. follow() then dims them by the baked floor under each model.
  const meshes = Object.values(nodes).flatMap(node => node.getChildMeshes())
  const around = new HemisphericLight('props sky', Vector3.Up(), scene)
  around.groundColor = new Color3(.35, .3, .26)
  around.intensity = 1
  const main = new DirectionalLight('props sun', Vector3.FromArray(sun?.to ?? [-.4, -1, .3]).normalize(), scene)
  if (sun) main.diffuse = Color3.FromArray(sun.colour).scale(1 / Math.max(...sun.colour))
  main.intensity = 1.5
  around.includedOnlyMeshes = meshes
  main.includedOnlyMeshes = meshes
  return nodes
}
