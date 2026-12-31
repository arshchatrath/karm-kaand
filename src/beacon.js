import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder.js'
import { CreateCylinder } from '@babylonjs/core/Meshes/Builders/cylinderBuilder.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture.js'
import { Constants } from '@babylonjs/core/Engines/constants.js'

// Just outside Kabir's own door, in the lane's metres.
export const HOME = [.08, .72]

function rangoli(c, s) {
  c.translate(s / 2, s / 2)
  const glow = c.createRadialGradient(0, 0, 0, 0, 0, s / 2)
  glow.addColorStop(0, '#888'); glow.addColorStop(.55, '#3a3a3a'); glow.addColorStop(1, '#000')
  c.fillStyle = glow; c.fillRect(-s / 2, -s / 2, s, s)
  c.strokeStyle = '#fff'; c.fillStyle = '#fff'; c.lineWidth = s / 110
  for (const [petals, near, far, wide] of [[8, .05, .19, .06], [16, .2, .34, .045]])
    for (let i = 0; i < petals; i++) {
      c.save(); c.rotate(i * 2 * Math.PI / petals)
      c.beginPath(); c.moveTo(0, -near * s)
      c.quadraticCurveTo(wide * s, -(near + far) / 2 * s, 0, -far * s)
      c.quadraticCurveTo(-wide * s, -(near + far) / 2 * s, 0, -near * s); c.stroke()
      c.beginPath(); c.arc(0, -(far + .035) * s, s / 90, 0, 7); c.fill()
      c.restore()
    }
  c.beginPath(); c.arc(0, 0, .41 * s, 0, 7); c.stroke()
}

function shaft(c, s) { // bright at the foot, gone at the top
  const up = c.createLinearGradient(0, s, 0, 0)
  up.addColorStop(0, '#777'); up.addColorStop(.25, '#2c2c2c'); up.addColorStop(.8, '#000'); up.addColorStop(1, '#000')
  c.fillStyle = up; c.fillRect(0, 0, s, s)
}

/** A glowing rangoli on the ground with light rising from it. set([x, y, z]) moves it, set(null) puts it out. */
export function createBeacon(scene, name, colour, size = 1.9) {
  const glowing = (kind, paint, pixels) => {
    const texture = new DynamicTexture(`${name} ${kind}`, pixels, scene, true)
    const c = texture.getContext()
    c.save(); paint(c, pixels); c.restore()
    c.globalCompositeOperation = 'multiply'; c.fillStyle = colour; c.fillRect(0, 0, pixels, pixels)
    texture.update()
    const material = new StandardMaterial(`${name} ${kind}`, scene)
    Object.assign(material, { emissiveTexture: texture, emissiveColor: Color3.Black(), diffuseColor: Color3.Black(), specularColor: Color3.Black(),
      disableLighting: true, backFaceCulling: false, disableDepthWrite: true, alpha: .99, alphaMode: Constants.ALPHA_ADD, fogEnabled: false })
    return material
  }
  const disc = CreateGround(`${name} rangoli`, { width: size, height: size }, scene)
  const light = CreateCylinder(`${name} light`, { height: 2.6, diameter: size * .8, tessellation: 40, cap: 0 }, scene)
  disc.material = glowing('rangoli', rangoli, 512)
  light.material = glowing('light', shaft, 128)
  disc.material.zOffset = -2
  light.parent = disc
  light.position.y = 1.3
  for (const mesh of [disc, light]) mesh.isPickable = false
  let time = 0
  const tick = scene.onBeforeRenderObservable.add(() => {
    if (!disc.isEnabled()) return
    // Across a small room the shaft reads as a haze over the picture. The rangoli still marks the spot.
    light.isVisible = !scene.indoors
    time += Math.min(.05, scene.getEngine().getDeltaTime() / 1000)
    const breath = .78 + .22 * Math.sin(time * 2.2)
    // The texture's level, not emissiveColor: that one is added to the texture and would make a solid tube.
    disc.material.emissiveTexture.level = breath * 1.5
    light.material.emissiveTexture.level = breath * 1.1
    disc.rotation.y = time * .12
  })
  disc.setEnabled(false)
  return {
    mesh: disc,
    set(at) {
      disc.setEnabled(Boolean(at))
      if (at) disc.position.set(at[0], at[1] + .025, at[2])
    },
    dispose() {
      scene.onBeforeRenderObservable.remove(tick)
      for (const mesh of [light, disc]) mesh.dispose(false, true)
    }
  }
}
