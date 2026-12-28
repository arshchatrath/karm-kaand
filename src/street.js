import { Vector3 } from '@babylonjs/core/Maths/math.vector'
import { Plane } from '@babylonjs/core/Maths/math.plane'
import { BoundingBox } from '@babylonjs/core/Culling/boundingBox'
import { Constants } from '@babylonjs/core/Engines/constants'
import { Mesh } from '@babylonjs/core/Meshes/mesh'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData'
import { VertexBuffer } from '@babylonjs/core/Buffers/buffer'
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder'
import { ShaderMaterial } from '@babylonjs/core/Materials/shaderMaterial'
import { RawTexture } from '@babylonjs/core/Materials/Textures/rawTexture'
import { MirrorTexture } from '@babylonjs/core/Materials/Textures/mirrorTexture'
import { Texture } from '@babylonjs/core/Materials/Textures/texture'
import { bakedShader, bumpPixels, noiseHeight, skyShader } from './atmosphere'
import { floorLight, liveLight } from './live-light'
import { installMotes } from './motes'
import { decodeExterior, readEffects, swayWeights } from './place'
import { lightFromSky, loadSky, skyTurn } from './sky'

const base = import.meta.env.BASE_URL
const NOON = [0, -1, 0]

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

function tile(scene, pixels, size) {
  const texture = RawTexture.CreateRGBATexture(pixels, size, size, scene, true, false, Texture.TRILINEAR_SAMPLINGMODE)
  texture.wrapU = texture.wrapV = Texture.WRAP_ADDRESSMODE
  texture.anisotropicFilteringLevel = 8
  return texture
}

const surfaceTiles = {
  tar: () => bumpPixels(Float32Array.from({ length: 256 * 256 }, ((chips, _, i) => chips[i * 4] / 255).bind(null, grainPixels())), 256, .8),
  plaster: () => bumpPixels(noiseHeight(256, [[4, 5, .3], [11, 9, .3], [31, 29, .2], [83, 80, .2]]), 256, 3),
  metal: () => bumpPixels(noiseHeight(256, [[3, 3, .55], [7, 6, .35], [90, 90, .1]]), 256, 3)
}

// Mains tubes stutter in short bursts, bulbs only breathe. 1 is full light.
export function flicker(kind, time, seed = 0) {
  if (kind === 'bulb') return 1 - .05 * (.5 + .5 * Math.sin(time * 9 + seed) * Math.sin(time * 5.3 + seed * 2))
  const spell = Math.sin(time * .43 + seed) + Math.sin(time * .27 + seed * 3)
  if (spell < 1.25) return 1
  return Math.sin(time * 47) + Math.sin(time * 31 + seed) > .3 ? .35 : .95
}

