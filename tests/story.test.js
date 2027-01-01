import test from 'node:test'
import assert from 'node:assert/strict'
import { STORAGE_KEY, loadChoice, saveChoice, iraDestination, rememberMeeting, canLeaveForIra } from '../src/story.js'

test('a first date leads to the rooftop, then the house, with Manu’s text left unanswered', () => {
  const data = new Map()
  const s = { getItem: k => data.get(k), setItem: (k, v) => data.set(k, v) }
  saveChoice(s, 'draft')
  assert.equal(iraDestination(s).scene, 'street')
  rememberMeeting(s, 'street')
  assert.equal(iraDestination(s).scene, 'rooftop')
  rememberMeeting(s, 'rooftop')
  rememberMeeting(s, 'street')
  assert.equal(iraDestination(s).scene, 'house')
  assert.equal(loadChoice(s), 'draft')
  for (const scene of ['house', 'office', 'junkyard']) {
    assert.equal(canLeaveForIra(new URL('https://game.invalid/?scene=' + scene)), false)
  }
})

test('unavailable or obsolete meeting saves allow a fresh start', () => {
  for (const s of [null, { getItem: () => '{' }, { getItem: () => '{"v":0,"stage":"roof"}' }]) {
    assert.equal(iraDestination(s).scene, 'street')
    assert.equal(rememberMeeting(s, 'street'), false)
  }
})

const store = (value = null) => ({ getItem: () => value, setItem (k, v) { assert.equal(k, STORAGE_KEY); value = v } })

test('the unsent draft persists, and old truth or lie saves read as the draft', () => {
  assert.equal(loadChoice(store('{"v":1,"choice":"truth"}')), 'draft')
  assert.equal(loadChoice(store('{"v":1,"choice":"lie"}')), 'draft')
  assert.equal(saveChoice(store(), 'truth'), false)
  const s = store()
  assert.equal(loadChoice(s), null)
  for (const choice of ['draft', null]) {
    assert.equal(saveChoice(s, choice), true)
    assert.equal(loadChoice(s), choice)
  }
})

test('rejects corrupt, stale-version and unknown saves', () => {
  for (const raw of ['{', 'null', '"truth"', '{"v":2,"choice":"truth"}', '{"v":1,"choice":"toString"}', '{"v":1,"choice":["lie"]}'])
    assert.equal(loadChoice(store(raw)), null, raw)
  assert.equal(saveChoice(store(), 'cheat'), false)
})

test('blocked storage does not throw', () => {
  const blocked = { getItem () { throw new Error('denied') }, setItem () { throw new Error('denied') } }
  assert.equal(loadChoice(blocked), null)
  assert.equal(saveChoice(blocked, 'draft'), false)
  assert.equal(loadChoice(null), null)
})
