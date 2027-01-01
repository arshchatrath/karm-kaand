import { LoadAssetContainerAsync } from '@babylonjs/core/Loading/sceneLoader.js'
import '@babylonjs/core/Loading/Plugins/babylonFileLoader.js'
import { DirectionalLight } from '@babylonjs/core/Lights/directionalLight.js'
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { Texture } from '@babylonjs/core/Materials/Textures/texture.js'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { Matrix, Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { liveLight } from './live-light.js'
import { loadPerson } from './people.js'
import driverPose from './auto-driver-pose.json' with { type: 'json' }

export async function loadAutoDriver(scene) {
  const driver=await loadPerson(scene,'shopkeeper',{
    assetRoot:(import.meta.env?.BASE_URL ?? './')+'people/',
    shadow:false,softSkin:false
  })
  scene.stopAnimation(driver.skeleton)
  for (const bone of driver.skeleton.bones) bone._matrix=Matrix.FromArray(driverPose[bone.name])
  driver.root.setEnabled(false)
  return driver
}

const START_X = -36.8
const MAIN_LANE_Z = 1.85
const TURN_X = -4.95
const TURN_RADIUS = 3.6
const BRANCH_X = TURN_X + TURN_RADIUS
const TURN_IN = TURN_X - START_X
const TURN_OUT = TURN_IN + Math.PI / 2 * TURN_RADIUS
const BRANCH_START_Z = MAIN_LANE_Z + TURN_RADIUS
const PARK_Z = 25.6
export const ROAD_TRIP_METRES = TURN_OUT + PARK_Z - BRANCH_START_Z

const HALF_WIDTH = .68
const HALF_LENGTH = 1.3
const MAX_SPEED = 5.2
const ACCELERATION = 1.45
const BRAKING = 3.4
const STEP = .2
const LOOK_AHEAD = 6
const STOP_GAP = .45
const DETAIL_DISTANCE = 8
const DETAIL_SPEED = .5

/** Positive Z is left when heading east (+X). The left turn enters the -X branch lane. */
export function roadTrafficPose(distance) {
  if (distance <= TURN_IN) return { x: START_X + distance, z: MAIN_LANE_Z, yaw: Math.PI / 2 }
  if (distance < TURN_OUT) {
    const angle = (distance - TURN_IN) / TURN_RADIUS
    return {
      x: TURN_X + TURN_RADIUS * Math.sin(angle),
      z: BRANCH_START_Z - TURN_RADIUS * Math.cos(angle),
      yaw: Math.PI / 2 - angle,
    }
  }
  const z = BRANCH_START_Z + distance - TURN_OUT
  // Ease a little left towards the kerb, leaving the footpath and site entrance clear.
  const park = Math.min(1, Math.max(0, (z - 20) / 5))
  return { x: BRANCH_X - .64 * park ** 2 * (3 - 2 * park), z, yaw: Math.atan(-.768 * park * (1 - park)) }
}

function setFootprint(box, { x, z, yaw }) {
  const alongX = Math.abs(Math.sin(yaw)), alongZ = Math.abs(Math.cos(yaw))
  box[0] = x
  box[1] = z
  box[2] = 2 * (HALF_WIDTH * alongZ + HALF_LENGTH * alongX)
  box[3] = 2 * (HALF_WIDTH * alongX + HALF_LENGTH * alongZ)
}

function overlaps([x, z, w, d], [a, b, width, depth], margin = 0) {
  return Math.abs(x - a) < (w + width) / 2 + margin && Math.abs(z - b) < (d + depth) / 2 + margin
}

function speedLimit(distance) {
  if (distance < TURN_OUT) return Math.min(MAX_SPEED, 2.5 + Math.max(0, TURN_IN - distance) * .5)
  const left = ROAD_TRIP_METRES - distance
  return Math.min(MAX_SPEED, 1.8 + Math.max(0, left - 5) * .5, Math.sqrt(2 * BRAKING * left))
}

/** metre-scale local motion shared by the scene and CPU tests. */
export function createRoadTraffic(obstacles) {
  let distance = 0, speed = 0, wait = 0
  let pose = roadTrafficPose(0)
  const footprint = [], probe = [], pedestrian = [0, 0, 1.12, 1.12]
  setFootprint(footprint, pose)

  function roomAhead(position) {
    const ahead = Math.min(LOOK_AHEAD, ROAD_TRIP_METRES - distance)
    pedestrian[0] = position.x
    pedestrian[1] = position.z
    for (let offset = 0; ; offset = Math.min(ahead, offset + STEP)) {
      setFootprint(probe, roadTrafficPose(distance + offset))
      if (overlaps(probe, pedestrian) || obstacles.some(box => box !== footprint && overlaps(probe, box, .11))) {
        return Math.max(0, offset - STEP - STOP_GAP)
      }
      if (offset >= ahead) return ahead
    }
  }

  return {
    footprint,
    get pose() { return pose },
    get distance() { return distance },
    get speed() { return speed },
    spawnClear(position) {
      return !overlaps(footprint, [position.x, position.z, .6, .6]) &&
        !obstacles.some(box => box !== footprint && overlaps(footprint, box, .11))
    },
    advance(seconds, position) {
      if (distance === ROAD_TRIP_METRES || !(seconds > 0)) return false
      const dt = Math.min(seconds, .1) // a backgrounded tab cannot jump the vehicle down the road
      const room = roomAhead(position)
      if (room === 0) wait = .35
      else wait = Math.max(0, wait - dt)
      const target = wait ? 0 : Math.min(speedLimit(distance), Math.sqrt(2 * BRAKING * room))
      const nextSpeed = Math.max(speed - BRAKING * dt, Math.min(target, speed + ACCELERATION * dt))
      const travel = Math.min(room, nextSpeed * dt)
      speed = travel < nextSpeed * dt ? 0 : nextSpeed
      if (travel <= 0) return false
      distance = Math.min(ROAD_TRIP_METRES, distance + travel)
      if (distance === ROAD_TRIP_METRES) speed = 0
      pose = roadTrafficPose(distance)
      setFootprint(footprint, pose)
      return true
    },
  }
}

/** Waits for the textures and shaders of these meshes, but never for more than `limit` ms.
 * Babylon's forceCompilationAsync is not enough: for PBR it does not wait for textures. */
export async function drawable(meshes, limit = 10000) {
  const until = performance.now() + limit
  while (performance.now() < until && !meshes.every(mesh => mesh.isDisposed() || mesh.isReady(true))) {
    await new Promise(done => setTimeout(done, 16))
  }
}

/** Install after the player has been placed and the cast has joined the obstacle list. */
export async function installTraffic(scene, name, place, player, ride, driver) {
  if (name !== 'road' || scene.isDisposed) return null
  const { obstacles } = place
  const traffic = ride ?? createRoadTraffic(obstacles)
  if (!traffic.spawnClear(player.position)) return null

  const assetRoot = (import.meta.env?.BASE_URL ?? './') + 'traffic/'
  let container, pivot, paint, farPaint, sky, sun, follow, tick, onDispose, disposed = false
  const dispose = () => {
    if (disposed) return
    disposed = true
    scene.onBeforeRenderObservable.remove(tick)
    scene.onDisposeObservable.remove(onDispose)
    const index = obstacles.indexOf(traffic.footprint)
    if (index !== -1) obstacles.splice(index, 1)
    follow?.()
    sky?.dispose()
    sun?.dispose()
    farPaint?.dispose(false, false)
    paint?.dispose(false, true)
    driver?.dispose()
    container?.dispose()
    pivot?.dispose()
  }

  try {
    let detailed = true
    let response = await fetch(assetRoot + 'auto-detailed.babylon').catch(() => null)
    if (!response?.ok) {
      detailed = false
      response = await fetch(assetRoot + 'station-auto.babylon')
    }
    if (!response.ok) throw new Error('Could not load the Station Road auto')
    const data = await response.text()
    const live = await place.live?.()
    if (scene.isDisposed || !traffic.spawnClear(player.position)) return null
    container = await LoadAssetContainerAsync('data:' + data, scene, { pluginExtension: '.babylon' })
    if (scene.isDisposed || !traffic.spawnClear(player.position)) {
      dispose()
      return null
    }
    const [mesh, distant] = container.meshes
    container.addAllToScene()
    pivot = new TransformNode('Station Road traffic pivot', scene)
    paint = new PBRMaterial('auto bodywork and trim', scene)
    paint.albedoTexture = new Texture(assetRoot + (detailed ? 'auto-colour.webp' : 'station-auto.webp'), scene)
    paint.metallic = detailed ? 1 : .12
    paint.roughness = detailed ? 1 : .68
    if (detailed) {
      paint.bumpTexture = new Texture(assetRoot + 'auto-normal.webp', scene)
      paint.bumpTexture.level = .62
      paint.metallicTexture = new Texture(assetRoot + 'auto-surface.webp', scene)
      paint.metallicTexture.gammaSpace = false
      paint.useAmbientOcclusionFromMetallicTextureRed = true
      paint.useRoughnessFromMetallicTextureGreen = true
      paint.useRoughnessFromMetallicTextureAlpha = false
      paint.useMetallnessFromMetallicTextureBlue = true
    }
    paint.backFaceCulling = false
    if (distant) {
      mesh.addLODLevel(DETAIL_DISTANCE, distant)
      farPaint = new PBRMaterial('distant auto bodywork', scene)
      farPaint.albedoTexture = paint.albedoTexture
      farPaint.metallic = .12
      farPaint.roughness = .68
      farPaint.backFaceCulling = false
    }
    for (const piece of container.meshes) {
      piece.parent = pivot
      piece.material = piece === distant ? farPaint : paint
      piece.isPickable = false
    }

    sky = new HemisphericLight('traffic sky', Vector3.Up(), scene)
    sky.groundColor = new Color3(.38, .34, .29)
    sky.intensity = 1.1
    sky.includedOnlyMeshes = [...container.meshes]
    const daylight = place.effects?.sun
    sun = new DirectionalLight('traffic sun', Vector3.FromArray(daylight?.to ?? [-.4, -1, .3]).normalize(), scene)
    if (daylight) sun.diffuse = Color3.FromArray(daylight.colour).scale(1 / Math.max(...daylight.colour))
    sun.intensity = 1.55
    sun.includedOnlyMeshes = [...container.meshes]

    const setPose = () => {
      const { x, z, yaw, y = 0 } = traffic.pose
      pivot.position.set(x, y + .012, z)
      pivot.rotation.y = yaw
      pivot.computeWorldMatrix(true) // the floor shadow reads the new pose in the same frame
    }
    setPose()
    // Nobody takes a seat until the auto and its driver can be drawn, or they ride along on thin air.
    if (ride) {
      pivot.setEnabled(false)
      await drawable([...container.meshes, ...driver?.root.getChildMeshes() ?? []])
      if (scene.isDisposed) {
        dispose()
        return null
      }
      pivot.setEnabled(true)
    }
    const passengerSeat = ride && new TransformNode('auto passenger seat', scene)
    if (passengerSeat) {
      passengerSeat.parent = pivot
      passengerSeat.position.set(-.12, .63, -.65)
    }
    if (driver) {
      driver.root.name='auto driver'
      driver.root.parent=pivot
      driver.root.position.set(0,.32,.51)
      driver.root.rotation.y=Math.PI
      driver.root.scaling.y=.90
      driver.root.setEnabled(true)
    }
    if (!ride) obstacles.push(traffic.footprint)
    let detailedParked = true
    tick = scene.onBeforeRenderObservable.add(() => {
      if (traffic.advance(scene.getEngine().getDeltaTime() / 1000, player.position)) setPose()
      if (ride || !distant) return
      const slowEnough = traffic.speed <= DETAIL_SPEED
      if (slowEnough === detailedParked) return
      detailedParked = slowEnough
      mesh.removeLODLevel(distant)
      mesh.addLODLevel(detailedParked ? DETAIL_DISTANCE : 0, distant)
    }, -1, Boolean(ride))
    const followLight = live?.follow ?? liveLight(scene, () => ({ level: 1, height: .014 }))
    follow = followLight(pivot, { width: 1.95, depth: 3.2 })
    onDispose = scene.onDisposeObservable.add(dispose)
    return { mesh, traffic, passengerSeat, dispose }
  } catch (error) {
    dispose()
    if (!scene.isDisposed) console.warn('Station Road auto left out:', error.message)
    return null
  }
}
