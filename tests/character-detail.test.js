import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { Bone } from '@babylonjs/core/Bones/bone.js'
import { Skeleton } from '@babylonjs/core/Bones/skeleton.js'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'
import { Scene } from '@babylonjs/core/scene.js'
import { LoadAssetContainerAsync } from '@babylonjs/core/Loading/sceneLoader.js'
import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode.js'
import { loadPerson, mainCast, personNames } from '../src/people.js'
import { refinePerson, refinePortrait } from '../src/character-detail.js'
import { addFibres } from '../src/fibres.js'

const people = new URL('../public/people/',import.meta.url)
const rigFields = [['position',3],['normal',3],['matricesIndices',4],['matricesWeights',4]]

function checkBuffers(mesh, fields) {
  const count = mesh.getTotalVertices()
  assert.ok(count > 0)
  assert.ok(mesh.getIndices().every(index => index < count))
  for (const [field, size] of fields) {
    const buffer = mesh.getVerticesData(field)
    assert.equal(buffer.length, count * size)
    assert.ok(buffer.every(Number.isFinite))
  }
  const weights = mesh.getVerticesData('matricesWeights')
  for (let i = 0; i < weights.length; i += 4) {
    assert.ok(Math.abs(weights[i] + weights[i + 1] + weights[i + 2] + weights[i + 3] - 1) < .001)
  }
}

function checkFibres(scene, mesh) {
  assert.ok(!scene.activeCamera)
  checkBuffers(mesh, [...rigFields, ['color', 4]])
  assert.equal(mesh.getIndices().length, mesh.getTotalVertices() * 2)
  const joints = mesh.getVerticesData('matricesIndices')
  const weights = mesh.getVerticesData('matricesWeights')
  const bones = mesh.skeleton.bones
  const head = bones.indexOf(bones.find(b=>b.name==='look') ?? bones.find(b=>b.name==='head'))
  assert.ok(head >= 0)
  for (let i = 0; i < joints.length; i += 4) {
    assert.equal(joints[i], head)
    assert.equal(weights[i], 1)
  }
}

for (const name of [...mainCast, ...personNames]) {
  test(name + ' Cinema geometry fits the rig and expression buffers', async t => {
    const engine = new NullEngine()
    const scene = new Scene(engine)
    t.after(() => engine.dispose())
    scene.metadata = { highPolyPeople: true, portraitDetail: true }
    const source = await readFile(new URL(name + '.babylon',people),'utf8')
    const { meshes: original, wardrobe } = JSON.parse(source)
    let meshes
    if (mainCast.includes(name)) {
      t.mock.method(globalThis,'fetch', async path => new Response(await readFile(new URL(path,people))))
      const actor = await loadPerson(scene,name,{assetRoot:'',shadow:false})
      meshes = actor.root.getChildMeshes()
      actor.express('open',.6)
    } else {
      const container = await LoadAssetContainerAsync('data:' + source,scene,{pluginExtension:'.babylon'})
      meshes = container.meshes
      meshes.forEach(refinePerson)
    }
    let triangles = 0
    for (const mesh of meshes) {
      const indices = mesh.getIndices()
      triangles += indices.length / 3
      if (mesh.name === 'fine hair') {
        checkFibres(scene, mesh)
        continue
      }
      const raw = original.find(v => v.name === mesh.name) ?? wardrobe.casual
      const count = mesh.getTotalVertices()
      const base = mainCast.includes(name) ? raw.indices[1] : raw.indices.length
      // The main cast ships at full detail and is not refined again.
      const refinable = !['ira','kabir','ira-father'].includes(name) && ['face','eyes','solid'].includes(mesh.name)
      const factor = !refinable ? 1 : mainCast.includes(name) ? 16 : 4
      assert.equal(indices.length, base * factor, mesh.name + ' triangle count')
      assert.equal(mesh.subMeshes.reduce((n,m)=>n+m.indexCount,0),indices.length)
      checkBuffers(mesh, [...rigFields, ['uv', 2]])
      const manager = mesh.morphTargetManager
      for (let i=0;i<(manager?.numTargets ?? 0);i++) {
        const target = manager.getTarget(i).getPositions()
        assert.equal(target.length,count*3)
        assert.ok(target.every(Number.isFinite))
      }
    }
    t.diagnostic(name + ' triangles ' + triangles)
  })
}

const curvedNormals = [-.18, 0, .98367, .18, 0, .98367, 0, 0, 1]

function fixture(t, name, positions, indices, normals = [...curvedNormals, ...curvedNormals]) {
  const engine = new NullEngine()
  t.after(() => engine.dispose())
  const mesh = new Mesh(name, new Scene(engine))
  mesh.setVerticesData('position', positions)
  mesh.setVerticesData('normal', normals)
  mesh.setVerticesData('uv', [0, 0, .4, 0, .2, .3, .6, 0, 1, 0, .8, .3])
  mesh.setVerticesData('matricesIndices', [7, 2, 9, 3, 2, 4, 1, 3, 7, 0, 0, 0,
                                         7, 2, 9, 3, 2, 4, 1, 3, 7, 0, 0, 0])
  mesh.setVerticesData('matricesWeights', [.48, .26, .16, .1, .2, .38, .34, .08, 1, 0, 0, 0,
                                          .48, .26, .16, .1, .2, .38, .34, .08, 1, 0, 0, 0])
  mesh.setIndices(indices)
  return mesh
}

