import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'vite'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'

// Builds the room without a GPU: canvas drawing is recorded as text and fill colours.
export async function build(load, variant) {
  const { Scene } = await load('@babylonjs/core/scene.js')
  const { classroom } = await load('/src/room.js')
  const { InternalTexture, InternalTextureSource } = await load('@babylonjs/core/Materials/Textures/internalTexture.js')
  const drawn = []
  const engine = new NullEngine()
  const context = new Proxy({}, {
    get: (_, key) => key === 'fillText' ? text => drawn.push(text)
      : key.startsWith('create') ? () => ({ addColorStop() {} })
      : key === 'measureText' ? () => ({ width: 0 }) : () => {},
    set: (_, key, value) => (key === 'fillStyle' && drawn.push(value), true),
  })
  engine.createCanvas = (width, height) => ({ width, height, getContext: () => context })
  engine.createDynamicTexture = () => new InternalTexture(engine, InternalTextureSource.Dynamic)
  engine.updateDynamicTexture = () => {}
  const scene = new Scene(engine)
  const out = classroom(scene, { addShadowCaster() {} }, variant)
  const meshes = scene.meshes.map(m => ({ name: m.name, position: m.getVerticesData('position'), color: m.getVerticesData('color'), at: m.position.asArray() }))
  return { drawn, meshes, obstacles: out.obstacles }
}

test('room B keeps room A geometry and changes only words and paint', async () => {
  const server = await createServer({ configFile: false, optimizeDeps: { noDiscovery: true, entries: [] }, server: { middlewareMode: true, hmr: false, watch: null }, logLevel: 'error' })
  try {
    const load = id => server.ssrLoadModule(id)
    const a = await build(load), b = await build(load, 'B')
    const shape = r => r.meshes.map(({ color, ...mesh }) => mesh)
    assert.deepEqual(shape(b), shape(a))
    assert.deepEqual(b.obstacles, a.obstacles)
    assert.equal(b.drawn.length, a.drawn.length)
    for (const [text, inA] of [['Morning Batch', true], ['Profit & Loss', true], ['Evening Batch', false]]) {
      assert.equal(a.drawn.includes(text), inA, `A: ${text}`)
      assert.equal(b.drawn.includes(text), !inA, `B: ${text}`)
    }
    assert.notDeepEqual(b.meshes.map(m => m.color), a.meshes.map(m => m.color))
  } finally { await server.close() }
})
