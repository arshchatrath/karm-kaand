import { Engine } from '@babylonjs/core/Engines/engine.js'
import { Scene } from '@babylonjs/core/scene.js'
import { ArcRotateCamera } from '@babylonjs/core/Cameras/arcRotateCamera.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { Color3, Color4 } from '@babylonjs/core/Maths/math.color.js'
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { installGrade } from './grade.js'
import { loadPerson, personNames } from './people.js'

const canvas = document.querySelector('canvas')
const engine = new Engine(canvas, true)
const scene = new Scene(engine)
scene.clearColor = new Color4(.17, .19, .21, 1)
const camera = new ArcRotateCamera('review', -Math.PI / 2, 1.42, 4.2, new Vector3(0, .95, 0), scene)
camera.lowerRadiusLimit = .5
camera.minZ = .04
camera.attachControl(canvas, true)
const query = new URLSearchParams(location.search)
installGrade(scene, camera, null, 1, false)
const floor = CreateGround('review floor', { width: 200, height: 200 }, scene)
floor.material = new StandardMaterial('review floor', scene)
floor.material.disableLighting = true
floor.material.emissiveColor = new Color3(.26, .26, .25)

const select = document.querySelector('#person')
const status = document.querySelector('output')
for (const name of personNames) select.add(new Option(name.replaceAll('-', ' '), name))
if (personNames.includes(query.get('person'))) select.value = query.get('person')
if (query.has('bare')) document.querySelector('nav').hidden = true
// Used by tools/people.py to photograph exact frames and to time a person.
const angles = { front: -90, side: 0, back: 90, quarter: -48, face: -84, 'face-side': -6, 'face-quarter': -46 }
const review = window.people = {
  scene,
  async still(view, clip, at) {
    const { skeleton } = person
    const range = skeleton.getAnimationRange(clip)
    scene.stopAllAnimations()
    for (const bone of skeleton.bones) for (const track of bone.animations) track.enableBlending = false
    scene.beginAnimation(skeleton, range.from, range.to, true).goToFrame(range.from + at * (range.to - range.from))
    scene.animationsEnabled = false
    scene.stopAllAnimations()
    const head = skeleton.bones.find(bone => bone.name === 'head').getAbsolutePosition(person.root)
    const close = view.startsWith('face')
    // Aim first: moving the target recomputes the angles and distance.
    camera.setTarget(close ? new Vector3(head.x, head.y + .075, head.z) : new Vector3(0, .87, 0))
    camera.alpha = angles[view] * Math.PI / 180
    camera.beta = close ? 1.53 : 1.47
    camera.radius = close ? .78 : 3.05
    await scene.whenReadyAsync()
  },
  renderer() {
    const gl = engine._gl
    return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)
  },
  // Cost of one walking person: the same view with and without them, GPU work included.
  async time(name, softSkin = true) {
    engine.stopRenderLoop()
    scene.animationsEnabled = true
    person?.dispose()
    person = undefined
    camera.setTarget(new Vector3(0, .87, 0))
    camera.alpha = -Math.PI / 2
    camera.radius = 3.05
    const gl = engine._gl
    const pixel = new Uint8Array(4)
    const sample = async () => {
      const times = []
      for (let i = 0; i < 160; i++) {
        const start = performance.now()
        scene.render()
        gl.bindFramebuffer(gl.FRAMEBUFFER, null)
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel)
        if (i >= 40) times.push(performance.now() - start)
        if (i % 8 === 7) await new Promise(resolve => setTimeout(resolve))
      }
      times.sort((a, b) => a - b)
      return times[times.length >> 1]
    }
    const empty = await sample()
    person = await loadPerson(scene, name, { softSkin, assetRoot: '/qa/people/' })
    person.play('walk')
    await scene.whenReadyAsync()
    const one = await sample()
    const crowd = [person]
    for (let i = 1; i < 6; i++) {
      crowd.push(await loadPerson(scene, name, { softSkin, assetRoot: '/qa/people/', position: new Vector3((i % 2 ? .5 : -.5) * Math.ceil(i / 2), 0, .6) }))
      crowd[i].play('walk')
    }
    await scene.whenReadyAsync()
    const six = await sample()
    for (const member of crowd.slice(1)) member.dispose()
    return { emptyMs: empty, onePersonMs: one, sixPeopleMs: six, perPersonMs: (six - empty) / 6 }
  },
}
let person
let request = 0
let side = 1

async function openPerson() {
  const attempt = ++request
  status.value = 'Loading adult character'
  try {
    const next = await loadPerson(scene, select.value, { assetRoot: '/qa/people/', softSkin: !query.has('hard') })
    if (attempt !== request) return next.dispose()
    person?.dispose()
    person = next
    side = 1
    status.value = 'Ready'
    review.ready = true
  } catch (error) {
    if (attempt === request) status.value = review.error = error.message
  }
}
select.addEventListener('change', openPerson)
for (const button of document.querySelectorAll('[data-clip]')) {
  button.addEventListener('click', () => person?.play(button.dataset.clip))
}
document.querySelector('#move').addEventListener('click', () => {
  person?.moveTo(new Vector3(side * 1.2, 0, 0))
  side *= -1
})
window.addEventListener('resize', () => engine.resize())
engine.runRenderLoop(() => scene.render())
openPerson()
