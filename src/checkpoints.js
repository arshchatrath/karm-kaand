import { travelURL } from './city-route.js'
import { epilogue } from './epilogue.js'
import { LIFE_KEY } from './interact.js'
import { OLD_SITE_KEY, SITE_KEY, relocateSiteProgress } from './site-save.js'

// Only story progress travels with a save. Preferences and account data stay on the device.
export const HISTORY = 'karm-kaand:checkpoints'
const story = 'karm-kaand:story', ira = 'karm-kaand:ira', call = 'karm-kaand:guard-call'
const journey = 'karm-kaand:journey', exam = 'karm-kaand:exam-morning'
const totals = { house: 5, site: 3, office: 6 }
const missions = Object.keys(totals).map(s => 'margin.mission.' + s)
const keys = [story, ira, call, journey, exam, ...missions, OLD_SITE_KEY]
export const STORY_KEYS = keys
const places = {
  classroom: 'Morning batch', street: 'Coaching street', rooftop: 'On the rooftop',
  house: 'Ira’s house', site: 'Bajrangi den', junkyard: 'The guard', office: 'Exam office',
  basti: 'Kabir’s room', 'basti-night': 'Study night', hall: 'Exam morning',
  road:'Station Road', platform:'Railway platform', studio:'News studio'
}
const bounded = (n, max, min = 0) => Number.isInteger(n) && n >= min && n <= max
const parse = text => { try { return JSON.parse(text) } catch { return null } }
function valid(key, data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) return false
  if (missions.includes(key) || key === OLD_SITE_KEY) {
    const place = key.slice('margin.mission.'.length)
    const max = key === OLD_SITE_KEY ? 3 : totals[place]
    const end = data.done === true && (data.progress === max ||
      place === 'house' && data.progress === 3 || place === 'office' && data.progress === 4)
    return data.version === 1 && bounded(data.progress, max) && bounded(data.checkpoint, 2, -1)
      && (data.done === undefined || typeof data.done === 'boolean') && (data.done ? end : data.progress < max)
      && (data.zip === undefined || (key === SITE_KEY && data.done && ['open', 'closed'].includes(data.zip)))
  }
  if (data.v !== 1) return false
  if (key === story) return ['truth', 'lie', 'draft', null].includes(data.choice)
  if (key === ira) return ['met', 'roof'].includes(data.stage)
  if (key === call) return true
  if (key === journey) return ['deal','job','dream','packed','visited','micOffer'].every(k => data[k] === undefined || typeof data[k] === 'boolean') &&
    (data.zip === undefined || ['open','closed'].includes(data.zip))
  return key === exam && !!data.steps && typeof data.steps === 'object' && !Array.isArray(data.steps) &&
    Object.entries(data.steps).every(([k, n]) => bounded(n, k === 'hall' ? 8 : k === 'basti-night' ? 11 : epilogue[k]?.lines?.length ?? -1))
}

export function validCheckpoint(entry) {
  return [1, 2].includes(entry?.v) && typeof entry.scene === 'string' && Object.hasOwn(places, entry.scene) &&
    (entry.meet === undefined || (entry.meet === true && ['street','rooftop'].includes(entry.scene))) &&
    (entry.fromRoad === undefined || entry.fromRoad === true) &&
    // Both optional: classroom A and the ground floor are saved as no field at all.
    (entry.room === undefined || (entry.room === 'B' && entry.scene === 'classroom')) &&
    (entry.floor === undefined || (entry.scene === 'street' && Array.isArray(entry.pose) && bounded(entry.floor, 10, 1))) &&
    typeof entry.id === 'string' && /^[a-z0-9-]{1,80}$/.test(entry.id) &&
    typeof entry.label === 'string' && entry.label.length <= 100 &&
    bounded(entry.at, 8640000000000000) && typeof entry.manual === 'boolean' &&
    (entry.pose == null || (Array.isArray(entry.pose) && entry.pose.length === 4 && entry.pose.every(Number.isFinite))) &&
    entry.data && typeof entry.data === 'object' && !Array.isArray(entry.data) &&
    Object.entries(entry.data).every(([key, value]) => keys.includes(key) && valid(key, value))
}

function relocate(entry) {
  if (entry.v === 2) return entry
  const { [OLD_SITE_KEY]: legacy, ...data } = entry.data
  if (legacy && !data[SITE_KEY]) data[SITE_KEY] = relocateSiteProgress(legacy)
  const scene = { site: 'junkyard', junkyard: 'site' }[entry.scene] ?? entry.scene
  return { ...entry, v: 2, data, scene, ...(scene !== entry.scene && { pose: null, label: places[scene] }) }
}

function describe(scene, key, data) {
  const value = data[key]
  if (key === story) return value.choice ? 'Manu · Mock result' : 'Morning batch'
  if (key === ira) return value.stage === 'met' ? 'Chai with Ira' : 'Sunday invitation'
  if (key === call) return 'The guard’s call'
  if (key === journey) return value.deal ? 'The guard’s plan' : value.packed && !value.visited ? 'Mock paper aur red pen' : 'The guard’s offer'
  if (key === exam) return places[scene] + ' · ' + value.steps[scene]
  if (missions.includes(key)) return places[key.slice('margin.mission.'.length)] + (value.done ? ' · Complete' :
    ' · ' + value.progress + '/' + totals[scene] + (value.checkpoint < 0 ? '' : ' · Point ' + (value.checkpoint + 1)))
  return places[scene]
}

