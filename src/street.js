import { Vector3, Vector4 } from '@babylonjs/core/Maths/math.vector'
import { Plane } from '@babylonjs/core/Maths/math.plane'
import { BoundingBox } from '@babylonjs/core/Culling/boundingBox'
import { Constants } from '@babylonjs/core/Engines/constants'
import { TransformNode } from '@babylonjs/core/Meshes/transformNode'
import { Mesh } from '@babylonjs/core/Meshes/mesh'
import '@babylonjs/core/Meshes/thinInstanceMesh'
import { shopOpenings, shutterMatrices } from './shutters.js'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData'
import { VertexBuffer } from '@babylonjs/core/Buffers/buffer'
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder'
import { ShaderMaterial } from '@babylonjs/core/Materials/shaderMaterial'
import { MirrorTexture } from '@babylonjs/core/Materials/Textures/mirrorTexture'
import { Texture } from '@babylonjs/core/Materials/Textures/texture'
import { bakedShader, bumpPixels, noiseHeight, skyShader } from './atmosphere'
import { peopleShadow, pickLight } from './people-shadow.js'
import { loadTiles, readTile, tile, tileSize } from './scan-tiles.js'
import { cameraClearance } from './chase-camera'
import { floorLight, liveLight } from './live-light'
import { installMotes } from './motes'
import { framePart, moveEffects, mover } from './joins.js'
import { restoreVijayStairs, vijayStairHeight } from './vijay-stairs.js'
import { coachingBounds, extendCoachingStreet } from './coaching-interior.js'
import { extendCoachingStairs, openStairBounds, stairFloors } from './coaching-stairs.js'
import { eastBendWalk, extendEastBend, openEastBend } from './east-bend.js'
import { decodeExterior, readEffects, swayWeights } from './place'
import { lightFromSky, loadSky, skyTurn } from './sky'
import { extendStationRoad, openStationBounds, stationLight } from './station-kabadi.js'
import { houseLightZones } from './house-story.js'
import { sections } from './world-layout.js'
import { openKabadi, openWorldRoad, openWorldStreet, trimWorldGuest } from './world-geometry.js'
import { extendUpperLane, extendUpperStreet, kabadiSeam, openUpperLaneBounds, upperLaneHeight } from './upper-lane.js'

const base = import.meta.env.BASE_URL
const NOON = [0, -1, 0]
const REACH = 20 // metres from which the city's puddles hold a reflection

// Stone chips in tar: each pixel is lit by where it sits on its nearest chip. Wraps at the edges, averages to mid grey.
export function grainPixels(size = 256, cells = 30) {
  let seed = 1729
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const chips = Array.from({ length: cells * cells }, () => [random(), random(), random()])
  const values = new Float32Array(size * size)
  let sum = 0
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const u = x / size * cells, v = y / size * cells
    const column = Math.floor(u), row = Math.floor(v)
    let first = 9, second = 9, value = 0
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
      const chip = chips[(row + j + cells) % cells * cells + (column + i + cells) % cells]
      const dx = column + i + chip[0] - u, dy = row + j + chip[1] - v
      const gap = Math.hypot(dx, dy)
      if (gap < first) {
        second = first
        first = gap
        value = chip[2] * .5 + (dx + dy) * .35
      } else if (gap < second) second = gap
    }
    sum += values[y * size + x] = value + Math.min(1, (second - first) * 3) * .45
  }
  const mean = sum / values.length
  const pixels = new Uint8Array(values.length * 4)
  values.forEach((value, i) => pixels.fill(Math.max(0, Math.min(255, 127.5 + (value - mean) * 150)), i * 4, i * 4 + 4))
  return pixels
}

async function request(file) {
  const response = await fetch(base + file)
  if (!response.ok) throw new Error('Could not load ' + file)
  return response
}

async function bakedData(id) {
  const [metadata, buffer] = await Promise.all([
    request(id + '.json').then(r => r.json()),
    request(id + '.bin').then(r => r.arrayBuffer())
  ])
  return decodeExterior(metadata, buffer)
}

