import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { chooseMove } from '../src/player.js'

const file = process.env.MOVES_FILE ?? new URL('../public/people/kabir.babylon', import.meta.url)
const [skeleton] = JSON.parse(await readFile(file, 'utf8')).skeletons
const { moves } = skeleton.metadata

test('each way of moving has its own clip at a natural speed', () => {
  const names = skeleton.ranges.map(range => range.name)
  const cases = [
    [{ speed:0 }, 'stand'], [{ speed:1.15, crouch:.55 }, 'stroll'], [{ speed:2.6 }, 'jog'],
    [{ speed:0, crouch:1 }, 'crouch'], [{ speed:.82, crouch:1 }, 'sneak'], [{ speed:2.6, kind:'jump' }, 'jump'],
  ]
  for (const [motion, clip] of cases) {
    const move = chooseMove(motion, moves)
    assert.equal(move.clip, clip)
    assert.ok(names.includes(clip), clip)
    if (moves[clip]) assert.ok(Math.abs(move.rate * moves[clip] - motion.speed) < .01, clip + ' feet slide')
  }
})

test('the gait does not flicker around the change from walk to jog', () => {
  assert.equal(chooseMove({ speed:1.45 }, moves, 'jog').clip, 'jog')
  assert.equal(chooseMove({ speed:1.45 }, moves, 'stroll').clip, 'stroll')
})

test('loops close without a jump', () => {
  for (const { name, from, to } of skeleton.ranges.filter(range => range.name in moves || range.name === 'stand')) {
    for (const bone of skeleton.bones) {
      const at = frame => bone.animation.keys.findLast(key => key.frame <= frame).values
      at(from).forEach((value, i) => assert.ok(Math.abs(value - at(to)[i]) < .001, name + ' ' + bone.name))
    }
  }
})

test('sprints when fast enough and pushes while the cart is ahead', () => {
  const moves = { stroll: 1.08, jog: 2.33, sneak: .79, sprint: 5.5, push: 2.3 }
  assert.equal(chooseMove({ speed: 4.4 }, moves, 'jog').clip, 'sprint')
  assert.equal(chooseMove({ speed: 3.2 }, moves, 'sprint').clip, 'sprint')
  assert.equal(chooseMove({ speed: 2.6 }, moves, 'jog').clip, 'jog')
  assert.equal(chooseMove({ speed: 2.6, push: true }, moves, 'jog').clip, 'push')
  assert.equal(chooseMove({ speed: 0, push: true }, moves, 'push').clip, 'stand')
})
