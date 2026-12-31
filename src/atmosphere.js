// Shaders for baked places. The baked picture is the base and every block below only bends it a little.
// Blocks are switched on by #define, so a place pays only for what it asks for.
// No semicolons in shader comments: Babylon splits the source at them and the shader breaks.

export const AIR = `
uniform vec3 eye;
uniform vec3 toSun;
#ifdef HAZE
uniform vec4 hazeColour;
uniform vec3 hazeSun;
uniform vec3 hazeHeight;
#endif
#ifdef LAMPS
uniform vec4 lampAt[LAMPS];
uniform vec4 lampColour[LAMPS];
#endif
#ifdef SHAFTS
uniform vec4 shaftAt[SHAFTS];
uniform vec4 shaftIn[SHAFTS];
uniform vec4 shaftTo[SHAFTS];
uniform vec3 shaftColour[SHAFTS];
#endif
// Light added and lost between the eye and a point far metres along ray. Closed forms, so no depth pass and no steps.
vec3 throughAir(vec3 c, vec3 ray, float far) {
#ifdef HAZE
  float rise = ray.y / hazeHeight.y;
  float x = rise * far;
  float path = exp(-max(eye.y - hazeHeight.x, 0.) / hazeHeight.y) * (abs(x) < .001 ? far : (1. - exp(-x)) / rise) * max(1. - hazeHeight.z / far, 0.);
  float fog = 1. - exp(-hazeColour.a * max(path, 0.));
  float facing = max(dot(ray, toSun), 0.);
  c = mix(c, hazeColour.rgb + hazeSun * (pow(facing, 6.) * .7 + pow(facing, 40.) * .6), fog);
#endif
#ifdef LAMPS
  for (int i = 0; i < LAMPS; i++) {
    vec3 q = eye - lampAt[i].xyz;
    float b = dot(q, ray);
    float h = sqrt(max(dot(q, q) - b * b, .0025));
    c += lampColour[i].rgb * lampAt[i].w * (atan(far + b, h) - atan(b, h)) / h;
  }
#endif
#ifdef SHAFTS
  // Points slide back along the light onto the opening, where a shaft is a straight box.
  for (int i = 0; i < SHAFTS; i++) {
    vec3 into = vec3(shaftIn[i].x, 0., shaftIn[i].y);
    vec3 side = vec3(-into.z, 0., into.x);
    vec3 q = eye - shaftAt[i].xyz;
    float speed = max(dot(shaftTo[i].xyz, into), .05);
    vec3 t = vec3(dot(q, into), dot(ray, into), 0.);
    vec3 slide = shaftTo[i].xyz / speed;
    vec3 from = vec3(t.x, dot(q - slide * t.x, side), q.y - slide.y * t.x);
    vec3 dir = vec3(t.y, dot(ray - slide * t.y, side), ray.y - slide.y * t.y);
    dir += (1. - step(vec3(1e-5), abs(dir))) * 1e-5;
    vec3 a = (vec3(0., -shaftIn[i].z, -shaftIn[i].w) - from) / dir;
    vec3 b = (vec3(shaftTo[i].w, shaftIn[i].z, shaftIn[i].w) - from) / dir;
    vec3 lo = min(a, b), hi = max(a, b);
    float near = max(max(lo.x, lo.y), max(lo.z, 0.));
    float stop = min(min(hi.x, hi.y), min(hi.z, far));
    float deep = from.x + dir.x * (near + stop) * .5;
    c += shaftColour[i] * shaftAt[i].w * max(stop - near, 0.) * (1. - smoothstep(.3, 1., deep / shaftTo[i].w));
  }
#endif
  return c;
}`

