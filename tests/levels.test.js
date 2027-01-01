import assert from 'node:assert/strict'
import { register } from 'node:module'
import test from 'node:test'
import { HISTORY, validCheckpoint } from '../src/checkpoints.js'
import { chapterAccess, cityRoute, loadJourney } from '../src/city-route.js'
import { createLevelSession, currentLevel, levels, levelsEnabled } from '../src/levels.js'
import { missionDone } from '../src/place.js'
import { iraDestination, loadChoice, loadGuardCall } from '../src/story.js'

// Let Node load the same exam state reader that the game uses.
register('data:text/javascript,' + encodeURIComponent(`export const load = (url, context, next) =>
  url.endsWith('.css') ? { format: 'module', source: '', shortCircuit: true } : next(url, context)`))
const { loadStep, scripts } = await import('../src/exam-morning.js')

const backupKey = 'karm-kaand:level-backup'
const story = 'karm-kaand:story'
const href = 'game://margin/index.html?scene=street&levels=1&quality=base&via=house%3A0&resume=prior&stairs=1'

function store(save = {}) {
  const data = new Map(Object.entries(save))
  return {
    data,
    getItem: key => data.get(key) ?? null,
    setItem: (key, value) => data.set(key, value),
    removeItem: key => data.delete(key)
  }
}

test('each level uses a valid starting save and the production chapter gates admit it', t => {
  const done = new Set(['house', 'site', 'office'])
  const sceneIds = [...new Set(levels.map(level => level.scene))].sort()
  const places = cityRoute('street', {}, id => done.has(id)).destinations.map(place => place.id)
  assert.ok(sceneIds.every(id => places.includes(id)), sceneIds.join())
  assert.equal(levels.length, 12)
  assert.equal(new Set(levels.map(level => level.id)).size, levels.length)
  const previous = Object.getOwnPropertyDescriptor(globalThis, 'localStorage')
  t.after(() => {
    if (previous) Object.defineProperty(globalThis, 'localStorage', previous)
    else delete globalThis.localStorage
  })
  for (const entry of levels) {
    const storage = store(entry.save)
    Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: storage })
    const state = {
      ...loadJourney(storage),
      studied: loadStep(storage, 'basti-night') === scripts['basti-night'].lines.length,
      examOver: loadStep(storage, 'hall') === scripts.hall.lines.length,
      choice: loadChoice(storage),
      ira: iraDestination(storage).scene,
      guardCalled: loadGuardCall(storage),
      oneWorld: true
    }
    const data = Object.fromEntries(Object.entries(entry.save).map(([key, value]) => [key, JSON.parse(value)]))
    assert.ok(validCheckpoint({ v: 1, scene: entry.scene, id: entry.id, label: entry.label, at: 0, manual: false, data }), entry.id)
    assert.equal(chapterAccess(state, missionDone)[entry.scene], true, entry.id)
    assert.equal(storage.getItem('margin.mission.' + entry.scene), null, entry.id)
    if (entry.scene === 'street') assert.equal(entry.meeting, entry.id === 'first-date')
    if (entry.meeting || entry.scene === 'rooftop') assert.equal(state.ira, entry.scene)
    if (entry.scene === 'junkyard') {
      assert.equal(state.guardCalled, true)
      assert.equal(state.deal, false)
      assert.equal(missionDone('site'), entry.id === 'guard-second')
    }
    if (entry.scene === 'basti-night' || entry.scene === 'hall') assert.equal(loadStep(storage, entry.scene), 0)
  }
})

test('two jumps across reloads restore byte-identical story keys and resume address', () => {
  const original = { [story]: '{ "v": 1, "choice": "lie" }', [HISTORY]: '{bad old log',
    'margin.mission.house': '{"version":1,"progress":2,"checkpoint":1}', 'margin.sound': 'off' }
  const storage = store(original)
  let address = href
  const session = () => createLevelSession({ storage, href: address, navigate: url => { address = url } })
  assert.equal(session().hasBackup(), false)
  assert.equal(session().jump('first-date'), true)
  assert.equal(address, 'game://margin/index.html?scene=street&levels=1&quality=base&meet=ira&level=first-date')
  assert.equal(storage.getItem(HISTORY), null)
  assert.equal(storage.getItem('margin.mission.house'), null)
  assert.equal(currentLevel(address, { scene: 'street', meeting: false }).id, 'first-date')
  const backup = storage.getItem(backupKey)
  storage.setItem(HISTORY, '{"v":1,"entries":[]}')
  storage.setItem('margin.mission.house', '{"version":1,"done":true}')
  assert.equal(session().jump('guard-second'), true)
  assert.equal(storage.getItem(backupKey), backup)
  assert.equal(session().restore(), true)
  assert.equal(address, href + '&levels-return=1')
  assert.deepEqual(Object.fromEntries(storage.data), original)
  assert.equal(session().hasBackup(), false)
})

