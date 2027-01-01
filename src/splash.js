// A liquid splash that breaks open a flat cover and floods out until the picture behind it is clear.
// It knows nothing about scenes: call splashReveal() over anything, or film.splash() in place of film.fromBlack().
import { foley } from './foley.js'

const ARMS = 15, DROPS = 18
const TAU = Math.PI * 2
const clamp = n => Math.min(1, Math.max(0, n))

const random = seed => () => {
  seed = seed + 0x6D2B79F5 | 0
  let n = Math.imul(seed ^ seed >>> 15, 1 | seed)
  n = n + Math.imul(n ^ n >>> 7, 61 | n) ^ n
  return ((n ^ n >>> 14) >>> 0) / 4294967296
}

/**
 * The splash at `t` (0 to 1), in screen heights from its centre. At 0 there is no hole; at 1 the body covers the screen.
 * arms: [cos, sin, length, tip radius]. drops: [x, y, radius].
 */
export function splashShape(t, { aspect = 16 / 9, at = [.5, .5], seed = 7 } = {}) {
  const next = random(seed)
  const far = Math.hypot(Math.max(at[0], 1 - at[0]) * aspect, Math.max(at[1], 1 - at[1]))
  const burst = 1 - (1 - clamp(t / .38)) ** 3 // thrown out fast, then it hangs
  const flood = clamp((t - .3) / .7) ** 2.1 // and then the rest follows
  const body = .15 * burst + far * 1.12 * flood
  const arms = Array.from({ length: ARMS }, (_, i) => {
    const angle = (i + (next() - .5) * .8) / ARMS * TAU
    return [Math.cos(angle), Math.sin(angle), body + burst * (.05 + .25 * next() ** 1.6) * (1 + flood), burst * (.012 + .026 * next())]
  })
  const drops = Array.from({ length: DROPS }, () => {
    const angle = next() * TAU, out = body + burst * (.14 + .4 * next()) * (1 + .25 * t + flood)
    return [Math.cos(angle) * out, Math.sin(angle) * out, burst * (.005 + .024 * next() ** 2)]
  })
  return { body, burst, arms, drops }
}

const VERTEX = `#version 300 es
in vec2 p; void main() { gl_Position = vec4(p, 0., 1.); }`
// Distance to the water's edge. Shapes melt into each other, so arms grow necks and drops pinch off.
const FRAGMENT = `#version 300 es
precision highp float;
uniform vec2 size, at; uniform float body, burst, time;
uniform vec4 arms[${ARMS}]; uniform vec3 drops[${DROPS}]; uniform vec3 cover, rim;
out vec4 colour;
float melt(float a, float b, float k) { float h = max(k - abs(a - b), 0.) / k; return min(a, b) - h * h * k * .25; }
float water(vec2 p) {
  float a = atan(p.y, p.x);
  p *= 1. + .035 * sin(a * 5. + time * 2.) + .022 * sin(a * 11. - time * 3.);
  float d = length(p) - body, k = .055 * burst + .0001;
  for (int i = 0; i < ${ARMS}; i++) {
    float along = clamp(dot(p, arms[i].xy) / max(arms[i].z, .0001), 0., 1.);
    d = melt(d, length(p - arms[i].xy * arms[i].z * along) - mix(.045 * burst, arms[i].w * (.45 + .55 * smoothstep(.75, 1., along)), along), k);
  }
  for (int i = 0; i < ${DROPS}; i++) d = melt(d, length(p - drops[i].xy) - drops[i].z, k * .5);
  return d;
}
void main() {
  vec2 p = (gl_FragCoord.xy / size - at) * vec2(size.x / size.y, 1.);
  float px = 1. / size.y, d = water(p);
  float hold = smoothstep(-px, px, d);
  // The lip of the water: thin, bright where it faces the light and dark on the far side.
  vec2 slope = vec2(water(p + vec2(.002, 0.)) - d, water(p + vec2(0., .002)) - d);
  float facing = dot(normalize(slope + 1e-6), normalize(vec2(-.5, .86)));
  float lip = smoothstep(-.02, -.001, d) * (1. - hold) * burst;
  float shine = lip * (.16 + .84 * pow(max(facing, 0.), 2.));
  float shade = lip * .45 * max(-facing, 0.);
  float alpha = max(hold, max(shine, shade));
  colour = vec4(cover * hold + rim * shine, alpha);
}`