/** effects is the place's own entry in place.js. cinema false keeps the look and drops what costs frame time. */
export async function installBakedPlace(scene, prefix, effects, cinema = true) {
  const [metadata, buffer] = await Promise.all([
    request(prefix + '.json').then(r => r.json()),
    request(prefix + '.bin').then(r => r.arrayBuffer())
  ])
  const data = decodeExterior(metadata, buffer)
  const { good, bad } = readEffects(effects, data.parts.map(part => part.name))
  if (bad.length) console.warn(prefix + ': effects left out: ' + bad.join(', '))
  const { sky, haze, lamps, shafts, sway } = good
  const { surfaces, water, motes } = cinema ? good : {}
  const sun = good.sun ?? { to: NOON, colour: [0, 0, 0] }

  const textures = new Map(data.parts.map(({texture}) => [texture, null]))
  const skyLoading = sky ? loadSky(scene, sky.mood) : null // a missing sky leaves the two baked colours
  await Promise.all([...textures.keys()].map(file => new Promise((resolve, reject) => {
    const texture = new Texture(base + file, scene, false, true, Texture.TRILINEAR_SAMPLINGMODE,
      resolve, () => reject(new Error('Could not load ' + file)))
    texture.anisotropicFilteringLevel = 8
    texture.wrapU = texture.wrapV = Texture.CLAMP_ADDRESSMODE
    textures.set(file, texture)
  })))
  const photo = await skyLoading
  const turn = sky ? skyTurn(sky.mood, sun.to) : 0
  const skyLook = [Math.cos(turn), Math.sin(turn), sky?.level ?? 1]

  const still = matchMedia('(prefers-reduced-motion: reduce)')
  const clock = { time: 0, still: still.matches }

  // Everything that looks through the air shares these defines and values.
  const airDefines = [haze && '#define HAZE', lamps && '#define LAMPS ' + lamps.length, shafts && '#define SHAFTS ' + shafts.length].filter(Boolean)
  const airUniforms = ['eye', 'toSun', ...(haze ? ['hazeColour', 'hazeSun', 'hazeHeight'] : []),
    ...(lamps ? ['lampAt', 'lampColour', 'lampDim'] : []), ...(shafts ? ['shaftAt', 'shaftIn', 'shaftTo', 'shaftColour'] : [])]
  const unit = v => v.map(n => n / Math.hypot(...v))
  const lit = []
  const giveAir = material => {
    material.setArray3('toSun', unit(sun.to).map(n => -n))
    if (haze) {
      material.setArray4('hazeColour', [...haze.colour, haze.density])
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
    material.onBindObservable.add(() => material.getEffect().setVector3('eye', scene._mirroredCameraPosition ?? scene.activeCamera.globalPosition))
  }

  let mirror
  if (water) {
    const engine = scene.getEngine()
    mirror = new MirrorTexture('floor mirror', { ratio: .5 }, scene, true,
      engine.getCaps().textureHalfFloatRender ? Constants.TEXTURETYPE_HALF_FLOAT : Constants.TEXTURETYPE_UNSIGNED_BYTE, Texture.TRILINEAR_SAMPLINGMODE)
    mirror.mirrorPlane = new Plane(0, -1, 0, water.height)
    mirror.renderParticles = false
    mirror.renderList = []
  }

  let grain
  const tiles = {}
  const moving = [], turning = []
  for (const part of data.parts) {
    if (photo && !sky.dome && part.name === 'sky') continue // the photograph is sharper than its bake on a dome
    const mesh = new Mesh(part.name, scene)
    const vertices = new VertexData()
    Object.assign(vertices, { positions: part.positions, uvs: part.uvs, indices: part.indices })
    vertices.applyToMesh(mesh)
    const detail = data.detail?.[part.name]
    const surface = surfaces?.[part.name]
    const areas = photo && surface?.gloss > 0 ? surface.areas : null
    const pools = water?.part === part.name ? water.pools : null
    const zones = sway?.filter(zone => zone.part === part.name)
    if (zones?.length) mesh.setVerticesBuffer(new VertexBuffer(scene.getEngine(), swayWeights(part.positions, zones), 'sway', false, false, 1))
    const defines = [...airDefines, detail && '#define GRAIN', surface && '#define SURFACE', areas && '#define GLOSS ' + areas.length,
      pools && '#define POOLS ' + pools.length, zones?.length && '#define SWAY'].filter(Boolean)
    const material = new ShaderMaterial(part.name, scene, bakedShader, {
      attributes: ['position', 'uv', ...(zones?.length ? ['sway'] : [])],
      uniforms: ['worldViewProjection', 'gain', 'time', 'metres', 'strength', 'fade', 'bumpShape', 'sunColour', 'skyTurn', 'glossAreas', 'screen', 'pools', 'wetness', ...airUniforms],
      samplers: ['baked', ...(detail ? ['grain'] : []), ...(surface ? ['bumps'] : []), ...(areas ? ['sky'] : []), ...(pools ? ['mirror'] : [])],
      defines
    })
    giveAir(material)
    if (detail) {
      grain ??= tile(scene, grainPixels(), 256)
      material.setTexture('grain', grain)
      for (const key of ['metres', 'strength', 'fade']) material.setFloat(key, detail[key])
    }
    if (surface) {
      material.setTexture('bumps', tiles[surface.kind] ??= tile(scene, surfaceTiles[surface.kind](), 256))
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
      material.setArray4('pools', pools.flat())
      material.setArray4('wetness', [water.roughness ?? .1, water.ripple ?? .0006, water.strength ?? 1, water.cool ? water.edge ?? .014 : 0])
      material.onBindObservable.add(() => {
        const engine = scene.getEngine()
        material.getEffect().setFloat2('screen', engine.getRenderWidth(), engine.getRenderHeight())
      })
    } else mirror?.renderList.push(mesh)
    if (zones?.length) moving.push(material)
    material.setTexture('baked', textures.get(part.texture))
    material.setFloat('gain', part.scale)
    mesh.material = material
    const fan = good.fans?.find(fan => fan.part === part.name)
    if (fan) {
      mesh.setPivotPoint(Vector3.FromArray(fan.pivot))
      turning.push([mesh, fan.radiansPerSecond])
    }
  }

  const dome = CreateBox('street-sky', { size: 1000 }, scene)
  dome.infiniteDistance = true
  dome.isPickable = false
  const material = new ShaderMaterial('street-sky', scene, skyShader, {
    attributes: ['position'], uniforms: ['worldViewProjection', 'horizon', 'top', 'skyTurn', 'skyTint', ...airUniforms],
    samplers: photo ? ['sky'] : [], defines: photo ? [...airDefines, '#define PHOTO'] : airDefines
  })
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

  const moveMotes = motes && installMotes(scene, motes, clock)
  const pools = water?.pools.map(([x, z, w, d]) => new BoundingBox(new Vector3(x - w, water.height - .02, z - d), new Vector3(x + w, water.height + .02, z + d)))
  const tick = () => {
    clock.still = still.matches
    const passed = clock.still ? 0 : Math.min(.05, scene.getEngine().getDeltaTime() / 1000)
    clock.time += passed
    for (const [mesh, speed] of turning) mesh.rotation.y += speed * passed
    for (const m of moving) m.setFloat('time', clock.time)
    if (lamps) {
      const glow = lamps.map((lamp, i) => lamp.flicker && !clock.still ? flicker(lamp.flicker, clock.time, i * 1.7) : 1)
      const at = lamps.flatMap((lamp, i) => [...lamp.at, (lamp.strength ?? .01) * glow[i]])
      for (const m of lit) {
        m.setArray4('lampAt', at)
        m.setFloats('lampDim', glow.map(g => (1 - g) * .8))
      }
    }
    moveMotes?.()
  }
  tick()
  scene.onBeforeRenderObservable.add(tick)
  if (mirror) {
    // The second drawing of the place is paid for only while some water is in view.
    scene.onBeforeRenderObservable.add(() => {
      const seen = pools.some(box => scene.activeCamera?.isInFrustum(box))
      const at = scene.customRenderTargets.indexOf(mirror)
      if (seen && at < 0) scene.customRenderTargets.push(mirror)
      else if (!seen && at >= 0) scene.customRenderTargets.splice(at, 1)
    })
  }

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
      lightAt = floorLight(data.parts, pictures, data.walk)
    }
    if (photo) lightFromSky(scene, sky.mood, turn, .3 * (sky.level ?? 1))
    const follow = liveLight(scene, lightAt, good.people ?? 1)
    return {
      at: lightAt,
      follow(node, options) {
        const meshes = mirror ? node.getChildMeshes() : []
        mirror?.renderList.push(...meshes)
        const stop = follow(node, options)
        return () => {
          stop()
          if (mirror) mirror.renderList = mirror.renderList.filter(mesh => !meshes.includes(mesh))
        }
      }
    }
  }
  data.effects = good
  scene.metadata = { ...scene.metadata, place: data }
  return data
}
