import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { createMotor } from '../src/locomotion.js'
import { cameraClearance, shoulderView } from '../src/chase-camera.js'
import { createStealth, normalizeLevel, stepStealth } from '../src/stealth.js'

const [{ metadata:{traversal}, ranges }] = JSON.parse(await readFile(
  new URL('../public/people/kabir.babylon', import.meta.url), 'utf8'
)).skeletons
const walk = [-10,10,-8,8]
const place = {
  walk,
  obstacles: [[-2,1,1,1]],
  floors: [
    {y:0,walk,obstacles:[[-2,1,1,1]]},
    {y:3.62,walk,obstacles:[[2,1,1,1,.9]],holes:[[0,0,2,2],[4,-2,1,1]]},
    {y:6.30,walk,obstacles:[],holes:[[4,1,2,2]]}
  ],
  climbs: [
    {from:0,to:1,foot:[0,.6],top:[0,1.42],yaw:0},
    {from:1,to:2,foot:[4,1.6],top:[4,2.42],yaw:0}
  ],
  drops: [
    {from:1,to:0,edge:[0,1],land:[0,.4]},
    {from:2,to:1,edge:[4,2],land:[4,1.4]}
  ],
  siteBoards: {0:[[0,.6,.45,.25,0,1.12],[0,.4,.7,.16,0,2.12]],1:[[4,1.4,.8,.3,0,3.735]]}
}
const input = (motor, pos, options) => motor.update(pos,1/60,{yaw:0,...options})
const setup = (x,z,floor=0,data=place) => {
  const motor=createMotor('site',data), pos={x,z}
  motor.reset(pos,floor)
  motor.setTraversal(traversal)
  return {motor,pos}
}
function finish(motor,pos,options) {
  for (let i=0;i<600 && motor.busy;i++) input(motor,pos,options)
  assert.equal(motor.busy,false)
}

test('floor collision and absolute step heights stay separate', () => {
  const {motor,pos}=setup(0,.6)
  assert.equal(motor.state.height,1.12)
  assert.equal(motor.clear(-2,1),false)
  assert.equal(motor.clear(2,1),true)
  motor.reset(pos,1)
  assert.equal(motor.state.height,3.62)
  assert.equal(motor.clear(-2,1),true)
  assert.equal(motor.clear(2,1),false)
  assert.equal(motor.clear(0,0),false)
  assert.equal(motor.terrain.heightAt(4,1.4,1),3.735)
  assert.equal(motor.terrain.heightAt(4,1.4,2),6.30)
})

test('each climb prompts only when facing correctly and finishes at its authored top', () => {
  for (const route of place.climbs) {
    const {motor,pos}=setup(...route.foot,route.from)
    assert.equal(input(motor,pos,{yaw:Math.PI}).hint,'')
    assert.equal(input(motor,pos).hint,'Space  Climb')
    motor.jump()
    assert.equal(input(motor,pos).kind,'freehang')
    assert.equal(motor.state.floor,route.from)
    finish(motor,pos)
    assert.deepEqual([pos.x,pos.z],route.top)
    assert.equal(motor.state.floor,route.to)
    assert.equal(motor.state.height,place.floors[route.to].y)
  }
})

test('a climb on a raised scaffold is offered only from the takeoff height', () => {
  const ground=setup(-.4,.6)
  assert.equal(input(ground.motor,ground.pos).hint,'')
  ground.motor.jump()
  assert.equal(input(ground.motor,ground.pos).kind,'jump')
  const scaffold=setup(0,.6)
  assert.equal(input(scaffold.motor,scaffold.pos).hint,'Space  Climb')
})

test('a jump into the lower hole lands at the authored height and holds movement during recovery', () => {
  const {motor,pos}=setup(0,1.45,1)
  motor.jump()
  input(motor,pos,{forward:-1})
  assert.equal(motor.state.kind,'jump')
  for (let i=0;i<90 && motor.state.floor===1;i++) input(motor,pos,{forward:-1})
  assert.equal(motor.state.kind,'hardland')
  assert.equal(motor.state.floor,0)
  assert.equal(motor.state.height,2.12)
  assert.deepEqual([pos.x,pos.z],[0,.4])
  assert.ok(input(motor,pos,{right:1}).frame >= traversal.hardland.impact)
  assert.deepEqual([pos.x,pos.z],[0,.4])
  finish(motor,pos,{forward:1})
  assert.deepEqual([pos.x,pos.z],[0,.4])
})

