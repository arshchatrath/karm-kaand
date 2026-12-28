import { MeshBuilder } from '@babylonjs/core/Meshes/meshBuilder'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial'
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight'
import { Color3, Color4 } from '@babylonjs/core/Maths/math.color'
import { Vector3 } from '@babylonjs/core/Maths/math.vector'
import { createGuardFallback, installMission } from './mission.js'

const level = {
  id: 'stealth-test',
  walk: [-6.7, 6.7, -5.7, 5.7],
  obstacles: [[-2.5, -1.9, .6, 6.6], [2.6, 1.7, 2.2, 1.2]],
  hides: [{ at: [-5, -2.6], radius: .55, name: 'Alcove' }],
  routes: [
    [[-.35, 1.5], [-.35, 2.6]],
    [[4.9, -4], [4.9, 3.7]]
  ],
  objectives: [
    { id: 'collect', at: [-5, .1], label: 'Collect practice file', seconds: 0, radius: .65 },
    { id: 'copy', at: [-5, -4.65], label: 'Copy practice file', seconds: 2, radius: .65 }
  ],
  checkpoints: [[-5, .1, 0]],
  spawn: [-5, -4.65, 0]
}

export function installStealthTest(scene, camera, options) {
  scene.clearColor = new Color4(.17, .19, .19, 1)
  const light = new HemisphericLight('grey-box light', new Vector3(.3, 1, -.4), scene)
  light.intensity = .85
  function material(name, color) {
    const mat = new StandardMaterial(name, scene)
    mat.diffuseColor = Color3.FromHexString(color)
    return mat
  }
  const concrete = material('grey-box concrete', '#747977')
  const dark = material('grey-box floor', '#4f5553')
  const checkpoint = material('practice checkpoint', '#bd9a5e')
  const alcove = material('practice alcove', '#658778')

  function box(name, x, z, width, depth, height, mat, y = height / 2) {
    const mesh = MeshBuilder.CreateBox(name, { width, depth, height }, scene)
    mesh.position.set(x, y, z)
    mesh.material = mat
    return mesh
  }
  box('floor', 0, 0, 14, 12, .12, dark, -.06)
  box('ceiling', 0, 0, 14, 12, .12, concrete, 3)
  for (const wall of [[0, -6, 14, .4], [0, 6, 14, .4], [-7, 0, .4, 12], [7, 0, .4, 12]]) {
    box('outer wall', ...wall, 3, concrete)
  }
  for (const obstacle of level.obstacles) box('cover', ...obstacle, 2.75, concrete)
  box('hiding marker', -5, -2.6, 1, 1, .025, alcove)
  box('checkpoint marker', -5, .1, 1, 1, .025, checkpoint)
  box('copy marker', -5, -4.65, .9, .9, .025, checkpoint)
  for (const [x, z] of [[-5.8, .1], [-5.8, -4.65]]) {
    box('practice work surface', x, z, .48, .68, .79, concrete)
  }
  const guards = level.routes.map(() => createGuardFallback(scene))
  installMission(scene, camera, level, { ...options, guards })
  scene.onAfterRenderObservable.add(() => {
    const { x, z } = camera.position
    const canvas = scene.getEngine().getRenderingCanvas()
    canvas.dataset.testX = x.toFixed(3)
    canvas.dataset.testZ = z.toFixed(3)
    canvas.dataset.testYaw = camera.rotation.y.toFixed(3)
  })
}
