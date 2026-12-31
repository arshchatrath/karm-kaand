const scenes = new Map([
  ['road', { file: 'road.ogg', volume: .24 }],
  ['platform', { file: 'platform.ogg', volume: .30 }],
])
const gestures = ['keydown', 'pointerdown', 'pointerup']
const noop = () => {}

export function createCityAmbience(name) {
  const scene = scenes.get(name)
  const { window, document } = globalThis
  const AudioContext = globalThis.AudioContext ?? globalThis.webkitAudioContext
  if (!scene || !window || !document || !AudioContext) {
    return { setEnabled: noop, setPaused: noop, dispose: noop }
  }

  const loading = new AbortController()
  let enabled = true
  let paused = false
  let disposed = false
  let activated = globalThis.navigator?.userActivation?.hasBeenActive === true
  let context, buffer, source, gain
  let requested = false

  function canPlay() {
    return activated && enabled && !paused && !document.hidden && !disposed
  }

  async function load() {
    requested = true
    try {
      const url = (import.meta.env?.BASE_URL ?? './') + 'ambience/' + scene.file
      const response = await fetch(url, { signal: loading.signal })
      if (!response.ok || disposed) return
      const bytes = await response.arrayBuffer()
      if (disposed) return
      const decoded = await context.decodeAudioData(bytes)
      if (disposed) return
      buffer = decoded
      play()
    } catch {
      // Missing or unsupported audio leaves the scene silent.
    }
  }

  function play() {
    if (!canPlay() || context?.state !== 'running' || source) return
    if (!buffer) {
      if (!requested) void load()
      return
    }
    const now = context.currentTime
    gain = context.createGain()
    gain.gain.setValueAtTime(0, now)
    gain.gain.linearRampToValueAtTime(scene.volume, now + .35)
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
      buffer = undefined
      if (context) void context.close().catch(noop)
    },
  }
}
