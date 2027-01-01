import { createHash } from 'node:crypto'
import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import { AIR, bakedShader, bumpPixels, noiseHeight, skyShader } from '../src/atmosphere.js'
import { places, readEffects, surfaceKinds, swayWeights } from '../src/place.js'

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8')

test('every effect a place asks for is well formed and names real parts', () => {
  for (const [name, { prefix, soon, effects }] of Object.entries(places)) {
    if (!effects) continue
    const parts = soon ? undefined : JSON.parse(read(`public/${prefix}.json`)).parts.map(part => part.name)
    assert.deepEqual(readEffects(effects, parts).bad, [], name)
  }
})

test('the scan tile pack matches the runtime material classes and layer layout', () => {
  const manifest = JSON.parse(read('src/detail/surface-tiles.json'))
  assert.deepEqual(manifest.sources.map(source => source.kind), surfaceKinds)
  const pack = readFileSync(new URL('../src/detail/surface-tiles.bin', import.meta.url))
  assert.equal(createHash('sha256').update(pack).digest('hex'), manifest.sha256)
  assert.equal(pack.length, (surfaceKinds.length + Math.ceil(surfaceKinds.length / 4)) * 256 * 256 * 4)
})

test('a place without effects loads as before', () => {
  assert.deepEqual(readEffects(undefined, ['ground']), { good: {}, bad: [] })
})

test('a bad effect is left out and the rest stay', () => {
  const base = places.street.effects
  const without = changes => readEffects({ ...base, ...changes }, ['ground', 'props', 'upper', 'rows', 'vehicles', 'shopfront'])
  for (const changes of [
    { sky: { mood: 'noon' } }, { sky: null }, { sun: { to: [0, 0, 0], colour: [1, 1, 1] } }, { haze: { ...base.haze, density: NaN } },
    { haze: { ...base.haze, extra: 1 } }, { water: { ...base.water, part: 'lake' } }, { water: { ...base.water, pools: [[0, 0, 0, 1]] } },
    { motes: [{ ...base.motes[0], count: 1e6 }] }, { motes: [] }, { sway: [{ ...base.sway[0], to: base.sway[0].from }] }, { sway: [null] },
    { surfaces: { ground: { ...base.surfaces.ground, kind: 'unknown' } } }, { surfaces: { moon: base.surfaces.ground } },
    { surfaces: null }, { bounce: [0, .2, 1] }, { bounce: [.2, .3] }, { look: { colour: 1 } }, { people: '1' }, { sparkle: 1 }, { constructor: {} }
  ]) {
    const { good, bad } = without(changes), [name] = Object.keys(changes)
    assert.deepEqual(bad, [name], JSON.stringify(changes))
    assert.equal(Object.hasOwn(good, name), false)
    assert.equal(good.people ?? 1.5, 1.5)
  }
  for (const effects of [null, [], 'all']) assert.deepEqual(readEffects(effects), { good: {}, bad: ['effects'] })
})

test('sway holds a line at its ends, a cloth at its top, and leaves the rest alone', () => {
  const zone = { from: [0, 0, 0], to: [10, 2, 1], amount: .1 }
  const at = (hold, ...p) => swayWeights(new Float32Array(p), [{ ...zone, hold }])[0]
  assert.ok(Math.abs(at('ends', 5, 1, .5) - .1) < 1e-6)
  assert.ok(at('ends', 0, 1, .5) < 1e-6 && at('ends', 10, 1, .5) < 1e-6)
  assert.ok(at('top', 5, 2, .5) < 1e-6 && Math.abs(at('top', 5, 0, .5) - .1) < 1e-6)
  assert.ok(at('bottom', 5, 0, .5) < 1e-6)
  assert.ok(at('edges', 5, 1, 0) < 1e-6)
  assert.equal(at('top', 11, 0, .5), 0)
})

test('detail tiles wrap and lean evenly, so they add no light of their own', () => {
  const size = 64, pixels = bumpPixels(noiseHeight(size, [[3, 4, .6], [15, 13, .4]]), size, 3)
  const mean = k => { let sum = 0; for (let i = k; i < pixels.length; i += 4) sum += pixels[i]; return sum / (size * size) }
  assert.ok(Math.abs(mean(1) - 127.5) < 1.5 && Math.abs(mean(2) - 127.5) < 1.5)
  let seam = 0, inside = 0
  for (let y = 0; y < size; y++) {
    seam = Math.max(seam, Math.abs(pixels[(y * size + size - 1) * 4] - pixels[y * size * 4]))
    inside = Math.max(inside, Math.abs(pixels[(y * size + 30) * 4] - pixels[(y * size + 31) * 4]))
  }
  assert.ok(seam <= inside * 2.5 + 2, `${seam} against ${inside}`)
})

test('no shader comment holds a semicolon, which Babylon would split the source at', () => {
  const sources = [AIR, bakedShader.vertexSource, bakedShader.fragmentSource, skyShader.vertexSource, skyShader.fragmentSource, read('src/motes.js')]
  for (const source of sources) for (const [comment] of source.matchAll(/^\s*\/\/.*$|;\s*\/\/.*$/gm)) {
    assert.ok(!comment.slice(comment.indexOf('//')).includes(';'), comment)
  }
})

test('every sky the game can ask for is shipped', () => {
  const files = [...read('src/sky.js').matchAll(/file: '([^']+)'/g)].map(match => match[1])
  assert.equal(files.length, 3)
  for (const file of files) assert.ok(existsSync(new URL('../public/' + file, import.meta.url)), file)
})
