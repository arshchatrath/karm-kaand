import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { afterDream } from '../src/city-route.js'
import { continueURL, createCheckpoints, validCheckpoint } from '../src/checkpoints.js'
import { smileShape } from '../src/face-motion.js'
import { HINGE } from '../src/story.js'

const captions = JSON.parse(readFileSync(new URL('../src/voiced-lines.json', import.meta.url)))
const read = file => readFileSync(new URL('../src/' + file, import.meta.url), 'utf8')

test('the dream ends on the street in front of the PG, not in the classroom', () => {
  const url = new URL(afterDream('game://margin/index.html?level=dream'))
  assert.equal(url.searchParams.get('scene'), 'street')
  assert.equal(url.searchParams.has('level'), false)
})

test('Hinge alternates and Kabir writes first', () => {
  assert.deepEqual(HINGE.map(([who]) => who), ['Kabir', 'Ira', 'Kabir', 'Ira'])
})

test('every dream and date line in the code has a voiced line', () => {
  for (const [file, prefix, least] of [['dream.js', 'D', 7], ['ira-meet.js', 'C', 40]]) {
    const ids = [...new Set(read(file).match(new RegExp(`'${prefix}\\d{3}[a-z]?'`, 'g')).map(id => id.slice(1, -1)))]
    assert.ok(ids.length >= least, file)
    for (const id of ids) assert.ok(captions[id]?.text, id)
  }
})

test('the smile lifts both corners alike and leaves the rest of the head alone', () => {
  const head = [.027, 1.655, -.156, -.027, 1.655, -.156, 0, 1.8, -.15, 0, 1.655, .05]
  const smile = smileShape(head)
  assert.ok(smile[1] > head[1] + .005)
  assert.ok(Math.abs(smile[0] + smile[3]) < 1e-6)
  assert.deepEqual([...smile.slice(6)], [...Float32Array.from(head.slice(6))])
})

test('a save made after the dream is valid, and opening the game carries on from the newest one', () => {
  const kept = new Map(), storage = { getItem: key => kept.get(key) ?? null, setItem: (key, value) => kept.set(key, value), removeItem: key => kept.delete(key) }
  assert.equal(continueURL(() => storage, 'https://kaand.live/play/'), null)
  assert.equal(continueURL(() => { throw new Error('blocked') }, 'https://kaand.live/play/'), null)
  storage.setItem('karm-kaand:story', JSON.stringify({ v: 1, choice: 'draft' }))
  createCheckpoints({ storage, scene: 'street', pose: () => [1, 2, 0, 0], navigate() {} }).save()
  const [saved] = createCheckpoints({ storage }).list()
  assert.ok(validCheckpoint(saved))
  assert.equal(saved.data['karm-kaand:story'].choice ?? JSON.parse(saved.data['karm-kaand:story']).choice, 'draft')
  const url = new URL(continueURL(() => storage, 'https://kaand.live/play/'))
  assert.deepEqual([url.pathname, url.searchParams.get('scene'), url.searchParams.get('resume')], ['/play/', 'street', saved.id])
})
