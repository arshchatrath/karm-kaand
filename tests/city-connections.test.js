import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { eastBendExit, extendEastBend, openEastBend } from '../src/east-bend.js'
import { createMotor } from '../src/locomotion.js'
import { beyondJoin } from '../src/coaching-access.js'
import { directions } from '../src/directions.js'
import { joinFor } from '../src/joins.js'
import station from '../src/joins/station.js'
import { canWalk, decodeExterior, nearestExit, places } from '../src/place.js'
import { extendStationRoad, openStationBounds, stationArrival, stationExits } from '../src/station-kabadi.js'
import { createTerrain } from '../src/terrain.js'

const read = file => readFileSync(new URL('../public/' + file, import.meta.url))

// Station Road as src/street.js builds it with the platform joined.
const road = decodeExterior(JSON.parse(read('road.json')), new Uint8Array(read('road.bin')).buffer)
extendEastBend(road)
extendStationRoad(road)
road.obstacles = [...road.obstacles.filter(box => !station.remove.some(gone => gone.every((n, i) => n === box[i]))), ...station.blocks]
road.walk = station.walk
openStationBounds(road)
openEastBend(road)
const doors = stationExits // as src/main.js hands them to walking
const toRoad = places.street.exits.findIndex(exit => exit.to === 'road')

test('Coaching Street arrives inside the bend gateway, clear of every door', () => {
  const spawn = stationArrival(new URLSearchParams({ via: 'street:' + toRoad }))
  assert.deepEqual(spawn, eastBendExit.arrival)
  const [x, z] = spawn
  assert.ok(canWalk(x, z, road.walk, road.obstacles))
  assert.equal(createTerrain('road', road).heightAt(x, z), 0)
  assert.equal(nearestExit(doors, x, z), null)
})

test('the player motor walks from the middle of the road round the bend to the Coaching Street door', () => {
  const motor = createMotor('road', road), position = { x: 0, z: 0 }, [tx, tz] = eastBendExit.at
  const heading = directions(road, eastBendExit.at)
  motor.reset(position)
  let point, last
  for (let i = 0; i < 4000 && Math.hypot(position.x - tx, position.z - tz) >= 1.4; i++) {
    const { x, z } = position
    if (!point || Math.hypot(x - last.x, z - last.z) > .12) { point = heading(x, z); last = { x, z } }
    motor.update(position, 1 / 30, { yaw: Math.atan2(point[0] - x, point[1] - z), forward: 1 })
  }
  assert.equal(nearestExit(doors, position.x, position.z)?.to, 'street', JSON.stringify(position))
})

test('the street door is at the bend, and going back keeps the street-side spawn', () => {
  assert.deepEqual(doors.find(exit => exit.to === 'street').at, eastBendExit.at)
  assert.deepEqual(doors.find(exit => exit.to === 'street').spawn, [19.5, -18.6, -Math.PI / 2])
})

test('the joined platform hides only its own door on Station Road', () => {
  const join = joinFor('road', () => false)
  assert.equal(join?.to, 'platform')
  assert.deepEqual(doors.filter(beyondJoin(join)), doors.filter(exit => exit.to !== 'platform'))
  assert.deepEqual(doors.filter(beyondJoin(null)), doors)
})
