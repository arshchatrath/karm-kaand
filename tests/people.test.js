import test from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { personNames } from '../src/people.js'

const folder = new URL('../public/people/', import.meta.url)

for (const name of personNames) {
  test(`${name} ships a complete, light character`, () => {
    const data = JSON.parse(readFileSync(new URL(`${name}.babylon`, folder), 'utf8'))
    for (const map of ['colour', 'normal', 'surface']) assert.ok(existsSync(new URL(`${name}-${map}.webp`, folder)))
    const [skeleton] = data.skeletons
    const traversal = name.startsWith('student-') ? ['cover', 'hardland'] : []
    assert.deepEqual(skeleton.ranges.map(range => range.name).sort(), ['habit', 'idle', 'walk', ...traversal].sort())
    assert.ok(skeleton.metadata.walkSpeed > .6 && skeleton.metadata.walkSpeed < 1.8)
    assert.deepEqual(data.meshes.map(mesh => mesh.name), ['solid', 'strands'])
    let triangles = 0
    for (const mesh of data.meshes) {
      const vertices = mesh.positions.length / 3
      triangles += mesh.indices.length / 3
      assert.equal(mesh.matricesWeights.length, vertices * 4)
      assert.ok(mesh.indices.every(index => index < vertices))
      assert.ok(mesh.matricesIndices.every(index => index < skeleton.bones.length))
    }
    assert.ok(triangles < 17000)
    // Ambient clips loop. Cover and landing each play once.
    for (const { name: clip, from, to } of skeleton.ranges) {
      if (traversal.includes(clip)) continue
      for (const bone of skeleton.bones) {
        const keys = bone.animation.keys
        const at = frame => keys.findLast(key => key.frame <= frame).values
        at(from).forEach((value, i) => assert.ok(Math.abs(value - at(to)[i]) < .002, `${bone.name} loops`))
      }
    }
  })
}
