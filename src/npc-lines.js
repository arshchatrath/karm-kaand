// Who says what, and when. The words are in npc-lines.json, made from docs/NPC_LINES.md by tools/pack_npc_lines.py.
import people from './npc-lines.json' with { type: 'json' }
import { secondsForCaption } from './dialogue.js'

const order = ['1', '2', '3', '4', '5 night', '5 exam', '5 results']

/** The part of the story people talk about. Nothing while the exam is over but the news has not broken. */
export function npcStage({ chapter, ira, studied, examOver, endBeat, }) {
  if (examOver) return ['call', 'complete'].includes(endBeat) ? '5 results' : null
  if (studied) return '5 exam'
  if (chapter >= 5) return '5 night'
  return chapter === 2 ? ira === 'house' ? '2 sun' : '2 sat' : String(chapter)
}

/** Someone's exchanges for a stage, or for the nearest earlier one they have. Never for a later one. */
export function exchangesFor(id, stage) {
  const stages = people[id]?.stages
  if (!stages || !stage) return []
  const day = stage.startsWith('2 ') ? stages[stage] ?? [] : []
  for (let i = order.indexOf(day.length || stage.startsWith('2 ') ? '2' : stage); i >= 0; i--) {
    const talks = [...i === 1 ? day : [], ...stages[order[i]] ?? []]
    if (talks.length) return talks
  }
  return []
}

export const promptFor = id => people[id]?.prompt ?? 'Talk to Lala'
export const repeatFor = id => people[id]?.stages.repeat?.[0]

/** What is said through a door: knock is 1 to 4. */
export function doorTalk(key, knock, stage) {
  const stages = people[key].stages
  const time = stage === '5 results' ? ' results' : ['3', '4', '5 night'].includes(stage) ? ' night' : ''
  return (stages['knock' + knock + time] ?? stages['knock' + knock])[0]
}

const GAP = 8, LINE = 3.4
/** Guards talk among themselves while a mission runs. The story's own caption always wins, and Kabir never answers.
 * event is something that just happened near them, said once. */
export function guardChatter(state, dt, id, event) {
  const lines = people['guards:' + id].stages
  const talk = state.chatter = { wait: 3, next: 0, heard: {}, turns: {}, events: [], ...state.chatter }
  const pick = (kind, name) => {
    const choices = lines[kind].flat().filter(([who]) => !name || who === name)
    const turn = talk.turns[kind] ?? 0
    talk.turns = { ...talk.turns, [kind]: turn + 1 }
    return choices[turn % choices.length]
  }
  const say = exchange => { talk.playing = exchange; talk.index = 0; talk.at = 0 }
  const names = id === 'site' ? ['Drone', 'Golu'] : ['Bhola', 'Dilip', 'Gopal', 'Jagdish']
  const here = name => !state.guards[names.indexOf(name)]?.away
  for (const name in talk.heard) talk.heard[name] -= dt
  if (state.caught) {
    if (!state.line || talk.playing) state.line = pick('caught').join(' · ')
    return
  }
  if (event && !talk.events.includes(event)) {
    talk.events = [...talk.events, event]
    say([pick(event)])
  }
  const wary = state.guards.findIndex(guard => !guard.away && !guard.blind && guard.suspicion > .3)
  if (wary >= 0) {
    if (!talk.alarm && !(talk.heard[names[wary]] > 0)) {
      say([pick('suspicious', names[wary])])
      talk.heard[names[wary]] = 10
    }
    talk.alarm = names[wary]
  } else if (talk.alarm && state.guards.every(guard => !guard.suspicion || guard.blind)) {
    if (here(talk.alarm)) say([pick('lost')])
    talk.alarm = undefined
  }
  if (state.line) return
  if (talk.playing) {
    const line = talk.playing[talk.index]
    if (line) {
      state.line = line.join(' · ')
      talk.at += dt
      const seconds = Math.max(LINE, (secondsForCaption(state.line) ?? 0) + .15)
      if (talk.at >= seconds) { talk.at -= seconds; talk.index++ }
      return
    }
    talk.playing = undefined
    talk.wait = GAP
  }
  talk.wait -= dt
  if (talk.wait > 0 || talk.alarm) return
  const chats = lines.chat.filter(chat => chat.every(([who]) => who === 'Lala' || here(who)))
  if (talk.next < chats.length) say(chats[talk.next++])
}
