import assert from 'node:assert/strict'
import test from 'node:test'
import {readFileSync} from 'node:fs'
import { createMotor, turnTowards } from '../src/locomotion.js'
import { cameraClearance } from '../src/chase-camera.js'
import { chapterAccess } from '../src/city-route.js'

const baked = name => JSON.parse(readFileSync(new URL('../public/'+name+'.json',import.meta.url)))
const empty = {walk:[-5,5,-5,5],obstacles:[]}
test('walk ramps up, brakes, keeps diagonals honest and slides along walls',()=>{
  const m=createMotor('classroom',empty)
  const pos={x:0,z:0}
  m.update(pos,.02,{yaw:0,forward:1,right:1})
  assert.ok(m.state.speed>0 && m.state.speed<1)
  for(let i=0;i<40;i++) m.update(pos,.02,{yaw:0,forward:1,right:1})
  assert.ok(m.state.speed<=2.6 && m.state.speed>2.5)
  const stop=pos.x
  for(let i=0;i<20;i++) m.update(pos,.02,{yaw:0})
  assert.ok(pos.x>stop && pos.x-stop<.1)
  assert.equal(m.state.speed,0)
  for(let i=0;i<90;i++) m.update(pos,.02,{yaw:0,forward:1})
  assert.ok(pos.z<=5 && pos.z>4.9)
  const angle=turnTowards(Math.PI-.02,-Math.PI+.4,.12)
  assert.ok(angle>Math.PI)
})

test('mission crouch supports quiet movement and stationary looking',()=>{
  const motor=createMotor('office',empty)
  const pos={x:0,z:0}
  for(let i=0;i<45;i++) motor.update(pos,1/60,{yaw:0,crouch:true,mission:true,forward:1})
  assert.ok(motor.state.crouch>.99)
  assert.ok(Math.abs(motor.state.speed-.82)<.001)
  const stopped={...pos}
  motor.update(pos,1/60,{yaw:1,crouch:true,mission:true})
  assert.deepEqual(pos,stopped)
  assert.equal(motor.state.yaw,0)
  for(let i=0;i<45;i++) motor.update(pos,1/60,{yaw:1,mission:true})
  assert.ok(motor.state.crouch<.001)
})

test('Space cannot cross a solid wall, and the landing ends on the floor',()=>{
  const m=createMotor('classroom',{...empty,obstacles:[[0,.8,2,.08]]})
  const pos={x:0,z:0}
  m.jump()
  let peak=0
  for(let i=0;i<36;i++) {
    m.update(pos,1/60,{forward:1,yaw:0})
    peak=Math.max(peak,m.state.rise)
    assert.ok(pos.z<.54)
  }
  assert.ok(peak>.31)
  assert.equal(m.state.rise,0)
  assert.ok(!m.busy)
})

test('thirty to 144 Hz approaches align to the real vault without four-centimetre precision',()=>{
  for(const hz of [30,60,144]){
    const pos={x:6.58,z:2.72}
    const m=createMotor('site',baked('site'))
    m.jump()
    let peak=0
    for(let i=0;i<hz*2;i++){
      m.update(pos,1/hz,{forward:i<3?1:0,yaw:.27})
      peak=Math.max(peak,m.state.rise)
      if(!m.busy) break
    }
    assert.ok(peak>1)
    assert.ok(Math.hypot(pos.x-7.29,pos.z-4.91)<.01)
    assert.equal(m.state.rise,0)
  }
})

test('walking over the curb climbs up and settles, both directions',()=>{
  const m=createMotor('street',baked('exterior'))
  const pos={x:0,z:-12.74}
  for(const forward of [1,-1]) {
    let lifted=false
    for(let i=0;i<55;i++){
      m.update(pos,1/60,{forward:i<26?forward:0,yaw:0})
      lifted ||= m.state.rise>.05
    }
    assert.ok(lifted)
    assert.equal(m.state.height,forward===1?.15:0)
  }
})

test('camera boom stops before a wall, passes over low furniture and respects room edges',()=>{
  const boom=cameraClearance({...empty,parts:[{
    positions:[-1,0,-1,1,0,-1,0,3,-1],indices:[0,1,2]
  }]})
  assert.ok(boom(0,1.4,0,0,.2,-2)<.5)
  assert.equal(boom(0,1.4,0,0,.2,2),1)
  assert.ok(cameraClearance(empty)(0,1,-4,0,0,-2)<.5)
})

test('the player must finish each stage before unlocking the next destination',()=>{
  const state={}, completed=new Set()
  const open=id=>chapterAccess(state,n=>completed.has(n))[id]===true
  for(const [key,advance] of [
    ['rooftop',()=>state.ira='rooftop'],['house',()=>state.ira='house'],
    ['junkyard',()=>{completed.add('house');state.guardCalled=true}],
    ['site',()=>state.job=true],['office',()=>{completed.add('site');state.deal=true}],
    ['basti-night',()=>completed.add('office')],['hall',()=>state.studied=true],
    ['platform',()=>state.examOver=true]
  ]) {
    assert.equal(open(key),false,key)
    advance()
    assert.equal(open(key),true,key)
  }
  assert.equal(open('studio'),true)
})
