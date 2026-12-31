import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { createCityAmbience } from '../src/city-ambience.js'

const flush = () => new Promise(resolve => setImmediate(resolve))

function fixture(t, hasBeenActive = false) {
  const window = new EventTarget()
  const document = new EventTarget()
  document.hidden = false
  const requests = [], sources = []
  let closed = 0
  const node = () => ({ connect() {}, disconnect() {} })
  class AudioContext {
    state = 'suspended'
    currentTime = 0
    async resume() { this.state = 'running' }
    async close() { closed++ }
    async decodeAudioData(bytes) { return bytes }
    createGain() {
      return { ...node(), gain: { setValueAtTime() {}, linearRampToValueAtTime() {} } }
    }
    createBufferSource() {
      return {
        ...node(),
        start() { sources.push(this) },
        stop() { this.stopped = true },
      }
    }
  }
  const globals = { AudioContext, window, document, navigator: { userActivation: { hasBeenActive } } }
  for (const [name, value] of Object.entries(globals)) {
    const original = Object.getOwnPropertyDescriptor(globalThis, name)
    Object.defineProperty(globalThis, name, { configurable: true, value })
    t.after(() => {
      if (original) Object.defineProperty(globalThis, name, original)
      else delete globalThis[name]
    })
  }
  let respond
  t.mock.method(globalThis, 'fetch', (url, { signal }) => {
    requests.push({ url, signal })
    return new Promise(resolve => { respond = resolve })
  })
  return {
    requests,
    sources,
    get closed() { return closed },
    get playing() { return sources.filter(source => !source.stopped).length },
    gesture(isTrusted) {
      const event = new Event('keydown')
      Object.defineProperty(event, 'isTrusted', { value: isTrusted })
      window.dispatchEvent(event)
    },
    hide(hidden) {
      document.hidden = hidden
      document.dispatchEvent(new Event('visibilitychange'))
    },
    respond(ok = true) { respond({ ok, async arrayBuffer() { return new ArrayBuffer(8) } }) },
  }
}

test('road waits for a trusted gesture and gates its single loop on enabled, paused and visible', async t => {
  const audio = fixture(t)
  const ambience = createCityAmbience('road')
  t.after(ambience.dispose)
  audio.gesture(false)
  await flush()
  assert.equal(audio.requests.length, 0)
  audio.gesture(true)
  audio.gesture(true)
  await flush()
  assert.deepEqual(audio.requests.map(request => request.url), ['./ambience/road.ogg'])
  ambience.setPaused(true)
  audio.respond()
  await flush()
  assert.equal(audio.playing, 0)
  ambience.setPaused(false)
  assert.equal(audio.playing, 1)
  assert.equal(audio.sources[0].loop, true)
  audio.hide(true)
  assert.equal(audio.playing, 0)
  ambience.setEnabled(false)
  audio.hide(false)
  assert.equal(audio.playing, 0)
  ambience.setEnabled(true)
  ambience.setEnabled(true)
  assert.equal(audio.playing, 1)
  ambience.dispose()
  assert.equal(audio.playing, 0)
  assert.equal(audio.closed, 1)
  assert.equal(audio.requests[0].signal.aborted, true)
})

test('platform honors a previous gesture and disposal during loading prevents playback', async t => {
  const audio = fixture(t, true)
  const ambience = createCityAmbience('platform')
  t.after(ambience.dispose)
  ambience.setEnabled(false)
  await flush()
  assert.equal(audio.requests.length, 0)
  ambience.setEnabled(true)
  await flush()
  assert.deepEqual(audio.requests.map(request => request.url), ['./ambience/platform.ogg'])
  ambience.dispose()
  audio.respond()
  audio.gesture(true)
  await flush()
  assert.equal(audio.sources.length, 0)
  assert.equal(audio.closed, 1)
})

test('unsupported locations and missing clips are silent', async t => {
  const audio = fixture(t, true)
  const unsupported = createCityAmbience('toString')
  unsupported.setEnabled(true)
  unsupported.setPaused(false)
  unsupported.dispose()
  await flush()
  assert.equal(audio.requests.length, 0)
  const ambience = createCityAmbience('road')
  t.after(ambience.dispose)
  await flush()
  audio.respond(false)
  await flush()
  assert.equal(audio.sources.length, 0)
})

test('both shipped Ogg clips fit the budget', () => {
  let total = 0
  for (const file of ['road.ogg', 'platform.ogg']) {
    const bytes = readFileSync(new URL('../public/ambience/' + file, import.meta.url))
    assert.equal(bytes.toString('ascii', 0, 4), 'OggS')
    total += bytes.length
  }
  assert.ok(total <= 800_000)
})