export const bakedShader = {
  vertexSource: `
precision highp float;
attribute vec3 position;
attribute vec2 uv;
uniform mat4 worldViewProjection;
varying vec2 texCoord;
varying vec3 place;
#ifdef THIN_INSTANCES
attribute vec4 world0, world1, world2, world3;
varying vec3 paint;
#endif
#ifdef SWAY
attribute float sway;
uniform float time;
#endif
void main() {
  texCoord = uv;
  place = position;
#ifdef THIN_INSTANCES
  place = (mat4(world0, world1, world2, world3) * vec4(position, 1.)).xyz;
  float lot = fract(dot(world3.xz, vec2(.341, .721)));
  paint = lot < .33 ? vec3(.78, 1., .8) : lot < .67 ? vec3(1.32, .89, .74) : vec3(.84, .97, 1.18);
#endif
#ifdef SWAY
  float phase = position.x * 1.7 + position.z * 2.3 + position.y * .8;
  float push = sin(time * 1.35 + phase) * .6 + sin(time * 2.9 + phase * 1.9) * .25 + sin(time * .31 + position.x * .1) * .5;
  place += vec3(.45, -.12, .9) * push * sway;
#endif
  gl_Position = worldViewProjection * vec4(place, 1.);
}`,
  fragmentSource: `
precision highp float;
uniform sampler2D baked;
uniform float gain;
#ifdef BAKED_TINT
uniform vec3 bakedTint;
#endif
#ifdef THIN_INSTANCES
varying vec3 paint;
#endif
#ifdef BOUNCE
uniform vec3 bounce;
#endif
varying vec2 texCoord;
varying vec3 place;
${AIR}
#ifdef HOUSE_SWEEP
uniform float beamHeight;
uniform vec2 beamOffset;
uniform vec4 beamZones[2];
uniform vec4 beamAt[2];
uniform vec2 beamAim[2];
#endif
#ifdef GRAIN
uniform sampler2D grain;
uniform float metres;
uniform float strength;
uniform float fade;
#endif
#ifdef LAMPS
uniform float lampDim[LAMPS];
#endif
#ifdef SURFACE
uniform sampler2D bumps;
#ifdef SCAN_TILE
uniform sampler2D relief;
#endif
uniform vec4 bumpShape;
uniform vec3 sunColour;
#endif
#ifdef GLOSS
uniform samplerCube sky;
uniform vec3 skyTurn;
uniform vec4 glossAreas[GLOSS];
#endif
#ifdef POOLS
uniform sampler2D mirror;
uniform float mirrorHeight;
uniform vec2 screen;
uniform vec4 pools[POOLS];
uniform vec4 wetness;
#endif
#ifdef KABIR_SHADOW
uniform vec4 shadowFoot;
uniform vec4 shadowCast;
uniform float shadowLength;
float kabirShadow() {
  if (shadowFoot.w <= 0.) return 0.;
  vec3 face = cross(dFdx(place), dFdy(place));
  float floorMask = smoothstep(.86, .98, abs(face.y) / max(length(face), 1e-12));
  floorMask *= 1. - smoothstep(.025, .075, abs(place.y - shadowFoot.y));
  vec2 offset = place.xz - shadowFoot.xz;
  float along = dot(offset, shadowCast.xy);
  float side = dot(offset, vec2(-shadowCast.y, shadowCast.x));
  if (floorMask <= 0. || along <= shadowCast.z || along >= shadowCast.w || abs(side) >= .30) return 0.;
  float progress = clamp(along / shadowLength, 0., 1.);
  float edge = smoothstep(shadowCast.z, shadowCast.z + .09, along) *
    (1. - smoothstep(shadowCast.w - .09, shadowCast.w, along));
  float distanceToCast = length(vec2(along - clamp(along, .08, shadowLength), side));
  float shape = 1. - smoothstep(mix(.16, .065, progress), mix(.30, .24, progress), distanceToCast);
  return shadowFoot.w * floorMask * edge * shape;
}
#endif
#ifdef CUTS
uniform vec3 cutLow[CUTS];
uniform vec3 cutHigh[CUTS];
#endif
void main() {
#ifdef CUTS
  for (int i = 0; i < CUTS; i++) if (all(greaterThan(place, cutLow[i])) && all(lessThan(place, cutHigh[i]))) discard;
#endif
  vec3 c = texture2D(baked, texCoord).rgb;
  // The deepest shadows keep only a few of the 256 steps, and the picture format leaves coloured blocks in them.
  c = mix(vec3(dot(c, vec3(.3, .59, .11))), c, smoothstep(.01, .08, max(c.r, max(c.g, c.b))));
  vec3 linear = mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c)) * gain;
#ifdef BAKED_TINT
  linear *= bakedTint;
#endif
#ifdef THIN_INSTANCES
  linear *= paint;
#endif
#ifdef BOUNCE
  // Recover shadow detail from the bake before grading. Black stays black, and each surface keeps its own colour.
  float bakedLight = dot(linear, vec3(.2126, .7152, .0722));
  linear += bounce * mix(vec3(1.), linear / max(bakedLight, .0001), .85) * sqrt(bakedLight) * (1. - smoothstep(.02, .24, bakedLight));
#endif
  float reach = distance(eye, place);
  vec3 ray = (place - eye) / max(reach, .001);
  float wet = 0.;
#ifdef POOLS
  for (int i = 0; i < POOLS; i++) wet = max(wet, smoothstep(0., .12, 1. - length((place.xz - pools[i].xy) / pools[i].zw)));
  vec3 plane = cross(dFdx(place), dFdy(place));
  wet *= smoothstep(.93, .995, abs(plane.y) / max(length(plane), 1e-12));
  wet *= 1. - smoothstep(.016, .052, abs(place.y - mirrorHeight));
  if (wetness.w > 0.) wet *= smoothstep(-wetness.w, -wetness.w * .15, c.b - c.r);
#endif
#ifdef GRAIN
  vec2 grainCoord = (place.xz + place.y) / metres;
  float close = 1. - smoothstep(fade * .25, fade, reach);
  float chips = texture2D(grain, grainCoord).r * .65 + texture2D(grain, grainCoord.yx * .43 + .37).r * .35;
  close *= smoothstep(-.02, .03, c.r - c.b);
  linear *= 1. + (chips * 2. - 1.) * strength * close;
#endif
#ifdef SURFACE
  // The bake holds no normals, so the flat one comes from the triangle and the small one from the tile.
  vec3 dx = dFdx(place), dy = dFdy(place);
  vec3 n = normalize(cross(dx, dy) + vec3(0., 1e-9, 0.));
  if (dot(n, ray) > 0.) n = -n;
  vec3 side = abs(n);
  vec3 tu = vec3(1., 0., 0.), tv = vec3(0., 0., 1.);
  if (side.x > side.y && side.x > side.z) { tu = vec3(0., 0., 1.); tv = vec3(0., 1., 0.); }
  else if (side.z > side.y) tv = vec3(0., 1., 0.);
  vec2 at = vec2(dot(place, tu), dot(place, tv)) / bumpShape.x;
  vec2 atX = vec2(dot(dx, tu), dot(dx, tv)) / bumpShape.x, atY = vec2(dot(dy, tu), dot(dy, tv)) / bumpShape.x;
  vec4 fine = textureGrad(bumps, at, atX, atY), broad = textureGrad(bumps, at.yx * .23 + .4, atX.yx * .23, atY.yx * .23);
  float seen = (1. - smoothstep(bumpShape.w * .25, bumpShape.w, reach)) * (1. - wet);
#ifdef SCAN_TILE
  vec2 lean = (fine.rg - .5) * vec2(2., -2.);
  float height = textureGrad(relief, at, atX, atY).r;
  float cavity = (1. - fine.a) * .7 + max(.5 - height, 0.) * .3;
  float roughMap = mix(fine.b, broad.b, .3);
  float rippleMap = height;
#else
  vec2 lean = (fine.gb - .5) + (broad.gb - .5).yx;
  float cavity = max(.55 - fine.r, 0.) * .65 + max(.5 - broad.r, 0.) * .35;
  float roughMap = mix(fine.a, broad.a, .3);
  float rippleMap = broad.r;
#endif
  // Detail occlusion adds to the contacts already in the bake.
  linear *= 1. - min(.16, cavity * bumpShape.y * .56) * seen;
  vec3 m = normalize(n - (tu * lean.x + tv * lean.y) * bumpShape.y * seen);
  float light = dot(linear, vec3(.2126, .7152, .0722));
  float sunlit = smoothstep(.1, .45, light) * smoothstep(-.05, .2, dot(n, toSun));
  linear *= max(1. + (dot(m, toSun) - dot(n, toSun)) * sunlit + (m.y - n.y) * .35 * (1. - sunlit), .3);
  float rough = clamp(.65 - bumpShape.z * .41 + (roughMap - .5) * .56, .17, 1.);
  float power = 2. / pow(rough, 4.);
  float view = max(dot(m, -ray), 0.);
  float shine = pow(max(dot(m, normalize(toSun - ray)), 0.), power) * (power + 8.) / 25.;
  linear += sunColour * min(shine, 6.) * .04 * sunlit * seen;
#ifdef GLOSS
  float polished = 0.;
  for (int i = 0; i < GLOSS; i++) polished = max(polished, smoothstep(0., .1, 1. - length((place.xz - glossAreas[i].xy) / glossAreas[i].zw)));
  vec3 back = reflect(ray, m);
  back = vec3(back.x * skyTurn.x + back.z * skyTurn.y, abs(back.y), back.z * skyTurn.x - back.x * skyTurn.y);
  float fresnel = .04 + .96 * pow(1. - view, 5.);
  linear += min(textureCubeLodEXT(sky, back, 1. + rough * 5.).rgb * skyTurn.z, vec3(2.)) * fresnel * bumpShape.z * polished * smoothstep(0., .22, light);
#endif
#endif
#ifdef KABIR_SHADOW
  float litFloor = smoothstep(.025, .32, dot(linear, vec3(.2126, .7152, .0722)));
  linear *= 1. - kabirShadow() * litFloor;
#endif
#ifdef LAMPS
  float lost = 0.;
  for (int i = 0; i < LAMPS; i++) lost += lampDim[i] / (1. + pow(distance(place, lampAt[i].xyz) / lampColour[i].w, 2.));
  linear *= max(1. - lost, .2);
#endif
#ifdef POOLS
  if (wet > 0.) {
    vec2 spot = gl_FragCoord.xy / screen;
    vec2 ripple = (sin(place.xz * 9. + place.zx * 5.) + sin(place.zx * 23.)) * wetness.y;
#ifdef SURFACE
    ripple += lean * wetness.y * 1.8;
    if (wetness.y > 0.) wet *= .8 + .2 * rippleMap;
#endif
    float glance = .02 + .98 * pow(1. - max(-ray.y, 0.), 5.);
    // A smaller mirror is already softer, so it is read at a sharper level: one level for each halving.
    float blur = wetness.x * 7. + min(wetness.y * 720., .9);
    vec2 step1 = vec2(exp2(blur)) / screen * .6;
    blur = max(blur + floor(log2(float(textureSize(mirror, 0).x) / screen.x) + 1.5), 0.);
    vec3 image = texture2DLodEXT(mirror, spot + ripple, blur).rgb * .4;
    image += texture2DLodEXT(mirror, spot + ripple + step1, blur).rgb * .15 + texture2DLodEXT(mirror, spot + ripple - step1, blur).rgb * .15;
    step1.x = -step1.x;
    image += texture2DLodEXT(mirror, spot + ripple + step1, blur).rgb * .15 + texture2DLodEXT(mirror, spot + ripple - step1, blur).rgb * .15;
    glance *= wetness.z;
    linear = mix(linear, linear * (wetness.w > 0. ? .35 : 1.) * (1. - glance) + min(image, vec3(4.)) * glance, wet);
  }
#endif
#ifdef HOUSE_SWEEP
  vec2 ground = place.xz + beamOffset;
  float beam = 0.;
  vec3 wallNormal = cross(dFdx(place), dFdy(place));
  wallNormal /= max(length(wallNormal), 1e-10);
  for (int j = 0; j < 2; j++) {
    vec4 zone = beamZones[j];
    if (ground.x <= zone.x || ground.x >= zone.y || ground.y <= zone.z || ground.y >= zone.w) continue;
    for (int i = 0; i < 2; i++) {
      vec2 arm = ground - beamAt[i].xy;
      float gap = length(arm);
      float edge = dot(arm / max(gap, .001), beamAim[i]);
      float radius = beamAt[i].z;
      if (edge <= beamAt[i].w || gap >= radius) continue;
      // The detection cone still owns the edge. Fade entirely inside it.
      float cone = smoothstep(0., .65, (edge - beamAt[i].w) / (1. - beamAt[i].w));
      float falloff = (1. - smoothstep(radius * .76, radius, gap)) / (1. + .11 * gap * gap);
      float centreHeight = beamHeight - gap * .48;
      float vertical = (place.y - centreHeight) / (.30 + .19 * gap);
      float glow = .14 + .86 * exp(-vertical * vertical);
      vec3 incidence = normalize(vec3(arm.x, place.y - beamHeight, arm.y) + vec3(0., .0001, 0.));
      beam = max(beam, cone * falloff * glow * (.30 + .70 * abs(dot(wallNormal, incidence))));
    }
  }
  linear += beam * vec3(1., .84, .66) * (.15 + 1.45 * min(.55, dot(linear, vec3(.24, .65, .11))));
#endif
  gl_FragColor = vec4(throughAir(linear, ray, reach), 1.);
}`
}

