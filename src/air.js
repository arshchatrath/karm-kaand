import { ShaderMaterial } from '@babylonjs/core/Materials/shaderMaterial'
import { Mesh } from '@babylonjs/core/Meshes/mesh'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData'
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder'
import '@babylonjs/core/Rendering/depthRendererSceneComponent'

const PREMULTIPLIED = 7, ADD = 1, ALWAYS = 519 // Babylon alpha modes, GL depth function
const MOTES = 1500

// Window numbers mirror the -x wall in room.js. Points are slid back along the sun onto the
// wall's inner face, where every shaft becomes a straight box: q = (distance in, height, z).
const SUNLIGHT = `
precision highp float;
uniform vec3 sunDir;
uniform float time;
uniform float linearOutput;
const float WALL_X = -4.9;
const float HALF_W = .79;
// Colours are written for display; HDR post-processing expects linear light instead.
vec3 shade(vec3 c) { return mix(c, pow(c, vec3(2.2)), linearOutput); }
vec2 slope() { return sunDir.yz / max(sunDir.x, .05); }
float windowZ(int i) { return -4.35 + 2.9 * float(i); }
// Wall thickness trims the opening: xy = lowest and highest lit height, zw = z limits about its centre.
vec4 opening() {
  vec2 s = slope() * .22;
  return vec4(1.04 + max(s.x, 0.), 2.72 + min(s.x, 0.), -HALF_W + max(s.y, 0.), HALF_W + min(s.y, 0.));
}
float band(float v, float lo, float hi, float soft) {
  return smoothstep(lo - soft, lo + soft, v) * (1. - smoothstep(hi - soft, hi + soft, v));
}
float bar(float d, float halfWidth, float soft) {
  return 1. - halfWidth / (halfWidth + soft) * (1. - smoothstep(halfWidth, halfWidth + soft * 2., abs(d)));
}
// Light left in a shaft at q, z measured from the window centre. Edges soften with distance.
float beam(vec3 q) {
  vec4 o = opening();
  float soft = .018 + .022 * max(q.x, 0.);
  vec2 frame = slope() * .12;
  return band(q.y, o.x, o.y, soft) * band(q.z, o.z, o.w, soft)
    * bar(q.y - 2.28 - frame.x, .035, soft) * bar(q.z - frame.y, .03, soft)
    * exp(-.13 * max(q.x, 0.));
}
// ponytail: desks shade the air below them by height only; sample the sun shadow map if it shows.
float underDesk(float y) { return mix(.3, 1., smoothstep(.15, .85, y)); }
`

const AIR_VERTEX = `
precision highp float;
attribute vec3 position;
uniform mat4 world;
uniform mat4 viewProjection;
varying vec3 vWorld;
void main(void) {
  vec4 p = world * vec4(position, 1.);
  vWorld = p.xyz;
  gl_Position = viewProjection * p;
}`

