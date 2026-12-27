import test from 'node:test'
import assert from 'node:assert/strict'
import { CHOICES, STORAGE_KEY, loadChoice, saveChoice } from '../src/story.js'

const store = (value = null) => ({ getItem: () => value, setItem (k, v) { assert.equal(k, STORAGE_KEY); value = v } })

test('choices persist and replay clears them', () => {
  const s = store()
  assert.equal(loadChoice(s), null)
  for (const choice of ['truth', 'lie', null]) {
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
  assert.equal(saveChoice(blocked, 'truth'), false)
  assert.equal(loadChoice(null), null)
})

test('the two answers get different replies and aura', () => {
  assert.notEqual(CHOICES.truth.reply, CHOICES.lie.reply)
  assert.notEqual(CHOICES.truth.aura, CHOICES.lie.aura)
})
