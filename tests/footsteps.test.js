import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createFootsteps } from '../src/footsteps.js'

function audioFixture(t) {
  const list = new Map()
  const requests = []
  const played = []
  const gains = []
  const stopped = []
  let created = 0, closed = 0
  t.mock.method(Math, 'random', () => .5)
  const node = () => ({ connect() {}, disconnect() {} })
  class AudioContext {
    constructor() { created++ }
    state = 'suspended'
    createGain() {
      const gain = { ...node(), gain: { value: 1 } }
      gains.push(gain)
      return gain
    }
    createBufferSource() {
      return {
        ...node(), playbackRate: {},
        start() { played.push(this.buffer) },
        stop() { stopped.push(this.buffer); this.onended() },
      }
    }
    async decodeAudioData(file) { return file }
    async resume() { this.state = 'running' }
    async close() { closed++; this.state = 'closed' }
  }
  t.mock.method(globalThis, 'fetch', async url => {
    const file = url.split('/').at(-1)
    requests.push(file)
    return { ok: true, async arrayBuffer() { return file } }
  })
  const globals = {
    AudioContext,
    window: {
      addEventListener(type, callback) { list.set(type, callback) },
      removeEventListener(type, callback) {
        if (list.get(type) === callback) list.delete(type)
      },
    },
  }
  for (const [name, value] of Object.entries(globals)) {
    const original = Object.getOwnPropertyDescriptor(globalThis, name)
    Object.defineProperty(globalThis, name, { configurable: true, value })
    t.after(() => {
      if (original) Object.defineProperty(globalThis, name, original)
      else delete globalThis[name]
    })
  }
  return {
    list, requests, played, gains, stopped,
    get created() { return created },
    get closed() { return closed },
    async gesture(isTrusted = true) {
      list.get('keydown')?.({ type: 'keydown', isTrusted })
      await new Promise(resolve => setImmediate(resolve))
    },
  }
}

test('silent until a trusted gesture, including when sound is enabled programmatically', async t => {
  const fixture = audioFixture(t)
  const { update, dispose, setEnabled } = createFootsteps('street')
  setEnabled(false)
  await fixture.gesture(false)
  update({ speed: 2, stride: .49 }, .016)
  update({ speed: 2, stride: .51 }, .016)
  setEnabled(true)
  assert.equal(fixture.created, 0)
  assert.deepEqual(fixture.requests, [])
  await fixture.gesture()
  assert.equal(fixture.created, 1)
  update({ speed: 2, stride: .99 }, .016)
  update({ speed: 2, stride: .01 }, .016)
  assert.deepEqual(fixture.played, ['outdoor-1.ogg'])
  setEnabled(false)
  assert.deepEqual(fixture.stopped, fixture.played)
  assert.equal(fixture.gains[0].gain.value, 0)
  update({ speed: 2, stride: .51 }, .016)
  setEnabled(true)
  update({ speed: 2, stride: .52 }, .016)
  assert.equal(fixture.played.length, 1)
  dispose()
  dispose()
  assert.equal(fixture.list.size, 0)
  assert.equal(fixture.closed, 1)
})

test('surface follows the place and one landing replaces the airborne step', async t => {
  const fixture = audioFixture(t)
  const { update, dispose } = createFootsteps('site')
  await fixture.gesture()
  update({ speed: 1.1, stride: .49, crouch: .20 }, .016)
  update({ speed: 1.1, stride: .51, crouch: .20 }, .016)
  update({ speed: 2, stride: .99, kind: 'jump', phase: .40 }, .016)
  update({ speed: 2, stride: .01, kind: 'jump', phase: .75 }, .016)
  update({ speed: 2, stride: .06, phase: 1, landing: .56 }, .016)
  update({ speed: 2, stride: .10, phase: 1, landing: .49 }, .016)
  assert.deepEqual(fixture.played, ['rubble-1.wav', 'rubble-2.wav', 'landing.ogg'])
  dispose()
})

test('fabric sounds once when reaching and again on release, with softer crouched steps', async t => {
  const fixture = audioFixture(t)
  const { update, dispose } = createFootsteps('house')
  update({ speed: 1.1, stride: .49 }, .016)
  await fixture.gesture()
  update({ speed: 1.1, stride: .51 }, .016)
  update({ speed: 1.1, stride: .99, crouch: .2 }, .016)
  update({ speed: 1.1, stride: .01, crouch: .33 }, .016)
  assert.ok(fixture.gains[2].gain.value < fixture.gains[1].gain.value)
  update({ reach: .28 }, .016)
  for (let i = 0; i < 25; i++) update({ reach: .9 }, .016)
  update({ reach: .4 }, .016)
  assert.deepEqual(fixture.played,
    ['interior-1.ogg', 'interior-2.ogg', 'fabric-1.wav', 'fabric-2.wav'])
  dispose()
})

test('unsupported audio is a silent no-op', () => {
  const footsteps = createFootsteps('rooftop')
  footsteps.setEnabled(true)
  footsteps.update({ speed: 2, stride: .49 }, .016)
  footsteps.update({ speed: 2, stride: .51 }, .016)
  footsteps.dispose()
})

