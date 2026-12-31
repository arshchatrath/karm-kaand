import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { Texture } from '@babylonjs/core/Materials/Textures/texture.js'
import backpack from './props/bag-b.json' with { type: 'json' }

const hook = [-.62, 1.22, 4.62]
const chair = { at: [.08, 3.63], use: [.05, 3.03], yaw: .22, eye: 1.21 }
const bed = { at: [-2.22, 3.44], use: [-1.55, 3.44], yaw: 0, eye: .71 }

export function addHomeActions(scene, interactions, camera, floor, move, storage) {
  const at = point => move ? move.flat(...point) : point
  const aim = yaw => move ? move.yaw(yaw) : yaw
  const point = ([x, z], height) => [x, floor(x, z) + height, z]
  const key = 'margin.kabir-backpack'
  let worn = true, actor, pack, pose, riding = false
  try {
    const saved = JSON.parse(storage.getItem(key))
    worn = saved?.v !== 1 || saved.worn !== false
  } catch { /* new guest */ }

  // A mesh on a bone is not a child of the body, so hiding the body leaves the bag in the air.
  const follow = () => pack.setEnabled(!worn || (!riding && actor.root.isEnabled()))
  function dress() {
    if (!pack) return
    const chest = actor.skeleton.bones.find(bone => bone.name === 'spine_03')
    const coat = actor.root.getChildMeshes().find(mesh => mesh.name === 'solid')
    if (worn && chest && coat) {
      pack.attachToBone(chest, coat)
      const fit = Vector3.TransformCoordinates(new Vector3(0, 1.05, .17), chest.getAbsoluteInverseBindMatrix())
      pack.position.copyFrom(fit)
      pack.rotation.set(-.075, Math.PI, 0)
    } else {
      pack.detachFromBone()
      pack.position.set(...point(at([hook[0], hook[2]]), hook[1]))
      pack.rotation.set(0, aim(0), 0)
    }
    follow()
  }
  const mount = person => {
    actor = person
    if (!actor) return
    pack = new Mesh('Kabir backpack', scene)
    Object.assign(new VertexData(), {
      positions: backpack.positions.map(n => n / 1e4),
      normals: backpack.normals.map(n => n / 100),
      uvs: backpack.uvs.map(n => n / 8192),
      indices: backpack.indices,
    }).applyToMesh(pack)
    pack.material = new PBRMaterial('Kabir backpack fabric', scene)
    pack.material.roughness = .8
    pack.material.albedoTexture = new Texture(import.meta.env.BASE_URL + 'prop-bag-b_Diffuse.jpg', scene)
    pack.isPickable = false
    actor.root.onEnabledStateChangedObservable.add(follow)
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
      available: () => worn === when && !pose && Boolean(pack), run: toggle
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
    setRiding(on) { riding = on; if (pack) follow() },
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
