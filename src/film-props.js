// Small things the filmed scenes put in front of the camera: marked papers, the map, the red pen, the mic.
import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder.js'
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder.js'
import { CreateSphere } from '@babylonjs/core/Meshes/Builders/sphereBuilder.js'
import { CreateCylinder } from '@babylonjs/core/Meshes/Builders/cylinderBuilder.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture.js'
import { VertexBuffer } from '@babylonjs/core/Buffers/buffer.js'
import { textureMaterial } from './scan-tiles.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'

// Paper is never flat white: fibres, a few soft creases and a hand's worth of grey, painted once and laid over every page.
let fibres
function paperGrain() {
  if (fibres) return fibres
  fibres = document.createElement('canvas')
  fibres.width = fibres.height = 512
  const c = fibres.getContext('2d'), image = c.createImageData(512, 512)
  let seed = 4177
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  for (let i = 0; i < image.data.length; i += 4) { const v = 236 + random() * 19; image.data.set([v, v - 1, v - 4, 255], i) }
  c.putImageData(image, 0, 0)
  for (let i = 0; i < 900; i++) {
    const x = random() * 512, y = random() * 512, turn = random() * 6.3, long = 3 + random() * 9
    c.strokeStyle = random() < .5 ? 'rgba(120,104,78,.13)' : 'rgba(255,255,255,.3)'
    c.beginPath(); c.moveTo(x, y); c.lineTo(x + Math.cos(turn) * long, y + Math.sin(turn) * long); c.stroke()
  }
  for (const [x, y, u, v] of [[0, 170, 512, 148], [330, 0, 352, 512], [0, 400, 210, 512]]) {
    for (const [shift, tone] of [[0, 'rgba(70,58,42,.2)'], [2.5, 'rgba(255,255,255,.42)']]) {
      c.strokeStyle = tone; c.lineWidth = 2; c.beginPath(); c.moveTo(x + shift, y + shift); c.quadraticCurveTo((x + u) / 2 + 6, (y + v) / 2 + 4, u + shift, v + shift); c.stroke()
    }
  }
  const shade = c.createLinearGradient(0, 0, 512, 512)
  shade.addColorStop(0, 'rgba(255,255,255,0)'); shade.addColorStop(.62, 'rgba(90,72,48,.05)'); shade.addColorStop(1, 'rgba(70,54,36,.27)')
  c.fillStyle = shade; c.fillRect(0, 0, 512, 512)
  return fibres
}

/** How far a point of a sheet stands off the table, in metres. u and v run from -1 to 1. */
export const curl = (u, v) => .0035 * (Math.max(0, u * .5 + v * .5) ** 4 * 3 + Math.max(0, -u * .6 - v * .4) ** 4 * 2) + .0007 * (1 - Math.cos(u * 2.4))

/** A printed sheet lying flat, top edge towards +z. draw(context, width, height) may be called again through redraw(). real: paper, and not a screen. */
export function sheet(scene, name, [width, depth], [w, h], draw, glow = .6, real = false) {
  const mesh = CreateGround(name, { width, height: depth, subdivisions: real ? 14 : 1, updatable: true }, scene)
  if (real) {
    const at = mesh.getVerticesData(VertexBuffer.PositionKind)
    for (let i = 0; i < at.length; i += 3) at[i + 1] = curl(at[i] / width * 2, at[i + 2] / depth * 2)
    mesh.updateVerticesData(VertexBuffer.PositionKind, at)
  }
  // Drawn at twice the size, so print stays sharp when the camera comes close.
  const picture = new DynamicTexture(name, { width: w * 2, height: h * 2 }, scene, true)
  picture.anisotropicFilteringLevel = 16
  const paper = mesh.material = new StandardMaterial(name, scene)
  paper.disableLighting = true
  paper.emissiveTexture = picture
  paper.emissiveColor = Color3.Black() // it would be added to the picture, not dim it
  picture.level = glow
  paper.backFaceCulling = false
  mesh.isPickable = false
  if (real) {
    const under = CreateGround(name + ' shadow', { width: width * 1.12, height: depth * 1.1 }, scene)
    under.parent = mesh
    under.position.set(width * .012, -.0016, -depth * .012)
    under.isPickable = false
    const soft = new DynamicTexture(name + ' shadow', { width: 64, height: 64 }, scene, false), c = soft.getContext()
    c.filter = 'blur(3px)'
    c.fillStyle = 'rgba(0,0,0,.62)'
    c.fillRect(6, 6, 52, 52)
    soft.hasAlpha = true
    soft.update()
    const dark = under.material = new StandardMaterial(name + ' shadow', scene)
    dark.disableLighting = true
    dark.diffuseTexture = soft
    dark.useAlphaFromDiffuseTexture = true
  }
  mesh.redraw = (how = draw) => {
    const c = picture.getContext()
    c.setTransform(2, 0, 0, 2, 0, 0)
    how(c, w, h)
    if (real) {
      c.save()
      c.globalCompositeOperation = 'multiply'
      c.drawImage(paperGrain(), 0, 0, w, h)
      c.restore()
    }
    picture.update()
  }
  mesh.redraw()
  return mesh
}

