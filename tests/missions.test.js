import assert from 'node:assert/strict'
import test from 'node:test'
import { NullEngine } from '@babylonjs/core/Engines/nullEngine.js'
import { FreeCamera } from '@babylonjs/core/Cameras/freeCamera.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { Scene } from '@babylonjs/core/scene.js'
// Each leg: objective, waypoints, wait before it, sneaking or not. tools/smoke_missions.py plays the same legs in the game.
import carefulRoutes from './mission-routes.json' with { type: 'json' }
import site from '../public/site.json' with { type: 'json' }
import oldYardLevel from '../tools/places/junkyard-level.json' with { type: 'json' }
import junkyard from '../public/junkyard.json' with { type: 'json' }
import office from '../public/office.json' with { type: 'json' }
import { installMission, movePlayer, walkSpeed } from '../src/mission.js'
import { missionWalk } from './mission-walk.js'
import { installPlaceMission, missionLevel, towCart } from '../src/missions.js'
import { canWalk } from '../src/place.js'
import { createStealth, normalizeLevel, stepStealth } from '../src/stealth.js'

const levels = {
  junkyard: normalizeLevel({ ...oldYardLevel, walk: junkyard.walk, obstacles: junkyard.obstacles,
    objectives: oldYardLevel.objectives.map((objective, index) => ({ ...objective, noise: [1.4, 1.6, 0][index] })) }),
  office: normalizeLevel(missionLevel('office', office))
}

function finishRoute(level, legs) {
  const dt = .05
  let at = level.spawn.slice(0, 2)
  const walk=missionWalk(level===levels.office ? 'office' : 'junkyard',level,at)
  let state = createStealth(level)
  let elapsed = 0

  function frame(input = {}) {
    state = stepStealth(level, state, { at, ...input }, dt)
    elapsed += dt
    assert.equal(state.caught, false, `Caught at ${at} after ${elapsed.toFixed(2)}s`)
  }

  for (const [id, waypoints, wait = 0, slow = true] of legs) {
    for (let i = 0; i < Math.round(wait / dt); i++) frame()
    for (const [x, z] of waypoints) {
      if (state.hidden) frame({ interact: true })
      let distance = Math.hypot(x - at[0], z - at[1])
      for (let i = 0; distance > .000001; i++) {
        assert.ok(i < 1000, `Could not reach ${x},${z}`)
        const next = walk(at,x,z,dt,slow)
        assert.notDeepEqual(next, at, `Blocked on the way to ${x},${z}`)
        at = next
        frame({ moving: true, slow, alternate: level === levels.office && state.progress === 2 })
        distance = Math.hypot(x - at[0], z - at[1])
      }
    }
    if (!id) continue
    const progress = state.progress
    const objective = level.objectives[progress]
    assert.equal(objective.id, id)
    if (level === levels.office && id === 'paper') {
      frame({ interact: true })
      for (let i = 0; i < 3; i++) frame({ alternate: true })
      const paperAt = at
      for (let i = 0; i < 6; i++) {
        at = walk(at, 1.75, 5.45, dt, true)
        frame({ moving: true, slow: true })
      }
      frame({ interact: true })
      assert.equal(state.hidden?.name, 'Under the controller’s desk')
      for (let i = 0; i < 50; i++) frame()
      frame({ interact: true })
      for (let i = 0; i < 6; i++) {
        at = walk(at, ...paperAt, dt, true)
        frame({ moving: true, slow: true })
      }
    }
    if (level === levels.office && id === 'wait') frame({ alternate: true })
    if (level === levels.office && id === 'return') frame({ alternate: true })
    const holding = !objective.hide
    frame({ interact: true, holding })
    if (objective.hide) assert.equal(state.hidden?.name, objective.hide === '*' ? 'Under the records desk' : objective.hide)
    for (let i = 0; state.progress === progress && i <= Math.ceil(objective.seconds / dt); i++) frame({ holding })
    assert.equal(state.progress, progress + 1, `Could not finish ${id}`)
  }
  assert.equal(state.progress, level.objectives.length)
}

function walkableFromSpawn(level) {
  const grid = 5
  const start = level.spawn.slice(0, 2).map(axis => Math.round(axis * grid))
  const queue = [start]
  const seen = new Set([start.join()])
  for (const [x, z] of queue) {
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const next = [x + dx, z + dz]
      const key = next.join()
      if (seen.has(key) || !canWalk(next[0] / grid, next[1] / grid, level.walk, level.obstacles)) continue
      if (!canWalk((x + dx / 2) / grid, (z + dz / 2) / grid, level.walk, level.obstacles)) continue
      seen.add(key)
      queue.push(next)
    }
  }
  return queue.map(point => point.map(axis => axis / grid))
}

