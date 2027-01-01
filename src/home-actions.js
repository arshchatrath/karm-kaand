import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { Texture } from '@babylonjs/core/Materials/Textures/texture.js'

const hook = [-.62, 1.22, 4.62]
const chair = { at: [.08, 3.63], use: [.05, 3.03], yaw: .22, eye: 1.21 }
const bed = { at: [-2.22, 3.44], use: [-1.55, 3.44], yaw: 0, eye: .71 }

/** His backpack in two shapes made by tools/leads_backpack.py: skinned on his back, and as it hangs on the hook. */
export async function loadBackpack(scene, actor, assetRoot) {
  const response = await fetch(assetRoot + 'kabir-backpack.json')
  if (!response.ok) throw new Error('Missing backpack')
  const data = await response.json()
  const texture = new Texture(assetRoot + 'kabir-backpack-colour.webp', scene)
  const make = (name, shape) => {
    const mesh = new Mesh(name, scene)
    Object.assign(new VertexData(), shape).applyToMesh(mesh)
    const material = new PBRMaterial(name + ' fabric', scene)
    material.metallic = 0
    material.roughness = .74
    material.specularIntensity = .45
    material.albedoTexture = texture
    mesh.material = material
    mesh.isPickable = false
    return mesh
  }
  const worn = make('Kabir backpack', data.worn)
  actor.wear(worn)
  return { worn, hung: make('Kabir backpack on its hook', data.hung) }
}

const key = 'margin.kabir-backpack'
/** Whether he has it on. He does until he hangs it up at home. */
export function carriesBackpack(storage) {
  try {
    const saved = JSON.parse(storage.getItem(key))
    return saved?.v !== 1 || saved.worn !== false
  } catch { return true } // new guest or blocked storage
}

/** Away from home there is no hook: he wears it, or it stayed in his room. Shaped like addHomeActions for player.js. */
export function awayFromHome(scene, storage) {
  return {
    busy: false,
    setRiding() {},
    update: () => null,
    async mount(person, assetRoot) {
      if (!person || !carriesBackpack(storage)) return
      try {
        const { hung } = await loadBackpack(scene, person, assetRoot)
        hung.dispose()
      } catch (error) { console.warn('Backpack unavailable', error) }
    }
  }
}

export function addHomeActions(scene, interactions, camera, floor, move, storage) {
  const at = point => move ? move.flat(...point) : point
  const aim = yaw => move ? move.yaw(yaw) : yaw
  const point = ([x, z], height) => [x, floor(x, z) + height, z]
  let worn = carriesBackpack(storage), bag, pose, riding = false

  // The worn one is part of him, so it hides with him. The auto's seat leaves no room for it.
  function dress() {
    if (!bag) return
    bag.worn.setEnabled(worn && !riding)
    bag.hung.setEnabled(!worn)
  }
  const mount = async (person, assetRoot) => {
    if (!person) return
    try {
      bag = await loadBackpack(scene, person, assetRoot)
    } catch (error) {
      console.warn('Backpack unavailable', error)
      return
    }
    bag.hung.position.set(...point(at([hook[0], hook[2]]), hook[1]))
    bag.hung.rotation.set(0, aim(Math.PI), 0) // straps to the wall
    dress()
  }
  const toggle = () => {
    worn = !worn
    try { storage.setItem(key, JSON.stringify({ v: 1, worn })) } catch { /* session only */ }
    dress()
  }
  for (const [when, label] of [[true, 'Set down the backpack'], [false, 'Pick up the backpack']]) {
    interactions.add({
      label, reach: 1.25, point: () => point(at([hook[0], hook[2]]), 1.43),
      available: () => worn === when && !pose && Boolean(bag), run: toggle
    })
  }

  for (const [action, spot] of [['Sit down', chair], ['Lie down', bed]]) {
    interactions.add({
      label: action, reach: .88, point: () => point(at(spot.use), 1.18), available: () => !pose,
      run() {
        pose = { spot, since: performance.now(), held: [camera.position.x, camera.position.z] }
        camera.rotation.y = aim(spot.yaw)
      }
    })
  }
  interactions.add({
    label: 'Get up', reach: .2, point: () => {
      const { x, z } = camera.position
      return point([x, z], camera.position.y)
    },
    available: () => Boolean(pose && !pose.leaving && performance.now() - pose.since > 650),
    run() { pose.since = performance.now(); pose.leaving = true },
  })
  return {
    mount,
    setRiding(on) { riding = on; dress() },
    get busy() { return Boolean(pose) },
    update() {
      if (!pose) return null
      const elapsed = (performance.now() - pose.since) / 1000
      const p = Math.min(1, elapsed / (pose.spot === bed ? .85 : 1.25))
      const mix = p * p * (3 - 2 * p), t = pose.leaving ? 1 - mix : mix
      const where = at(pose.spot.at)
      camera.position.x = pose.held[0] + t * (where[0] - pose.held[0]) * .5
      camera.position.z = pose.held[1] + t * (where[1] - pose.held[1]) * .5
      camera.position.y = 1.6 + t * (pose.spot.eye - 1.6)
      if (pose.spot === bed) camera.rotation.x = -.9 * t
      if (pose.leaving && p === 1) { pose = null; return null }
      return {
        clip: pose.spot === bed ? 'stand' : pose.leaving ? 'standup' : p < 1 ? 'sitdown' : 'sit',
        loop: !pose.leaving && (pose.spot === bed || p === 1),
        at: where, yaw: aim(pose.spot.yaw),
        pitch: pose.spot === bed ? -Math.PI / 2 * t : 0,
        height: pose.spot === bed ? .48 * t : 0
      }
    }
  }
}
