// Whose progress the website keeps. A signed-in player's is saved to their account. A guest's lasts one
// visit, and every new visit starts at the first scene. The desktop game never runs any of this.
import { createCheckpoints, continueURL, HISTORY, STORY_KEYS, validCheckpoint } from './checkpoints.js'
import { LIFE_KEY } from './interact.js'
import { connectGoogle } from '../website/player-account.js'
import { noteSignedOut, readAccount, writeAccount, forgetAccount } from '../website/account-note.js'

/** Saves set aside for an account to take. Entries are marked once offered and never removed. */
export const KEPT_KEY = 'karm-kaand:kept-save'
/** Present while the progress in storage is a guest's, which nobody is keeping. */
export const GUEST_KEY = 'karm-kaand:guest'
export const VISIT_KEY = 'karm-kaand:visit'
const working = [...STORY_KEYS, HISTORY, LIFE_KEY]

const parse = text => { try { return JSON.parse(text) } catch { return null } }
const memory = data => {
  const held = new Map(Object.entries(data))
  return { getItem: key => held.get(key) ?? null, setItem: (key, value) => held.set(key, value), removeItem: key => held.delete(key) }
}
const historyOf = storage => createCheckpoints({ storage }).list()

function readKept(storage) {
  const log = parse(storage.getItem(KEPT_KEY))
  return log?.v === 1 && Array.isArray(log.list) ? log.list.filter(item => item?.data && typeof item.data === 'object') : []
}
const writeKept = (storage, list) => storage.setItem(KEPT_KEY, JSON.stringify({ v: 1, list }))

/** Copies the progress in storage to the kept slot, unless a guest made it. Throws if it cannot be kept. */
function setAside(storage, owner) {
  if (storage.getItem(GUEST_KEY)) return
  const data = {}
  for (const key of working) {
    const text = storage.getItem(key)
    if (text !== null) data[key] = text
  }
  if (![...STORY_KEYS, HISTORY].some(key => data[key])) return
  // A kept slot that cannot be read is moved over, not written over.
  const raw = storage.getItem(KEPT_KEY)
  if (raw !== null && parse(raw)?.v !== 1) storage.setItem(KEPT_KEY + ':unreadable', raw)
  const list = readKept(storage)
  if (!list.some(item => JSON.stringify(item.data) === JSON.stringify(data))) writeKept(storage, [...list, { owner, used: false, data }])
}

const markVisit = session => { try { session.setItem(VISIT_KEY, '1') } catch { /* the address then says it */ } }
/** True while the player is moving between places: the address names one and this tab has been playing. */
function visiting(session, url) {
  if (!url.search) return false
  try { return session.getItem(VISIT_KEY) === '1' } catch { return true }
}

/** Clears the last visit's progress for a guest. Returns the address to open instead, or null. */
export function startGuestVisit({ storage, session, href, shared = false }) {
  const url = new URL(href)
  // Another tab is playing this same progress: join it instead of clearing it under the player.
  const fresh = !shared && !visiting(session, url)
  const account = readAccount(storage)
  if (account) {
    // Signed out since the last load. Anything the account does not have is set aside for them.
    const [latest] = historyOf(storage)
    if (latest && latest.at !== account.synced) setAside(storage, account.uid)
    storage.setItem(GUEST_KEY, '1')
    forgetAccount(storage)
  }
  if (fresh) {
    setAside(storage, null)
    for (const key of working) storage.removeItem(key)
  }
  storage.setItem(GUEST_KEY, '1')
  markVisit(session)
  return fresh && url.search ? url.origin + url.pathname : null
}

// A story no further than the dream: not worth asking a player about.
const barely = entry => Object.entries(entry.data).every(([key, value]) =>
  key === 'karm-kaand:story' ? value.choice !== 'truth' && value.choice !== 'lie' :
    key === 'karm-kaand:journey' && !value.visited && !value.job && !value.deal && !value.micOffer)

/**
 * Brings this browser and the account together. Nothing the player has not chosen against is overwritten, and
 * whatever is passed over stays in this browser's checkpoint list. choose(options) asks the player, or gives null.
 * Returns the checkpoint to load, or null to carry on as now.
 */
