import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import { carries } from '../src/carried.js'
import { casts, missionCastLoader } from '../src/cast.js'

test('station guards share a rifle and gatekeepers retain their original role', () => {
  for (const place of ['road', 'platform']) {
    const guard = casts[place].find(part => part.police)
    assert.equal(carries[guard.carry].file, 'carried-rifle')
  }
  for (const place of ['street', 'studio']) {
    assert.equal(casts[place].find(part => part.person === 'guard').carry, undefined)
  }
  const siteGuard = casts.junkyard.find(part => part.appearance === 'corrupt-guard')
  assert.equal(siteGuard.person, 'guard')
  assert.equal(siteGuard.appearance, 'corrupt-guard')
  assert.equal(carries[siteGuard.carry].bone, 'spine_03')
  const boss = casts.site.find(part => part.person === 'goon-boss')
  assert.equal(boss.obstacle, false)
  assert.equal(carries[boss.carry].bone, 'hand_r')
})

test('mission costumes retain the original patrol identity and loader options', async () => {
  const options = { position: { x: 1, z: 2 } }
  const scene = {}
  const load = async (receivedScene, name, receivedOptions) => {
    assert.equal(receivedScene, scene)
    assert.equal(receivedOptions, options)
    return { root: { name } }
  }
  for (const [place, role, appearance] of [
    ['site', 'shopkeeper', 'goon-hoodie'],
    ['site', 'guard', 'goon-yard'],
    ['office', 'guard', 'office-guard']
  ]) {
    const actor = await missionCastLoader(place, load)(scene, role, options)
    assert.equal(actor.root.name, role)
    assert.equal(actor.root.metadata.castAppearance, appearance)
  }
  assert.equal(missionCastLoader('house', load), undefined)
})

test('carry props ship offline with one 1K texture set and within their triangle budgets', () => {
  for (const [name, budget] of [['carried-pistol', 5500], ['carried-rifle', 8400]]) {
    const url = suffix => new URL(`../public/props/${name}${suffix}`, import.meta.url)
    const { meshes: [mesh] } = JSON.parse(readFileSync(url('.babylon'), 'utf8'))
    const vertices = mesh.positions.length / 3
    assert.ok(vertices && mesh.positions.every(Number.isFinite))
    assert.equal(mesh.uvs.length, vertices * 2)
    assert.equal(mesh.normals.length, vertices * 3)
    assert.ok(mesh.indices.length > 0 && mesh.indices.length % 3 === 0 && mesh.indices.length / 3 <= budget)
    assert.ok(mesh.indices.every(index => Number.isInteger(index) && index >= 0 && index < vertices))
    for (const map of ['colour', 'surface', 'normal']) {
      const image = url(`-${map}.webp`)
      assert.ok(existsSync(image))
      const webp = readFileSync(image)
      const format = webp.toString('ascii', 12, 16)
      const vp8 = webp.indexOf(Buffer.from([0x9d, 0x01, 0x2a]), 20)
      const dimensions = format === 'VP8L' ? [1 + (webp.readUInt32LE(21) & 0x3fff), 1 + ((webp.readUInt32LE(21) >>> 14) & 0x3fff)]
        : [webp.readUInt16LE(vp8 + 3) & 0x3fff, webp.readUInt16LE(vp8 + 5) & 0x3fff]
      assert.deepEqual(dimensions, [1024, 1024])
    }
  }
})
