import assert from 'node:assert/strict'
import { register } from 'node:module'
import test from 'node:test'
import { createCheckpoints, HISTORY } from '../src/checkpoints.js'
import { noteSignedIn, noteSignedOut, readAccount } from '../website/account-note.js'

// Let Node load modules that bring their own styles.
register('data:text/javascript,' + encodeURIComponent(`export const load = (url, context, next) =>
  url.endsWith('.css') ? { format: 'module', source: '', shortCircuit: true } : next(url, context)`))
const { createAutoSave, GUEST_KEY, KEPT_KEY, openVisit, startGuestVisit, syncAccount } = await import('../src/visit.js')

const story = 'karm-kaand:story', journey = 'karm-kaand:journey'
const bare = 'https://kaand.live/play/'
const inside = bare + '?scene=street&resume=x'

function box() {
  const data = new Map()
  return { data, getItem: key => data.get(key) ?? null, setItem: (key, value) => data.set(key, String(value)), removeItem: key => data.delete(key) }
}
let clock = 1000
/** Plays a little: a choice to Manu, and optionally Shamsher's job, recorded as checkpoints. */
function play(storage, { choice = 'truth', job = false } = {}) {
  const now = Date.now
  Date.now = () => ++clock
  const game = createCheckpoints({ storage, scene: job ? 'junkyard' : 'street' })
  game.storage.setItem(story, JSON.stringify({ v: 1, choice }))
  if (job) game.storage.setItem(journey, JSON.stringify({ v: 1, job: true, deal: false }))
  Date.now = now
  return game.list()[0]
}
const cloud = (entry = null) => {
  const slot = { entry, writes: 0, async read() { return slot.entry }, async write(next) { slot.entry = next; slot.writes++ } }
  return slot
}
const latest = storage => createCheckpoints({ storage }).list()[0]
const never = () => assert.fail('the player should not be asked')

test('a guest keeps progress between places, and starts again on the next visit', () => {
  const storage = box(), session = box()
  assert.equal(startGuestVisit({ storage, session, href: bare }), null)
  play(storage)
  assert.equal(startGuestVisit({ storage, session, href: inside }), null)
  assert.ok(storage.getItem(story), 'moving between places keeps it')
  assert.equal(startGuestVisit({ storage, session, href: bare }), null)
  assert.equal(storage.getItem(story), null, 'opening the game again starts over')
  assert.equal(storage.getItem(HISTORY), null)
  assert.equal(storage.getItem(KEPT_KEY), null, 'a guest’s own progress is nobody’s to keep')

  play(storage)
  assert.equal(startGuestVisit({ storage, session: box(), href: inside }), bare, 'an old address in a new tab starts over')
})

test('a save already on the device is set aside for the first account, never deleted', () => {
  const storage = box()
  const old = play(storage, { job: true })
  storage.setItem('margin.sound', 'off')
  startGuestVisit({ storage, session: box(), href: bare })
  assert.equal(storage.getItem(journey), null)
  assert.equal(storage.getItem('margin.sound'), 'off', 'preferences stay')
  const [kept] = JSON.parse(storage.getItem(KEPT_KEY)).list
  assert.equal(JSON.parse(kept.data[HISTORY]).entries[0].id, old.id)
  startGuestVisit({ storage, session: box(), href: bare })
  assert.equal(JSON.parse(storage.getItem(KEPT_KEY)).list.length, 1)
})

test('first sign-in hands the old device save to an empty account and loads it', async () => {
  const storage = box()
  const old = play(storage, { job: true })
  startGuestVisit({ storage, session: box(), href: bare })
  const slot = cloud()
  const load = await syncAccount({ storage, uid: 'a', slot, choose: never })
  assert.equal(load.id, old.id)
  assert.equal(slot.entry.id, old.id)
  assert.equal(readAccount(storage).synced, old.at)
  assert.equal(storage.getItem(GUEST_KEY), null)
  assert.equal(JSON.parse(storage.getItem(KEPT_KEY)).list[0].used, true, 'marked, not removed')
  assert.ok(latest(storage), 'and it is in the checkpoint list')
})

test('an account save and a different game here: the player chooses, and neither is lost', async () => {
  const other = box()
  const theirs = play(other, { job: true })
  for (const answer of ['account', 'here']) {
    const storage = box()
    startGuestVisit({ storage, session: box(), href: bare })
    const mine = play(storage, { choice: 'lie' })
    const slot = cloud(theirs)
    let asked
    const load = await syncAccount({ storage, uid: 'a', slot, choose: options => (asked = options.map(o => o.from), options.find(o => o.from === answer)) })
    assert.deepEqual(asked, ['account', 'here'])
    assert.equal(load?.id ?? null, answer === 'account' ? theirs.id : null)
    assert.equal(slot.entry.id, answer === 'account' ? theirs.id : mine.id)
    const ids = createCheckpoints({ storage }).list().map(entry => entry.id)
    assert.ok(ids.includes(theirs.id) && ids.includes(mine.id))
  }
  const storage = box()
  startGuestVisit({ storage, session: box(), href: bare })
  play(storage, { choice: 'lie' })
  const slot = cloud(theirs)
  assert.equal(await syncAccount({ storage, uid: 'a', slot, choose: () => null }), null, 'decide later')
  assert.equal(slot.writes, 0)
})