test('blocked or corrupt storage stops a jump before touching story progress', () => {
  const storage = store({ [backupKey]: '{broken', [story]: 'original' })
  const navigate = () => assert.fail('unexpected navigation')
  const session = createLevelSession({ storage, href, navigate })
  assert.equal(session.jump('house'), false)
  assert.equal(session.restore(), false)
  assert.deepEqual(Object.fromEntries(storage.data), { [backupKey]: '{broken', [story]: 'original' })
  const blocked = createLevelSession({ href, navigate })
  assert.equal(blocked.hasBackup(), false)
  assert.equal(blocked.jump('house'), false)
  assert.equal(blocked.restore(), false)
})

test('a demo opened at the root can keep using an older backup from index.html', () => {
  const legacyHref = 'http://localhost:4173/index.html?levels=1'
  const storage = store({
    [backupKey]: JSON.stringify({ v: 1, href: legacyHref, save: {
      [story]: 'original choice',
      'karm-kaand:ira': null,
      'karm-kaand:guard-call': null,
      'karm-kaand:journey': null,
      'margin.mission.house': null,
      'margin.mission.office': null,
      'karm-kaand:exam-morning': null,
      [HISTORY]: null
    } }),
    'margin.mission.junkyard': 'original yard progress'
  })
  let address = 'http://localhost:4173/?levels=1&scene=street'
  const session = () => createLevelSession({ storage, href: address, navigate: url => { address = url } })
  assert.equal(session().jump('guard-second'), true)
  assert.equal(new URL(address).searchParams.get('scene'), 'junkyard')
  assert.equal(storage.getItem('margin.mission.junkyard'), null)
  assert.equal(session().restore(), true)
  assert.equal(address, legacyHref + '&levels-return=1')
  assert.equal(storage.getItem(story), 'original choice')
  assert.equal(storage.getItem('margin.mission.junkyard'), 'original yard progress')
  assert.equal(storage.getItem('margin.mission.site'), null)
  assert.equal(session().hasBackup(), false)
})

test('a partial write rolls back before leaving and preserves the original backup', () => {
  const storage = store({ [story]: 'original', [HISTORY]: 'original history' })
  const setItem = storage.setItem
  storage.setItem = (key, value) => {
    if (key === 'karm-kaand:ira') throw new Error('full')
    setItem(key, value)
  }
  let address = href
  const session = createLevelSession({ storage, href, navigate: url => { address = url } })
  assert.equal(session.jump('house'), false)
  assert.equal(address, href)
  assert.equal(storage.getItem(story), 'original')
  assert.equal(storage.getItem(HISTORY), 'original history')
  assert.equal(session.hasBackup(), true)
  assert.equal(session.restore(), true)
  assert.equal(address, href + '&levels-return=1')
})

test('the picker requires dev mode or an explicit query flag', () => {
  for (const query of ['', 'levels=0', 'level=classroom']) {
    assert.equal(levelsEnabled(new URLSearchParams(query), false), false)
    assert.equal(levelsEnabled(new URLSearchParams(query), true), true)
  }
  assert.equal(levelsEnabled(new URLSearchParams('levels=1'), false), true)
})

test('the pause menu can replay the night approach with the mic mission unstarted', () => {
  const entry = levels.find(level => level.id === 'house-night')
  assert.equal(entry?.scene, 'house')
  const storage = store(entry.save)
  assert.equal(loadJourney(storage).job, true)
  assert.equal(loadJourney(storage).visited, true)
  assert.equal(loadJourney(storage).micOffer, true)
  assert.equal(storage.getItem('margin.mission.house'), null)
})
