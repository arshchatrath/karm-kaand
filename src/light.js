import { MaterialPluginBase } from '@babylonjs/core/Materials/materialPluginBase'
import { Texture } from '@babylonjs/core/Materials/Textures/texture'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData'

// Bounced light for the static room, path traced offline by tools/bake.py. The sun itself stays
// real time, so moving things still cast shadows. Rebake after changing geometry or tints in room.js.

// FNV over millimetre positions. A stale bake is skipped, never shown on the wrong walls.
export function signature (positions) {
  let h = 2166136261
  for (let i = 0; i < positions.length; i++) h = Math.imul(h ^ Math.round(positions[i] * 1000), 16777619)
  return h >>> 0
}

class RoomLight extends MaterialPluginBase {
  constructor (material, textures, range, kind) {
    super(material, 'RoomLight', 200, { ROOMLIGHT: false, ROOMWALL: false, ROOMWEAR: false, ROOMWOOD: false, ROOMSTEEL: false })
    this.texture = textures.light
    this.peel = textures.peel
    this.range = range
    this.kind = kind
    this._enable(true)
  }

  getClassName () { return 'RoomLight' }
  prepareDefines (defines) { defines.ROOMLIGHT = true; defines.ROOMWALL = this.kind === 'plaster'; defines.ROOMWEAR = ['floor', 'door'].includes(this.kind); defines.ROOMWOOD = this.kind === 'wood'; defines.ROOMSTEEL = this.kind === 'steel' }
  isReadyForSubMesh () { return this.texture.isReady() && this.peel.isReady() }
  getAttributes (attributes) { if (!attributes.includes('uv2')) attributes.push('uv2') }
  getSamplers (samplers) { samplers.push('roomLight', 'roomPeel') }
  getUniforms () {
    return { ubo: [{ name: 'roomLightRange', size: 1, type: 'float' }], fragment: 'uniform float roomLightRange;' }
  }

  bindForSubMesh (buffer) {
    buffer.updateFloat('roomLightRange', this.range)
    buffer.setTexture('roomLight', this.texture)
    if (this.kind === 'plaster') buffer.setTexture('roomPeel', this.peel)
  }

  getCustomCode (type) {
    if (type === 'vertex') return {
      CUSTOM_VERTEX_DEFINITIONS: `
#ifndef UV2
attribute vec2 uv2;
#endif
varying vec2 vRoomLight;`,
      CUSTOM_VERTEX_MAIN_END: 'vRoomLight = uv2;'
    }
    return {
      CUSTOM_FRAGMENT_DEFINITIONS: `
varying vec2 vRoomLight;
uniform sampler2D roomLight;
uniform sampler2D roomPeel;
float grimeHash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
float grimeNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(grimeHash(i), grimeHash(i + vec2(1, 0)), f.x), mix(grimeHash(i + vec2(0, 1)), grimeHash(i + vec2(1, 1)), f.x), f.y);
}
float grimeFbm(vec2 p) { return grimeNoise(p) * .5 + grimeNoise(p * 2.1 + 7.0) * .3 + grimeNoise(p * 4.7 + 3.0) * .2; }`,
      CUSTOM_FRAGMENT_UPDATE_ALBEDO: `
{
  bool upright = abs(vNormalW.y) < .5;
  vec2 p = upright ? vec2(vPositionW.x + vPositionW.z, vPositionW.y) : vPositionW.xz;
#if defined(ROOMWALL)
  float h = upright ? vPositionW.y : 3.2;
  float windows = smoothstep(-4.4, -4.85, vPositionW.x);
  float damp = max(max(smoothstep(.55, .05, h), smoothstep(3.0, 3.7, h) * .8), windows * .45);
  float dirt = smoothstep(.4, .75, grimeFbm(p * .75 + 11.0)) * .22;
  if (upright) {
    dirt += smoothstep(.45, .8, grimeFbm(vec2(p.x * 5.0, h * .35 + 5.0))) * .4 * smoothstep(2.2, 3.7, h); // seepage
    dirt += .3 * smoothstep(1.6, 1.0, h) * grimeFbm(p * 2.6);                                            // hands, shoulders
    dirt += .35 * smoothstep(.35, .1, h);                                                                 // mop line
  } else dirt += .2 * smoothstep(.55, .76, grimeFbm(p * .9 + 31.0));
  surfaceAlbedo *= mix(vec3(1.0), vec3(.42, .33, .22), clamp(dirt, 0.0, .85));
  // Paint that has let go: raised dark lip, bare lime plaster inside.
  float m = grimeFbm(p * 1.3 + 3.0) + .2 * grimeNoise(p * 9.0) + .08 * grimeNoise(p * 31.0);
  float edge = .97 - .24 * damp;
  float chip = smoothstep(edge, edge + .012, m);
  surfaceAlbedo *= 1.0 - .4 * smoothstep(edge - .035, edge, m) * (1.0 - chip);
  surfaceAlbedo = mix(surfaceAlbedo, texture2D(roomPeel, p * .8).rgb * vec3(.66, .6, .5), chip);
#elif defined(ROOMWOOD)
  // Varnish long gone: faded and grey where hands and elbows rub, dark where dirt settles.
  float grain = grimeNoise(vec2(vPositionW.x * 5.0, (vPositionW.z + vPositionW.y) * 150.0));
  grain = mix(grain, .5, smoothstep(.25, .9, fwidth((vPositionW.z + vPositionW.y) * 150.0))); // no shimmer far away
  float rubbed = smoothstep(.5, .68, grimeFbm(vec2(vPositionW.x * 2.6, (vPositionW.z + vPositionW.y) * 7.0) + 9.0) + .22 * (grain - .5));
  float grey = dot(surfaceAlbedo, vec3(.3, .55, .15));
  surfaceAlbedo = mix(surfaceAlbedo, vec3(grey) * vec3(1.1, 1.0, .86), .42);
  surfaceAlbedo *= mix(.62, 1.35, smoothstep(.22, .7, grimeFbm(p * 3.3 + 21.0))) * (.82 + .36 * grain);
  surfaceAlbedo = mix(surfaceAlbedo, vec3(.30, .25, .185) * (.7 + .5 * grain), rubbed * .55);
#elif defined(ROOMSTEEL)
  // Chipped enamel over rust, worst near the wet-mopped floor.
  vec2 q = vec2(vPositionW.x + vPositionW.z * 1.7, vPositionW.y);
  float rust = smoothstep(.0, .05, grimeFbm(q * 9.0) + .3 * grimeNoise(q * 70.0) - .84 + .24 * smoothstep(.3, .0, vPositionW.y));
  surfaceAlbedo *= .7 + .4 * grimeNoise(q * 14.0 + 4.0);
  surfaceAlbedo = mix(surfaceAlbedo, mix(vec3(.10, .035, .014), vec3(.22, .09, .035), grimeNoise(q * 45.0)), rust);
#elif defined(ROOMWEAR)
  surfaceAlbedo *= mix(vec3(.62, .58, .53), vec3(1.12), smoothstep(.2, .75, grimeFbm(p * 1.9 + 5.0)));
#endif
}`,
      CUSTOM_FRAGMENT_BEFORE_FINALCOLORCOMPOSITION: `
vec3 bounced = texture2D(roomLight, vRoomLight).rgb;
bounced *= bounced * roomLightRange;
// The bake knows flat surfaces only: lean the normal map toward the windows to keep its relief.
bounced *= 1.0 + .7 * dot(normalW - normalize(vNormalW), vec3(-.87, .5, 0.0));
finalDiffuse += surfaceAlbedo.rgb * bounced;
#ifdef REFLECTION
finalIrradiance = vec3(0.0);
finalRadianceScaled *= clamp(dot(bounced, vec3(.7)), 0.0, 1.0);
#endif`
    }
  }
}