function painter(canvas, cover, rim) {
  const gl = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false })
  if (!gl) return null
  const program = gl.createProgram()
  for (const [type, text] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const shader = gl.createShader(type)
    gl.shaderSource(shader, text)
    gl.compileShader(shader)
    gl.attachShader(program, shader)
  }
  gl.linkProgram(program)
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null
  gl.useProgram(program)
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
  const corner = gl.getAttribLocation(program, 'p')
  gl.enableVertexAttribArray(corner)
  gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0)
  const spot = name => gl.getUniformLocation(program, name)
  gl.uniform3fv(spot('cover'), cover)
  gl.uniform3fv(spot('rim'), rim)
  const at = Object.fromEntries(['size', 'at', 'body', 'burst', 'time', 'arms', 'drops'].map(name => [name, spot(name)]))
  return {
    draw(t, options, seconds) {
      const width = innerWidth, height = innerHeight
      if (canvas.width !== width || canvas.height !== height) Object.assign(canvas, { width, height })
      const shape = splashShape(t, { ...options, aspect: width / height })
      gl.viewport(0, 0, width, height)
      gl.uniform2f(at.size, width, height)
      gl.uniform2f(at.at, options.at[0], 1 - options.at[1])
      gl.uniform1f(at.body, shape.body)
      gl.uniform1f(at.burst, shape.burst)
      gl.uniform1f(at.time, t * seconds)
      gl.uniform4fv(at.arms, shape.arms.flat())
      gl.uniform3fv(at.drops, shape.drops.flat())
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    },
    free: () => gl.getExtension('WEBGL_lose_context')?.loseContext(),
  }
}

/**
 * Covers `parent` and splashes it open. Resolves once the picture is clear.
 * at: where it lands, as shares of the screen from the top left. cover, rim: colours from 0 to 1. seed: another splash shape.
 * enter: milliseconds for the cover to close over a picture that is still showing. covered: called while nothing shows, to change what is behind.
 * Reduced motion, or a computer without WebGL 2, gets a plain fade of the same length.
 */
export async function splashReveal({ parent = document.body, seconds = 1.8, at = [.5, .5], cover = [0, 0, 0], rim = [1, .93, .78], seed = 7, sound = true, enter = 0, covered } = {}) {
  const canvas = document.createElement('canvas')
  canvas.className = 'splash'
  canvas.setAttribute('aria-hidden', 'true')
  canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none'
  parent.append(canvas)
  const paint = matchMedia('(prefers-reduced-motion: reduce)').matches ? null : painter(canvas, cover, rim)
  if (paint) paint.draw(0, { at, seed }, seconds)
  else canvas.style.background = `rgb(${cover.map(n => n * 255)})`
  if (enter) await canvas.animate({ opacity: [0, 1] }, enter).finished
  covered?.()
  if (!paint) {
    return canvas.animate({ opacity: [1, 0] }, { duration: seconds * 1000, fill: 'forwards' }).finished.then(() => canvas.remove())
  }
  return new Promise(done => {
    let t = 0, last
    const frame = now => {
      if (last === undefined && sound) foley('splash')
      t = Math.min(1, t + Math.min(50, now - (last ?? now)) / 1000 / seconds) // a slow frame delays the splash rather than skipping it
      last = now
      if (t < 1 && canvas.isConnected) {
        paint.draw(t, { at, seed }, seconds)
        return requestAnimationFrame(frame)
      }
      paint.free()
      canvas.remove()
      done()
    }
    requestAnimationFrame(frame)
  })
}
