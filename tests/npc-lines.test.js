import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import test from 'node:test'
import { casts } from '../src/cast.js'
import { bedFor } from '../src/city-ambience.js'
import { cueForCaption } from '../src/dialogue.js'
import { doorTalk, exchangesFor, guardChatter, npcStage } from '../src/npc-lines.js'

const people = JSON.parse(readFileSync(new URL('../src/npc-lines.json', import.meta.url)))

test('everyone who can be talked to has their own lines, each with a named speaker', () => {
  for (const [place, parts] of Object.entries(casts)) parts.forEach((part, i) => {
    if (part.talk !== false) assert.ok(people[place + ':' + i], `${place}:${i} has nothing to say`)
  })
  for (const [id, { stages }] of Object.entries(people)) for (const [stage, talks] of Object.entries(stages)) {
    assert.ok(talks.length, id + ' ' + stage)
    for (const line of talks.flat()) assert.ok(line.length === 2 && line.every(Boolean), `${id} ${stage} ${line}`)
  }
})

test('all NPC exchanges, door replies and guard chatter have playable local cues', () => {
  for (const { stages } of Object.values(people)) {
    for (const [speaker, text] of Object.values(stages).flat(2)) {
      const cue = cueForCaption(`${speaker} · ${text}`)
      assert.ok(cue && existsSync(new URL(`../public/dialogue/${cue}.ogg`, import.meta.url)), `${speaker}: ${text}`)
    }
  }
})

test('the walker is Saxena uncle, not the chai seller', () => {
  assert.match(people['street:6'].prompt, /Saxena/)
  assert.ok(exchangesFor('street:6', '1').flat().every(([who]) => ['Saxena', 'Kabir'].includes(who)))
})

test('nobody gives the ending away', () => {
  for (const [id, { stages }] of Object.entries(people)) for (const [stage, talks] of Object.entries(stages)) {
    if (!stage.endsWith('results')) assert.doesNotMatch(talks.flat().map(line => line[1]).join(' '), /\bleak\b|AIR 1/i, id + ' ' + stage)
  }
})

test('the stage follows the story and never runs ahead of it', () => {
  assert.equal(npcStage({ chapter: 1, ira: 'street' }), '1')
  assert.equal(npcStage({ chapter: 2, ira: 'rooftop' }), '2 sat')
  assert.equal(npcStage({ chapter: 2, ira: 'house' }), '2 sun')
  assert.equal(npcStage({ chapter: 5 }), '5 night')
  assert.equal(npcStage({ chapter: 5, studied: true, examOver: true, endBeat: 'news' }), null)
  assert.equal(npcStage({ chapter: 5, studied: true, examOver: true, endBeat: 'complete' }), '5 results')
  assert.deepEqual(exchangesFor('junkyard:0', '2 sun'), [])
  assert.deepEqual(exchangesFor('junkyard:0', '5 exam'), people['junkyard:0'].stages['5 night'])
  assert.deepEqual(exchangesFor('street:3', '2 sun'), people['street:3'].stages['2 sun'])
  assert.equal(exchangesFor('street:0', '2 sun').length, 2)
  assert.deepEqual(exchangesFor('street:0', '2 sat'), people['street:0'].stages['2'])
})

test('each door answers for itself, and differently at night', () => {
  assert.notDeepEqual(doorTalk('east-tin', 1, '1'), doorTalk('east-tin', 1, '4'))
  assert.deepEqual(doorTalk('east-tin', 2, '4'), doorTalk('east-tin', 2, '1'))
  assert.equal(doorTalk('east-tin', 4, '1').length, 1)
})

test('guards chat, react and never talk over the story', () => {
  const state = { guards: [0, 1, 2, 3].map(() => ({ suspicion: 0 })), line: '' }
  const heard = new Set()
  const run = seconds => { for (let t = 0; t < seconds; t += .1) { state.line = ''; guardChatter(state, .1, 'office'); if (state.line) heard.add(state.line) } }
  run(25)
  assert.ok([...heard].some(line => line.startsWith('Bhola · Kal exam hai')))
  heard.clear()
  state.guards[1].suspicion = .5
  run(1)
  assert.deepEqual([...heard].map(line => line.split(' · ')[0]), ['Dilip'])
  state.line = 'Register · M. Rao'
  guardChatter(state, .1, 'office')
  assert.equal(state.line, 'Register · M. Rao')
  state.caught = true
  state.line = ''
  guardChatter(state, 0, 'office')
  assert.ok(state.line)
})

test('every place has a bed', () => {
  assert.equal(bedFor('street'), 'street')
  assert.equal(bedFor('basti', { night: true }), 'night')
  assert.equal(bedFor('street', { floor: 2 }), 'fan')
  assert.equal(bedFor('street', { floor: 9, roof: true }), 'wind')
  for (const place of Object.keys(casts)) assert.ok(bedFor(place))
})