export function createCheckpoints({storage, scene: pickScene, pose = () => null, navigate, meeting = false, fromRoad = false, room = null, floor = () => 0, onCheckpoint, onRecord}) {
  let leaving = false
  function list() {
    try {
      const log = parse(storage.getItem(HISTORY))
      return log?.v === 1 && Array.isArray(log.entries) ? log.entries.filter(validCheckpoint).map(relocate) : []
    } catch { return [] }
  }
  function record(entries) {
    let manual = 0, auto = 0
    const keep = entries.filter(item => item.manual ? ++manual <= 8 : ++auto <= 48)
    storage.setItem(HISTORY, JSON.stringify({v:1, entries:keep}))
    try { onRecord?.(keep[0]) } catch { /* The save is already safe. */ }
  }
  function capture(manual = false, key = '') {
    if (leaving) return false
    const scene = typeof pickScene === 'function' ? pickScene() : pickScene
    try {
      const data = {}
      for (const field of keys) {
        const value = parse(storage.getItem(field))
        if (valid(field, value)) data[field] = value
      }
      if (!data[SITE_KEY] && data[OLD_SITE_KEY]) data[SITE_KEY] = relocateSiteProgress(data[OLD_SITE_KEY])
      delete data[OLD_SITE_KEY]
      if (key && !data[key]) return false
      const history = list()
      // Opening the game at the default classroom must never displace Continue.
      if (!manual && !key && history.length && (scene === 'classroom' ||
        (history[0].scene === scene && !!history[0].fromRoad === fromRoad &&
         !!history[0].meet === meeting && JSON.stringify(history[0].data) === JSON.stringify(data)))) return true
      const at = Date.now()
      const id = at.toString(36) + '-' + Math.random().toString(36).slice(2)
      const entry = { v:2, id, at, scene, data, manual, label:describe(scene,key,data) }
      if (fromRoad) entry.fromRoad = true
      if (room === 'B') {
        entry.room = room
        // Both rooms are the 'classroom' scene, so the label says which one; progress stays after it.
        entry.label = 'Room B · Evening batch' + (entry.label === places.classroom ? '' : ' · ' + entry.label)
      }
      if (meeting && key !== ira && ['street','rooftop'].includes(scene)) entry.meet = true
      if ((!entry.meet || manual) && key !== ira) entry.pose = pose()
      if (entry.pose && floor()) entry.floor = floor()
      if (!validCheckpoint(entry)) return false
      record([entry, ...history])
      // Only announce an earned milestone after the history write succeeds.
      // A changing dialogue line or simply opening a room is not a milestone.
      if (missions.includes(key) || key === journey || key === ira ||
          (key === exam && data[key].steps[scene] === (scene === 'hall' ? 8 : 11))) {
        try { onCheckpoint?.(entry.label) } catch { /* The save is already safe. */ }
      }
      return true
    } catch { return false }
  }
  // Restore all fields together, rolling back writes if the device runs out of storage.
  function apply(entry) {
    const prior = new Map()
    if (leaving || !validCheckpoint(entry)) return false
    entry = relocate(entry)
    try {
      for (const key of [...keys, HISTORY]) prior.set(key, storage.getItem(key))
      for (const key of keys) {
        if (Object.hasOwn(entry.data,key)) storage.setItem(key,JSON.stringify(entry.data[key]))
        else storage.removeItem(key)
      }
      record([entry,...list().filter(item => item.id !== entry.id)])
      leaving = true
      navigate(entry)
      return true
    } catch {
      leaving = false
      for (const [key, value] of prior) {
        try { if (value === null) storage.removeItem(key); else storage.setItem(key,value) } catch {}
      }
      return false
    }
  }
  return {
    list, arrive: () => capture(), save: () => capture(true),
    restore: id => apply(list().find(entry => entry.id === id)),
    importSave: apply,
    /** Adds another device's or the account's checkpoints behind this one's, without loading any. */
    merge(entries) {
      const history = list(), have = new Set(history.map(item => item.id))
      record([...history, ...entries.filter(item => validCheckpoint(item) && !have.has(item.id) && have.add(item.id))])
    },
    newGame() {
      const started = apply({v:2,id:'new-' + Date.now(),at:Date.now(),manual:false,
        scene:'classroom',label:'New game',data:{}})
      if (started) try { storage.removeItem(LIFE_KEY) } catch {} // doors, switches and small talk start over too
      return started
    },
    storage: {
      getItem: key => storage.getItem(key),
      setItem(key, text) {
        const changed = storage.getItem(key) !== text
        storage.setItem(key, text)
        if (changed && keys.includes(key)) capture(false,key)
      }
    }
  }
}

/** A story that has just begun, so it opens on the dream. */
export const isNewGame = id => /^new-/.test(id ?? '')

/** Where opening the game should carry on from: the newest save, or null for a new player. */
export function continueURL(getStorage, href) {
  try {
    const [last] = createCheckpoints({ storage: getStorage() }).list()
    if (!last) return null
    const url = new URL(travelURL(href, last.scene, last.meet === true))
    if (last.room === 'B') url.searchParams.set('via', 'street:6') // the door to the evening room
    url.searchParams.set('resume', last.id)
    return url.href
  } catch { return null } // blocked or broken storage plays as a new game
}
