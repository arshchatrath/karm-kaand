import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import * as scenes from '../src/story-scenes.js'

// story-sets.js needs the browser's texture canvas to run, so its beats are read as text.
const source = readFileSync(new URL('../src/story-sets.js', import.meta.url), 'utf8')
const part = name => {
  const from = source.search(new RegExp(`const ${name} = \\{`))
  const next = ['houseVisit', 'offer', 'handoff', 'newDeal', 'mapTalk', 'fall'].map(other => source.search(new RegExp(`const ${other} = \\{`))).filter(at => at > from)
  return source.slice(from, next.length ? Math.min(...next) : undefined)
}
const spoken = name => [...part(name).matchAll(/cue: '(\w+)'/g)].map(match => match[1])

test('the filmed scenes say every line of the script, in order', () => {
  for (const name of ['houseVisit', 'offer', 'newDeal', 'mapTalk']) assert.deepEqual(spoken(name), scenes[name], name)
  assert.deepEqual(spoken('handoff'), [...scenes.handoff, ...scenes.bagVoice])
  assert.deepEqual(spoken('fall'), ['END005', 'END010', 'END020'])
})

test('every beat uses a camera its scene has', () => {
  for (const name of ['houseVisit', 'offer', 'handoff', 'newDeal', 'mapTalk', 'fall']) {
    const text = part(name)
    for (const [, shot] of text.matchAll(/shot: '(\w+)'/g)) assert.match(text, new RegExp(`(?:^\\s+|shots\\.)${shot}(?::| =) \\{ at:`, 'm'), `${name}: ${shot}`)
  }
})
