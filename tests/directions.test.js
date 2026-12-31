import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {decodeExterior,nearestExit,places} from '../src/place.js'
import {casts} from '../src/cast.js'
import {extendEastBend,openEastBend} from '../src/east-bend.js'
import {mover} from '../src/joins.js'
import station from '../src/joins/station.js'
import {extendStationRoad,openStationBounds,stationArrival,stationExits} from '../src/station-kabadi.js'
import {createMotor} from '../src/locomotion.js'
import {directions} from '../src/directions.js'

const read=file=>readFileSync(new URL('../public/'+file, import.meta.url))
const json=name=>JSON.parse(read(places[name].prefix+'.json'))

// map is what the route guide reads; solid adds the people the motor also bumps into.
function follow(name, target, radius, start, map=json(name), solid=map, done) {
  const [x,z]=start ?? [map.spawn[0],map.spawn[2]]
  const position={x,z}
  const heading=directions(map,target)
  const motor=createMotor(name,solid)
  done ??= ()=>Math.hypot(position.x-target[0],position.z-target[1])<radius
  motor.reset(position)
  let point, last
  for (let i=0;i<6000;i++) {
    const {x,z}=position
    if (done(x,z) && !motor.busy) return position
    if (!point || Math.hypot(x-last.x,z-last.z)>.12) {
      point=heading(x,z)
      last={x,z}
    }
    const yaw=Math.atan2(point[0]-x,point[1]-z)
    motor.update(position,1/30,{yaw,forward:1})
  }
  assert.fail(name+' stuck at '+JSON.stringify(position)+' following '+point+' toward '+target)
}

for (const [name, target, radius] of [
  ['street',[4.48,-11.9],1.7], ['rooftop',[-6.6,-4.5],1.7], ['site',[-1.9,2.75],1.7],
  ['basti-night',[-.9,3.4],1.12], ['hall',[-.42,1.8],1.12]
]) test('walk to the story prompt in '+name,()=>follow(name,target,radius))

// Station Road as src/street.js joins it: east bend, Kabadi Road and the platform.
const road=decodeExterior(JSON.parse(read('road.json')), new Uint8Array(read('road.bin')).buffer)
const move=mover({host:'road',...station})
extendEastBend(road)
extendStationRoad(road)
road.obstacles=[...road.obstacles.filter(box=>!station.remove.some(gone=>gone.every((n,i)=>n===box[i]))), ...json('platform').obstacles.map(move.box), ...station.blocks]
road.walk=station.walk
openStationBounds(road)
openEastBend(road)
// Whoever stands still is an obstacle too (BODY in src/cast.js). Walkers move, so they are left out.
const standing=(name,place=at=>at)=>casts[name].filter(one=>one.at).map(one=>[...place(one.at),.4,.4])
const crowd={...road, obstacles:[...road.obstacles, ...standing('road'), ...standing('platform',([x,z])=>move.flat(x,z))]}
const crossing=[0,0]

for (const gate of stationExits) {
  test('walk from the crossing to '+gate.to,()=>{
    // The platform is walked into, not loaded with E.
    if (gate.to==='platform') return follow('road',[50,0],0,crossing,road,crowd,station.inside)
    follow('road',gate.at,0,crossing,road,crowd,(x,z)=>nearestExit(stationExits,x,z)?.to===gate.to)
  })
  test('walk back to the crossing from '+gate.to,()=>{
    const back=places[gate.to].exits.findIndex(exit=>exit.to==='road' || (gate.to!=='street' && exit.to==='street'))
    const [x,z]=stationArrival(new URLSearchParams({via:gate.to+':'+back}))
    assert.deepEqual([x,z],gate.arrival.slice(0,2))
    assert.equal(nearestExit(stationExits,x,z),null)
    follow('road',crossing,1.5,[x,z],road,crowd)
  })
}
