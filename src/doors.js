import { doorTalk } from './npc-lines.js'
import { foley } from './foley.js'

// The coordinates are the near faces of the baked leaves. The joined lane uses the same IDs.
const laneDoors = [
  ['north-yellow', [-4.46, 1.31]],
  ['north-blue', [-10.46, 1.31]],
  ['south-green', [2.9, -1.31]],
  ['south-pink', [-3.1, -1.31]],
  ['south-steel', [-9.1, -1.31]],
  ['east-flat', [.91, 6.46]],
  ['east-tin', [4.35, 3.42]],
]
const COOL = 45000
export function doorMood(saved, now) {
  if (!Number.isInteger(saved?.level) || saved.level < 1 || saved.level > 4 ||
      !Number.isFinite(saved.at) || saved.at > now) return 0
  return Math.max(0, saved.level - Math.floor((now - saved.at) / COOL))
}

export function addDoors(interactions, place, { talk, life, move, reveal, stage = () => '1' }) {
  if (!['basti', 'basti-night'].includes(place)) return
  let knocking = false
  for (const [key, point] of laneDoors) {
    const id = 'basti:' + key
    const [x, z] = move ? move.flat(...point) : point
    interactions.add({
      label: 'Knock on the door',
      reach: 1.65,
      edge: .38,
      point: () => [x, 1.35 + (move?.point([0, 0, 0])[1] ?? 0), z],
      available: () => !knocking && doorMood(life.doors[id], Date.now()) < 4,
      async run() {
        const now = Date.now()
        const mood = doorMood(life.doors[id], now)
        if (mood === 4) return
        life.doors[id] = { level: mood + 1, at: now }
        life.save()
        foley('knock')
        knocking = true
        let close
        try {
          await new Promise(done => setTimeout(done, 750)) // nobody is standing behind it waiting
          if (mood < 3 && reveal) {
            const shut = await reveal(key, point)
            if (shut) {
              foley('door-open')
              close = () => { foley('door-close'); return shut() }
            }
          }
        } finally { knocking = false }
        const started = talk.start(doorTalk(key, mood + 1, stage()).map(([who, words]) =>
          [close || who === 'Kabir' ? who : who + ' · through the door', words, who]), undefined, close)
        if (!started) close?.()
      },
    })
  }
}
