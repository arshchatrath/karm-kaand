// Volumes go with the levels tools/pack_sounds.py cuts the loops to.
const scenes = new Map([
  ['road', { file: 'road.ogg', volume: .24 }],
  ['platform', { file: 'platform.ogg', volume: .30 }],
  ['street', { file: 'street.ogg', volume: .42 }],
  ['chai', { file: 'chai.ogg', volume: .34 }],
  ['night', { file: 'night.ogg', volume: .32 }],
  ['fan', { file: 'fan.ogg', volume: .3 }],
  ['room', { file: 'room.ogg', volume: .28 }],
  ['wind', { file: 'wind.ogg', volume: .32 }],
  ['auto', { file: 'auto.ogg', volume: .5 }],
])
const indoors = { classroom: 'fan', house: 'fan', hall: 'fan', office: 'room', studio: 'room' }

/** What a place sounds like. Upstairs in the coaching centre the street is gone; on its roof there is wind. */
export function bedFor(place, { night = false, floor = 0, roof = false } = {}) {
  if (place === 'rooftop' || roof || place === 'site') return 'wind'
  if (indoors[place]) return indoors[place]
  if (floor && place === 'street') return 'fan'
  if (place === 'platform') return 'platform'
  if (night || place === 'basti-night') return 'night'
  return place === 'road' ? 'road' : place === 'junkyard' ? 'wind' : 'street'
}

const gestures = ['keydown', 'pointerdown', 'pointerup']
const noop = () => {}

export function createCityAmbience(name) {
  let scene = scenes.get(name)
  const { window, document } = globalThis
  const AudioContext = globalThis.AudioContext ?? globalThis.webkitAudioContext
  if (!window || !document || !AudioContext) {
    return { setEnabled: noop, setPaused: noop, setPlace: noop, setLevel: noop, dispose: noop }
  }

  const loading = new AbortController()
  let enabled = true
  let paused = false, level = 1
  let disposed = false
  let activated = globalThis.navigator?.userActivation?.hasBeenActive === true
  let context, source, gain
  const buffers = new Map(), requested = new Set()

  function canPlay() {
    return scene && activated && enabled && !paused && !document.hidden && !disposed
  }

  async function load(file) {
    requested.add(file)
    try {
      const url = (import.meta.env?.BASE_URL ?? './') + 'ambience/' + file
      const response = await fetch(url, { signal: loading.signal })
      if (!response.ok || disposed) return
      const bytes = await response.arrayBuffer()
      if (disposed) return
      const decoded = await context.decodeAudioData(bytes)
      if (disposed) return
      buffers.set(file, decoded)
      play()
    } catch {
      // Missing or unsupported audio leaves the scene silent.
    }
  }

  function play() {
    if (!canPlay() || context?.state !== 'running' || source) return
    const buffer = buffers.get(scene.file)
    if (!buffer) {
      if (!requested.has(scene.file)) void load(scene.file)
      return
    }
    const now = context.currentTime
    gain = context.createGain()
    gain.gain.setValueAtTime(0, now)
    gain.gain.linearRampToValueAtTime(scene.volume * level, now + .8)
    gain.connect(context.destination)
    source = context.createBufferSource()
    source.buffer = buffer
    source.loop = true
    source.connect(gain)
    source.start()
  }

  function stop() {
    if (!source) return
    source.stop()
    source.disconnect()
    gain.disconnect()
    source = gain = undefined
  }

  async function sync() {
    if (!canPlay()) {
      stop()
      return
    }
    try {
      context ??= new AudioContext()
      if (context.state !== 'running') await context.resume()
      play()
    } catch {
      // Autoplay and device failures can be retried on the next gesture.
    }
  }

  function onGesture(event) {
    if (!event.isTrusted || event.repeat || (event.type === 'pointerdown' &&
        event.pointerType !== 'mouse')) return
    activated = true
    void sync()
  }

  for (const type of gestures) window.addEventListener(type, onGesture, true)
  document.addEventListener('visibilitychange', sync)
  // Let the caller apply the sound setting and pause state in the same turn.
  queueMicrotask(sync)

  return {
    setEnabled(value) {
      enabled = Boolean(value)
      void sync()
    },
    /** One place fades out while the next fades in. */
    setPlace(next) {
      const to = scenes.get(next)
      if (to === scene) return
      if (source) {
        const now = context.currentTime
        gain.gain.cancelScheduledValues(now)
        gain.gain.setValueAtTime(scene.volume * level, now)
        gain.gain.linearRampToValueAtTime(0, now + 1.2)
        source.stop(now + 1.25)
        source = gain = undefined
      }
      scene = to
      void sync()
    },
    /** Everything around the table drops away for a line that matters, and comes back. */
    setLevel(value) {
      if (value === level) return
      level = value
      if (!gain) return
      gain.gain.cancelScheduledValues(context.currentTime)
      gain.gain.setTargetAtTime(scene.volume * level, context.currentTime, .25)
    },
    setPaused(value) {
      paused = Boolean(value)
      void sync()
    },
    dispose() {
      if (disposed) return
      disposed = true
      stop()
      for (const type of gestures) window.removeEventListener(type, onGesture, true)
      document.removeEventListener('visibilitychange', sync)
      loading.abort()
      buffers.clear()
      if (context) void context.close().catch(noop)
    },
  }
}
