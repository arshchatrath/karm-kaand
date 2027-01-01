import { ShaderMaterial } from '@babylonjs/core/Materials/shaderMaterial.js'
import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData.js'

// Particles as a pure function of seed and time, all in the vertex shader (as in air.js). They run on the GPU
// everywhere WebGL2 does, so there is no buffer to simulate and no CPU fallback to keep in step.
const PREMULTIPLIED = 7
const vertexSource = `
precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 view;
uniform mat4 projection;
uniform vec3 at;
uniform vec3 box;
uniform float time;
varying vec2 corner;
varying vec2 look;
#ifdef SMOKE
varying vec3 puff;
#endif
void main() {
  vec3 s = position;
  corner = vec2(mod(uv.x, 2.), floor(uv.x / 2.)) * 2. - 1.;
  float size = .004;
  float alpha = 1.;
  look = vec2(uv.y, 0.);
#ifdef DUST
  vec3 drift = vec3(.011, -.005, .008) * (.5 + s.zxy);
  vec3 p = at + (fract(s + drift * time / box * 2.) - .5) * box + sin(time * .4 + s.yzx * 40.) * .03;
  size = .0018 + .0028 * uv.y * uv.y;
  alpha = .35 + .65 * pow(.5 + .5 * sin(time * (.6 + s.x) + s.y * 60.), 3.);
#endif
#ifdef INSECTS
  float a = s.x * 6.28 + time * (1.6 + 2.6 * s.y);
  vec3 p = at + box * .5 * (.3 + .7 * s.z) * vec3(sin(a) + .4 * sin(a * 2.7 + s.y * 9.), .8 * sin(a * 1.7 + s.z * 20.) + .3 * sin(a * 5.1), cos(a * 1.1) + .4 * sin(a * 3.3 + s.x * 9.)) * .7;
  size = .004 + .004 * uv.y;
  alpha = .6 + .4 * sin(time * 38. + s.x * 50.);
#endif
#ifdef STEAM
  float age = fract(s.x + time * .28 * (.8 + .4 * s.y));
  vec3 p = at + vec3((s.y - .5) * box.x, age * box.y, (s.z - .5) * box.z);
  p.xz += vec2(.5, .3) * box.y * .5 * age * age + sin(vec2(5., 4.) * age + s.zy * 6.28 + time * .3) * .05 * age;
  size = mix(.02, .13, age) * (.7 + .6 * uv.y);
  alpha = sin(3.1416 * sqrt(age));
#endif
#ifdef SMOKE
  // Puffs swell as they climb, lean with the wind and thin out.
  float age = fract(s.x + time * .085 * (.75 + .5 * s.y));
  vec3 p = at + vec3((s.y - .5) * box.x, age * box.y, (s.z - .5) * box.z);
  p.xz += vec2(.42, .2) * box.y * age * age + sin(vec2(3.1, 2.3) * age * 2. + s.zy * 6.28 + time * .22) * .22 * age;
  size = mix(.1, .5, sqrt(age)) * (.75 + .5 * uv.y) * clamp(box.y / 2.2, .2, 1.6);
  alpha = smoothstep(0., .14, age) * pow(1. - age, 1.35);
  puff = vec3(s.yz * 40., age * 1.6 + time * .05);
#endif
#ifdef EMBERS
  float age = fract(s.x + time * .3 * (.6 + .8 * s.y));
  vec3 p = at + vec3((s.y - .5) * box.x, age * box.y, (s.z - .5) * box.z);
  p.xz += sin(vec2(7., 5.) * age + s.zy * 6.28 + time * .9) * .16 * age + vec2(.3, .14) * box.y * age * age;
  size = .0035 + .005 * uv.y * (1. - age);
  alpha = (1. - age) * (.55 + .45 * sin(time * (14. + 9. * s.z) + s.y * 50.));
#endif
#ifndef LITTER
  vec4 eyeSpace = view * vec4(p, 1.);
#else
  // Lies still most of the time, slides a little in a gust, and hops when the gust is strong.
  float wave = time * .23 + s.x * 5.;
  float gust = smoothstep(.55, 1., sin(wave));
  float gone = (floor(wave / 6.2832) + smoothstep(.17, .33, fract(wave / 6.2832))) * (.5 + s.y) * 1.6;
  float along = fract(s.x + gone / box.x);
  vec3 p2 = at + vec3((along - .5) * box.x, .014 + box.y * gust * pow(abs(sin(time * 2.3 + s.z * 9.)), 2.), (s.z - .5) * box.z);
  float turn = s.y * 6.28 + gone * 3.;
  float tilt = gust * sin(time * 5. + s.x * 20.) * 1.2;
  vec2 flat2 = corner * vec2(.045, .026) * (.6 + .6 * uv.y);
  vec2 spun = vec2(flat2.x * cos(turn) - flat2.y * sin(turn), flat2.x * sin(turn) + flat2.y * cos(turn));
  p2 += vec3(spun.x, corner.x * .02 * sin(tilt) + corner.y * corner.x * .004, spun.y * cos(tilt));
  vec4 eyeSpace = view * vec4(p2, 1.);
  size = 0.;
  alpha = smoothstep(0., .04, along) * smoothstep(1., .96, along);
#endif
  eyeSpace.xy += corner * size;
  // Close motes would be big soft discs, and far ones only shimmer.
#if defined(DUST) || defined(INSECTS)
  alpha *= smoothstep(.25, .8, eyeSpace.z) * (1. - smoothstep(6., 11., eyeSpace.z));
#endif
#ifdef SMOKE
  // A puff in the face would be a grey sheet.
  alpha *= smoothstep(.7, 2.2, eyeSpace.z);
#endif
  look.y = alpha;
  gl_Position = projection * eyeSpace;
}`
const fragmentSource = `
precision highp float;
varying vec2 corner;
varying vec2 look;
uniform vec4 tint;
#ifdef SMOKE
varying vec3 puff;
float speck(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float cloud(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3. - 2. * f);
  return mix(mix(speck(i), speck(i + vec2(1., 0.)), f.x), mix(speck(i + vec2(0., 1.)), speck(i + 1.), f.x), f.y);
}
#endif
void main() {
  float r = dot(corner, corner);
#ifdef LITTER
  float shape = look.x > .55 ? step(max(abs(corner.x), abs(corner.y)), .9 + .1 * sin(corner.x * 7. + look.x * 30.)) : step(r + corner.x * corner.x * corner.y * .6, .75);
  if (shape * look.y < .02) discard;
  vec3 c = mix(vec3(.17, .1, .035), vec3(.5, .47, .4), step(.55, look.x)) * (.7 + .5 * fract(look.x * 13.)) * (1. - .25 * smoothstep(.1, 0., abs(corner.y)));
  gl_FragColor = vec4(c * tint.rgb * look.y, look.y);
#else
  float a = max(1. - r, 0.);
  a = a * a * look.y * tint.a;
#ifdef SMOKE
  vec2 q = corner * 1.5 + puff.xy + vec2(0., -puff.z);
  float n = cloud(q) * .5 + cloud(q * 2.3 + 7.) * .3 + cloud(q * 4.9 + 3.) * .2;
  a *= smoothstep(.22, .78, n) * 1.5;
  // Lit from above, darker underneath.
  gl_FragColor = vec4(tint.rgb * (.72 + .36 * corner.y + .3 * (n - .5)) * a, a);
  return;
#endif
#ifdef STEAM
  gl_FragColor = vec4(tint.rgb * a, a);
#else
  gl_FragColor = vec4(tint.rgb * a, 0.);
#endif
#endif
}`

