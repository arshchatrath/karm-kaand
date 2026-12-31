import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'
import { Scene } from '@babylonjs/core/scene.js'
import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode.js'
import { LoadAssetContainerAsync } from '@babylonjs/core/Loading/sceneLoader.js'
import '@babylonjs/core/Loading/Plugins/babylonFileLoader.js'
import '@babylonjs/core/Animations/animatable.js'
import { installPlayerPose } from '../src/player-pose.js'

const asset = new URL('../public/people/student-strap.babylon', import.meta.url)

test('layers poses over the shipped student-strap rig during real scene renders', async t => {
  const engine = new NullEngine()
  t.after(() => engine.dispose())
  const scene = new Scene(engine)
  scene.texturesEnabled = false
  new FreeCamera('camera', new Vector3(0, 2, -5), scene)
  const raw = await readFile(asset, 'utf8')
  const container = await LoadAssetContainerAsync('data:' + raw, scene, { pluginExtension: '.babylon' })
  container.addAllToScene()
  const [skeleton] = container.skeletons
  const root = new TransformNode('player', scene)
  root.position.set(3, .4, 7)
  root.rotation.y = 1.2
  for (const node of container.rootNodes) node.parent = root
  const initialRoot = root.computeWorldMatrix(true).clone()
  const bones = Object.fromEntries(skeleton.bones.map(bone => [bone.name, bone]))
  const update = installPlayerPose(scene, { skeleton, root })
  let input = {}
  const snapshot = () => skeleton.bones.map(bone => Array.from(bone.getLocalMatrix().m))
  let animated
  scene.onBeforeRenderObservable.add(() => {
    animated = snapshot()
    update(input)
  })
  const walk = skeleton.getAnimationRange('walk')
  let clip = scene.beginAnimation(skeleton, walk.from, walk.to, true)
  clip.pause()
  clip.goToFrame(walk.from + 7)
  function point(name) {
    skeleton.computeAbsoluteMatrices(true)
    return bones[name].getAbsolutePosition()
  }
  const render = () => scene.render()

  render()
  const initial = snapshot()
  const hip = point('pelvis')
  const leftFoot = point('foot_l')
  const rightFoot = point('foot_r')
  input = { crouch: 1, speed: .9, stride: .1 }
  render()
  assert.ok(point('pelvis').y < hip.y - .15)
  assert.ok(Vector3.Distance(point('foot_l'), leftFoot) < .003)
  assert.ok(Vector3.Distance(point('foot_r'), rightFoot) < .003)
  const crouched = snapshot()
  assert.deepEqual(animated, initial)
  for (let frame = 0; frame < 24; frame++) render()
  assert.deepEqual(snapshot(), crouched)
  update(input)
  assert.deepEqual(snapshot(), crouched)

  input = { ...input, lookYaw: .75, lookPitch: -.3 }
  render()
  assert.notDeepEqual(snapshot(), crouched)
  assert.ok(Vector3.Distance(point('foot_l'), leftFoot) < .003)
  assert.ok(Vector3.Distance(point('foot_r'), rightFoot) < .003)
  input = { crouch: 1, speed: .9, stride: .1 }
  render()
  assert.deepEqual(snapshot(), crouched)

  input = { step: .12, stride: 0, speed: 1 }
  render()
  assert.ok(Math.abs(point('foot_l').y - leftFoot.y - .12) < .003)
  assert.ok(Vector3.Distance(point('foot_r'), rightFoot) < .003)
  input = { step: -.06, stride: .5, speed: 1 }
  render()
  assert.ok(point('foot_r').y < rightFoot.y - .02)

  for (const kind of ['hop', 'climb', 'jump']) {
    input = { kind, phase: .45, stride: 0 }
    render()
    assert.ok(point('foot_l').y > leftFoot.y + .19, kind)
    assert.ok(point('foot_r').y > rightFoot.y + .05, kind)
    const leadingFoot = point('foot_l')
    input = { ...input, stride: .5 }
    render()
    assert.ok(Vector3.Distance(point('foot_l'), leadingFoot) < .003)
    input = { kind, phase: 1 }
    render()
    assert.deepEqual(snapshot(), initial)
  }

  input = { landing: 1 }
  render()
  assert.ok(point('pelvis').y < hip.y - .10)
  assert.ok(Vector3.Distance(point('foot_l'), leftFoot) < .003)
  input = {}
  render()
  const hands = { l: point('hand_l'), r: point('hand_r') }
  for (const [side, hand, other, outward] of [[-1, 'l', 'r', 1], [1, 'r', 'l', -1]]) {
    input = { reach: 1, side }
    render()
    const active = point('hand_' + hand).subtract(hands[hand])
    const balance = point('hand_' + other).subtract(hands[other])
    assert.ok(active.z < -.15)
    assert.ok(active.x * outward > .06)
    assert.ok(active.length() > balance.length() * 1.5)
    assert.ok(balance.length() > .03)
  }
  assert.ok(root.computeWorldMatrix(true).equals(initialRoot))

  clip.stop()
  const idle = skeleton.getAnimationRange('idle')
  clip = scene.beginAnimation(skeleton, idle.from, idle.to, true)
  clip.pause()
  clip.goToFrame(idle.from + 6)
  render()
  const idleBase = animated
  assert.notDeepEqual(idleBase, initial)
  assert.notDeepEqual(snapshot(), idleBase)
  scene.animationsEnabled = false
  input = {}
  render()
  assert.deepEqual(snapshot(), idleBase)
  update({ crouch: 1 })
  root.dispose()
  assert.deepEqual(snapshot(), idleBase)
  update({ crouch: 1 })
  assert.deepEqual(snapshot(), idleBase)
})