const splitPositions = [-.02, 0, 0, .02, 0, 0, 0, .02, 0, -.02, 0, 0, .02, 0, 0, 0, -.02, 0]
const splitIndices = [0, 1, 2, 4, 3, 5]

test('refinePerson uses one level when passed directly to forEach', t => {
  const solid = fixture(t, 'solid', splitPositions, splitIndices)
  const strands = fixture(t, 'strands', splitPositions, splitIndices)
  const meshes = [solid, strands]
  meshes.forEach(refinePerson)
  assert.equal(solid.getIndices().length, 24)
  assert.equal(strands.getIndices().length, 6)
  assert.equal(refinePortrait(strands), null)
})

for (const name of ['face', 'eyes', 'solid']) {
  test(`refinePortrait curves ${name} twice and composes the original deltas across UV cuts`, t => {
    const mesh = fixture(t, name, splitPositions, splitIndices)
    const morph = refinePortrait(mesh)
    assert.equal(mesh.getIndices().length, 96)
    checkBuffers(mesh, [...rigFields, ['uv', 2]])
    const position = mesh.getVerticesData('position')
    const uv = mesh.getVerticesData('uv')
    const weights = mesh.getVerticesData('matricesWeights')
    const joints = mesh.getVerticesData('matricesIndices')
    const firstMidpoint = 6, oppositeMidpoint = 9, quarter = 12
    assert.ok(position[firstMidpoint * 3 + 2] > .001)
    assert.deepEqual(position.slice(18, 21), position.slice(27, 30))
    assert.notEqual(uv[firstMidpoint * 2], uv[oppositeMidpoint * 2])
    assert.deepEqual(Array.from(joints.slice(24, 28)), [7, 2, 4, 1])
    assert.ok(Math.abs(weights[24] - .48 / 1.66) < 1e-6)

    const zero = morph(new Int16Array(18))
    assert.deepEqual(Array.from(zero), Array.from(position))
    const delta = new Int16Array(18)
    delta[4] = delta[13] = 8001
    const target = morph(delta)
    assert.equal(target.length, position.length)
    assert.ok(Math.abs(target[firstMidpoint * 3 + 1] - .040005) < 1e-7)
    assert.ok(Math.abs(target[quarter * 3 + 1] - .0200025) < 1e-7)
    assert.deepEqual(target.slice(18, 21), target.slice(27, 30))
    const twin = Array.from({ length: position.length / 3 }, (_, i) => i).find(i =>
      i !== quarter && position[i * 3] === position[quarter * 3] &&
      position[i * 3 + 1] === position[quarter * 3 + 1] && position[i * 3 + 2] === position[quarter * 3 + 2])
    assert.ok(twin !== undefined)
    assert.deepEqual(target.slice(3 * twin, 3 * twin + 3), target.slice(3 * quarter, 3 * quarter + 3))
  })
}

test('open lid edges stay coincident through both levels at full closure', t => {
  const mesh = fixture(t, 'face', [-.02, .004, 0, .02, .004, 0, 0, .02, 0,
                                   -.02, -.004, 0, .02, -.004, 0, 0, -.02, 0], splitIndices)
  const morph = refinePortrait(mesh)
  const delta = new Int16Array(18)
  delta[1] = delta[4] = -400
  delta[10] = delta[13] = 400
  const closed = morph(delta)
  const shared = new Map()
  for (let i = 0; i < closed.length; i += 3) {
    if (Math.abs(closed[i + 1]) < 1e-7 && Math.abs(closed[i + 2]) < 1e-7) {
      const x = Math.round(closed[i] * 10000)
      shared.set(x, (shared.get(x) ?? 0) + 1)
    }
  }
  assert.deepEqual([...shared].sort((a, b) => a[0] - b[0]), [[-200, 2], [-100, 2], [0, 2], [100, 2], [200, 2]])
})

test('fine hair keeps its head weights and can update without a camera', t => {
  const engine = new NullEngine()
  t.after(() => engine.dispose())
  const scene = new Scene(engine)
  const skeleton = new Skeleton('portrait', 'portrait', scene)
  new Bone('head', skeleton)
  const guide = Buffer.alloc(18)
  const coordinates = [0, 0, 0, 0, 12, 0, 3, 24, 0]
  coordinates.forEach((value, index) => guide.writeInt16LE(value, index * 2))
  skeleton.metadata = { fibres: guide.toString('base64') }
  const scalp = new Mesh('strands', scene)
  scalp.parent = new TransformNode('actor', scene)
  const hair = addFibres(scene, skeleton, scalp)
  assert.ok(hair)
  checkFibres(scene, hair)
  assert.doesNotThrow(() => scene.onBeforeRenderObservable.notifyObservers(scene))
  assert.equal(hair.isVisible, false)
})