const ink = '#24222a', red = '#c81f26'
const write = (c, words, x, y, font, colour = ink, align = 'left') => { c.textAlign = align; c.fillStyle = colour; c.font = font; c.fillText(words, x, y) }

/** The question he studies at night, word for word the one in the exam booklet. */
export function question(c, x, y) {
  write(c, '17.  A block slides down a rough incline of', x, y, '500 25px Hind')
  write(c, 'angle 30° with constant velocity. The', x + 46, y + 34, '500 25px Hind')
  write(c, 'coefficient of kinetic friction is', x + 46, y + 68, '500 25px Hind')
  for (const [i, option] of ['(A)  1/2', '(B)  1/√3', '(C)  √3/2', '(D)  √3'].entries()) write(c, option, x + 46 + i % 2 * 190, y + 112 + (i >> 1) * 38, '500 24px Hind')
}
const page = (c, w, h, colour = '#f4efe2') => { c.fillStyle = colour; c.fillRect(0, 0, w, h); c.strokeStyle = '#0002'; c.strokeRect(1, 1, w - 2, h - 2) }

/** Kabir's mock paper. circle: how much of Ira's red circle is drawn. note: the last line she writes. torn: its corner is taped back on. */
export const mock = ({ circle = 0, note = '', torn = false } = {}) => (c, w, h) => {
  page(c, w, h)
  write(c, 'MARGIN · MOCK 3', 34, 58, '600 32px Hind')
  write(c, 'Kabir', 34, 96, '28px Kalam, Hind', '#26428b')
  write(c, '38/180', w - 34, 80, '600 46px Hind', red, 'right')
  c.strokeStyle = '#0005'; c.lineWidth = 2; c.beginPath(); c.moveTo(34, 116); c.lineTo(w - 34, 116); c.stroke()
  question(c, 34, 160)
  for (let row = 0; row < 7; row++) { c.fillStyle = '#26428bbb'; c.fillRect(60, 360 + row * 36, 210 + row * 67 % 170, 5) }
  c.strokeStyle = red; c.lineWidth = 5; c.lineCap = 'round'
  for (const y of [350, 458]) { c.beginPath(); c.moveTo(w - 74, y); c.lineTo(w - 60, y + 16); c.lineTo(w - 34, y - 18); c.stroke() }
  if (circle) { c.beginPath(); c.ellipse(190, 433, 166, 34, -.03, -2.4, -2.4 + circle * 6.5); c.stroke() }
  if (note) { c.save(); c.translate(w / 2, h - 66); c.rotate(-.05); write(c, note, 0, 0, '54px Kalam, Hind', red, 'center'); c.restore() }
  if (torn) {
    c.strokeStyle = '#6b5f4a'; c.lineWidth = 2; c.beginPath(); c.moveTo(w - 96, 0); c.lineTo(w - 74, 34); c.lineTo(w - 48, 50); c.lineTo(w - 30, 84); c.lineTo(w, 100); c.stroke()
    c.fillStyle = '#e8dfb877'; c.save(); c.translate(w - 58, 48); c.rotate(.75); c.fillRect(-15, -44, 30, 88); c.restore()
  }
}
/** The stolen copy, and the same page as the exam prints it. */
export const copied = (c, w, h) => {
  page(c, w, h, '#e9e7e1')
  write(c, 'SANJEEVANI · PHYSICS', 34, 58, '600 32px Hind')
  question(c, 34, 124)
  c.strokeStyle = '#26428b'; c.lineWidth = 3
  write(c, 'μ = tan θ', 62, 372, '40px Kalam, Hind', '#26428b')
  write(c, 'μ = sin 30° = 1/2', 62, 430, '40px Kalam, Hind', '#26428b')
  c.beginPath(); c.moveTo(54, 420); c.lineTo(370, 414); c.stroke()
  write(c, '∴ μ = 1/√3', 62, 492, '44px Kalam, Hind', '#26428b')
  c.strokeRect(50, 448, 250, 62)
}
export const booklet = tick => (c, w, h) => {
  page(c, w, h, '#f6f4ee')
  write(c, 'SANJEEVANI ENTRANCE EXAM', w / 2, 44, '600 27px Hind', ink, 'center')
  write(c, 'PHYSICS  ·  SET B', w / 2, 76, '500 22px Hind', ink, 'center')
  question(c, 34, 124)
  if (tick) { c.strokeStyle = '#26428b'; c.lineWidth = 5; c.beginPath(); c.arc(272, 228, 27, -2, -2 + tick * 6.6); c.stroke() }
  write(c, '18.  Two identical springs are joined in', 34, 372, '500 25px Hind')
  write(c, 'series. The time period becomes', 80, 406, '500 25px Hind')
}
/** The folded office plan with two rooms marked by hand. */
export const plan = (c, w, h) => {
  page(c, w, h, '#dccfae')
  c.strokeStyle = '#0002'; c.lineWidth = 3
  for (const x of [w / 3, w * 2 / 3]) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, h); c.stroke() }
  c.beginPath(); c.moveTo(0, h / 2); c.lineTo(w, h / 2); c.stroke()
  write(c, 'SANJEEVANI OFFICE', w / 2, 50, '600 30px Hind', ink, 'center')
  c.strokeStyle = ink; c.lineWidth = 5
  c.strokeRect(50, 80, w - 100, h - 130)
  for (const [x, y, rw, rh] of [[50, 80, 230, 170], [280, 80, 180, 170], [460, 80, w - 510, 170], [50, 340, 300, h - 390], [470, 340, w - 520, h - 390]]) c.strokeRect(x, y, rw, rh)
  write(c, 'Gate', 400, h - 62, '26px Kalam, Hind', ink, 'center')
  c.strokeStyle = red; c.lineWidth = 7
  c.beginPath(); c.ellipse(165, 165, 104, 70, -.06, 0, 6.6); c.stroke()
  c.beginPath(); c.ellipse(w - 145, 420, 100, 72, .05, 0, 6.6); c.stroke()
  write(c, 'Controller', 165, 160, '34px Kalam, Hind', red, 'center')
  write(c, 'paper', 165, 194, '30px Kalam, Hind', red, 'center')
  write(c, 'Records', w - 145, 415, '34px Kalam, Hind', red, 'center')
  write(c, 'photocopy', w - 145, 449, '30px Kalam, Hind', red, 'center')
}

