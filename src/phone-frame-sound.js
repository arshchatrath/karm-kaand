import { sounds } from './film-sound.js'
import { soundEnabled } from './foley.js'

// Reuse the film's glass tick. The second layer is the fingertip on the frame.
export function createPhoneSound(target) {
  const film = sounds()
  const events = new AbortController()
  let context, noise, ringBus, ringTimer

  // A real click unlocks audio. No cues are queued while autoplay is blocked.
  function activate(event) {
    if (!event.isTrusted) return
    try {
      const Audio = target.AudioContext ?? target.webkitAudioContext
      if (!Audio) return
      if (!context) {
        context = new Audio()
        const frames = Math.ceil(context.sampleRate * .28)
        noise = context.createBuffer(1, frames, context.sampleRate)
        const samples = noise.getChannelData(0)
        for (let i = 0; i < frames; i++) samples[i] = Math.random() * 2 - 1
      }
      if (context.state !== 'running') void context.resume().catch(() => {})
      film.unlock()
    } catch { /* Phone actions can proceed without an audio device. */ }
  }
  target.addEventListener('click', activate, { capture: true, signal: events.signal })

  function layer({ frequency, duration, volume, shape, delay = 0, output = context.destination }) {
    if (!soundEnabled()) return
    const at = context.currentTime + delay
    const gain = context.createGain()
    gain.gain.setValueAtTime(.0001, at)
    gain.gain.exponentialRampToValueAtTime(volume, at + .007)
    gain.gain.exponentialRampToValueAtTime(.0001, at + duration)
    gain.connect(output)
    let source
    if (shape) {
      source = context.createOscillator()
      source.type = shape
      source.frequency.value = frequency
      source.connect(gain)
    } else {
      source = context.createBufferSource()
      source.buffer = noise
      const filter = context.createBiquadFilter()
      filter.type = 'bandpass'
      filter.Q.value = 2.4
      filter.frequency.value = frequency
      source.connect(filter).connect(gain)
    }
    source.start(at)
    source.stop(at + duration)
  }

  function stopRing() {
    target.clearInterval(ringTimer)
    ringBus?.disconnect()
    ringBus = undefined
  }

  return {
    tap() {
      if (!context || context.state === 'closed') return
      if (context.state === 'running') film.tap()
      layer({ frequency: 760, duration: .026, volume: .022 })
    },
    buzz() {
      if (!context || context.state === 'closed') return
      // Vibration motor and the aluminum midframe it rattles against.
      for (const delay of [0, .17]) {
        layer({ frequency: 144, duration: .11, volume: .105, shape: 'triangle', delay })
        layer({ frequency: 525, duration: .10, volume: .065, delay })
      }
    },
    ring() {
      stopRing()
      if (!context || context.state === 'closed') return
      ringBus = context.createGain()
      ringBus.connect(context.destination)
      const pulse = () => {
        // Twin pulses through the plastic speaker cavity and its perforated grille.
        for (const delay of [0, .27]) {
          layer({ frequency: 512, duration: .21, volume: .18, shape: 'triangle', delay, output: ringBus })
          layer({ frequency: 1040, duration: .15, volume: .065, delay, output: ringBus })
        }
      }
      pulse()
      ringTimer = target.setInterval(() => { if (context.state === 'running') pulse() }, 1750)
    },
    stopRing,
    dispose() {
      events.abort()
      stopRing()
      film.close()
      if (context && context.state !== 'closed') void context.close().catch(() => {})
    },
  }
}
