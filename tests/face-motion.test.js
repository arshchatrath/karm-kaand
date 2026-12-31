import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'
import { Scene } from '@babylonjs/core/scene.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { loadPerson, mainCast } from '../src/people.js'

const assets = new URL('../public/people/', import.meta.url)

for (const name of mainCast) {
  test(`${name} aims both shipped eyes and layers blink over speech`, async t => {
    t.mock.method(globalThis, 'fetch', async path => new Response(await readFile(new URL(path, assets))))
    const engine = new NullEngine()
    t.after(() => engine.dispose())
    t.mock.method(engine, 'getDeltaTime', () => 1000 / 120)
    const scene = new Scene(engine)
    const person = await loadPerson(scene, name, { assetRoot: '', shadow: false, yaw: .8, position: new Vector3(3, .3, 2) })
    t.after(() => person.dispose())
    const { skeleton, root } = person
    const face = root.getChildMeshes().find(mesh => mesh.name === 'face')
    const strands = root.getChildMeshes().find(mesh => mesh.name === 'strands')
    const bones = Object.fromEntries(skeleton.bones.map(bone => [bone.name, bone]))
    const advance = frames => {
      for (let i = 0; i < frames; i++) scene.onBeforeRenderObservable.notifyObservers(scene)
    }
    const morph = (mesh, key) => mesh.morphTargetManager.getTargetByName(key).influence
    const forward = bone => Vector3.TransformNormal(new Vector3(0, 0, -1),
      bone.getAbsoluteInverseBindMatrix().multiply(bone.getAbsoluteMatrix()).multiply(face.getWorldMatrix())).normalize()
    const alignment = (bone, point) => Vector3.Dot(forward(bone),
      point.subtract(bone.getAbsolutePosition(face)).normalize())

    // Put the inherited body clip at a noninitial pose, as the scene does before rendering.
    person.play('habit')
    scene.getAnimatableByTarget(skeleton).goToFrame(205)
    advance(1)
    const inheritedHead = bones.head.getLocalMatrix().clone()
    const center = Vector3.Center(bones.eye_l.getAbsolutePosition(face), bones.eye_r.getAbsolutePosition(face))
    const target = center.add(Vector3.TransformNormal(new Vector3(.48, -.4, -1.65), face.getWorldMatrix()))
    person.express('open', .65)
    const input = target.clone()
    person.lookAt(input)
    input.setAll(0)
    const oldHead = alignment(bones.look, target)
    const oldEye = alignment(bones.eye_l, target)
    advance(10)
    assert.ok(alignment(bones.eye_l, target) - oldEye > alignment(bones.look, target) - oldHead)
    advance(110)
    for (const eye of [bones.eye_l, bones.eye_r]) {
      assert.ok(alignment(eye, target) > .998, `failed to aim ${eye.name}: ${alignment(eye, target)}`)
    }
    assert.ok(bones.head.getLocalMatrix().equals(inheritedHead))
    const down = morph(face, 'lids-down')
    assert.ok(down > .1)

    let fullBlink = false
    for (let i = 0; i < 300; i++) {
      advance(1)
      const blink = morph(face, 'blink')
      assert.equal(blink, morph(strands, 'blink'))
      assert.equal(morph(face, 'open'), .65)
      if (blink === 1) {
        fullBlink = true
        assert.equal(morph(face, 'lids-down'), 0)
      }
    }
    assert.ok(fullBlink)
    scene.animationsEnabled = false
    const stopped = bones.eye_l.getLocalMatrix().clone()
    person.lookAt(null)
    advance(50)
    assert.ok(bones.eye_l.getLocalMatrix().equals(stopped))
    scene.animationsEnabled = true
    advance(100)
    assert.ok(morph(face, 'lids-down') < down)
    assert.equal(morph(face, 'open'), .65)
  })
}
