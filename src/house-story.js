import { angleDelta, bearing } from './stealth.js'
import { houseExit } from './world-layout.js'

const sofa = [-.72, 1.45]
const curtain = { name: 'Behind the study curtain', at: [7.76, 3.08], radius: .52, eye: .95 }
const marks = [
  { name: 'books', at: [-1.75, .95, .32] },
  { name: 'window', at: [-1.8, 3.58, 1.5] },
  { name: 'wind chime', at: [-3.45, 3.1, 2.2] },
  { name: 'creaky tiles', at: [2.8, 1.35, 0] }
]
const chai = [-1.55, .6, .46]
const gap = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1])

function looking(at, mark, yaw, pitch) {
  return Math.abs(angleDelta(yaw, bearing(at, mark))) < .28 &&
    Math.abs(pitch - Math.atan2(1.6 - mark[2], gap(at, mark))) < .4
}

export function houseStory(level) {
  const [, approach, mic, , leave] = level.objectives
  const study = { ...approach, at: curtain.at }
  return {
    ...level,
    hides: [...level.hides, curtain],
    objectives: [
      { id: 'enter', at: sofa, radius: 1.1, seat: { at: [-.26, 1.2], yaw: -Math.PI / 2 }, seconds: 0, label: 'Sit near the sofa and mark the books',
        hint: 'Leave the mock paper · return at night' },
      { ...study, label: 'Reach the window and steady the wind chime', seconds: .75,
        hint: 'Steady the chime' },
      { ...mic, label: 'Plant the microphone by the books',
        hint: 'Read Rao’s note and tuck in the mic' },
      { id: 'return', at: curtain.at, hide: curtain.name, radius: curtain.radius, seconds: 3,
        label: 'Hide behind the curtain while Rao gets water' },
      { ...leave, label: 'Slip out of Ira’s house' }
    ],
    objectiveReady: (goal, state) => goal.id !== 'enter' || state.house?.marks.includes('books'),
    checkpointFor: state => state.progress >= 2 ? 1 : state.progress === 1 ? 0 : state.checkpoint,
    advance(state, { at, yaw = 0, pitch = 0, moving, slow, crouch, alternate, holding }, dt) {
      const house = state.house = { day: 0, night: 0, noise: 0, marks: [], ...state.house }
      const father = state.guards[0]
      father.blind = true
      if (!state.progress) {
        house.day += dt
        father.away = false
        const opening = [
          'Rao · Joote bahar. Study partner. Study kitni, partner kitna?',
          'Kabir · Nabbe aur das, sir.',
          'Rao · Total sau. Kam se kam pehla sawaal sahi hai.'
        ]
        state.line = opening[Math.floor(house.day / 4)] ?? ''
        if (gap(at, sofa) > 1.1) return
        const watching = house.day % 11 > 8.5
        const mark = marks.find(item => looking(at, item.at, yaw, pitch))
        if (watching) {
          state.signal = looking(at, chai, yaw, pitch) ? 'Rao looks back down' : 'Rao looked up · look at the chai'
          return
        }
        if (mark) {
          if (alternate && !house.marks.includes(mark.name)) house.marks = [...house.marks, mark.name]
          state.signal = house.marks.includes(mark.name) ? `Marked · ${mark.name}` : `Q · Mark the ${mark.name}`
        } else state.signal = 'Look around · Q to mark'
        return
      }

      state.tone = 'night'
      house.night += dt
      father.away = state.progress !== 3
      const snoring = (house.night - .6 + 8) % 8 < 3.5
      const rug = at[0] > -3 && at[0] < -.25 && at[1] > -.35 && at[1] < 1.85
      const tiles = at[0] > 2.6 && at[0] < 5.6
      const footfall = moving ? (crouch ? .08 : slow ? .13 : .64) * (tiles ? 2.6 : rug ? .22 : 1) : 0
      const handling = state.progress === 1 && holding && gap(at, study.at) < study.radius ? .6 : 0
      house.noise = Math.max(0, house.noise + dt * (snoring || state.hidden ? -.6 : footfall + handling - .16))
      if (house.noise >= 1) {
        state.caught = true
        state.line = 'Rao · Raat ke do baje bhi study chal rahi hai?'
      } else if (state.progress === 2 && gap(at, mic.at) <= mic.radius) {
        state.line = holding ? 'Kabir · Sorry, sir.' : 'Rao ka note · Ladka mehnati hai. Madad karna.'
      } else if (house.night < 4) state.line = 'Kabir · Din mein guest. Raat mein bina appointment.'
      if (snoring && !house.snoring) state.cue = 'snore'
      house.snoring = snoring
      state.meter = Math.min(1, house.noise)
      state.meterLabel = 'Noise'
      state.signal = snoring ? 'NOISE · Rao is snoring, move now' :
        rug ? 'NOISE · The rug muffles footsteps' : 'NOISE · Stay low or wait'
    }
  }
}

export function nightHouseStory(level) {
  const [, , mic, , leave] = level.objectives
  return {
    ...level,
    hides: [...level.hides, curtain],
    objectives: [
      { id: 'study', at: curtain.at, radius: .78, label: 'Rao ki study mein jao.' },
      { ...mic, label: 'Mic rakho.' },
      { ...leave, at: houseExit, radius: .23, threshold: true, seconds: 0, label: 'Bina pakde bahar niklo.' },
    ],
  }
}