for (const [name, level] of Object.entries(levels)) {
  test(`${name} can be finished by a careful route`, () => finishRoute(level, carefulRoutes[name]))

  test(`${name} objectives and hides connect to the spawn on the baked floor`, () => {
    const reachable = walkableFromSpawn(level)
    for (const { at: [x, z], radius = .6, id, name: hide } of [...level.objectives, ...level.hides]) {
      assert.ok(canWalk(x, z, level.walk, level.obstacles), `Blocked marker: ${id ?? hide}`)
      assert.ok(reachable.some(([a, b]) => Math.hypot(x - a, z - b) <= radius), `No route to ${id ?? hide}`)
    }
  })

  test(`${name} guards catch a straight run from the entry`, () => {
    const dt = .05
    let state = createStealth(level)
    let [x, z, yaw] = level.spawn
    for (let i = 0; i < 160 && !state.caught; i++) {
      const speed = dt * walkSpeed(false)
      const at = movePlayer(level, x, z, speed * Math.sin(yaw), speed * Math.cos(yaw))
      state = stepStealth(level, state, { at, moving: x !== at[0] || z !== at[1] }, dt)
      x = at[0]
      z = at[1]
    }
    assert.ok(state.caught)
  })
}

test('a place without a mission requires no scene, assets or DOM', async () => {
  assert.equal(await installPlaceMission(null, null, 'classroom', null), null)
  assert.equal(await installPlaceMission(null, null, 'constructor', null), null)
})

function browserFixture(t, reducedMotion = false) {
  function node() {
    const children = new Map()
    return {
      style: { setProperty() {} },
      append() {}, remove() {},
      querySelector(selector) {
        if (!children.has(selector)) children.set(selector, node())
        return children.get(selector)
      }
    }
  }
  const events = new EventTarget()
  const elements = []
  const document = { ...node(), body: node(), createElement() {
    const element = node()
    elements.push(element)
    return element
  } }
  const globals = {
    document, addEventListener: events.addEventListener.bind(events),
    matchMedia: () => ({ matches: reducedMotion })
  }
  for (const [name, value] of Object.entries(globals)) {
    const original = Object.getOwnPropertyDescriptor(globalThis, name)
    Object.defineProperty(globalThis, name, { value, configurable: true, writable: true })
    t.after(() => {
      if (original) Object.defineProperty(globalThis, name, original)
      else delete globalThis[name]
    })
  }
  const engine = new NullEngine()
  const scene = new Scene(engine)
  const camera = new FreeCamera('test', Vector3.Zero(), scene)
  t.mock.method(engine, 'getDeltaTime', () => 50)
  t.after(() => engine.dispose())
  return {
    scene, camera, elements,
    frame: () => scene.onBeforeRenderObservable.notifyObservers(scene),
    key(type, code) { events.dispatchEvent(Object.assign(new Event(type), { code })) }
  }
}

test('failed people assets leave visible guards and a corrupt save starts at the entry', async t => {
  const { scene, camera, frame } = browserFixture(t)
  const requested = []
  const saveKeys = []
  const mission = await installPlaceMission(scene, camera, 'site', site, {
    storage: { getItem(key) {
      saveKeys.push(key)
      return '{'
    } },
    async loadPerson(_, name, { assetRoot }) {
      requested.push(assetRoot + name + '.babylon')
      throw new Error('Missing local people file')
    }
  })
  const guards = scene.meshes.filter(mesh => mesh.name === 'guard capsule placeholder')
  assert.deepEqual([...new Set(saveKeys)], ['margin.mission.site', 'margin.mission.junkyard'])
  assert.deepEqual(requested, ['./people/shopkeeper.babylon', './people/guard.babylon'])
  assert.equal(guards.length, missionLevel('site', site).routes.length)
  assert.deepEqual(camera.position.asArray(), site.spawn.slice(0, 3))
  assert.equal(mission.complete, false)
  const start = guards.map(guard => guard.position.asArray())
  for (let i = 0; i < 30; i++) frame()
  assert.notDeepEqual(guards.map(guard => guard.position.asArray()), start)
  mission.dispose()
  assert.equal(scene.meshes.length, 0)
})