/** Resolves true once every room mesh carries baked light, false when the bake is missing or stale. */
export async function installLight (scene, hemi) {
  const base = import.meta.env.BASE_URL
  const pending = { light: true }
  scene.addPendingData(pending)
  try {
    const [info, data] = await Promise.all([
      fetch(`${base}room-light.json`).then(r => r.json()),
      fetch(`${base}room-light.bin`).then(r => r.arrayBuffer())
    ])
    const meshes = info.meshes.map(m => scene.getMeshByName(m.name))
    const fresh = meshes.every((mesh, i) => mesh && signature(mesh.getVerticesData('position')) === info.meshes[i].signature)
    if (!fresh) {
      console.warn('Room light is out of date. Run: python tools/bake.py')
      return false
    }
    const texture = new Texture(`${base}room-light.webp`, scene, { invertY: true })
    texture.anisotropicFilteringLevel = 4
    texture.wrapU = texture.wrapV = Texture.CLAMP_ADDRESSMODE
    texture.gammaSpace = false
    const peel = new Texture(`${base}white_rough_plaster_Diffuse.jpg`, scene, { useSRGBBuffer: true })
    meshes.forEach((mesh, i) => {
      const { vertices, indices, offset } = info.meshes[i]
      const from = new Uint32Array(data, offset, vertices)
      const order = new Uint32Array(data, offset + vertices * 4, indices)
      const uv = new Uint16Array(data, offset + (vertices + indices) * 4, vertices * 2)
      const pull = (kind, size) => {
        const old = mesh.getVerticesData(kind)
        const out = new Float32Array(vertices * size)
        for (let v = 0; v < vertices; v++) for (let k = 0; k < size; k++) out[v * size + k] = old[from[v] * size + k]
        return out
      }
      const next = new VertexData()
      next.positions = pull('position', 3)
      next.normals = pull('normal', 3)
      next.uvs = pull('uv', 2)
      next.colors = pull('color', 4)
      next.uvs2 = Float32Array.from(uv, n => n / 65535)
      next.indices = order
      next.applyToMesh(mesh)
      const kind = mesh.name.slice(5)
      const source = mesh.material
      mesh.material = source.clone(`${kind}-lit`)
      // Share, not copy: a cloned canvas texture comes out blank and never becomes ready.
      for (const map of ['albedoTexture', 'bumpTexture', 'metallicTexture']) {
        if (source[map]) { mesh.material[map].dispose(); mesh.material[map] = source[map] }
      }
      new RoomLight(mesh.material, { light: texture, peel }, info.range, kind)
      hemi.excludedMeshes.push(mesh)
    })
    scene.getMeshByName('room-contact')?.setEnabled(false) // the bake has real contact shadows
    return true
  } catch (error) {
    console.warn('Room light unavailable', error)
    return false
  } finally {
    scene.removePendingData(pending)
  }
}