test('running off the roof rolls on the middle floor and stops before a hole', () => {
  const {motor,pos}=setup(4,3,2)
  for (let i=0;i<110 && !motor.busy;i++) input(motor,pos,{forward:-1})
  assert.equal(motor.state.kind,'roll')
  for (let i=0;i<80 && motor.state.floor===2;i++) input(motor,pos)
  assert.equal(motor.state.floor,1)
  assert.ok(Math.abs(motor.state.height-3.735)<.0001)
  finish(motor,pos)
  assert.ok(motor.clear(pos.x,pos.z))
  assert.ok(pos.z>-2)
})

test('an unsigned hole finds the floor below and a drop under a metre has no hard landing clip', () => {
  const data = {...place, floors:place.floors.map((floor,i) => i===1 ? {...floor,y:.7} : floor), drops:[]}
  const {motor,pos}=setup(4,-1.4,1,data)
  for (let i=0;i<100 && !motor.busy;i++) input(motor,pos,{forward:-1,slow:true})
  assert.equal(motor.state.kind,'fall')
  finish(motor,pos)
  assert.equal(motor.state.floor,0)
  assert.equal(motor.state.height,0)
  assert.ok(pos.z < -1.5)
})

test('without floors the old terrain, wall and jump remain in use', () => {
  const {motor,pos}=setup(-2,0,0,{walk,obstacles:place.obstacles})
  assert.equal(motor.clear(-2,1),false)
  motor.jump()
  assert.equal(input(motor,pos,{forward:1}).kind,'jump')
  finish(motor,pos)
  assert.ok(pos.z<.3)
  assert.equal(motor.state.floor,0)
  assert.equal(input(motor,pos).hint,'')
})

test('low shelf plays the crouch turn and releases when Kabir stands', () => {
  const {motor,pos}=setup(2,1.85,1)
  assert.equal(input(motor,pos,{crouch:true}).cover,true)
  for (let i=0;i<150;i++) input(motor,pos,{crouch:true})
  assert.ok(Math.abs(motor.state.frame-(ranges.find(r=>r.name==='cover').to-ranges.find(r=>r.name==='cover').from))<.001)
  assert.equal(input(motor,pos).cover,false)
})

test('a searching guard uses cover and cannot see Kabir through another floor', () => {
  const level=normalizeLevel({spawn:[-3,-3],routes:[[[0,0]]],objectives:[],obstacles:[]})
  let state=createStealth(level)
  state.guards[0].suspicion=.6
  state.guards[0].target=[0,.7]
  state=stepStealth(level,state,{at:[0,0],floor:1,coverAt:()=>({at:[0,0],yaw:0})},.1)
  assert.equal(state.caught,false)
  assert.ok(state.guards[0].cover.hold>0)
  for (let i=0;i<31;i++) state=stepStealth(level,state,{at:[0,0],floor:1},.1)
  assert.equal(state.guards[0].cover,null)
})

test('the camera tests slab triangles above the former height cutoff', () => {
  const parts=[{name:'structure',positions:[-2,6.3,-2,2,6.3,-2,0,6.3,2],indices:[0,1,2]}]
  const cast=cameraClearance({...place,parts})
  assert.ok(cast(0,5.8,0,0,1,0)<.5)
  assert.equal(cast(0,5.8,0,0,0,1),1)
})

test('the landing camera clears the underside of a raised slab', () => {
  const here={position:{x:0,y:1.6,z:0},rotation:{x:0,y:0}}
  const view={
    position:{set(x,y,z) { Object.assign(this,{x,y,z}) }},
    rotation:{set() {}},
  }
  const parts=[{name:'structure',positions:[-3,3.3,-3,3,3.3,-3,0,3.3,-.6],indices:[0,1,2]}]
  const follow=shoulderView(view,{...place,parts})
  assert.ok(follow(here,{kind:'hardland',height:2.12,rise:0,crouch:0},1/60))
  assert.ok(view.position.y<3.3)
})