const surfaceTiles = {
  tar: () => bumpPixels(Float32Array.from({ length: 256 * 256 }, ((chips, _, i) => chips[i * 4] / 255).bind(null, grainPixels())), 256, .8),
  plaster: () => bumpPixels(noiseHeight(256, [[4, 5, .3], [11, 9, .3], [31, 29, .2], [83, 80, .2]]), 256, 3),
  metal: () => bumpPixels(noiseHeight(256, [[3, 3, .55], [7, 6, .35], [90, 90, .1]]), 256, 3)
}

function scanTiles(scene, data, kind) {
  const { slopes, height } = readTile(data, kind), relief = new Uint8Array(slopes.length)
  height.forEach((h, i) => { relief[i * 4] = h })
  return { bumps: tile(scene, slopes, tileSize), relief: tile(scene, relief, tileSize) }
}

// Mains tubes stutter in short bursts, bulbs only breathe. 1 is full light.
export function flicker(kind, time, seed = 0) {
  if (kind === 'bulb') return 1 - .05 * (.5 + .5 * Math.sin(time * 9 + seed) * Math.sin(time * 5.3 + seed * 2))
  const spell = Math.sin(time * .43 + seed) + Math.sin(time * .27 + seed * 3)
  if (spell < 1.25) return 1
  return Math.sin(time * 47) + Math.sin(time * 31 + seed) > .3 ? .35 : .95
}

/** effects is the place's own entry in place.js. cinema false keeps the look and drops what costs frame time.
 * built: a small opening made in this place's own fence or wall, with the same fields as a join's.
 * join: an entry of joins.js with the guest's prefix and effects. moved: set on the guest's own call. */
