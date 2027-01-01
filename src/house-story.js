import { angleDelta, bearing } from './stealth.js'
import { houseNight, moveBounds, sections, within } from './world-layout.js'
import { cameraSees } from './den.js'
import { mover } from './joins.js'

const houseLocal = mover(sections.house).local
const wallAt = houseLocal(houseNight.wall.x, houseNight.wall.z)
const windowAt = houseLocal(houseNight.window.x, houseNight.window.z)
const courtLand = houseLocal(houseNight.wall.x - .66, houseNight.wall.z)
const spawn = houseLocal(...houseNight.spawn)
const exit = houseLocal(...houseNight.exit)
export const nightHouseObjective = 'Ira ke ghar ki deewar chadho, Rao ki study mein mic rakho, aur bina pakde niklo.'
const escapeObjective = 'Mic lag gaya. Khidki se bahar niklo aur deewar se neeche utro.'
const sweepHint = 'Light ka sweep dekho. Roshni hatne par chadho.'
export const houseLightZones = [
  moveBounds([houseNight.court[0], houseNight.wall.x + .63, houseNight.court[2], houseNight.court[3]], houseLocal),
  [windowAt[0] - .36, windowAt[0] + .36, windowAt[1] - .38, windowAt[1] + .24]
]
const cameras = [
  { at: houseLocal(61.94, 11.66), range: 4.6, angle: .20, from: -1.30, travel: -2.38, period: 9.4 },
  { at: houseLocal(58.03, 11.72), range: 3.35, angle: .17, from: 1.61, travel: 1.65, period: 10.6 }
]

export function houseCameras(time) {
  return cameras.map(({ at, range, angle, from, travel, period }) => ({
    at, range, angle, yaw: from + travel * (.5 - .5 * Math.cos(time * Math.PI * 2 / period))
  }))
}

export function houseLit(beams, at) {
  return houseLightZones.some(box => within(...at, box)) && beams.some(beam => cameraSees(beam, at, []))
}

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
        state.line = house.day < 5.2 ? opening[0] : house.day < 8 ? opening[1] : house.day < 12 ? opening[2] : ''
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
  const [, , oldMic] = level.objectives
  const mic = { ...oldMic, at: [9.18, .50], radius: .55, glow: false, label: nightHouseObjective, hint: 'Mic rakho' }
  return {
    ...level, spawn: [...spawn, -Math.PI / 2], checkpoints: [], routes: [], hides: [],
    restart: true, saveOnlyOnComplete: true,
    objectives: [
      { id: 'wall', at: wallAt, glow: false, threshold: true, radius: 1, label: nightHouseObjective },
      { id: 'study', at: windowAt, glow: false, threshold: true, radius: 1, label: nightHouseObjective },
      mic,
      { id: 'window', at: windowAt, glow: false, threshold: true, radius: 1, label: escapeObjective },
      { id: 'leave', at: exit, glow: false, threshold: true, radius: .35, label: escapeObjective }
    ],
    objectiveReady(goal, state) {
      if (!state.house || state.house.traversing) return false
      const [x,z] = state.house.at
      if (goal.id === 'wall') return gap(state.house.at, courtLand) < .33
      if (goal.id === 'study') return z < windowAt[1] - .4
      if (goal.id === 'window') return z > windowAt[1] + .4
      if (goal.id === 'leave') return x > wallAt[0] + .63
      return z < windowAt[1] - .4
    },
    advance(state, { at, traversing, holding, noCatch }, dt) {
      const before = state.house
      const time = (before?.time ?? 0) + dt
      const beams = houseCameras(time)
      const lit = houseLit(beams, at)
      if (lit && !noCatch) {
        state.caught = true
        for (const beam of beams) if (cameraSees(beam, at, [])) beam.yaw = bearing(beam.at, at)
      }
      state.house = { at, traversing, time, beams }
      state.meter = Number(lit)
      state.meterLabel = 'Camera exposure'
      if (state.progress < 2 && at[1] >= windowAt[1]) state.signal = sweepHint
      if (state.progress === 1 && !traversing && at[1] < windowAt[1] - .4) state.cue = 'chair'
      if (state.progress === 2) {
        if (holding && gap(at, mic.at) <= mic.radius && state.hold > .95) state.line = 'Kabir · Sorry, sir.'
        else if (holding && gap(at, mic.at) <= mic.radius || gap(at, oldMic.at) < .9) {
          state.line = 'Rao ka note · Ladka mehnati hai. Madad karna.'
        }
      }
    }
  }
}