export function installMotes(scene, list, clock, own) {
  let seed = 8117
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const made = list.map(({ kind, at, box, count, colour, alpha = 1 }, i) => {
    const mesh = own(new Mesh('motes-' + kind + i, scene))
    const positions = [], uvs = [], indices = []
    for (let n = 0; n < count; n++) {
      const s = [random(), random(), random()], size = random()
      for (let corner = 0; corner < 4; corner++) { positions.push(...s); uvs.push(corner, size) }
      indices.push(n * 4, n * 4 + 1, n * 4 + 2, n * 4 + 1, n * 4 + 3, n * 4 + 2)
    }
    Object.assign(new VertexData(), { positions, uvs, indices }).applyToMesh(mesh)
    mesh.alwaysSelectAsActiveMesh = true
    mesh.isPickable = false
    const material = own(new ShaderMaterial(mesh.name, scene, { vertexSource, fragmentSource }, {
      attributes: ['position', 'uv'], uniforms: ['view', 'projection', 'at', 'box', 'time', 'tint'],
      defines: ['#define ' + kind.toUpperCase()], needAlphaBlending: true
    }))
    material.alphaMode = PREMULTIPLIED
    material.disableDepthWrite = true
    material.backFaceCulling = false
    material.setArray3('at', at)
    material.setArray3('box', box)
    material.setArray4('tint', [...colour, alpha])
    // Decoration must never keep the scene from becoming ready.
    material.onError = (_, errors) => { console.warn(mesh.name + ' disabled:', errors); mesh.setEnabled(false) }
    mesh.material = material
    return { mesh, material }
  })
  return () => {
    for (const { mesh, material } of made) {
      mesh.isVisible = !clock.still
      material.setFloat('time', clock.time)
    }
  }
}
