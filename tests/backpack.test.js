import assert from 'node:assert/strict'
import test from 'node:test'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'
import { Scene } from '@babylonjs/core/scene.js'
import { awayFromHome, carriesBackpack } from '../src/home-actions.js'

const saved = value => ({ getItem: () => value })
const shape = { positions: [0, 0, 0, 1, 0, 0, 0, 1, 0], normals: [0, 0, 1, 0, 0, 1, 0, 0, 1], uvs: [0, 0, 1, 0, 0, 1], indices: [0, 1, 2] }

test('he has his backpack unless he left it on its hook', () => {
  assert.equal(carriesBackpack(saved(null)), true)
  assert.equal(carriesBackpack(saved('{"v":1,"worn":true}')), true)
  assert.equal(carriesBackpack(saved('{"v":1,"worn":false}')), false)
  assert.equal(carriesBackpack(saved('not json')), true)
  assert.equal(carriesBackpack({ getItem() { throw new Error('blocked') } }), true)
})

test('away from home he wears the backpack, with no spare one left hanging', async t => {
  const engine = new NullEngine(), scene = new Scene(engine)
  t.after(() => { scene.dispose(); engine.dispose() })
  t.mock.method(globalThis, 'fetch', async () => Response.json({ worn: shape, hung: shape }))
  const worn = [], kabir = { wear: mesh => worn.push(mesh.name) }
  await awayFromHome(scene, saved('{"v":1,"worn":false}')).mount(kabir, './')
  assert.deepEqual(worn, [])
  await awayFromHome(scene, saved(null)).mount(kabir, './')
  assert.deepEqual(worn, ['Kabir backpack'])
  assert.deepEqual(scene.meshes.map(mesh => mesh.name), ['Kabir backpack'])
})
