import test from 'node:test'
import assert from 'node:assert/strict'
import { characters, groups } from '../src/characters.js'
import { readFile } from 'node:fs/promises'
import { fitRadius, movesOf, showFor } from '../src/cast-menu.js'

test('the character roster has unique display names, uses each group and has valid quality values', () => {
  assert.equal(new Set(characters.map(({ name }) => name)).size, characters.length)
  assert.deepEqual(new Set(characters.map(({ group }) => group)), new Set(groups))
  for (const { name, holds } of characters) assert.ok(['close', 'talk', 'street'].includes(holds), name)
})

test('framing fits height in a wide stage and width in a narrow stage', () => {
  const fov = Math.PI / 2
  assert.ok(Math.abs(fitRadius(2, 1, .4, 2, fov) - 1.2) < 1e-10)
  assert.ok(Math.abs(fitRadius(2, 1, .4, .25, fov) - 2.2) < 1e-10)
})

test('the studio lists every move Kabir has, each with a proper name', async () => {
  const [{ ranges }] = JSON.parse(await readFile(new URL('../public/people/kabir.babylon', import.meta.url), 'utf8')).skeletons
  const moves = movesOf(ranges)
  assert.equal(moves.length, ranges.length)
  assert.ok(moves.length >= 26)
  assert.equal(moves[0][0], 'idle')
  for (const [clip, label] of moves) assert.notEqual(clip, label)
  assert.equal(showFor({ from: 0, to: 10 }), 2.5)
  assert.equal(showFor({ from: 10, to: 160 }), 5)
})
