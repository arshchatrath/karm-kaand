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
const replies = [
  ['Who do you want to meet?', 'Sorry, wrong house.', 'Koi baat nahi, beta. Try next door.'],
  ['Who do you want to meet?', 'I’m just checking the address.', 'Same house as before. Ask at the shop.'],
  ['Who do you want to meet?', 'Sorry, aunty.', 'Bas karo. Mere paas kaam hai.'],
  ['Bas! I’m not opening. Go away!'],
]

export function doorMood(saved, now) {
  if (!Number.isInteger(saved?.level) || saved.level < 1 || saved.level > 4 ||
      !Number.isFinite(saved.at) || saved.at > now) return 0
  return Math.max(0, saved.level - Math.floor((now - saved.at) / COOL))
}

export function addDoors(interactions, place, { talk, life, move, reveal }) {
  if (!['basti', 'basti-night'].includes(place)) return
  for (const [key, point] of laneDoors) {
    const id = 'basti:' + key
    const [x, z] = move ? move.flat(...point) : point
    interactions.add({
      label: 'Knock on the door',
      reach: 1.65,
      edge: .38,
      point: () => [x, 1.35 + (move?.point([0, 0, 0])[1] ?? 0), z],
      available: () => doorMood(life.doors[id], Date.now()) < 4,
      async run() {
        const now = Date.now()
        const mood = doorMood(life.doors[id], now)
        if (mood === 4) return
        life.doors[id] = { level: mood + 1, at: now }
        life.save()
        const close = mood < 3 ? await reveal?.(key, point) : null
        const started = talk.start(replies[mood].map((words, i) => [i === 1 ? 'Kabir' : close ? 'Resident' : 'Resident · through the door', words]), undefined, close)
        if (!started) close?.()
      },
    })
  }
}