export const skyShader = {
  vertexSource: `
precision highp float;
attribute vec3 position;
uniform mat4 worldViewProjection;
varying vec3 direction;
void main() {
  direction = position;
  gl_Position = worldViewProjection * vec4(position, 1.);
}`,
  fragmentSource: `
precision highp float;
varying vec3 direction;
uniform vec3 horizon;
uniform vec3 top;
${AIR}
#ifdef PHOTO
uniform samplerCube sky;
uniform vec3 skyTurn;
uniform vec3 skyTint;
#endif
void main() {
  vec3 ray = normalize(direction);
  vec3 c = mix(horizon, top, max(0., ray.y));
#ifdef PHOTO
  c = min(textureCube(sky, vec3(ray.x * skyTurn.x + ray.z * skyTurn.y, max(ray.y, .004), ray.z * skyTurn.x - ray.x * skyTurn.y)).rgb * skyTurn.z * skyTint, vec3(6.));
#endif
  gl_FragColor = vec4(throughAir(c, ray, 600.), 1.);
}`
}

// Keep the whole width of the penumbra on Kabir's side of collision walls.
const SHADOW_RADIUS = .30
export function characterShadow(sun, heightAt, obstacles, clearance) {
  const [dx, dy, dz] = sun.to
  const across = Math.hypot(dx, dz)
  if (dy >= 0 || across < .001) return null
  const ux = dx / across, uz = dz / across
  const length = Math.max(.08, Math.min(4, 1.62 * across / -dy))
  const strength = Math.min(.42, .32 * Math.max(...sun.colour))
  if (!strength) return null

  function at(node) {
    if (!node?.isEnabled()) return null
    const { x, y, z } = node.getAbsolutePosition()
    const floor = heightAt(x, z)
    const opacity = strength * Math.max(0, 1 - Math.abs(y - floor) / .12)
    if (!opacity) return null
    let start = -SHADOW_RADIUS, stop = length + SHADOW_RADIUS
    for (const [cx, cz, width, depth] of obstacles) {
      const left = cx - x - width / 2 - SHADOW_RADIUS, right = cx - x + width / 2 + SHADOW_RADIUS
      const back = cz - z - depth / 2 - SHADOW_RADIUS, front = cz - z + depth / 2 + SHADOW_RADIUS
      if ((!ux && (left > 0 || right < 0)) || (!uz && (back > 0 || front < 0))) continue
      const near = Math.max(ux ? Math.min(left / ux, right / ux) : -Infinity, uz ? Math.min(back / uz, front / uz) : -Infinity)
      const far = Math.min(ux ? Math.max(left / ux, right / ux) : Infinity, uz ? Math.max(back / uz, front / uz) : Infinity)
      if (near > far) continue
      if (near <= 0 && far >= 0) return null
      if (near > 0) stop = Math.min(stop, near)
      else start = Math.max(start, far)
    }
    // The baked triangles also cover walls that the player cannot reach.
    for (const side of [0, -SHADOW_RADIUS, SHADOW_RADIUS]) {
      const sx = x - uz * side, sz = z + ux * side, sy = floor + .06
      if (side && clearance(x, sy, z, sx - x, 0, sz - z) < 1) return null
      stop *= clearance(sx, sy, sz, ux * stop, 0, uz * stop)
      start *= clearance(sx, sy, sz, ux * start, 0, uz * start)
    }
    if (stop - start < .18) return null
    return { foot: [x, floor, z, opacity], cast: [ux, uz, start, stop] }
  }
  return { length, at }
}

