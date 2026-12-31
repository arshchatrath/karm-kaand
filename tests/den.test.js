import assert from 'node:assert/strict'
import test from 'node:test'
import { denLevel, removeBakedDenProps, showBagChoice, siteCamera } from '../src/den.js'
import { createStealth, normalizeLevel, stepStealth } from '../src/stealth.js'

test('the den requires each floor, a distraction, and a cart getaway', () => {
  const walk = [-10, 10, -8, 8]
  const floors = [0, 3.62, 6.42].map(y => ({ y, walk, obstacles: [], holes: [] }))
  const level = normalizeLevel(denLevel({
    spawn: [5.8, 1.6, -6.78, -.4], walk, obstacles: [], floors, cameras: [],
    climbs: [{ from: 0, to: 1 }, { from: 1, to: 2 }],
    drops: [{ from: 2, to: 1 }, { from: 1, to: 0 }]
  }))
  let state = createStealth(level)
  const step = (at, floor, input) => {
    state = stepStealth(level, state, { at, floor, ...input }, .05)
    assert.equal(state.caught, false)
  }
  step([5.99, -3.27], 0, { interact: true })
  assert.equal(state.progress, 1)
  step([2.53, 6.27], 0, { alternate: true, interact: true })
  assert.equal(state.den.scrap, 0)
  step([8, -4], 1, { alternate: true })
  assert.equal(state.guards[0].blind, true)
  for (let i = 0; i < 202; i++) step([8, -4], 1)
  assert.equal(state.guards[1].away, true)
  step([2.53, 6.27], 1, { interact: true })
  assert.equal(state.progress, 1)
  step([2.53, 6.27], 2, { interact: true })
  assert.equal(state.progress, 2)
  assert.equal(state.checkpoint, 0)
  step([5.99, -3.27], 0)
  assert.equal(state.den.loaded, true)
  for (let i = 0; i < 44; i++) {
    step([5.96, -3.27 - i * .09], 0, { moving: true, slow: true })
  }
  step([5.96, -7], 0, { interact: true })
  assert.equal(state.progress, 3)
})

test('upper cameras share a short green window but face different ways', () => {
  const floors = [{ y: 0 }, { y: 3.62 }, { y: 6.42 }]
  const middle = { at: [-2.81, 5.59, -.28], yaw: -.73 }
  const roof = { at: [4.22, 7.14, 5.01], yaw: 2.71 }
  assert.equal(siteCamera(middle, 2, 0, floors).floor, 1)
  assert.equal(siteCamera(roof, 3, 0, floors).floor, 2)
  for (const time of [0, .3, 2, 4.8]) {
    assert.equal(siteCamera(middle, 2, time, floors).green, siteCamera(roof, 3, time, floors).green)
  }
  assert.equal(siteCamera(middle, 2, 2, floors).green, false)
  assert.notEqual(siteCamera(roof, 3, 0, floors).yaw, siteCamera(roof, 3, 2, floors).yaw)
})

test('a red camera can see past its own mount, but not through other cover', () => {
  function inspect(obstacles) {
    const level = normalizeLevel({
      ...denLevel({ spawn: [0, 4, 0], cameras: [{ at: [0, 2.49, 0], yaw: 0 }], obstacles }),
      routes: []
    })
    let state = { ...createStealth(level), den: { time: 1.5 } }
    for (let i = 0; i < 20; i++) state = stepStealth(level, state, { at: [0, 4] }, .05)
    return state
  }
  const mount = [0, 0, .5, .5]
  assert.equal(inspect([mount]).caught, true)
  assert.equal(inspect([mount, [0, 2, 1, .5]]).caught, false)
})

test('live den props replace the baked stand-ins without removing nearby stock', () => {
  const level = {
    floors: [{ y: 0 }, { y: 3.62 }, { y: 6.42 }],
    objectives: [{}, { floor: 2 }]
  }
  const points = [
    5.5, .2, -3, 5.8, .3, -3, 5.5, .2, -2.8,
    5.5, .022, -3, 5.8, .022, -3, 5.5, .022, -2.8,
    2.5, 6.6, 6, 2.7, 6.7, 6, 2.5, 6.6, 6.2,
    3.4, 6.6, 6, 3.5, 6.7, 6, 3.6, 6.6, 6.2
  ]
  const mesh = {
    indices: points.filter((_, i) => i % 3 === 0).map((_, i) => i),
    getIndices() { return this.indices },
    getVerticesData() { return points },
    setIndices(indices) { this.indices = indices }
  }
  removeBakedDenProps(mesh, level, { bag: {} })
  assert.deepEqual(mesh.indices, [0, 1, 2, 3, 4, 5, 9, 10, 11])
  removeBakedDenProps(mesh, level, { handcart: {} })
  assert.deepEqual(mesh.indices, [3, 4, 5, 9, 10, 11])
})

test('releasing the zip hold keeps both options available until choice or timeout', t => {
  t.mock.timers.enable({ apis: ['setTimeout', 'setInterval'] })
  const unzip = { hidden: false }
  const [open, close] = [{ hidden: true }, { hidden: true }]
  const nodes = { p: {}, b: {}, output: { hidden: true } }
  const dialog = {
    setAttribute() {}, classList: { add() {} }, querySelectorAll: () => [unzip, open, close],
    querySelector: selector => nodes[selector], showModal() {}, close() {}, remove() {}, focus() {}
  }
  t.mock.method(dialog, 'remove')
  const previous = globalThis.document
  globalThis.document = { createElement: () => dialog, body: { append() {} } }
  t.after(() => { globalThis.document = previous })
  let saved = { version: 1, progress: 2, checkpoint: 0 }
  const storage = { getItem: () => JSON.stringify(saved), setItem: (_, value) => { saved = JSON.parse(value) } }
  let finished = 0
  showBagChoice(storage, 0, () => finished++)
  unzip.onpointerdown()
  t.mock.timers.tick(550)
  unzip.onpointerup()
  assert.equal(open.hidden, false)
  assert.equal(close.hidden, false)
  assert.equal(finished, 0)
  t.mock.timers.tick(5000)
  assert.deepEqual(saved, { version: 1, progress: 3, checkpoint: 0, done: true, zip: 'closed' })
  assert.equal(finished, 1)
})