const AIR_FRAGMENT = `${SUNLIGHT}
varying vec3 vWorld;
uniform vec3 cameraPosition;
uniform mat4 view;
uniform vec2 screen;
uniform sampler2D depthMap;
const int STEPS = 9;
float hash(vec3 p) {
  p = fract(p * .1031);
  p += dot(p, p.zyx + 31.32);
  return fract((p.x + p.y) * p.z);
}
float noise(vec3 p) {
  vec3 i = floor(p), f = fract(p);
  f = f * f * (3. - 2. * f);
  return mix(
    mix(mix(hash(i), hash(i + vec3(1., 0., 0.)), f.x), mix(hash(i + vec3(0., 1., 0.)), hash(i + vec3(1., 1., 0.)), f.x), f.y),
    mix(mix(hash(i + vec3(0., 0., 1.)), hash(i + vec3(1., 0., 1.)), f.x), mix(hash(i + vec3(0., 1., 1.)), hash(i + vec3(1., 1., 1.)), f.x), f.y), f.z);
}
void main(void) {
  vec3 ray = normalize(vWorld - cameraPosition);
  float far = length(vWorld - cameraPosition);
  float sceneZ = texture2D(depthMap, gl_FragCoord.xy / screen).r;
  if (sceneZ > 0.) far = min(far, sceneZ / max((view * vec4(ray, 0.)).z, .01));

  // The slide along the sun is linear, so the view ray stays a straight line in shaft space.
  vec2 s = slope();
  vec3 from = vec3(cameraPosition.x - WALL_X, cameraPosition.yz - s * (cameraPosition.x - WALL_X));
  vec3 dir = vec3(ray.x, ray.yz - s * ray.x);
  dir += (1. - step(1e-5, abs(dir))) * 1e-5;
  vec4 o = opening();
  float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715))));
  float lit = 0.;
  for (int w = 0; w < 4; w++) {
    float z = windowZ(w);
    vec3 a = (vec3(0., o.x - .2, z + o.z - .2) - from) / dir;
    vec3 b = (vec3(10., o.y + .2, z + o.w + .2) - from) / dir;
    vec3 lo = min(a, b), hi = max(a, b);
    float t0 = max(max(lo.x, max(lo.y, lo.z)), 0.);
    float t1 = min(min(hi.x, min(hi.y, hi.z)), far);
    if (t1 <= t0) continue;
    float dt = (t1 - t0) / float(STEPS), sum = 0.;
    for (int i = 0; i < STEPS; i++) {
      float t = t0 + (float(i) + jitter) * dt;
      vec3 q = from + dir * t;
      vec3 p = cameraPosition + ray * t;
      float light = beam(q - vec3(0., 0., z));
      if (light < .004) continue;
      float streak = .3 + 1.4 * noise(vec3(q.y * 7., q.z * 7., 3.));
      float dust = .5 + noise(p * 1.7 + vec3(-.09, .05, -.06) * time);
      sum += light * streak * dust * underDesk(p.y);
    }
    lit += sum * dt;
  }

  // Dust scatters forward, so shafts glow most when looking toward the windows.
  float c = dot(ray, -normalize(sunDir));
  float phase = .8 + .8 * pow(max(c, 0.), 3.);
  float shaft = .12 * (1. - exp(-lit * .95 * phase));
  float haze = .022 * (1. - exp(-far * .075));
  vec3 color = shade(vec3(1., .91, .76)) * shaft + shade(vec3(.84, .84, .8)) * haze;
  gl_FragColor = vec4(color, shaft * .62 + haze);
}`

// Every mote is a pure function of its seed and time: no simulation state, no readback.
const DUST_VERTEX = `${SUNLIGHT}
attribute vec3 position;
attribute vec2 uv;
uniform mat4 view;
uniform mat4 projection;
varying vec2 vCorner;
varying float vLight;
void main(void) {
  float window = floor(uv.x * .5);
  vec2 corner = vec2(mod(uv.x, 2.), uv.y) * 2. - 1.;
  vec3 seed = position;
  vec4 o = opening();
  vec3 q = vec3(
    6.5 * fract(seed.x + time * .0035 * (.5 + seed.y)),
    mix(o.x, o.y, fract(seed.y + time * .006 * (seed.z - .3))),
    mix(o.z, o.w, fract(seed.z + time * .005 * (seed.x - .5))));
  q.yz += .035 * sin(time * (.25 + seed.zx * .4) + seed.xy * 40.);
  vec3 p = vec3(WALL_X + q.x, q.yz + slope() * q.x);
  p.z += -4.35 + 2.9 * window;
  vec4 eye = view * vec4(p, 1.);
  float size = mix(.0022, .0062, fract(seed.x * 57.3 + seed.y * 13.7));
  float twinkle = .55 + .45 * sin(time * (.6 + seed.y * 1.6) + seed.z * 90.);
  vLight = beam(q) * twinkle * smoothstep(0., .3, q.x) * (1. - smoothstep(5.8, 6.5, q.x))
    * step(.02, p.y) * underDesk(p.y) * smoothstep(.25, .8, eye.z);
  vCorner = corner;
  eye.xy += corner * max(size, eye.z * .0014);
  gl_Position = projection * eye;
}`

