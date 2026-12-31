// The way through between Upper Lane and Kabadi Road. Only one of the two is ever loaded, so each closed end
// gets the same painted doorway, folded-back iron gate and enamel sign. Looks only: E, walking and the solid
// wall behind stay as they are.
import { Color3, Color4 } from '@babylonjs/core/Maths/math.color.js'
import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode.js'
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder.js'
import { CreatePlane } from '@babylonjs/core/Meshes/Builders/planeBuilder.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture.js'
import { stationOrigin } from './kabadi-road.js'
import { kabadiSeam } from './upper-lane.js'

const [ox, , oz] = stationOrigin, [x, z] = [kabadiSeam.at[0], kabadiSeam.at[1]]

// at: the middle of the seam in that scene's metres. Local -z faces the player, so the road side turns round.
export const passages = {
  street: { at: [x, kabadiSeam.y, z], yaw: 0, sign: ['कबाड़ी रोड', 'KABADI ROAD  ↑'] },
  road: { at: [x - ox, kabadiSeam.y, z - oz], yaw: Math.PI, sign: ['अपर लेन', 'UPPER LANE  ↑'] }
}

// Metres. FACE clears the proudest brick or plaster; the road wall stops 2.59 m above the paving.
export const size = { face: .09, wide: 1.6, high: 2, jamb: .18, sign: [2.1, .42], top: 2.57 }

const iron = '#2c5a4b', stone = '#b9ab8e'

// Unlit vertex colours, shaded by face so the trim reads as solid under any sun.
function block(scene, [w, h, d], [px, py, pz], hex) {
  const base = Color3.FromHexString(hex)
  // CreateBox faces: back, front (towards the player), right, left, top, bottom.
  const faceColors = [.5, 1, .72, .72, 1.12, .45].map(s => new Color4(base.r * s, base.g * s, base.b * s, 1))
  const box = CreateBox('upper-passage block', { width: w, height: h, depth: d, faceColors }, scene)
  box.position.set(px, py, pz)
  return box
}

function frame(scene) {
  const { face, wide, high, jamb } = size, out = []
  const back = .03, proud = face + .11 // into the wall, and out from it
  const depth = back + proud, mid = (back - proud) / 2
  for (const side of [-1, 1]) {
    out.push(block(scene, [jamb, high, depth], [side * (wide + jamb) / 2, high / 2, mid], stone))
    // Channel gate pushed open to both sides: upright bars with their crossed braces bunched up.
    for (let i = 0; i < 4; i++) {
      const bx = side * (wide / 2 - .035 - i * .075)
      out.push(block(scene, [.028, high - .1, .028], [bx, (high - .1) / 2 + .05, -face - .05], iron))
    }
    for (const y of [.35, 1.05, 1.75]) for (const lean of [-1, 1]) {
      const brace = block(scene, [.34, .02, .012], [side * (wide / 2 - .148), y, -face - .03], iron)
      brace.rotation.z = lean * .9
      out.push(brace)
    }
  }
  out.push(block(scene, [wide + jamb * 2, .13, depth], [0, high + .065, mid], stone))
  out.push(block(scene, [wide + jamb * 2, .03, depth + .03], [0, .015, mid - .015], stone)) // sill, flat enough to walk over
  out.push(block(scene, [wide, .045, .05], [0, high - .045, -face - .05], iron)) // gate rail
  return Mesh.MergeMeshes(out, true, true)
}

// A few steps going back into shade, with daylight at the far end: a way through, not a locked room.
function doorway(g, w, h) {
  g.fillStyle = '#171310'; g.fillRect(0, 0, w, h)
  for (let i = 0; i < 5; i++) {
    const k = i / 5, side = w * .34 * k, top = h * .24 * k, foot = h * .2 * k
    g.fillStyle = ['#3a3027', '#30281f', '#272019', '#1f1a15', '#181410'][i]
    g.fillRect(side, top, w - side * 2, h - top - foot)
  }
  g.fillStyle = '#d8c9a2'; g.fillRect(w * .39, h * .34, w * .22, h * .38) // the far opening
  g.fillStyle = '#8d7c60'; g.fillRect(w * .39, h * .62, w * .22, h * .1) // its sunlit floor
  g.strokeStyle = '#5b4d3c'; g.lineWidth = 4
  for (const side of [0, 1]) {
    g.beginPath(); g.moveTo(side * w, h); g.lineTo(w * (.39 + side * .22), h * .72); g.stroke()
  }
}

const plate = lines => (g, w, h) => {
  g.fillStyle = '#f2ead6'; g.fillRect(0, 0, w, h)
  g.fillStyle = '#123f7a'; g.fillRect(9, 9, w - 18, h - 18)
  g.fillStyle = '#f7f1de'; g.textAlign = 'center'; g.textBaseline = 'middle'
  g.font = '600 86px Hind, sans-serif'; g.fillText(lines[0], w / 2, h * .32, w - 60)
  g.font = '600 72px Hind, sans-serif'; g.fillText(lines[1], w / 2, h * .73, w - 60)
}

/**
 * name is the loaded host scene, 'street' or 'road', and the meshes are in its own metres. Call after
 * installGrade, so the unlit colours can allow for the place's exposure. Any other name adds nothing.
 */
export function installUpperPassage(scene, name) {
  if (!Object.hasOwn(passages, name)) return null
  const { at, yaw, sign } = passages[name], { face, wide, high, top } = size
  const node = new TransformNode('upper-passage', scene)
  node.position.set(...at)
  node.rotation.y = yaw

  const level = (scene.imageProcessingConfiguration.exposure || 1) ** (-1 / 2.2)
  const unlit = (label, texture) => {
    const material = new StandardMaterial(label, scene)
    Object.assign(material, { disableLighting: true, specularColor: Color3.Black(), emissiveColor: new Color3(level, level, level), diffuseTexture: texture })
    return material
  }
  const painted = (label, w, h, draw) => {
    const texture = new DynamicTexture(label, { width: w, height: h }, scene, true)
    draw(texture.getContext(), w, h)
    texture.update()
    texture.anisotropicFilteringLevel = 8
    return unlit(label, texture)
  }
  const panel = (label, width, height, y, material) => {
    const mesh = CreatePlane(label, { width, height }, scene)
    mesh.position.set(0, y, -face)
    mesh.material = material
    return mesh
  }

  const trim = frame(scene)
  trim.name = 'upper-passage gate'
  trim.material = unlit('upper-passage iron', null)
  const meshes = [
    panel('upper-passage doorway', wide, high, high / 2, painted('upper-passage doorway', 384, 480, doorway)),
    trim,
    panel('upper-passage sign', ...size.sign, top - size.sign[1] / 2, painted('upper-passage sign', 1050, 210, plate(sign)))
  ]
  for (const mesh of meshes) {
    mesh.parent = node
    mesh.isPickable = false
    mesh.computeWorldMatrix(true)
    mesh.freezeWorldMatrix()
  }
  return { node, meshes, dispose: () => node.dispose(false, true) }
}