export async function installBakedPlace(scene, prefix, effects, cinema = true, { join, moved, built, section } = {}) {
  const nativePrefix = prefix === 'basti-night' ? prefix : prefix.replace(/-night$/, '')
  const placement = section && mover(section)
  const root = placement && new TransformNode(section.id + ' geometry', scene)
  if (root) {
    root.position.set(...section.at)
    root.rotation.y = -section.turn * Math.PI / 2
  }
  const cleanup = [], own = resource => { cleanup.push(() => resource.dispose()); return resource }
  const observe = (observable, callback) => {
    const observer = observable.add(callback)
    cleanup.push(() => observable.remove(observer))
  }
  const dispose = () => {
    for (const close of cleanup.splice(0).reverse()) close()
    root?.dispose()
  }
  const move = join && mover(join)
  const guestLoading = join && installBakedPlace(scene, join.prefix, moveEffects(join.effects, move, join.at[1]), cinema, { moved: { ...join, move }, section })
  guestLoading?.catch(() => {}) // reported where it is awaited
  try {
  const [data, bend, shutter] = await Promise.all([
    bakedData(prefix),
    section && nativePrefix === 'road' && bakedData(prefix.endsWith('-night') ? 'bend-night' : 'bend'),
    ['road','exterior','studio'].includes(nativePrefix) && bakedData('shutter')
  ])
  if (nativePrefix === 'road' && !section) extendEastBend(data)
  if (moved?.to === 'basti') restoreVijayStairs(data)
  if (nativePrefix === 'exterior') {
    extendCoachingStreet(data)
    extendCoachingStairs(data)
  }
  const cuts = (join ?? built)?.open ?? moved?.trim
  data.join = join
  if (join?.remove) data.obstacles = data.obstacles.filter(box => !join.remove.some(gone => gone.every((value, i) => value === box[i])))
  if (join ?? built) {
    const { frame, patch } = join ?? built
    const groups = frame[0]?.boxes ? frame : [{ dim: 1, boxes: frame }]
    const added = groups.map(({ dim, boxes }, i) => {
      const part = framePart(data.parts, { frame: boxes, patch })
      return part && { ...part, name: 'gateway' + (i || ''), scale: part.scale * dim }
    })
    for (const part of data.parts) part.cuts = part.cuts ? [...part.cuts, ...cuts] : cuts
    data.parts.push(...added.filter(Boolean))
    if (join?.to === 'basti') extendUpperStreet(data, { kabadi: Boolean(section) })
  }
  // After the join's cuts, which belong to the station's own geometry.
  if (nativePrefix === 'road') extendStationRoad(data, section ? openKabadi(section.access) : [], section?.at)
  if (moved) {
    for (const part of data.parts) Object.assign(part, { positions: moved.move.positions(part.positions), cuts })
    data.obstacles = data.obstacles.map(moved.move.box)
    const [x0, x1, z0, z1] = data.walk, a = moved.move.flat(x0, z0), b = moved.move.flat(x1, z1)
    data.walk = [Math.min(a[0], b[0]), Math.max(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[1], b[1])]
    if (moved.to === 'basti') {
      if (section) {
        const a = moved.move.point([-.84, 1.20, 4.29]), b = moved.move.point([-.39, 1.72, 4.77])
        const bag = data.parts.find(part => part.name === 'things')
        if (bag) bag.cuts = [...bag.cuts ?? [], [
          ...a.map((n, i) => Math.min(n, b[i])), ...a.map((n, i) => Math.max(n, b[i]))
        ]]
      }
      extendUpperLane(data, { kabadi: Boolean(section) })
      // The lane's paving lies a storey up, where floorLight would not look for it.
      for (const part of data.parts) if (part.name === 'upper-lane-ground') part.floorY = kabadiSeam.y
    }
  }
  if (section && !moved && nativePrefix !== 'road' && nativePrefix !== 'exterior') trimWorldGuest(data, section.id, section.access, section.phase)
  const { good, bad } = readEffects(effects, data.parts.map(part => part.name))
  if (bad.length) console.warn(prefix + ': effects left out: ' + bad.join(', '))
  const { sky, haze, lamps, shafts, sway, bounce } = good
  const { surfaces, water, motes } = cinema ? good : {}
  const sun = good.sun ?? { to: NOON, colour: [0, 0, 0] }
  const textures = new Map(data.parts.map(({texture}) => [texture, null]))
  for (const part of [...bend?.parts ?? [], ...shutter?.parts ?? []]) textures.set(part.texture, null)
  const skyLoading = sky ? loadSky(scene, sky.mood) : null // a missing sky leaves the two baked colours
  await Promise.all([...textures.keys()].map(file => new Promise((resolve, reject) => {
    const texture = new Texture(base + file, scene, false, true, Texture.TRILINEAR_SAMPLINGMODE,
      resolve, () => reject(new Error('Could not load ' + file)))
    texture.anisotropicFilteringLevel = 8
    texture.wrapU = texture.wrapV = Texture.CLAMP_ADDRESSMODE
    textures.set(file, own(texture))
  })))
  const photo = await skyLoading
  if (photo && !(section?.sky && !moved)) own(photo)
  const guest = await guestLoading
  if (guest) cleanup.push(guest.dispose)
  if (guest) {
    data.walk = join.walk
    data.obstacles = [...data.obstacles, ...guest.obstacles, ...join.blocks]
  }
  const stationWalk = data.walk
  if (nativePrefix === 'road') {
    openStationBounds(data, section ? openKabadi(section.access) : [])
    if (section) openWorldRoad(data, section.access, section.phase, bend)
    else openEastBend(data)
  }
  if (nativePrefix === 'exterior') {
    coachingBounds(data)
    if (data.parts.some(part => part.name === 'stairs-stone')) {
      openStairBounds(data)
      openUpperLaneBounds(data, { kabadi: Boolean(section) })
      data.floors = stairFloors(data.walk)
    }
  }

  if (section && nativePrefix === 'exterior') openWorldStreet(data)

  const cast = cinema ? peopleShadow(scene) : null
  if (cast) {
    // Shadows are thrown in world metres, and a joined place answers for its own floor.
    const point = placement ? placement.point : at => at, aim = placement ? placement.aim : to => to
    const local = placement ? (x, z) => { const [a, , b] = placement.localPoint([x, 0, z]); return [a, b] } : (x, z) => [x, z]
    const clearance = good.sun && cameraClearance({ ...data })
    const light = {
      sun: good.sun && { ...good.sun, to: aim(good.sun.to) }, lamps: (lamps ?? []).map(lamp => point(lamp.at)),
      open: (at, to) => {
        const a = placement ? placement.localPoint(at) : at, [x, y, z] = good.sun.to, far = 9 / Math.hypot(x, y, z)
        return clearance(...a, -x * far, -y * far, -z * far) >= 1
      }
    }
    const [x0, x1, z0, z1] = moved ? data.walk : join?.lit ?? data.walk
    own(cast.add({
      holds: (x, z) => { const [a, b] = local(x, z); return moved?.inside ? moved.inside(a, b) : a >= x0 && a <= x1 && b >= z0 && b <= z1 },
      pick: at => pickLight(light, at)
    }))
  }

  const turn = sky ? skyTurn(sky.mood, sun.to) : 0
  const skyLook = [Math.cos(turn), Math.sin(turn), sky?.level ?? 1]

  const still = matchMedia('(prefers-reduced-motion: reduce)')
  const clock = { time: 0, still: still.matches }

  // Everything that looks through the air shares these defines and values.
  const airDefines = [haze && '#define HAZE', lamps && '#define LAMPS ' + lamps.length, shafts && '#define SHAFTS ' + shafts.length].filter(Boolean)
  const airUniforms = ['eye', 'toSun', ...(haze ? ['hazeColour', 'hazeSun', 'hazeHeight'] : []),
    ...(lamps ? ['lampAt', 'lampColour', 'lampDim'] : []), ...(shafts ? ['shaftAt', 'shaftIn', 'shaftTo', 'shaftColour'] : [])]
  const unit = v => v.map(n => n / Math.hypot(...v))
  const lit = [], airy = []
  // Air and glow know no walls, so a room of its own counts only while the eye is in it. 1 inside, 0 half a metre outside.
  const inside = ([x, z, w, d]) => {
    const camera = scene.activeCamera?.globalPosition
    const eye = placement && camera ? Vector3.FromArray(placement.localPoint(camera.asArray())) : camera
    return eye ? Math.max(0, 1 - 2 * Math.hypot(Math.max(0, Math.abs(eye.x - x) - w), Math.max(0, Math.abs(eye.z - z) - d))) : 0
  }
  const giveAir = material => {
    material.setArray3('toSun', unit(sun.to).map(n => -n))
    if (haze) {
      material.setArray4('hazeColour', [...haze.colour, haze.density])
      airy.push(material)
      material.setArray3('hazeSun', haze.sun ?? [0, 0, 0])
      material.setArray3('hazeHeight', [haze.base ?? 0, haze.height, haze.start ?? 0])
    }
    if (lamps) {
      material.setArray4('lampColour', lamps.flatMap(({ colour, reach = 3 }) => [...colour, reach]))
      lit.push(material)
    }
    if (shafts) {
      material.setArray4('shaftAt', shafts.flatMap(({ at, strength = .02 }) => [...at, strength]))
      material.setArray4('shaftIn', shafts.flatMap(({ into, size }) => [...unit(into), size[0] / 2, size[1] / 2]))
      material.setArray4('shaftTo', shafts.flatMap(({ to = sun.to, length }) => [...unit(to), length]))
      material.setArray3('shaftColour', shafts.flatMap(({ colour }) => colour))
    }
    // The mirror draws the same meshes from below the floor, so the eye is asked for at every bind.
    material.onBindObservable.add(() => {
      const eye = scene._mirroredCameraPosition ?? scene.activeCamera.globalPosition
      material.getEffect().setVector3('eye', placement ? Vector3.FromArray(placement.localPoint(eye.asArray())) : eye)
    })
  }

  let mirror, mirrorOn = section ? 0 : 1
  const rough = water?.roughness > .3
  if (water) {
    const engine = scene.getEngine()
    // A rough floor blurs what it shows, so a quarter-size picture looks the same there and costs less.
    mirror = new MirrorTexture('floor mirror', { ratio: rough ? .25 : .5 }, scene, true,
      engine.getCaps().textureHalfFloatRender ? Constants.TEXTURETYPE_HALF_FLOAT : Constants.TEXTURETYPE_UNSIGNED_BYTE, Texture.TRILINEAR_SAMPLINGMODE)
    own(mirror)
    mirror.mirrorPlane = new Plane(0, -1, 0, water.height + (section?.at[1] ?? 0))
    mirror.renderParticles = false
    // Everything stands above the floor, so nothing needs cutting at it. A cutting plane would make the
    // graphics driver build a second version of every person's material, a freeze of seconds.
    mirror.onBeforeRenderObservable.add(() => { scene.clipPlane = null })
    mirror.renderList = []
  }

  let grain
  const packedDetail = surfaces && await loadTiles()
  const tiles = new Map()
  const moving = [], turning = []
  const renderParts = data.parts.slice()
  const sweep = section?.phase === 'night' && section.access.house === true &&
    ['road', 'house'].includes(section.id)
  const [houseX, , houseZ] = sections.house.at
  const beamOffset = sweep && [section.at[0] - houseX, section.at[2] - houseZ]
  if (shutter) {
    const doors = shopOpenings(nativePrefix, data, !!section)
    const light = section?.phase === 'night' || prefix.endsWith('-night') ? .21 : section?.phase === 'dusk' ? .45 : 1
    renderParts.push({ ...shutter.parts[0], name: 'roller-shutter', scale: shutter.parts[0].scale * light,
      matrices: shutterMatrices(doors) })
  }
  for (const part of renderParts) {
    if (part.hidden) continue // only the camera feels it
    if (section && part.name === 'neighbours') continue // towers without backs, made to be seen from this street alone
    if (part.name === 'sky' && (section || photo && !sky.dome)) continue // the photograph is sharper than its bake on a dome
    const mesh = own(new Mesh(part.name, scene))
    if (root) mesh.parent = root
    const vertices = new VertexData()
    Object.assign(vertices, { positions: part.positions, uvs: part.uvs, indices: part.indices })
    vertices.applyToMesh(mesh)
    if (part.matrices) mesh.thinInstanceSetBuffer('matrix', part.matrices, 16, true)
    // The connecting roads are cut from this place's own paint, so they keep its grain and surface too.
    const source = part.name === 'bend-ground' ? 'ground' :
      /^(kabadi|upper-lane)-/.test(part.name) ? data.parts.find(one => one.texture === part.texture).name : part.name
    const detail = data.detail?.[source]
    const surface = surfaces?.[source]
    const areas = photo && surface?.gloss > 0 ? surface.areas : null
    const pools = water?.part === part.name ? water.pools : null
    const zones = sway?.filter(zone => zone.part === part.name)
    const fan = good.fans?.find(fan => fan.part === part.name)
    const receivesShadow = cast && part.name !== 'sky' && part.name !== 'skyline' && !fan && !zones?.length
    if (zones?.length) mesh.setVerticesBuffer(new VertexBuffer(scene.getEngine(), swayWeights(part.positions, zones), 'sway', false, false, 1))
    const bouncePart = bounce && part.name !== 'sky' && part.name !== 'skyline'
    const sweepPart = sweep && !['sky', 'skyline'].includes(part.name)
    const defines = [...airDefines, part.tint && '#define BAKED_TINT', sweepPart && '#define HOUSE_SWEEP', detail && '#define GRAIN', surface && '#define SURFACE', surface && packedDetail && '#define SCAN_TILE', areas && '#define GLOSS ' + areas.length,
      pools && '#define POOLS ' + pools.length, bouncePart && '#define BOUNCE', zones?.length && '#define SWAY', receivesShadow && '#define CAST',
      part.cuts && '#define CUTS ' + part.cuts.length].filter(Boolean)
    const material = new ShaderMaterial(part.name, scene, bakedShader, {
      attributes: ['position', 'uv', ...(zones?.length ? ['sway'] : [])],
      uniforms: ['worldViewProjection', 'gain', 'time', 'metres', 'strength', 'fade', 'bumpShape', 'sunColour', 'skyTurn', 'glossAreas', 'screen', 'pools', 'wetness', 'mirrorHeight', 'mirrorOn', 'cutLow', 'cutHigh', 'bounce', ...airUniforms,
        ...(receivesShadow ? ['castMatrix', 'castShape', 'castWay'] : []), ...(part.tint ? ['bakedTint'] : []),
        ...(sweepPart ? ['beamHeight', 'beamOffset', 'beamZones', 'beamAt', 'beamAim'] : [])],
      samplers: ['baked', ...(detail ? ['grain'] : []), ...(surface ? ['bumps'] : []), ...(surface && packedDetail ? ['relief'] : []), ...(areas ? ['sky'] : []), ...(pools ? ['mirror'] : []), ...(receivesShadow ? ['castMap'] : [])],
      defines
    })
    own(material)
    giveAir(material)
    if (part.tint) material.setArray3('bakedTint',part.tint)
    if (sweepPart) {
      material.setFloat('beamHeight',2.16-section.at[1])
      material.setArray2('beamOffset', beamOffset)
      material.setArray4('beamZones', houseLightZones.flat())
      material.onBindObservable.add(() => {
        const beams = scene.metadata?.houseBeams
        const effect = material.getEffect()
        effect.setArray4('beamAt', beams?.flatMap(beam => [...beam.at, beam.range, Math.cos(beam.angle)]) ?? [0, 0, 0, 1, 0, 0, 0, 1])
        effect.setArray2('beamAim', beams?.flatMap(beam => [Math.sin(beam.yaw), Math.cos(beam.yaw)]) ?? [0, 0, 0, 0])
      })
    }
    if (bouncePart) material.setArray3('bounce', bounce)
    if (part.cuts) {
      material.setArray3('cutLow', part.cuts.flatMap(cut => cut.slice(0, 3)))
      material.setArray3('cutHigh', part.cuts.flatMap(cut => cut.slice(3)))
    }
    if (receivesShadow) {
      material.onBindObservable.add(() => cast.bind(material.getEffect(), root))
    }
    if (detail) {
      grain ??= own(tile(scene, grainPixels(), 256))
      material.setTexture('grain', grain)
      for (const key of ['metres', 'strength', 'fade']) material.setFloat(key, detail[key])
    }
    if (surface) {
      if (!tiles.has(surface.kind)) {
        const fallback = surfaceTiles[surface.kind] ?? surfaceTiles.plaster
        tiles.set(surface.kind, packedDetail
          ? scanTiles(scene, packedDetail, surface.kind)
          : { bumps: tile(scene, fallback(), tileSize) })
        const { bumps, relief } = tiles.get(surface.kind)
        own(bumps)
        if (relief) own(relief)
      }
      const { bumps, relief } = tiles.get(surface.kind)
      material.setTexture('bumps', bumps)
      if (relief) material.setTexture('relief', relief)
      material.setArray4('bumpShape', [surface.metres, surface.depth, surface.gloss, surface.fade])
      material.setArray3('sunColour', sun.colour)
    }
    if (areas) {
      material.setTexture('sky', photo)
      material.setArray3('skyTurn', skyLook)
      material.setArray4('glossAreas', areas.flat())
    }
    if (pools) {
      material.setTexture('mirror', mirror)
      material.setFloat('mirrorHeight', water.height)
      material.setArray4('pools', pools.flat())
      material.setArray4('wetness', [water.roughness ?? .1, water.ripple ?? .0006, water.strength ?? 1, water.cool ? water.edge ?? .014 : 0])
      material.onBindObservable.add(() => {
        const engine = scene.getEngine()
        material.getEffect().setFloat2('screen', engine.getRenderWidth(), engine.getRenderHeight())
        material.getEffect().setFloat('mirrorOn', mirrorOn)
      })
    } else mirror?.renderList.push(mesh)
    if (zones?.length) moving.push(material)
    material.setTexture('baked', textures.get(part.texture))
    material.setFloat('gain', part.scale)
    mesh.material = material
    if (fan) {
      mesh.setPivotPoint(Vector3.FromArray(fan.pivot))
      turning.push([mesh, fan.radiansPerSecond])
    }
  }

  let dome
  if (!moved && (!section || section.sky)) {
  dome = CreateBox('street-sky', { size: 1000 }, scene)
  if (!section) own(dome)
  dome.infiniteDistance = true
  dome.isPickable = false
  const material = new ShaderMaterial('street-sky', scene, skyShader, {
    attributes: ['position'], uniforms: ['worldViewProjection', 'horizon', 'top', 'skyTurn', 'skyTint', ...airUniforms],
    samplers: photo ? ['sky'] : [], defines: photo ? [...airDefines, '#define PHOTO'] : airDefines
  })
  if (!section) own(material)
  material.backFaceCulling = false
  material.setVector3('top', Vector3.FromArray(data.sky.top))
  material.setVector3('horizon', Vector3.FromArray(data.sky.horizon))
  if (photo) {
    material.setTexture('sky', photo)
    material.setArray3('skyTurn', skyLook)
    material.setArray3('skyTint', sky.tint ?? [1, 1, 1])
  }
  giveAir(material)
  dome.material = material
  mirror?.renderList.push(dome)
  }

  // The mote shader uses world coordinates directly, bypassing the section root.
  const clouds = motes && placement ? moveEffects({ motes }, placement, section.at[1]).motes : motes
  const moveMotes = clouds ? installMotes(scene, clouds, clock, own) : null
  const lift = section?.at[1] ?? 0
  const pools = water?.pools.map(([x, z, w, d]) => {
    const corners = [[x - w, 0, z - d], [x + w, 0, z + d]].map(at => placement ? placement.point(at) : at)
    const edge = (k, pick) => pick(corners[0][k], corners[1][k])
    return new BoundingBox(new Vector3(edge(0, Math.min), water.height + lift - .02, edge(2, Math.min)), new Vector3(edge(0, Math.max), water.height + lift + .02, edge(2, Math.max)))
  })
  const tick = () => {
    clock.still = still.matches
    const passed = clock.still ? 0 : Math.min(.05, scene.getEngine().getDeltaTime() / 1000)
    clock.time += passed
    for (const [mesh, speed] of turning) mesh.rotation.y += speed * passed
    for (const m of moving) m.setFloat('time', clock.time)
    if (haze?.room) {
      const density = haze.density * (1 - inside(haze.room) / 2)
      for (const m of airy) m.setArray4('hazeColour', [...haze.colour, density])
    }
    if (lamps) {
      const glow = lamps.map((lamp, i) => lamp.flicker && !clock.still ? flicker(lamp.flicker, clock.time, i * 1.7) : 1)
      const at = lamps.flatMap((lamp, i) => [...lamp.at, (lamp.strength ?? .01) * glow[i] * (lamp.room ? inside(lamp.room) : 1)])
      for (const m of lit) {
        m.setArray4('lampAt', at)
        m.setFloats('lampDim', glow.map(g => (1 - g) * .8))
      }
    }
    moveMotes?.()
  }
  tick()
  observe(scene.onBeforeRenderObservable, tick)
  if (mirror) {
    // The second drawing of the place is paid for only while some water is in view.
    // In the city that also means close by, and the water dries out of sight before its mirror stops.
    const still = mirror.renderList
    let frame = 0
    observe(scene.onBeforeRenderObservable, () => {
      const camera = scene.activeCamera, eye = camera?.globalPosition
      let near = Infinity
      for (const box of pools) if (camera?.isInFrustum(box)) {
        const dx = Math.max(box.minimumWorld.x - eye.x, 0, eye.x - box.maximumWorld.x), dz = Math.max(box.minimumWorld.z - eye.z, 0, eye.z - box.maximumWorld.z)
        near = Math.min(near, Math.hypot(dx, dz))
      }
      if (section) mirrorOn = Math.max(0, Math.min(1, (REACH - near) / 6))
      const seen = section ? mirrorOn > 0 : near < Infinity
      const at = scene.customRenderTargets.indexOf(mirror)
      if (seen && at < 0) scene.customRenderTargets.push(mirror)
      else if (!seen && at >= 0) scene.customRenderTargets.splice(at, 1)
      if (!section || !seen || frame++ % 15) return
      const people = scene.rootNodes.filter(root => root instanceof TransformNode && !root.name.endsWith(' geometry') && root.isEnabled() &&
        Math.hypot(root.position.x - eye.x, root.position.z - eye.z) < 12)
        .flatMap(root => root.getChildMeshes()).filter(mesh => !/shadow|strands/.test(mesh.name) && mesh.isVisible)
      const sky = scene.getMeshByName('street-sky')
      mirror.renderList = [...still, ...(sky && !still.includes(sky) ? [sky] : []), ...people]
    })
    cleanup.push(() => {
      const at = scene.customRenderTargets.indexOf(mirror)
      if (at >= 0) scene.customRenderTargets.splice(at, 1)
    })
  }

  const floorParts = data.parts
  const mirrors = [mirror, guest?.mirror].filter(Boolean)
  if (guest) {
    guest.mirror?.renderList.push(dome)
    data.parts = [...data.parts, ...guest.parts]
  }
  let floorWalk = join?.lit ?? (prefix === 'road' ? stationWalk : data.walk)
  // Upper Lane runs past the edges of both floors it joins.
  const [laneWest, laneEast] = kabadiSeam.span
  if (nativePrefix === 'road' && !section) floorWalk = eastBendWalk(floorWalk)
  if (moved?.to === 'basti') floorWalk = [Math.min(floorWalk[0], laneWest), Math.max(floorWalk[1], laneEast), floorWalk[2], kabadiSeam.at[1]]
  if (join?.to === 'basti') floorWalk = [data.walk[0], ...floorWalk.slice(1)]

  // For people and moving things. The pictures are read back on first use only.
  let lightAt
  data.live = async () => {
    if (!lightAt) {
      const pictures = new Map()
      for (const [file, texture] of textures) {
        const level = Math.max(0, Math.round(Math.log2(texture.getSize().width / 256))), scale = 2 ** level
        const { width, height } = texture.getSize()
        const pixels = await texture.readPixels(0, level)
        if (pixels) pictures.set(file, { data: pixels, width: Math.round(width / scale), height: Math.round(height / scale) })
      }
      const sample = (parts, walk) => floorLight(parts, pictures, walk)
      lightAt = nativePrefix === 'road' ? stationLight(floorParts, floorWalk, sample, data.stationOrigin) : sample(floorParts, floorWalk)
      if (guest) {
        const own = lightAt, theirs = await guest.lightAt()
        lightAt = (x, z) => (join.inside(x, z) ? theirs : own)(x, z)
      }
    }
    if (photo) lightFromSky(scene, sky.mood, turn, .3 * (sky.level ?? 1))
    const joinedEffects = guest ? (x, z) => join.inside(x, z) ? guest.effects : null : null
    const follow = liveLight(scene, lightAt, good.people ?? 1, good.fill, joinedEffects)
    return {
      at: lightAt,
      follow(node, options) {
        // Never the shadow under the feet. Loose hair is too fine to be seen in a rough floor.
        const meshes = mirrors.length ? node.getChildMeshes().filter(mesh => !/shadow/.test(mesh.name) && !(rough && mesh.name === 'strands')) : []
        for (const floor of mirrors) floor.renderList.push(...meshes)
        const stop = follow(node, options)
        return () => {
          stop()
          for (const floor of mirrors) floor.renderList = floor.renderList.filter(mesh => !meshes.includes(mesh))
        }
      }
    }
  }
  data.effects = good
  if (moved) return Object.assign(data, { mirror, dispose, lightAt: async () => (await data.live()).at })
  if (!section) scene.metadata = { ...scene.metadata, place: data }
  return Object.assign(data, { dispose, root })
  } catch (error) {
    dispose()
    guestLoading?.then?.(guest => guest.dispose(), () => {})
    throw error
  }
}