const DUST_FRAGMENT = `${SUNLIGHT}
varying vec2 vCorner;
varying float vLight;
void main(void) {
  float glow = 1. - smoothstep(.15, 1., length(vCorner));
  gl_FragColor = vec4(shade(vec3(1., .87, .64)), glow * min(vLight * 1.5, 1.));
}`

function dustMesh(scene) {
  const positions = [], uvs = [], indices = []
  let seed = 4099 // fixed, so the air matches on every load
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  for (let i = 0; i < MOTES; i++) {
    const at = [rnd(), rnd(), rnd()]
    // u packs the window number and the corner's x
    for (const [x, y] of [[0, 0], [1, 0], [1, 1], [0, 1]]) {
      positions.push(...at)
      uvs.push(i % 4 * 2 + x, y)
    }
    const v = i * 4
    indices.push(v, v + 1, v + 2, v, v + 2, v + 3)
  }
  const mesh = new Mesh('dust', scene)
  Object.assign(new VertexData(), { positions, uvs, indices }).applyToMesh(mesh)
  mesh.alwaysSelectAsActiveMesh = true // positions are seeds, so its bounds mean nothing
  return mesh
}

/** Sunlit haze and dust for the first classroom. Returns a cleanup function. */
export function installAir(scene, camera, sun) {
  const engine = scene.getEngine()
  // Assumes no other depth renderer on this camera; the shader needs camera-space z.
  const depth = scene.enableDepthRenderer(camera, false, false, undefined, true)
  const depthMap = depth.getDepthMap()

  const air = CreateBox('air', { width: 9.8, height: 3.7, depth: 12, sideOrientation: Mesh.BACKSIDE }, scene)
  air.position.y = 1.85
  const dust = dustMesh(scene)

  const material = (mesh, vertexSource, fragmentSource, attributes, uniforms, samplers, alphaMode, order) => {
    const m = new ShaderMaterial(mesh.name, scene, { vertexSource, fragmentSource },
      { attributes, uniforms: ['sunDir', 'time', 'linearOutput', ...uniforms], samplers, needAlphaBlending: true })
    m.alphaMode = alphaMode
    m.disableDepthWrite = true
    // Decoration must never keep the scene from becoming ready.
    m.onError = (_, errors) => {
      console.warn(`${mesh.name} shader disabled:`, errors)
      mesh.setEnabled(false)
    }
    mesh.material = m
    mesh.alphaIndex = order
    mesh.isPickable = false
    return m
  }
  const airMaterial = material(air, AIR_VERTEX, AIR_FRAGMENT, ['position'],
    ['world', 'view', 'viewProjection', 'cameraPosition', 'screen'], ['depthMap'], PREMULTIPLIED, 1)
  airMaterial.depthFunction = ALWAYS // the shader stops at scene depth itself
  airMaterial.setTexture('depthMap', depthMap)
  const dustMaterial = material(dust, DUST_VERTEX, DUST_FRAGMENT, ['position', 'uv'],
    ['view', 'projection'], [], ADD, 2)
  dustMaterial.backFaceCulling = false

  const screen = { x: 1, y: 1 }
  const resize = () => {
    screen.x = engine.getRenderWidth()
    screen.y = engine.getRenderHeight()
    airMaterial.setVector2('screen', screen)
    const size = depthMap.getSize()
    if (size.width !== screen.x || size.height !== screen.y) depthMap.resize({ width: screen.x, height: screen.y })
  }
  resize()
  const resized = engine.onResizeObservable.add(resize)

  let time = 0
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)')
  const update = () => {
    if (!reducedMotion.matches) time += Math.min(.05, engine.getDeltaTime() / 1000)
    for (const m of [airMaterial, dustMaterial]) {
      m.setFloat('time', time)
      m.setFloat('linearOutput', scene.imageProcessingConfiguration.applyByPostProcess ? 1 : 0)
      m.setVector3('sunDir', sun.direction)
    }
  }
  update()
  const ticking = scene.onBeforeRenderObservable.add(update)

  return () => {
    scene.onBeforeRenderObservable.remove(ticking)
    engine.onResizeObservable.remove(resized)
    air.dispose()
    dust.dispose()
    airMaterial.dispose()
    dustMaterial.dispose()
    scene.disableDepthRenderer(camera)
  }
}
