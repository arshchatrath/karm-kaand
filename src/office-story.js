import { guardChatter } from './npc-lines.js'

const gap = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1])
const tricks = [
  { name: 'Blink the lights', at: [8.5, 8.4], cue: 'lights' },
  { name: 'Slam the drawer', at: [10.35, 8.65], cue: 'drawer' },
  { name: 'Roll the chair', at: [11.05, 9.38], cue: 'chair' }
]

export function officeStory(level) {
  const [paper, copier, exit] = level.objectives
  const desk = level.hides.find(spot => spot.name === 'Under the records desk')
  return {
    ...level,
    hides: [
      ...level.hides.map(spot => spot === desk ? { ...spot, eye: .6 } : spot),
      { at: [1.42, 5.45], radius: .5, name: 'Under the controller’s desk', eye: .6 }
    ],
    objectives: [
      { ...paper, label: 'Find the exam paper in the controller’s office', hint: paper.label, noise: .8 },
      { ...copier, label: 'Start the photocopier in records', hint: 'Start the photocopier', seconds: 0, noise: 1.6 },
      { id: 'wait', at: desk.at, label: 'Hide while it copies', hide: '*', seconds: copier.seconds, noise: 0 },
      { ...copier, id: 'copy', label: 'Collect the copy', seconds: .4, noise: .65 },
      { ...paper, id: 'return', label: 'Check the register and replace the original', seconds: .8, noise: .8 },
      { ...exit, noise: 0 }
    ],
    objectiveReady(goal, state) {
      if (goal.id === 'paper') return Boolean(state.office?.ratCleared)
      if (goal.id === 'wait') return state.office?.tricks.length === tricks.length
      if (goal.id === 'return') return Boolean(state.office?.signed)
      return true
    },
    advance(state, { at, alternate, holding, interact }, dt) {
      const office = state.office = { time: 0, shoo: 0, tricks: [], ...state.office }
      office.time += dt
      if (office.dimUntil > office.time) state.tone = 'dim'
      const atPaper = gap(at, paper.at) < 1.2
      if (state.progress === 0 && !office.ratCleared) {
        if (atPaper && !office.rat && (holding || interact)) {
          office.rat = office.time
          state.cue = 'rat'
        }
        if (!office.rat) {
          state.line = office.time < 4.4 ? 'Kabir · Operation AIR 1. Ek aadmi. Ek samosa advance.' :
            office.time < 8 ? 'Bhola · Paper kitna safe hai?' :
              office.time < 12 ? 'Dilip · Teen taale.' : ''
          if (atPaper) state.signal = 'E · Reach for the envelope'
          return
        }
        for (const guard of state.guards) guard.listening = true
        if (office.shoo < 3) {
          state.shadow = atPaper
          state.task = `Shoo the rat with Q · ${office.shoo}/3`
          if (atPaper && alternate) {
            office.shoo++
            state.cue = office.shoo === 3 ? 'drawer' : 'rat'
            state.line = 'Kabir · Shuuu. Bhai, paper chahiye toh token le.'
            if (office.shoo === 3) office.patrol = office.time
          }
          return
        }
        state.task = 'The pen stand fell · find a hiding spot'
        state.line = office.time - office.patrol < 3 ? 'Bhola · Kaun hai? Andar kaun hai?' :
          'Dilip · Verma ji toh nahi?'
        if (state.hidden) {
          office.safe = (office.safe ?? 0) + dt
          if (office.safe >= 2.4) {
            office.ratCleared = true
            state.line = 'Bhola · Chooha hai.'
          }
        } else {
          office.safe = 0
          if (office.time - office.patrol >= 9) state.caught = true
        }
      }
      if (state.progress === 2) {
        if (!office.copyStarted) {
          office.copyStarted = office.time
          state.cue = 'copier'
        }
        const next = tricks.find(trick => !office.tricks.includes(trick.cue))
        if (next) {
          state.task = next.name + ' while the copier runs'
          state.line = 'Bhola · Verma ji? Pension ki file table chaar pe hai.'
          state.watch = next.at
          if (gap(at, next.at) < 1.03 && !state.hidden) {
            state.signal = 'Q · ' + next.name
            if (alternate) {
              office.tricks = [...office.tricks, next.cue]
              if (next.cue === 'lights') office.dimUntil = office.time + .8
              else state.cue = next.cue
            }
          }
        }
      }
      if (state.progress === 4 && atPaper) {
        state.line = office.signed ? 'Kabir · Sirf unhone sign kiya.' :
          'Rao · Haan beta. Shamsher par shak hai. Paper dekhne aaya hoon.'
        if (!office.signed) {
          state.signal = 'Q · Check the register'
          if (alternate) {
            office.signed = true
            office.signUntil = office.time + 5
          }
        }
        if (office.signUntil > office.time) state.signal = 'REGISTER · M. Rao, 1:10 AM'
      }
    }
  }
}

export function officeWorldStory(level) {
  const [paper, copier, exit] = level.objectives
  return {
    ...level,
    hides: [...level.hides, { at: [1.42, 5.45], radius: .54, name: 'Under the controller’s desk', eye: .6 }],
    objectives: [
      { ...paper, label: 'Controller ke cabin se question paper lo.' },
      { ...copier, label: 'Records room mein paper ki copy nikalo.' },
      { ...paper, id: 'return', seconds: .8, label: 'Original paper cabin mein wapas rakho.' },
      { ...exit, at: [-14.92, 0], threshold: true, seconds: 0, label: 'Copy le kar office se bahar niklo.' }
    ],
    objectiveReady(goal, state) {
      return goal.id !== 'exit' || state.office?.signed
    },
    caughtBy(state) { guardChatter(state, 0, 'office') },
    advance(state, input, dt) {
      this.cabin(state, input, dt)
      guardChatter(state, dt, 'office', state.progress === 1 && state.hold > 0 ? 'copier' : undefined)
    },
    cabin(state, { at }, dt) {
      if (state.progress !== 3) return
      const office = state.office ??= { waiting: 0 }
      if (office.signed) return
      if (gap(at, paper.at) < 4.4 || state.hidden) office.waiting += dt
      if (office.waiting > 4) {
        office.signed = true
        return
      }
      state.task = 'Rao is in the cabin. Wait for him to leave.'
      state.line = office.waiting > 1.8 ? 'Register · M. Rao · 1:10 a.m.' : 'Footsteps outside the cabin'
      if (office.waiting) state.watch = paper.at
    }
  }
}
