import { PointLight } from '@babylonjs/core/Lights/pointLight.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'

// Board positions are on the playable side of the fixture. The final field
// identifies live lamps by position in the place's existing effects list.
const boards = {
  basti: [[.72, 1.42, 1.84, [0], 'room']],
  'basti-night': [[.72, 1.42, 1.84, [0], 'desk lamp']],
  house: [
    [-3.83, 1.25, -.72, [0, 4, 5], 'living room'],
    [3.82, 1.25, .22, [2], 'kitchen'],
    [4.24, 1.25, 2.35, [3, 6], 'passage'],
    [5.64, 1.28, .78, [1, 7], 'study'],
  ],
  office: [
    [-6.05, 1.42, 1.45, [0], 'west corridor'],
    [.95, 1.42, 1.75, [1], 'central corridor'],
    [8.7, 1.42, 1.75, [2], 'east corridor'],
    [-9.25, 1.42, 2.35, [3], 'entrance'],
    [-8.75, 1.5, -10.1, [4], 'west office'],
    [6.25, 1.5, -9.6, [5], 'east office'],
    [14.75, 1.5, 7.6, [6], 'records wing'],
    [-1.45, 1.42, 2.25, [7], 'guard room'],
  ],
  classroom: [[4.74, 1.42, 3.72, [], 'classroom'], [-3.02, 1.42, 5.74, [], 'classroom']],
}

export function createSwitchClick(scene) {
  let context, enabled = true
  scene.onDisposeObservable.addOnce(() => { context?.close().catch(() => {}) })
  return {
    setEnabled(value) { enabled = value },
    play(on) {
      if (!enabled) return
      try {
        context ??= new AudioContext()
        context.resume().catch(() => {})
        const tone = context.createOscillator(), gain = context.createGain(), at = context.currentTime
        tone.type = 'triangle'
        tone.frequency.setValueAtTime(on ? 530 : 390, at)
        tone.frequency.exponentialRampToValueAtTime(125, at + .025)
        gain.gain.setValueAtTime(.12, at)
        gain.gain.exponentialRampToValueAtTime(.001, at + .034)
        tone.connect(gain).connect(context.destination)
        tone.start(at)
        tone.stop(at + .04)
      } catch { /* The switch works without an audio device. */ }
    },
  }
}

export function addSwitches(interactions, name, effects, { scene, life, move, click, liveLamps }) {
  let tubeGlow, tubes
  if (name === 'classroom') {
    tubeGlow = scene.getMaterialByName('glow')?.emissiveColor
    tubes = [[-3.65, 2.95, 5.82], [4.81, 2.85, 1.4], [4.81, 2.85, -2.6],
      [-2.4, 2.85, -5.82], [2.4, 2.85, -5.82]].map((point, index) => {
      const lamp = new PointLight('classroom tube ' + index, Vector3.FromArray(point), scene)
      lamp.diffuse = new Color3(.95, .97, 1)
      lamp.intensity = .28
      lamp.range = 3.2
      return lamp
    })
  }
  for (const [x, y, z, indices, label] of boards[name] ?? []) {
    const id = name + ':' + label
    const lamps = indices.map(i => effects?.lamps?.[i]).filter(Boolean)
    if (!lamps.length && !tubes) continue
    const at = [x, y, z]
    const point = move ? move.point(at) : at
    const isOn = () => life.switches[id] !== false
    for (const lamp of lamps) liveLamps.push({ at: move ? move.point(lamp.at) : lamp.at, isOn })
    const apply = () => {
      for (const tube of tubes ?? []) tube.setEnabled(isOn())
      tubeGlow?.set(isOn() ? 1 : .09, isOn() ? .97 : .09, isOn() ? .88 : .09)
    }
    apply()
    interactions.add({
      get label() { return 'Switch ' + (isOn() ? 'off ' : 'on ') + (label === 'desk lamp' ? 'the desk lamp' : label + ' lights') },
      reach: 1.6,
      edge: .34,
      point: () => point,
      run() {
        const on = !isOn()
        life.switches[id] = on
        apply()
        click.play(on)
        life.save()
      },
    })
  }
}