test('pause freezes player and patrols and releases keys before resume', async t => {
  const { scene, camera, frame, key } = browserFixture(t)
  let paused = false
  const mission = await installPlaceMission(scene, camera, 'office', office, {
    paused: () => paused,
    loadPerson: async () => { throw new Error('Missing local people file') },
    storage: { getItem() { throw new Error('Storage blocked') } }
  })
  const positions = () => scene.meshes.map(mesh => mesh.position.asArray())
  key('keydown', 'KeyW')
  frame()
  assert.ok(camera.position.x > office.spawn[0])
  const at = camera.position.asArray()
  const guards = positions()
  paused = true
  assert.equal(mission.syncPause(), true)
  for (let i = 0; i < 30; i++) frame()
  assert.deepEqual(camera.position.asArray(), at)
  assert.deepEqual(positions(), guards)
  paused = false
  for (let i = 0; i < 30; i++) frame()
  assert.deepEqual(camera.position.asArray(), at)
  assert.notDeepEqual(positions(), guards)
  key('keydown', 'KeyW')
  frame()
  assert.ok(camera.position.x > at[0])
  mission.dispose()
})

test('reduced-motion catch shows the stamp and retries from the saved checkpoint', async t => {
  const { scene, camera, elements, frame, key } = browserFixture(t, true)
  const mission = await installMission(scene, camera, levels.junkyard, {
    saveKey: 'test',
    storage: { getItem: () => '{"version":1,"progress":1,"checkpoint":0}' }
  })
  const [hud, card] = elements
  const stamp = hud.querySelector('.mission-fail')
  const objective = card.querySelector('strong')
  assert.equal(stamp.hidden, true)
  assert.equal(objective.textContent, oldYardLevel.objectives[1].label)
  key('keydown', 'KeyW')
  for (let i = 0; i < 80 && stamp.hidden; i++) frame()
  assert.equal(stamp.hidden, false)
  assert.equal(scene.animationTimeScale, 1)
  for (let i = 0; i < 9; i++) frame()
  key('keydown', 'Enter')
  frame()
  assert.equal(stamp.hidden, true)
  assert.deepEqual(camera.position.asArray(), junkyard.spawn.slice(0, 3))
  assert.equal(objective.textContent, oldYardLevel.objectives[1].label)
  mission.dispose()
})

test('a finished mission leaves an ordinary place on later visits', async () => {
  const storage = { getItem: () => JSON.stringify({ version: 1, progress: levels.office.objectives.length, checkpoint: 2 }) }
  assert.equal(await installPlaceMission(null, null, 'office', office, { storage }), null)
})

test('the handcart follows the careful walk to the store and out without entering a wall', () => {
  const clear = (x, z) => canWalk(x, z, junkyard.walk, junkyard.obstacles)
  const handcart = { position: { x: 8.95, z: 2.31 }, rotation: { y: 0 } }
  const tow = towCart({ handcart }, clear)
  let [x, z] = [8.95, 2.31]
  for (const [a, b] of carefulRoutes.junkyard.slice(1).flatMap(leg => leg[1])) {
    const steps = Math.ceil(Math.hypot(a - x, b - z) / .05), [dx, dz] = [(a - x) / steps, (b - z) / steps]
    for (let i = 0; i < steps; i++) {
      tow({ progress: 1 }, { x: x += dx, z: z += dz }, 0, false)
      const cart = handcart.position
      assert.ok(clear(cart.x, cart.z), `cart in a wall at ${cart.x}, ${cart.z}`)
      assert.ok(Math.hypot(cart.x - x, cart.z - z) < 1.6)
    }
  }
  tow({ progress: 1 }, { x: 0, z: -10.5 }, 0, true) // a retry at the gate, with the wall right behind
  assert.ok(clear(handcart.position.x, handcart.position.z))
})

test('a mission with a final choice keeps its previous checkpoint until the choice saves', t => {
  const { scene, frame, camera, key } = browserFixture(t)
  const saved = { version: 1, progress: 2, checkpoint: 0 }
  const writes = []
  const level = {
    spawn: [0, 0, 0], walk: [-3, 3, -3, 3], checkpoints: [[0, 0]],
    objectives: [
      { id: 'cart', at: [0, 0] },
      { id: 'bag', at: [0, 0] },
      { id: 'exit', at: [0, 0] }
    ]
  }
  const completed = []
  const mission = installMission(scene, camera, level, {
    saveKey: 'test', saved,
    storage: { setItem: (_, value) => writes.push(JSON.parse(value)) },
    saveOnComplete: false,
    onComplete: state => completed.push(state.checkpoint)
  })
  key('keydown', 'KeyE')
  frame()
  frame()
  assert.equal(mission.complete, true)
  assert.deepEqual(completed, [0])
  assert.deepEqual(writes, [])
})
