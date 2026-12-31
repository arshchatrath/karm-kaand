import assert from 'node:assert/strict'
import { test } from 'node:test'
import { floorLight, liveLight } from '../src/live-light.js'

// A 4 by 4 m floor whose left half is dark and right half is bright, at height .1.
const part = {
  positions: new Float32Array([0, .1, 0, 4, .1, 0, 4, .1, 4, 0, .1, 4]), uvs: new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]),
  indices: new Uint32Array([0, 1, 2, 0, 2, 3]), texture: 'floor.webp', scale: 2
}
const data = new Uint8Array(8 * 8 * 4)
for (let i = 0; i < 64; i++) data.fill(i % 8 < 4 ? 40 : 220, i * 4, i * 4 + 4)
const pictures = new Map([['floor.webp', { data, width: 8, height: 8 }]])

test('light level follows the baked floor', () => {
  const at = floorLight([part], pictures, [0, 4, 0, 4])
  assert.ok(at(3.5, 2).level > .9)
  assert.ok(at(.5, 2).level < .1)
  const edge = at(2, 2).level
  assert.ok(edge > .1 && edge < .95, 'a shadow edge is a soft change')
  assert.ok(Math.abs(at(1, 1).height - .1) < 1e-6)
})

test('no floor picture means full light, not a black figure', () => {
  assert.deepEqual(floorLight([part], new Map(), [0, 4, 0, 4])(1, 1), { level: 1, height: 0 })
  assert.equal(floorLight([part], pictures, [0, 4, 0, 4])(90, 90).level, 1)
})

test('a bright room fills people in with its own colour, and other places leave them to the floor', () => {
  for (const [fill, expected] of [[undefined, .2], [{ least: .5, colour: [1.3, .9, .6] }, .6]]) {
    const material = { directIntensity: 1, environmentIntensity: 1 }
    let tick
    const cool = { r: .86 }, sky = { name: 'people sky', diffuse: cool }
    const scene = { lights: [sky, { name: 'props sky', diffuse: cool }], getEngine: () => ({ getDeltaTime: () => 16 }),
      onBeforeRenderObservable: { add: run => { tick = run }, remove() {} } }
    const node = { getChildMeshes: () => [{ material }], getAbsolutePosition: () => ({ x: 0, z: 0 }) }
    const stop = liveLight(scene, () => ({ level: .2, height: 0 }), 1, fill)(node, { shadow: false })
    tick()
    assert.ok(Math.abs(material.directIntensity - expected) < 1e-9)
    assert.equal(sky.diffuse.r, fill ? 1.3 : .86)
    assert.equal(scene.lights[1].diffuse, cool)
    stop()
    assert.equal(material.directIntensity, 1)
  }
})