test('a guest who has barely begun gets the account’s game without a question', async () => {
  const other = box()
  const theirs = play(other, { job: true })
  const storage = box()
  startGuestVisit({ storage, session: box(), href: bare })
  play(storage, { choice: 'draft' })
  assert.equal((await syncAccount({ storage, uid: 'a', slot: cloud(theirs), choose: never })).id, theirs.id)
})

test('a signed-in browser takes a newer cloud save, and uploads what it played offline', async () => {
  const storage = box()
  const first = play(storage)
  const slot = cloud()
  await syncAccount({ storage, uid: 'a', slot, choose: never })
  const offline = play(storage, { job: true })
  assert.equal(await syncAccount({ storage, uid: 'a', slot, choose: never }), null)
  assert.equal(slot.entry.id, offline.id)

  const elsewhere = play(box(), { choice: 'lie', job: true })
  slot.entry = elsewhere
  assert.equal((await syncAccount({ storage, uid: 'a', slot, choose: never })).id, elsewhere.id)
  assert.notEqual(first.id, elsewhere.id)
})

test('automatic saving never writes over a save from another device, and survives being offline', async () => {
  const storage = box()
  noteSignedIn('a', storage)
  const slot = cloud(), warned = []
  const auto = createAutoSave({ storage, uid: 'a', slot, onConflict: entry => warned.push(entry.id) })
  const first = play(storage)
  await auto.push(first)
  assert.equal(slot.entry.id, first.id)
  await auto.push(first)
  assert.equal(slot.writes, 1)

  const write = slot.write
  slot.write = async () => { throw new Error('offline') }
  await auto.push(play(storage, { job: true }))
  slot.write = write

  const elsewhere = play(box(), { choice: 'lie' })
  slot.entry = elsewhere
  const mine = play(storage, { choice: 'lie', job: true })
  await auto.push(mine)
  assert.equal(slot.entry.id, elsewhere.id)
  assert.deepEqual(warned, [elsewhere.id])
  auto.settle(elsewhere)
  await auto.push(mine)
  assert.equal(slot.entry.id, mine.id)
})

test('signing out keeps what the account lacks, and the next visit starts over', () => {
  const storage = box(), session = box()
  noteSignedIn('a', storage)
  play(storage, { job: true })
  noteSignedOut(storage)
  startGuestVisit({ storage, session, href: bare })
  assert.equal(storage.getItem(journey), null)
  assert.equal(readAccount(storage), null)
  assert.equal(JSON.parse(storage.getItem(KEPT_KEY)).list[0].owner, 'a')
})

test('another account is not offered a save set aside for the first', async () => {
  const storage = box()
  noteSignedIn('a', storage)
  play(storage, { job: true })
  noteSignedOut(storage)
  startGuestVisit({ storage, session: box(), href: bare })
  const slot = cloud()
  assert.equal(await syncAccount({ storage, uid: 'b', slot, choose: never }), null)
  assert.equal(slot.writes, 0)
})

test('the visit opens for guests and signed-in players, online or not', async () => {
  const guest = await openVisit({ storage: box(), session: box(), href: bare, connect: () => assert.fail('guests wait on nothing') })
  assert.deepEqual(guest, { guest: true, go: null })

  const storage = box()
  play(storage, { job: true })
  noteSignedIn('a', storage)
  const offline = await openVisit({ storage, session: box(), href: bare, connect: async () => { throw new Error('offline') } })
  assert.deepEqual(offline, { guest: false, go: null })
  assert.ok(storage.getItem(journey), 'an offline signed-in player keeps playing')

  const slot = cloud(play(box(), { choice: 'lie', job: true }))
  const google = { current: () => ({ uid: 'a' }), saveSlot: async () => slot }
  const opened = await openVisit({ storage, session: box(), href: bare, connect: async () => google, choose: options => options[0] })
  assert.equal(opened.guest, false)
  assert.equal(new URL(opened.go).searchParams.get('resume'), slot.entry.id)
})

test('bad data in storage does not stop a visit', async () => {
  const storage = box()
  for (const key of [story, journey, HISTORY, KEPT_KEY, 'karm-kaand:account']) storage.setItem(key, '{broken')
  assert.equal(startGuestVisit({ storage, session: box(), href: bare }), null)
  assert.equal(storage.getItem(KEPT_KEY + ':unreadable'), '{broken')
  const slot = cloud({ v: 9, junk: true })
  assert.equal(await syncAccount({ storage, uid: 'a', slot, choose: never }), null)
  assert.equal(slot.writes, 0)
})
