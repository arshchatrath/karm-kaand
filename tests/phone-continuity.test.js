import test from 'node:test'
import assert from 'node:assert/strict'
import { guardHandoffAvailable, guardMeetingUrl, loadGuardCall, rememberGuardCall } from '../src/story.js'
import { writeProgress } from '../src/stealth.js'

test('the guard handoff follows the saved house and junkyard completion flags', t => {
  const data = new Map()
  const storage = {
    getItem: key => data.get(key),
    setItem: (key, value) => data.set(key, value)
  }
  const original = Object.getOwnPropertyDescriptor(globalThis, 'localStorage')
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: storage })
  t.after(() => {
    if (original) Object.defineProperty(globalThis, 'localStorage', original)
    else delete globalThis.localStorage
  })

  assert.equal(guardHandoffAvailable(), false)
  const house = 'margin.mission.house'
  data.set(house, '{')
  assert.equal(guardHandoffAvailable(), false)
  writeProgress(storage, house, { progress: 4, checkpoint: 2 }, false)
  assert.equal(guardHandoffAvailable(), false)
  writeProgress(storage, house, { progress: 5, checkpoint: 2 }, true)
  assert.equal(guardHandoffAvailable(), true)

  const junkyard = 'margin.mission.junkyard'
  writeProgress(storage, junkyard, { progress: 1, checkpoint: 0 }, false)
  assert.equal(guardHandoffAvailable(), true)
  writeProgress(storage, junkyard, { progress: 3, checkpoint: 0 }, true)
  assert.equal(guardHandoffAvailable(), false)

  Object.defineProperty(globalThis, 'localStorage', {
    configurable: true,
    get() { throw new Error('Storage denied') }
  })
  assert.equal(guardHandoffAvailable(), false)
})

test('the phone can only take the player to the junkyard from the street during the handoff', () => {
  const houseDone = name => name === 'house'
  const street = new URL('file:///game/index.html?scene=street&via=house:0&meet=ira&quality=base')

  assert.equal(guardMeetingUrl(street, () => false), null)
  assert.equal(guardMeetingUrl(street, () => true), null)
  for (const scene of ['classroom', 'rooftop', 'house', 'junkyard', 'office', 'site', 'unknown']) {
    const from = new URL('file:///game/index.html?scene=' + scene)
    assert.equal(guardMeetingUrl(from, houseDone), null, scene)
  }
  const destination = guardMeetingUrl(street, houseDone)
  assert.equal(destination.href, 'file:///game/index.html?scene=junkyard&quality=base')
  assert.equal(street.searchParams.get('scene'), 'street')
})

test('the versioned call marker survives a reload and tolerates unavailable storage', () => {
  let value
  const storage = { getItem: () => value, setItem: (_key, saved) => { value = saved } }
  assert.equal(loadGuardCall(storage), false)
  assert.equal(rememberGuardCall(storage), true)
  assert.equal(loadGuardCall(storage), true)
  value = '{"v":0}'
  assert.equal(loadGuardCall(storage), false)
  assert.equal(loadGuardCall(null), false)
  assert.equal(rememberGuardCall(null), false)
})