export async function syncAccount({ storage, uid, slot, choose }) {
  const checkpoints = createCheckpoints({ storage, navigate: () => {} })
  const cloud = await slot.read()
  // A cloud save this version cannot read is left alone.
  if (cloud && !validCheckpoint(cloud)) return null
  const note = readAccount(storage)
  const synced = note?.uid === uid && !note.out ? note.synced : 0
  const kept = readKept(storage)
  const offered = kept.filter(item => !item.used && (!item.owner || item.owner === uid))
  const current = checkpoints.list()[0]
  const done = (entry, load) => {
    writeAccount({ uid, synced: entry?.at ?? 0 }, storage)
    storage.removeItem(GUEST_KEY)
    return load ? entry : null
  }
  if (synced && !offered.length) {
    if (cloud?.at === synced || !cloud) {
      // Only this browser has moved on, for instance after playing offline.
      if (current && (!cloud || current.at !== synced)) {
        await slot.write(current)
        return done(current)
      }
      return done(cloud)
    }
    if (!current || current.at === synced) return done(cloud, true)
  }
  let options = [
    cloud && { from: 'account', entry: cloud },
    ...offered.map(item => ({ from: 'device', entry: historyOf(memory(item.data))[0] })),
    current && { from: 'here', entry: current }
  ].filter(option => option?.entry)
  const same = entry => JSON.stringify([entry.scene, entry.data])
  options = options.filter((option, i) => options.findIndex(other => same(other.entry) === same(option.entry)) === i)
  const real = options.filter(option => option.from === 'account' || !barely(option.entry))
  if (real.length) options = real
  if (!options.length) return done(null)
  const pick = options.length === 1 ? options[0] : await choose(options)
  if (!pick) return null // asked again next time
  if (pick.from !== 'account') await slot.write(pick.entry)
  checkpoints.merge([...offered.flatMap(item => historyOf(memory(item.data))), ...cloud ? [cloud] : []])
  for (const item of offered) item.used = true
  if (offered.length) writeKept(storage, kept)
  return done(pick.entry, pick.from !== 'here')
}

/** Writes each new checkpoint to the account, unless another device has saved there since this one looked. */
export function createAutoSave({ storage, uid, slot, onConflict = () => {} }) {
  let chain = Promise.resolve(), stopped = false
  return {
    push(entry) {
      return chain = chain.then(async () => {
        const note = readAccount(storage)
        if (stopped || !entry || note?.uid !== uid || note.out || entry.at === note.synced) return
        const cloud = await slot.read()
        if (cloud && cloud.at !== note.synced && cloud.at !== entry.at) {
          stopped = true
          return onConflict(cloud)
        }
        await slot.write(entry)
        writeAccount({ uid, synced: entry.at }, storage)
      }).catch(() => {}) // offline: the next checkpoint or visit tries again
    },
    /** The player has settled which save the account holds. */
    settle(entry) {
      writeAccount({ uid, synced: entry.at }, storage)
      stopped = false
    },
    stop() { stopped = true }
  }
}

/**
 * Runs before the game loads on the website. Returns an address to open instead, or null to carry on.
 * guest in the answer says whether progress will be dropped after this visit.
 */
export async function openVisit({ storage, session, href, config, choose, connect = connectGoogle, wait = 6000, shared = false }) {
  const url = new URL(href)
  const account = readAccount(storage)
  if (account && !account.out) {
    // Moving between places: the game itself saves ahead, so nothing waits on the network.
    if (visiting(session, url)) return { guest: false, go: null }
    markVisit(session)
    try {
      let timer
      const late = new Promise((_, reject) => { timer = setTimeout(() => reject(new Error('late')), wait) })
      const google = await Promise.race([connect(config), late]).finally(() => clearTimeout(timer))
      if (google.current()?.uid === account.uid) {
        const entry = await syncAccount({ storage, uid: account.uid, slot: await google.saveSlot(), choose })
        if (!entry || !createCheckpoints({ storage, navigate: () => {} }).importSave(entry)) return { guest: false, go: null }
        return { guest: false, go: continueURL(() => storage, url.origin + url.pathname) }
      }
      noteSignedOut(storage)
    } catch {
      return { guest: false, go: null } // offline: play what this browser has
    }
  }
  return { guest: true, go: startGuestVisit({ storage, session, href, shared }) }
}
