import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'
import { Scene } from '@babylonjs/core/scene.js'
import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { loadPerson } from '../src/people.js'
import { installPlayerPose } from '../src/player-pose.js'
import { casts } from '../src/cast.js'

const folder = new URL('../public/people/', import.meta.url)

for (const cinema of [false,true]) {
  test('Kabir keeps his own rigged accessories while moving in '+(cinema?'Cinema':'Base'), async t => {
    const engine = new NullEngine()
    t.after(()=>engine.dispose())
    const scene = new Scene(engine)
    scene.metadata={highPolyPeople:cinema,portraitDetail:cinema}
    new FreeCamera('review',new Vector3(0,1.5,-1),scene)
    t.mock.method(globalThis,'fetch',async path=>new Response(await readFile(new URL(path,folder))))
    const actor = await loadPerson(scene,'kabir',{assetRoot:'',shadow:false,portrait:true})
    const pose = installPlayerPose(scene,actor)
    actor.play('walk')
    pose({stride:.42,speed:1,reach:.5,side:-1,crouch:.1,rise:.1,phase:.4})
    scene.render()
    const meshes = actor.root.getChildMeshes()
    for(const accessory of ['earphones','frames','face','eyes','solid','strands']) {
      const mesh = meshes.find(m=>m.name===accessory)
      assert.ok(mesh,accessory)
      assert.equal(mesh.skeleton,actor.skeleton)
      assert.ok(mesh.getIndices().every(i=>i<mesh.getTotalVertices()))
      const weights = mesh.getVerticesData('matricesWeights')
      assert.equal(weights.length,mesh.getTotalVertices()*4)
      for(let i=0;i<weights.length;i+=4) assert.ok(Math.abs(weights[i]+weights[i+1]+weights[i+2]+weights[i+3]-1)<.001)
    }
    assert.ok(!meshes.some(m=>m.name==='fine hair'))  // his curls are finished hair cards
    const triangles=meshes.reduce((n,m)=>n+m.getTotalIndices()/3,0)
    t.diagnostic('Kabir triangles '+triangles)
    assert.ok(cinema ? triangles>70000 : triangles<30000)  // he ships finished, with his own light version
    actor.dispose()
    assert.equal(scene.meshes.length,0)
  })
}

test('the patrol uniforms stay separate from private security and mission guards',()=>{
  const patrol = Object.entries(casts).filter(([,group])=>group.some(part=>part.police)).map(([name])=>name)
  assert.deepEqual(patrol.sort(),['platform','road'])
  assert.ok(casts.junkyard.some(p=>p.person==='guard' && !p.police))
  assert.ok(casts.studio.some(p=>p.person==='guard' && !p.police))
})