// Height, slope and roughness of a small tile. Wraps at the edges. R height, GB slope around .5, A roughness.
export function bumpPixels(height, size, slope = 1) {
  const pixels = new Uint8Array(size * size * 4)
  const at = (x, y) => height[((y + size) % size) * size + (x + size) % size]
  const byte = v => Math.max(0, Math.min(255, Math.round(v)))
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const h = at(x, y)
    pixels.set([byte(h * 255), byte(127.5 + (at(x + 1, y) - at(x - 1, y)) * 255 * slope),
      byte(127.5 + (at(x, y + 1) - at(x, y - 1)) * 255 * slope), byte(230 - h * 150)], (y * size + x) * 4)
  }
  return pixels
}

// Value noise that wraps. Plaster is lumpy with trowel sweeps, metal is smooth with a few dents.
export function noiseHeight(size, octaves, seed = 97) {
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const out = new Float32Array(size * size)
  for (const [across, down, weight] of octaves) {
    const grid = Float32Array.from({ length: across * down }, random)
    const ease = t => t * t * (3 - 2 * t)
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      const u = x / size * across, v = y / size * down, i = Math.floor(u), j = Math.floor(v)
      const a = ease(u - i), b = ease(v - j), g = (p, q) => grid[(q % down) * across + p % across]
      out[y * size + x] += weight * ((g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b)
    }
  }
  return out
}
