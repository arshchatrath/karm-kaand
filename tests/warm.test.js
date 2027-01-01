import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { streetFiles } from '../src/warm.js'

test('the street the dream ends on is fetched ahead: its baked places, sky and people', async () => {
  const read = async file => JSON.parse(readFileSync(new URL('../public/' + file, import.meta.url), 'utf8'))
  const files = await streetFiles(read)
  for (const file of ['exterior.bin', 'exterior-ground.webp', 'basti.bin', 'road-ground.webp', 'bend.bin',
    'kloofendal_48d_partly_cloudy_puresky_1k.hdr', 'people/kabir.babylon', 'people/ira.bin', 'people/chaiwala.babylon', 'people/constable.bin'])
    assert.ok(files.includes(file), file)
  assert.equal(new Set(files).size, files.length)
})