const plain = (scene, name, hex, glow = .35, kind, repeat) => {
  const material = new StandardMaterial(name, scene)
  material.diffuseColor = Color3.FromHexString(hex)
  material.emissiveColor = material.diffuseColor.scale(glow)
  material.specularColor = kind ? new Color3(.1, .1, .1) : new Color3(.5, .5, .5)
  material.specularPower = kind ? 24 : 90 // bare plastic shines
  if (kind) textureMaterial(material, kind, repeat)
  return material
}
/** The black edge and back of a phone held sideways, behind the picture it shows. */
export function phoneBody(scene, picture) {
  const body = CreateBox('phone body', { width: .156, height: .008, depth: .074 }, scene)
  body.parent = picture
  body.position.y = -.0046
  body.material = plain(scene, 'phone body', '#121214', .5)
  body.isPickable = false
}
/** The dark inside of the bag, seen through its open zip. */
export function opening(scene) {
  const hole = CreateSphere('open zip', { diameterX: .3, diameterY: .05, diameterZ: .46, segments: 16 }, scene)
  hole.material = plain(scene, 'open zip', '#070504', 1, 'cloth', 2)
  hole.isPickable = false
  return hole
}
export function redPen(scene) {
  const pen = CreateCylinder('red pen', { height: .145, diameterTop: .009, diameterBottom: .009, tessellation: 12 }, scene)
  pen.material = plain(scene, 'red pen', '#c01820', .3)
  const nib = CreateCylinder('red pen nib', { height: .018, diameterTop: .002, diameterBottom: .008, tessellation: 12 }, scene)
  nib.parent = pen
  nib.position.y = .08
  nib.material = plain(scene, 'red pen nib', '#d9d5cc')
  pen.rotation.x = Math.PI / 2
  pen.isPickable = nib.isPickable = false
  return pen
}
export function microphone(scene) {
  const mic = CreateBox('small microphone', { width: .062, height: .026, depth: .046 }, scene)
  mic.material = plain(scene, 'small microphone', '#17161a', .5)
  const light = CreateBox('microphone light', { width: .008, height: .004, depth: .008 }, scene)
  light.parent = mic
  light.position.set(.018, .015, 0)
  light.material = plain(scene, 'microphone light', '#ff3020', 1)
  mic.isPickable = light.isPickable = false
  return mic
}
export function book(scene, hex = '#5b3a24') {
  const cover = CreateBox('register', { width: .25, height: .034, depth: .345 }, scene)
  cover.material = plain(scene, 'register', hex, .2, 'cloth', 2)
  cover.isPickable = false
  return cover
}
