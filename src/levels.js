import { HISTORY } from './checkpoints.js'
import { travelURL, webDemo } from './city-route.js'

// Starting saves from qa/demo.html, in the same story order.
const json = JSON.stringify
const done = progress => json({ version: 1, progress, checkpoint: -1, done: true })
const chose = { 'karm-kaand:story': json({ v: 1, choice: 'truth' }) }
const met = { ...chose, 'karm-kaand:ira': json({ v: 1, stage: 'met' }) }
const roof = { ...met, 'karm-kaand:ira': json({ v: 1, stage: 'roof' }) }
const trip = (job, more) => ({ 'karm-kaand:journey': json({ v: 1, visited: true, job, deal: false, ...more }) })
// After the Sunday visit come Shamsher's offer, the bag, and then the mic in Ira's house.
const called = { ...roof, ...trip(false), 'karm-kaand:guard-call': json({ v: 1 }) }
const job = { ...called, ...trip(true) }
const yard = { ...job, 'margin.mission.site': done(3) }
const deal = { ...yard, 'margin.mission.house': done(5), ...trip(true, { micOffer: true, deal: true }) }
const office = { ...deal, 'margin.mission.office': done(6) }
const studied = { ...office, 'karm-kaand:exam-morning': json({ v: 1, steps: { 'basti-night': 11 } }) }
const end = { ...office, 'karm-kaand:exam-morning': json({ v: 1, steps: { 'basti-night': 11, hall: 8 } }) }

export const levels = [
  [1, 'dream', 'Friday morning: the dream', {}, 'classroom'],
  [1, 'classroom', 'Classroom', {}, 'classroom'],
  [1, 'street', 'Coaching street', chose, 'street'],
  [1, 'first-date', 'First date', chose, 'street', true],
  [2, 'rooftop', 'Rooftop meeting', met, 'rooftop'],
  [2, 'basti', 'Basti Lane', roof, 'basti'],
  [2, 'house', 'Ira’s house: Sunday visit', roof, 'house'],
  [3, 'guard-first', 'The guard, first meeting', called, 'junkyard'],
  [3, 'site', 'Mission: Bajrangi den', job, 'site'],
  [3, 'guard-second', 'The guard, second meeting', yard, 'junkyard'],
  [4, 'house-night', 'Mission: Ira’s house at night', {
    ...roof, 'margin.mission.site': done(3), ...trip(true, { micOffer: true })
  }, 'house'],
  [5, 'office', 'Mission: Exam office', deal, 'office'],
  [5, 'basti-night', 'Study night', office, 'basti-night'],
  [5, 'hall', 'Exam morning', studied, 'hall'],
  [5, 'road', 'Station Road', end, 'road'],
  [5, 'platform', 'Railway platform', end, 'platform'],
  [5, 'studio', 'News studio', end, 'studio']
].map(([chapter, id, label, save, scene, meeting = false]) => ({ chapter, id, label, save, scene, meeting }))

const backupKey = 'karm-kaand:level-backup'
const keys = [...Object.keys(end), 'margin.mission.junkyard', HISTORY]
// Earlier versions omitted these mission keys from the story backup.
const legacyKeys = ['margin.mission.site', 'margin.mission.junkyard']
const entryPath = url => url.pathname.replace(/\/index\.html$/, '/')
const returnParam = 'levels-return'

// The desktop build also offers the chapter menu, so every chapter can be opened for review.
// ponytail: turn this off (drop `desktop`) before a public release.
export function levelsEnabled(params, dev = import.meta.env?.DEV === true,
  desktop = globalThis.location?.protocol === 'game:') {
  return !webDemo && (dev || desktop || params.get('levels') === '1')
}

// Arrival normally records a new checkpoint. Keep the restored history exact.
export function consumeStoryReturn(url) {
  if (!levelsEnabled(url.searchParams) || url.searchParams.get(returnParam) !== '1') return false
  url.searchParams.delete(returnParam)
  return true
}

export function currentLevel(href, { scene, meeting, afterSite }) {
  if (scene === 'junkyard') return levels.find(entry => entry.id === (afterSite ? 'guard-second' : 'guard-first'))
  const params = new URL(href).searchParams
  const selected = params.get('level')
  const direct = levels.find(entry => entry.id === selected && entry.scene === scene)
  if (direct && (scene !== 'street' || direct.meeting === (params.get('meet') === 'ira'))) return direct
  return levels.find(entry => entry.scene === scene && (scene !== 'street' || entry.meeting === meeting))
}

export function createLevelSession({ storage, href, navigate }) {
  const here = new URL(href)
  let leaving = false
  const capture = () => Object.fromEntries(keys.map(key => [key, storage.getItem(key)]))
  function apply(save, prior) {
    // Free space before writing, and leave unrelated preferences and accounts alone.
    for (const key of keys) if (save[key] == null && prior[key] !== null) storage.removeItem(key)
    for (const key of keys) if (save[key] != null && save[key] !== prior[key]) storage.setItem(key, save[key])
  }
  function backup() {
    const raw = storage.getItem(backupKey)
    if (raw === null) return null
    const data = JSON.parse(raw)
    if (data?.v !== 1 || typeof data.href !== 'string' ||
        !keys.every(key => data.save?.[key] === null || typeof data.save?.[key] === 'string' ||
          (data.save?.[key] === undefined && legacyKeys.includes(key)))) throw new Error('Invalid level backup')
    const url = new URL(data.href)
    if (url.protocol !== here.protocol || url.host !== here.host || entryPath(url) !== entryPath(here)) throw new Error('Invalid level return address')
    return data
  }
  function change(url, getSave, clearBackup = false) {
    if (leaving) return false
    let prior
    try {
      prior = capture()
      const save = getSave(prior)
      apply(save, prior)
      leaving = true
      navigate(url.href)
      if (clearBackup) {
        try { storage.removeItem(backupKey) } catch { /* The story is already restored. */ }
      }
      return true
    } catch {
      leaving = false
      // The backup was written before any story keys changed. Keep it on disk
      // if storage also stops accepting the rollback.
      try { if (prior) apply(prior, capture()) } catch {}
      return false
    }
  }
  return {
    hasBackup() {
      try { return storage.getItem(backupKey) !== null } catch { return false }
    },
    jump(id) {
      const entry = levels.find(level => level.id === id)
      if (!entry) return false
      const url = new URL(travelURL(href, entry.scene, entry.meeting))
      url.searchParams.delete('resume')
      url.searchParams.delete('stairs')
      if (id === 'house-night') url.searchParams.delete('world')
      url.searchParams.delete(returnParam)
      url.searchParams.set('level', id)
      return change(url, prior => {
        const saved = backup()
        if (!saved || legacyKeys.some(key => !Object.hasOwn(saved.save, key))) {
          storage.setItem(backupKey, json({ v: 1, href: saved?.href ?? href, save: { ...prior, ...saved?.save } }))
        }
        return entry.save
      })
    },
    restore() {
      try {
        const saved = backup()
        if (!saved) return false
        const url = new URL(saved.href)
        url.searchParams.set(returnParam, '1')
        return change(url, prior => ({ ...prior, ...saved.save }), true)
      } catch { return false }
    }
  }
}
