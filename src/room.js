import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial'
import { Texture } from '@babylonjs/core/Materials/Textures/texture'
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture'
import { Mesh } from '@babylonjs/core/Meshes/mesh'
import '@babylonjs/core/Meshes/instancedMesh'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData'
import { CreateCylinderVertexData } from '@babylonjs/core/Meshes/Builders/cylinderBuilder'
import { Matrix, Vector3 as V } from '@babylonjs/core/Maths/math.vector'
import { Color3 as C } from '@babylonjs/core/Maths/math.color'
import almirah from './props/almirah.json'
import bagA from './props/bag-a.json'
import bagB from './props/bag-b.json'
import bottleBody from './props/bottle-body.json'
import bottleCap from './props/bottle-cap.json'
import fanModel from './props/fan.json'
import street from './props/street.json'

const HALF_PI = Math.PI / 2
const HINDI = '"Hind","Nirmala UI",sans-serif'
const HAND = '"Kalam","Nirmala UI",cursive'

// Seeded, so the room is identical on every load.
let seed = 1729
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647
const spread = n => (rnd() - .5) * 2 * n
const pick = list => list[Math.floor(rnd() * list.length)]

/* ---------- geometry: every piece is appended to one vertex buffer per material ---------- */

// Downloaded models, shrunk and quantised by tools/props.py.
const model = ({ positions, normals, uvs, indices }) => ({
  positions: positions.map(n => n / 1e4), normals: normals.map(n => n / 100), uvs: uvs.map(n => n / 8192), indices
})
const ALMIRAH = model(almirah), BAGS = [['bag-a', model(bagA)], ['bag-b', model(bagB)]]
const BOTTLE = model(bottleBody), CAP = model(bottleCap), FAN = model(fanModel), STREET = model(street)

const linear = hex => C.FromHexString(hex).toLinearSpace()
const move = (x, y, z, rx = 0, ry = 0, rz = 0) =>
  Matrix.RotationYawPitchRoll(ry, rx, rz).multiply(Matrix.Translation(x, y, z))

// 24-vertex box whose bevel strips share the face normals, so edges catch light without extra vertices.
function boxData([w, h, d], bevel) {
  const half = [w / 2, h / 2, d / 2]
  const b = Math.min(bevel, ...half.map(n => n * .6))
  const positions = [], normals = [], indices = []
  const id = (axis, s) => axis * 8 + (s[0] > 0) + (s[1] > 0) * 2 + (s[2] > 0) * 4
  for (let axis = 0; axis < 3; axis++) for (let i = 0; i < 8; i++) {
    const s = [i & 1 ? 1 : -1, i & 2 ? 1 : -1, i & 4 ? 1 : -1]
    positions.push(...s.map((v, k) => v * (half[k] - (k === axis ? 0 : b))))
    normals.push(...s.map((v, k) => k === axis ? v : 0))
  }
  const at = i => V.FromArray(positions, i * 3)
  const tri = (p, q, r) => {
    const outward = at(p).add(at(q)).add(at(r))
    const flip = V.Dot(V.Cross(at(q).subtract(at(p)), at(r).subtract(at(p))), outward) > 0
    indices.push(p, ...(flip ? [r, q] : [q, r]))
  }
  const quad = (p, q, r, s) => { tri(p, q, r); tri(p, r, s) }
  const sign = [-1, 1]
  for (let a = 0; a < 3; a++) {
    const u = (a + 1) % 3, v = (a + 2) % 3
    const corner = (sa, su, sv) => { const s = []; s[a] = sa; s[u] = su; s[v] = sv; return s }
    for (const s of sign) quad(...[[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([p, q]) => id(a, corner(s, p, q))))
    if (b) for (const p of sign) for (const q of sign)
      quad(id(u, corner(-1, p, q)), id(u, corner(1, p, q)), id(v, corner(1, p, q)), id(v, corner(-1, p, q)))
  }
  if (b) for (const x of sign) for (const y of sign) for (const z of sign)
    tri(id(0, [x, y, z]), id(1, [x, y, z]), id(2, [x, y, z]))
  return { positions, normals, indices }
}

function createKit() {
  let buckets = {}
  let base = Matrix.Identity()
  const put = (mat, data, matrix, tint = '#ffffff', gain = 1) => {
    const out = buckets[mat] ??= { positions: [], normals: [], uvs: [], colors: [], indices: [] }
    const world = matrix.multiply(base)
    const first = out.positions.length / 3
    const c = linear(tint).scale(gain)
    for (let i = 0; i < data.positions.length; i += 3) {
      const p = V.TransformCoordinates(V.FromArray(data.positions, i), world)
      const n = V.TransformNormal(V.FromArray(data.normals, i), world).normalize()
      out.positions.push(p.x, p.y, p.z)
      out.normals.push(n.x, n.y, n.z)
      out.colors.push(c.r, c.g, c.b, 1)
    }
    for (const uv of data.uvs) out.uvs.push(uv)
    for (const i of data.indices) out.indices.push(i + first)
  }
  return {
    put,
    within(matrix, build) {
      const outer = base
      base = matrix.multiply(outer)
      build()
      base = outer
    },
    // tile: metres per texture repeat. grain: run the texture's V axis along the longest side.
    box(mat, size, pos, tint, { r = [], bevel = .004, tile = 1, grain = false, gain = 1 } = {}) {
      const data = boxData(size, bevel)
      const off = grain ? [rnd(), rnd()] : [0, 0]
      const [thin, wide, long] = [0, 1, 2].sort((a, b) => size[a] - size[b])
      data.uvs = []
      for (let i = 0; i < 24; i++) {
        const p = data.positions.slice(i * 3, i * 3 + 3)
        if (grain) {
          // One sheared projection for the whole plank: no UV jump across the bevels, no stretched edges.
          data.uvs.push((p[wide] + p[thin]) / tile + off[0], (p[long] + p[thin]) / tile + off[1])
          continue
        }
        const [u, v] = [[2, 1], [0, 2], [0, 1]][i >> 3]
        data.uvs.push((p[u] + pos[u]) / tile, (p[v] + pos[v]) / tile)
      }
      put(mat, data, move(...pos, ...r), tint, gain)
    },
    rod(mat, [bottom, top, height], pos, tint, { r = [], sides = 16 } = {}) {
      put(mat, CreateCylinderVertexData({ height, diameterTop: top, diameterBottom: bottom, tessellation: sides }),
        move(...pos, ...r), tint)
    },
    // Faces local -z. rect is [left, top, right, bottom] as 0..1 of the canvas.
    card(mat, [w, h], pos, [l, t, r, b] = [0, 0, 1, 1], rot = [], tint) {
      const x = w / 2, y = h / 2
      put(mat, {
        positions: [-x, -y, 0, x, -y, 0, x, y, 0, -x, y, 0],
        normals: [0, 0, -1, 0, 0, -1, 0, 0, -1, 0, 0, -1],
        uvs: [l, 1 - b, r, 1 - b, r, 1 - t, l, 1 - t],
        indices: [0, 1, 2, 0, 2, 3],
      }, move(...pos, ...rot), tint)
    },
    disc(mat, radius, pos, [l, t, r, b], sides = 40) {
      const data = { positions: [], normals: [], uvs: [], indices: [] }
      for (let i = 0; i < sides; i++) {
        const x = Math.cos(i / sides * Math.PI * 2), y = Math.sin(i / sides * Math.PI * 2)
        data.positions.push(x * radius, y * radius, 0)
        data.normals.push(0, 0, -1)
        data.uvs.push(l + (r - l) * (x + 1) / 2, 1 - b + (b - t) * (y + 1) / 2)
        if (i > 1) data.indices.push(0, i - 1, i)
      }
      put(mat, data, move(...pos))
    },
    flush(scene, materials, prefix) {
      const meshes = Object.entries(buckets).map(([mat, data]) => {
        const mesh = new Mesh(`${prefix}-${mat}`, scene)
        const vertices = new VertexData()
        Object.assign(vertices, data)
        vertices.applyToMesh(mesh)
        mesh.material = materials[mat]
        mesh.isPickable = false
        return mesh
      })
      buckets = {}
      return meshes
    },
  }
}

/* ---------- painted canvases ---------- */

function painted(scene, name, width, height, draw) {
  const texture = new DynamicTexture(name, { width, height }, scene, true)
  draw(texture.getContext(), width, height)
  texture.update()
  texture.anisotropicFilteringLevel = 16
  texture.wrapU = texture.wrapV = Texture.CLAMP_ADDRESSMODE
  return texture
}

const BOARD_H = 1280, BOARD_CANVAS_H = 1664 // sign strip sits under the board in the same canvas
// Room B, the evening batch: the same room with other words and paint. Strings are swapped inside the
// painters, so every rnd() call, mesh and position (and so the baked light) stays as in room A.
const ROOM_B = {
  dado: '#679a9e', band: '#1f3f6e', batchPaper: '#7a2742',
  words: {
    'Morning Batch': 'Evening Batch', 'लाभ और हानि': 'साधारण ब्याज', 'Profit & Loss': 'Simple Interest', 'Class - 14': 'Class - 9',
    'क्रय मूल्य (CP) = ₹ 800': 'मूलधन (P) = ₹ 800',
    'विक्रय मूल्य (SP) = ₹ 1000': 'दर (R) = 10 %,  समय (T) = 2 वर्ष',
    'लाभ = SP - CP = ₹ 200': 'SI = P×R×T / 100 = ₹ 160',
    'Profit %  =  200/800 × 100  =  25 %': 'मिश्रधन  =  800 + 160  =  ₹ 960',
    'Margin %  =  200/1000 × 100  =  20 %': 'CI  =  800 × 1.1² − 800  =  ₹ 168',
    'ध्यान दें :  लाभ हमेशा CP पर,  margin हमेशा SP पर !': 'ध्यान दें :  SI हर साल बराबर,  CI बढ़ता जाता है !',
    'Q.  एक दुकानदार 20% छूट देकर भी': 'Q.  साधारण ब्याज से कोई धन',
    '20% लाभ कमाता है।  MP = ?': '5 वर्ष में दोगुना।  दर = ?',
    '(a) 125    (b) 140    (c) 150    (d) 160': '(a) 10%    (b) 15%    (c) 20%    (d) 25%',
    'CP = 100   →   SP = 120': 'SI = P ,   T = 5',
    'MP × 80/100 = 120': 'P × R × 5 / 100 = P',
    'MP = 150': 'R = 20%',
    'गृहकार्य : Q. 21 – 40': 'गृहकार्य : Q. 41 – 60',
    'Mock Test : रविवार, 8 बजे': 'Mock Test : शनिवार, 5 बजे',
    'MARGIN COACHING CENTRE': 'EVENING BATCH · ROOM B',
  },
  batch: { 'नया बैच': 'शाम का बैच', 'UDAAN 2.0': 'LAKSHYA B', 'सोमवार से': 'कमरा B', 'सुबह 6:30  |  शाम 5:30': 'रोज़ शाम 5:30 बजे' },
}

function drawBoard(g, w, room) {
  const say = text => room?.words[text] ?? text
  g.fillStyle = '#1d3a30'
  g.fillRect(0, 0, w, BOARD_H)
  // Old lessons, wiped but never washed.
  for (let i = 0; i < 90; i++) {
    g.save()
    g.translate(rnd() * w, rnd() * BOARD_H)
    g.rotate(spread(.5))
    g.scale(1, .22)
    const r = 160 + rnd() * 420
    const smear = g.createRadialGradient(0, 0, 0, 0, 0, r)
    smear.addColorStop(0, 'rgba(205,222,208,.055)')
    smear.addColorStop(1, 'rgba(205,222,208,0)')
    g.fillStyle = smear
    g.fillRect(-r, -r, r * 2, r * 2)
    g.restore()
  }
  const white = '#edf0e4', yellow = '#f4d977', pink = '#f0a9a4', blue = '#a9d3e6'
  const write = (text, x, y, size, color = white, tilt = -.006) => {
    g.save()
    g.translate(x, y)
    g.rotate(tilt + spread(.004))
    g.font = `${size}px ${HAND}`
    g.fillStyle = color
    g.globalAlpha = .88
    g.fillText(say(text), 0, 0)
    g.globalAlpha = .22
    g.fillText(say(text), 3, 2)
    g.restore()
  }
  const line = (points, color = white, width = 7) => {
    g.strokeStyle = color
    g.lineWidth = width
    g.lineCap = g.lineJoin = 'round'
    g.beginPath()
    points.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](x + spread(3), y + spread(3)))
    g.stroke()
  }
  write('दिनांक : 27 / 12', 90, 125, 62)
  write('Morning Batch', 90, 215, 58, blue)
  write('लाभ और हानि', 1240, 150, 120, yellow)
  write('Profit & Loss', 2090, 150, 104, yellow)
  line([[1230, 192], [2010, 184], [2830, 190]], yellow, 8)
  write('विषय : गणित', 3370, 125, 66)
  write('Class - 14', 3370, 215, 58, blue)

  write('क्रय मूल्य (CP) = ₹ 800', 130, 395, 82)
  write('विक्रय मूल्य (SP) = ₹ 1000', 130, 520, 82)
  write('लाभ = SP - CP = ₹ 200', 130, 645, 82, pink)
  write('Profit %  =  200/800 × 100  =  25 %', 130, 815, 84)
  write('Margin %  =  200/1000 × 100  =  20 %', 130, 950, 84, yellow)
  line([[120, 988], [1120, 980], [1890, 986]], yellow)
  write('ध्यान दें :  लाभ हमेशा CP पर,  margin हमेशा SP पर !', 130, 1130, 70, pink)

  line([[2140, 300], [2146, 700], [2138, 1190]], white, 5)
  write('Q.  एक दुकानदार 20% छूट देकर भी', 2220, 370, 66)
  write('20% लाभ कमाता है।  MP = ?', 2330, 465, 66)
  write('(a) 125    (b) 140    (c) 150    (d) 160', 2220, 575, 60, blue)
  write('CP = 100   →   SP = 120', 2220, 710, 68)
  write('MP × 80/100 = 120', 2220, 815, 68)
  write('MP = 150', 2220, 935, 84, yellow)
  g.strokeStyle = yellow
  g.lineWidth = 7
  g.beginPath()
  g.ellipse(2420, 908, 265, 74, -.03, .15, Math.PI * 2 + .35)
  g.stroke()
  line([[3230, 1010], [3230, 690], [3690, 1010], [3230, 1010]])
  line([[3230, 970], [3270, 970], [3270, 1010]], white, 5)
  write('9', 3165, 870, 58)
  write('12', 3420, 1075, 58)
  write('15 ?', 3490, 825, 58, pink)
  write('गृहकार्य : Q. 21 – 40', 2220, 1130, 66)
  write('Mock Test : रविवार, 8 बजे', 3000, 1200, 62, pink)

  // Chalk skips on the board's tooth.
  for (let i = 0; i < 42000; i++) {
    g.fillStyle = `rgba(29,58,48,${.25 + rnd() * .5})`
    g.fillRect(rnd() * w, rnd() * BOARD_H, 1 + rnd() * 5, 1 + rnd() * 3)
  }

  g.fillStyle = room?.band ?? '#7c1f1a'
  g.fillRect(0, BOARD_H, w, BOARD_CANVAS_H - BOARD_H)
  g.strokeStyle = '#e8c873'
  g.lineWidth = 8
  g.strokeRect(26, BOARD_H + 26, w - 52, BOARD_CANVAS_H - BOARD_H - 52)
  g.textAlign = 'center'
  g.fillStyle = '#fbecc3'
  g.font = '172px "Yatra One",serif'
  g.fillText('मार्जिन कोचिंग सेंटर', w * .27, BOARD_H + 252)
  g.font = '142px "Yatra One",serif'
  g.fillText(say('MARGIN COACHING CENTRE'), w * .73, BOARD_H + 242, 1960)
  g.fillRect(w * .492, BOARD_H + 90, 6, 204)
  g.textAlign = 'left'
}

const CELL_W = 720, CELL_H = 1024, COLS = 4, ROWS = 2
const cell = i => {
  const x = i % COLS, y = Math.floor(i / COLS), pad = .003
  return [x / COLS + pad, y / ROWS + pad, (x + 1) / COLS - pad, (y + 1) / ROWS - pad]
}
const [FORMULA, RANKS, BATCH, TIMETABLE, RULES, NOTEBOOK, MOCK, CLOCK] = [0, 1, 2, 3, 4, 5, 6, 7]

function drawPrints(g, room) {
  const sheet = (i, paper, draw) => {
    g.save()
    g.translate((i % COLS) * CELL_W, Math.floor(i / COLS) * CELL_H)
    g.beginPath()
    g.rect(0, 0, CELL_W, CELL_H)
    g.clip()
    g.fillStyle = paper
    g.fillRect(0, 0, CELL_W, CELL_H)
    draw()
    g.restore()
  }
  const text = (s, x, y, size, color, align = 'left', weight = 400) => {
    g.font = `${weight} ${size}px ${HINDI}`
    g.fillStyle = color
    g.textAlign = align
    g.fillText(room?.batch[s] ?? s, x, y, CELL_W - 50)
  }
  const bar = (y, h, color) => { g.fillStyle = color; g.fillRect(0, y, CELL_W, h) }

  sheet(FORMULA, '#efe6cc', () => {
    bar(0, 150, '#1f4a5c')
    text('सूत्र तालिका', 360, 70, 62, '#fff3cf', 'center', 700)
    text('FORMULA SHEET', 360, 125, 38, '#f0c65d', 'center', 700)
    ;[['Profit %', '(SP - CP) / CP × 100'], ['Discount %', '(MP - SP) / MP × 100'], ['Simple Interest', 'P × R × T / 100'],
      ['Speed', 'Distance / Time'], ['Average', 'Sum / Number'], ['Circle', 'A = πr²   C = 2πr'], ['Cylinder', 'V = πr²h'],
      ['(a + b)²', 'a² + 2ab + b²']].forEach(([name, formula], i) => {
      if (i % 2) bar(178 + i * 100, 100, '#e2d6b4')
      text(name, 36, 242 + i * 100, 36, '#8a2f22', 'left', 700)
      text(formula, 310, 242 + i * 100, 38, '#23313a')
    })
  })
  sheet(RANKS, '#f6d675', () => {
    bar(0, 210, '#8d1f1c')
    text('हमारे सितारे', 360, 100, 82, '#ffe9a6', 'center', 700)
    text('RAJYA SANYUKT PARIKSHA', 360, 172, 40, '#ffffff', 'center', 700)
    ;['Ananya R.', 'Farhan Q.', 'Meenal T.', 'Joseph K.', 'Harpreet S.'].forEach((name, i) => {
      g.fillStyle = '#fff6da'
      g.fillRect(40, 245 + i * 126, 640, 108)
      g.fillStyle = '#8d1f1c'
      g.beginPath()
      g.arc(110, 299 + i * 126, 44, 0, 7)
      g.fill()
      text([4, 11, 27, 35, 52][i], 110, 314 + i * 126, 42, '#fff', 'center', 700)
      text(name, 185, 314 + i * 126, 46, '#33221a', 'left', 700)
      text('चयनित', 655, 314 + i * 126, 34, '#8d1f1c', 'right')
    })
    text('अगला नाम आपका !', 360, 965, 60, '#8d1f1c', 'center', 700)
  })
  sheet(BATCH, room?.batchPaper ?? '#174a86', () => {
    g.fillStyle = '#f2b430'
    g.beginPath()
    g.moveTo(0, 520); g.lineTo(720, 380); g.lineTo(720, 720); g.lineTo(0, 830)
    g.fill()
    text('नया बैच', 360, 145, 112, '#fff', 'center', 700)
    text('UDAAN 2.0', 360, 285, 106, '#f7c948', 'center', 700)
    text('Foundation + Mock Tests', 360, 365, 44, '#dbe9f8', 'center')
    text('सोमवार से', 360, 610, 92, '#17345a', 'center', 700)
    text('सुबह 6:30  |  शाम 5:30', 360, 690, 48, '#17345a', 'center', 700)
    text('गणित · तर्कशक्ति · सामान्य ज्ञान', 360, 895, 42, '#fff', 'center')
    text('MARGIN COACHING CENTRE', 360, 965, 38, '#f7c948', 'center', 700)
  })
  sheet(TIMETABLE, '#f7f5ec', () => {
    text('समय सारणी  /  TIME TABLE', 360, 80, 46, '#1d4d39', 'center', 700)
    const rows = [['', '6:30', '7:45', '9:00'], ['सोम', 'Maths', 'Reasoning', 'GK'], ['मंगल', 'English', 'Maths', 'Doubt'],
      ['बुध', 'Maths', 'Science', 'GK'], ['गुरु', 'Reasoning', 'Maths', 'English'], ['शुक्र', 'Science', 'GK', 'Doubt'],
      ['शनि', 'Maths', 'Revision', '—'], ['रवि', 'MOCK', 'MOCK', 'Solutions']]
    rows.forEach((row, y) => row.forEach((value, x) => {
      g.fillStyle = y === 7 ? '#f3cbb9' : !y || !x ? '#cfe0cf' : '#ffffff'
      g.fillRect(30 + x * 166, 120 + y * 108, 160, 102)
      text(value, 110 + x * 166, 183 + y * 108, 32, '#222b26', 'center', !y || !x ? 700 : 400)
    }))
  })
  sheet(RULES, '#f3ead6', () => {
    g.strokeStyle = '#a02a20'
    g.lineWidth = 16
    g.strokeRect(22, 22, 676, 980)
    text('शांति बनाए रखें', 360, 170, 82, '#a02a20', 'center', 700)
    text('KEEP SILENCE', 360, 260, 66, '#a02a20', 'center', 700)
    ;['मोबाइल बंद रखें', 'Phones on silent', 'समय पर आएँ', 'Be on time', 'पंखे बंद करके जाएँ', 'Switch off fans & lights']
      .forEach((s, i) => text(s, 360, 390 + i * 92 + (i >> 1) * 18, i % 2 ? 42 : 56, '#2b2a28', 'center', i % 2 ? 400 : 700))
  })
  sheet(NOTEBOOK, '#f8f5e9', () => {
    for (let y = 120; y < 1010; y += 40) bar(y, 2, '#a9c3dc')
    g.fillStyle = '#d98a8a'
    g.fillRect(110, 0, 3, CELL_H)
    g.fillStyle = '#26408c'
    g.textAlign = 'left'
    ;['लाभ और हानि', 'CP = 800,  SP = 1000', 'Profit = 200', '% = 200/800 × 100', '   = 25%', '', 'margin → SP पर !!', '',
      'Q.  MP = ?', '80% of MP = 120', 'MP = 120 × 100/80', '    = 150', '', 'HW  21 - 40'].forEach((s, i) => {
      g.font = `36px ${HAND}`
      g.fillText(s, 135 + spread(5), 112 + i * 60)
    })
  })
  sheet(MOCK, '#fbfaf4', () => {
    text('MOCK TEST – 14', 360, 65, 44, '#222', 'center', 700)
    text('समय : 60 मिनट      पूर्णांक : 180', 360, 112, 28, '#222', 'center')
    bar(135, 3, '#222')
    for (let i = 0; i < 24; i++) {
      const x = i < 12 ? 36 : 380, y = 185 + (i % 12) * 68
      text(`${i + 1}.`, x, y, 24, '#222', 'left', 700)
      g.fillStyle = '#77756f'
      g.fillRect(x + 42, y - 15, 210 + rnd() * 50, 5)
      g.fillRect(x + 42, y - 3, 120 + rnd() * 110, 5)
      const answer = Math.floor(rnd() * 4)
      for (let k = 0; k < 4; k++) {
        g.beginPath()
        g.arc(x + 56 + k * 62, y + 23, 10, 0, 7)
        g.strokeStyle = '#444'
        g.lineWidth = 2
        g.stroke()
        if (k === answer && i < 17) { g.fillStyle = '#1e2f6e'; g.fill() }
      }
    }
  })
  sheet(CLOCK, '#f4f1e6', () => {
    g.translate(360, 512)
    g.scale(1, CELL_H / CELL_W) // the card is square, the cell is not
    for (let i = 1; i <= 12; i++) {
      const a = i * Math.PI / 6
      text(i, Math.sin(a) * 265, 26 - Math.cos(a) * 265, 74, '#1d1d1d', 'center', 700)
    }
    const hand = (angle, length, width, color) => {
      g.strokeStyle = color
      g.lineWidth = width
      g.lineCap = 'round'
      g.beginPath()
      g.moveTo(0, 0)
      g.lineTo(Math.sin(angle) * length, -Math.cos(angle) * length)
      g.stroke()
    }
    hand((9 + 47 / 60) * Math.PI / 6, 150, 20, '#1d1d1d')
    hand(47 * Math.PI / 30, 225, 13, '#1d1d1d')
    hand(47 * Math.PI / 30, 245, 5, '#b3261e')
  })
}

function drawOutside(g, w, h) {
  const sky = g.createLinearGradient(0, 0, 0, h)
  sky.addColorStop(0, '#cfe0e6')
  sky.addColorStop(.5, '#ffe9c0')
  sky.addColorStop(1, '#f2c88f')
  g.fillStyle = sky
  g.fillRect(0, 0, w, h)
  let x = 0
  while (x < w) {
    const bw = 110 + rnd() * 170, top = h * (.42 + rnd() * .22)
    g.fillStyle = pick(['#d9b894', '#cfae92', '#dcc3a0', '#c5b09b'])
    g.fillRect(x, top, bw, h)
    g.fillStyle = 'rgba(104,82,68,.4)'
    for (let wy = top + 34; wy < h; wy += 72) for (let wx = x + 20; wx < x + bw - 34; wx += 52) g.fillRect(wx, wy, 23, 34)
    if (rnd() > .4) { g.fillStyle = '#5b5550'; g.fillRect(x + 28, top - 38, 48, 34) }
    x += bw + 6
  }
  for (let i = 0; i < 1500; i++) { // neem canopy
    const cx = w * (i % 2 ? .24 : .74)
    g.fillStyle = pick(['rgba(112,128,62,.5)', 'rgba(146,154,82,.45)', 'rgba(84,104,54,.5)'])
    g.beginPath()
    g.ellipse(cx + spread(1) * rnd() * 230, h * .72 + spread(1) * rnd() * 190, 16, 8, rnd() * 3, 0, 7)
    g.fill()
  }
}

/* Years of bored students: pen, compass point, tea rings. White is untouched wood (multiply blend). */
const DESK_COLS = 2, DESK_ROWS = 4, DESK_PX = [1024, 288]
const deskCell = i => [i % DESK_COLS / DESK_COLS, (i >> 1) / DESK_ROWS, (i % DESK_COLS + 1) / DESK_COLS, ((i >> 1) + 1) / DESK_ROWS]
const DOODLES = ['KABIR', 'पढ़ ले भाई', 'R + S', '38/180', 'LAST BENCH', 'बोर हो गया', 'AIR 1 ?', 'F = ma', 'MANU', 'chai?', 'सो रहा हूँ', '2 + 2 = 5', 'HELP', 'topper = darpok', 'Sunday kab hai', 'लास्ट बेंच गैंग']
function drawScribbles(g, w, h) {
  g.fillStyle = '#fff'
  g.fillRect(0, 0, w, h)
  const [cw, ch] = DESK_PX
  for (let i = 0; i < DESK_COLS * DESK_ROWS; i++) {
    g.save()
    g.translate(i % DESK_COLS * cw, (i >> 1) * ch)
    g.beginPath()
    g.rect(0, 0, cw, ch)
    g.clip()
    // Hand grease along the reader's edge and soft spills.
    const edge = g.createLinearGradient(0, ch, 0, ch * .55)
    edge.addColorStop(0, 'rgba(70,48,30,.5)')
    edge.addColorStop(1, 'rgba(70,48,30,0)')
    g.fillStyle = edge
    g.fillRect(0, 0, cw, ch)
    for (let n = 0; n < 5; n++) {
      const x = rnd() * cw, y = rnd() * ch, r = 30 + rnd() * 90
      const spot = g.createRadialGradient(x, y, 0, x, y, r)
      spot.addColorStop(0, `rgba(50,32,18,${.12 + rnd() * .25})`)
      spot.addColorStop(1, 'rgba(50,32,18,0)')
      g.fillStyle = spot
      g.fillRect(x - r, y - r, r * 2, r * 2)
    }
    if (rnd() < .6) { // tea ring
      g.strokeStyle = 'rgba(60,34,16,.45)'
      g.lineWidth = 3
      const a = rnd() * 6
      g.beginPath()
      g.arc(rnd() * cw, rnd() * ch, 25, a, a + 4.6)
      g.stroke()
    }
    // Scratches, mostly along the grain.
    for (let n = 0; n < 110; n++) {
      const x = rnd() * cw, y = rnd() * ch, l = 15 + rnd() * rnd() * 260, a = spread(rnd() < .8 ? .12 : 1.5)
      g.strokeStyle = `rgba(40,24,14,${.12 + rnd() * .4})`
      g.lineWidth = .6 + rnd() * 1.3
      g.beginPath()
      g.moveTo(x, y)
      g.quadraticCurveTo(x + Math.cos(a) * l / 2, y + Math.sin(a) * l / 2 + spread(5), x + Math.cos(a) * l, y + Math.sin(a) * l)
      g.stroke()
    }
    for (let n = 0; n < 7; n++) {
      const carved = rnd() < .35
      g.save()
      g.translate(50 + rnd() * (cw - 190), 35 + rnd() * (ch - 60))
      g.rotate(spread(.35))
      g.fillStyle = g.strokeStyle = carved ? 'rgba(38,20,10,.85)' : pick(['rgba(28,42,110,.7)', 'rgba(25,25,30,.65)', 'rgba(130,28,28,.6)'])
      g.lineWidth = carved ? 3 : 1.6
      const kind = rnd()
      if (kind < .7) {
        g.font = `${carved ? 700 : 400} ${17 + rnd() * 20}px ${HAND}`
        g.fillText(pick(DOODLES), 0, 0)
      } else if (kind < .85) { // noughts and crosses
        for (const k of [12, 24]) { g.strokeRect(k, 0, .1, 36); g.strokeRect(0, k, 36, .1) }
        g.font = `14px ${HAND}`
        for (let c = 0; c < 9; c++) if (rnd() < .7) g.fillText(pick(['x', 'o']), c % 3 * 12 + 2, (c / 3 | 0) * 12 + 10)
      } else { // days left
        for (let c = 0; c < 9; c++) c % 5 === 4 ? g.strokeRect(c * 7 - 30, 11, 30, .1) : g.strokeRect(c * 7, 0, .1, 22)
      }
      g.restore()
    }
    g.restore()
  }
}

/* ---------- materials ---------- */

function createMaterials(scene, room) {
  const plain = (name, roughness, metallic = 0) => {
    const m = new PBRMaterial(name, scene)
    m.metallic = metallic
    m.roughness = roughness
    return m
  }
  const load = (file, srgb) => {
    const t = new Texture(`${import.meta.env.BASE_URL}${file}.jpg`, scene)
    t.gammaSpace = srgb
    t.anisotropicFilteringLevel = 12
    return t
  }
  const scanned = (name, id, bump) => {
    const m = plain(name, 1)
    m.albedoTexture = load(`${id}_Diffuse`, true)
    m.metallicTexture = load(`${id}_Rough`, false)
    m.useRoughnessFromMetallicTextureAlpha = false
    m.useRoughnessFromMetallicTextureGreen = true
    m.bumpTexture = load(`${id}_nor_gl`, false)
    m.bumpTexture.level = bump
    // Screen-space tangents come out negated in a left-handed scene, so OpenGL maps need both flips.
    m.invertNormalMapX = m.invertNormalMapY = true
    return m
  }
  const canvas = (name, roughness, ...size) => {
    const m = plain(name, roughness)
    m.albedoTexture = painted(scene, name, ...size)
    return m
  }
  const glow = plain('glow', .4)
  glow.emissiveColor = new C(1, .97, .88)
  const outside = canvas('outside', 1, 2048, 768, drawOutside)
  outside.unlit = true
  const contact = plain('contact', 1)
  contact.unlit = true
  contact.albedoColor = C.Black()
  contact.opacityTexture = painted(scene, 'contact', 128, 128, g => {
    const fade = g.createRadialGradient(64, 64, 0, 64, 64, 64)
    fade.addColorStop(0, 'rgba(0,0,0,.62)')
    fade.addColorStop(.55, 'rgba(0,0,0,.36)')
    fade.addColorStop(1, 'rgba(0,0,0,0)')
    g.clearRect(0, 0, 128, 128)
    g.fillStyle = fade
    g.fillRect(0, 0, 128, 128)
  })
  const prop = (name, { bump = true, rough = null } = {}) => {
    const m = plain(name, rough ?? 1)
    m.albedoTexture = load(`prop-${name}_Diffuse`, true)
    if (rough === null) {
      m.metallicTexture = load(`prop-${name}_Rough`, false)
      m.useRoughnessFromMetallicTextureAlpha = false
      m.useRoughnessFromMetallicTextureGreen = true
    }
    if (bump) {
      m.bumpTexture = load(`prop-${name}_nor_gl`, false)
      m.invertNormalMapX = m.invertNormalMapY = true
    }
    return m
  }
  const street = prop('street', { bump: false, rough: 1 })
  street.unlit = true
  const scribble = canvas('scribble', 1, DESK_PX[0] * DESK_COLS, DESK_PX[1] * DESK_ROWS, drawScribbles)
  scribble.unlit = true
  scribble.alpha = .999 // send it to the blended pass
  scribble.alphaMode = 4 // multiply
  scribble.zOffset = -1
  return {
    scribble, street,
    almirah: prop('almirah'), fan: prop('fan'),
    'bag-a': prop('bag-a', { rough: .85 }), 'bag-b': prop('bag-b', { bump: false, rough: .8 }),
    bottle: plain('bottle', .3, .35),
    floor: scanned('floor', 'granite_tile', .8),
    plaster: scanned('plaster', 'white_plaster_02', 1),
    wood: scanned('wood', 'plywood', .8),
    door: scanned('door', 'green_rough_planks', .8),
    paint: plain('paint', .52),
    // Kept mostly dielectric: with no environment map a true metal would render black.
    steel: plain('steel', .34, .25),
    board: canvas('board', .93, 4096, BOARD_CANVAS_H, (g, w) => drawBoard(g, w, room)),
    prints: canvas('prints', .8, CELL_W * COLS, CELL_H * ROWS, g => drawPrints(g, room)),
    glow, outside, contact,
  }
}

/* ---------- the room ---------- */

const CREAM = '#fbf6e8', DADO = '#6fa5a2', TRIM = '#7a3a26', STEEL = '#8d979b', FRAME = '#3d5558'
const WOOD = { grain: true, tile: .9, gain: 1.15 }
const DESK_X = [-3.75, -1.6, 1.6, 3.75], DESK_Z = [-3.4, -2, -.6, .8, 2.2]
const DESK_W = 1.5, DESK_D = .9
const FLAT = [HALF_PI, 0, 0] // card lying face up, its top pointing away from the reader

/** variant 'B' is the evening-batch room; anything else is the original. */
export function classroom(scene, shadows, variant = 'A') {
  const room = variant === 'B' ? ROOM_B : null
  seed = 1729
  const kit = createKit()
  const { put, box, rod, card, disc, within } = kit
  const materials = createMaterials(scene, room)
  const obstacles = []
  const blob = (x, z, w, d) => card('contact', [w, d], [x, .004, z], undefined, FLAT)

  /* shell */
  const shell = { bevel: 0, tile: 3.1, gain: 2.1 }
  box('floor', [10.3, .2, 12.3], [0, -.1, 0], '#fffaea', { bevel: 0, tile: 4.1, gain: 2.9 })
  box('plaster', [10.3, .2, 12.3], [0, 3.8, 0], '#f7f1e2', shell)
  box('plaster', [10.3, 3.7, .22], [0, 1.85, 6.01], CREAM, shell)
  box('plaster', [10.3, 3.7, .22], [0, 1.85, -6.01], CREAM, shell)
  box('plaster', [.22, 3.7, 12], [5.01, 1.85, 0], CREAM, shell)
  for (const z of [-1.3, 3.55]) box('plaster', [9.8, .26, .24], [0, 3.57, z], '#f3ead4', { ...shell, bevel: .008 })

  /* -x wall: real openings, so the sun draws the grilles on the floor */
  const sill = .98, head = 2.78, openW = 1.7, openings = [-4.35, -1.45, 1.45, 4.35]
  box('plaster', [.22, sill, 12], [-5.01, sill / 2, 0], CREAM, shell)
  box('plaster', [.22, 3.7 - head, 12], [-5.01, (3.7 + head) / 2, 0], CREAM, shell)
  const edges = [-6, ...openings.flatMap(z => [z - openW / 2, z + openW / 2]), 6]
  for (let i = 0; i < edges.length; i += 2)
    box('plaster', [.22, head - sill, edges[i + 1] - edges[i]], [-5.01, (sill + head) / 2, (edges[i] + edges[i + 1]) / 2], CREAM, shell)
  const midY = (sill + head) / 2, openH = head - sill
  for (const z of openings) {
    for (const side of [-1, 1]) box('paint', [.09, openH, .06], [-5.02, midY, z + side * (openW / 2 - .03)], FRAME)
    for (const y of [sill + .03, head - .03, 2.28]) box('paint', [.09, .06, openW - .1], [-5.02, y, z], FRAME)
    box('paint', [.07, openH, .05], [-5.02, midY, z], FRAME)
    for (let i = 1; i < 12; i++) if (i !== 6) rod('steel', [.014, .014, openH - .08], [-5.0, midY, z - openW / 2 + i * openW / 12], '#4c5c5d', { sides: 6 })
    for (const y of [1.36, 1.72, 2.06]) box('steel', [.007, .026, openW - .1], [-5.0, y, z], '#4c5c5d', { bevel: .001 })
    box('plaster', [.34, .045, openW + .16], [-4.96, sill, z], '#cdc6b8', { tile: 2.4, bevel: .008, gain: 2.1 })
  }
  put('street', STREET, Matrix.Identity(), '#fff1da', 2.4)
  card('outside', [24, 9], [-13, 2.6, 0], undefined, [0, -HALF_PI, 0])

  /* oil-painted dado, stripe and skirting */
  const dado = (w, x, z, along) => {
    const run = (mat, y, h, t, tint, o) => box(mat, along ? [t, h, w] : [w, h, t], [x, y, z], tint, o)
    run('plaster', .52, .86, .014, room?.dado ?? DADO, shell)
    run('paint', .955, .022, .02, TRIM, { bevel: .002 })
    run('paint', .06, .12, .036, '#5a3a2c')
  }
  dado(11.8, -4.9, 0, true)
  dado(9.8, 0, 5.9)
  dado(9.8, 0, -5.9)
  // Break the +x wall around the door.
  const doorZ = 4.65
  dado(10, 4.9, -.9, true)
  dado(.72, 4.9, 5.54, true)

  /* door */
  within(move(4.88, 0, doorZ, 0, HALF_PI), () => {
    for (const side of [-1, 1]) box('paint', [.08, 2.18, .09], [side * .53, 1.09, 0], '#51331f')
    box('paint', [1.14, .08, .09], [0, 2.18, 0], '#51331f')
    box('door', [.98, 2.13, .05], [0, 1.075, .005], '#b5dfff', { grain: true, tile: 1.1, gain: 1.7 })
    for (const y of [.55, 1.55]) for (const x of [-.23, .23]) box('door', [.35, .78, .02], [x, y, -.025], '#b5dfff', { grain: true, tile: 1.1, gain: 2, bevel: .009 })
    box('steel', [.3, .03, .03], [-.3, 1.08, -.05], '#b7bcba')
    rod('steel', [.02, .02, .16], [-.4, 1.22, -.06], '#b7bcba')
    card('prints', [.36, .51], [.16, 1.62, -.037], cell(RULES), [0, 0, .012])
  })

  /* blackboard and signboard */
  const bx = -.1, by = 1.78, bw = 4.8, bh = 1.5
  card('board', [bw, bh], [bx, by, 5.855], [0, 0, 1, BOARD_H / BOARD_CANVAS_H])
  box('paint', [bw, bh, .03], [bx, by, 5.875], '#20352c', { bevel: 0 })
  for (const side of [-1, 1]) {
    box('wood', [bw + .16, .08, .06], [bx, by + side * (bh / 2 + .04), 5.86], '#9a7350', WOOD)
    box('wood', [.08, bh, .06], [bx + side * (bw / 2 + .04), by, 5.86], '#9a7350', WOOD)
  }
  box('wood', [bw * .6, .025, .11], [bx, by - bh / 2 - .085, 5.81], '#9a7350', WOOD)
  for (let i = 0; i < 9; i++)
    rod('paint', [.011, .01, .035 + rnd() * .04], [bx - .9 + i * .12 + spread(.03), by - bh / 2 - .067, 5.8], pick(['#fffdf2', '#fffdf2', '#f5d76e', '#eda6a0']), { r: [0, spread(.6), HALF_PI], sides: 8 })
  box('wood', [.15, .035, .055], [bx + .75, by - bh / 2 - .05, 5.8], '#c79a6b', { ...WOOD, r: [0, .15, 0] })
  box('paint', [.146, .02, .052], [bx + .75, by - bh / 2 - .026, 5.8], '#4a4b50', { r: [0, .15, 0] })
  card('board', [4.1, .384], [bx, 3.03, 5.855], [0, BOARD_H / BOARD_CANVAS_H, 1, 1])
  box('paint', [4.16, .44, .03], [bx, 3.03, 5.875], '#caa04f')

  /* wall clock */
  within(move(3.75, 2.86, 5.87), () => {
    rod('paint', [.38, .38, .05], [0, 0, 0], '#23272b', { r: [HALF_PI], sides: 40 })
    disc('prints', .168, [0, 0, -.027], cell(CLOCK))
  })

  /* posters: slightly crooked, taped corners */
  const poster = (index, x, y, z, yaw, w = .56) => within(move(x, y, z, 0, yaw, spread(.018)), () => {
    const h = w * CELL_H / CELL_W
    card('prints', [w, h], [0, 0, 0], cell(index))
    for (const sx of [-1, 1]) for (const sy of [-1, 1])
      card('paint', [.075, .026], [sx * w * .47, sy * h * .485, -.002], undefined, [0, 0, sx * sy * -.75], '#d9c38e')
  })
  poster(FORMULA, -3.72, 1.95, 5.885, 0, .84)
  poster(BATCH, 3.35, 1.85, 5.885, 0, .74)
  poster(TIMETABLE, 4.32, 1.75, 5.885, 0, .6)
  poster(RANKS, 4.885, 1.92, 2.1, HALF_PI, .86)
  poster(BATCH, 4.885, 1.85, .7, HALF_PI, .7)
  poster(FORMULA, 4.885, 1.9, -.45, HALF_PI, .74)
  poster(RULES, 4.885, 1.85, -2.6, HALF_PI, .66)
  poster(RANKS, -1.7, 1.9, -5.885, Math.PI, .86)
  poster(TIMETABLE, -.5, 1.85, -5.885, Math.PI, .7)
  poster(BATCH, .75, 1.9, -5.885, Math.PI, .82)

  /* switchboards with surface conduit, the way it is always retrofitted */
  const PVC = '#ece7d8'
  const switches = (x, y, z, yaw, regulators) => within(move(x, y, z, 0, yaw), () => {
    box('paint', [.4, .24, .05], [0, 0, 0], '#6b4630', { bevel: .006 })
    box('paint', [.37, .21, .012], [0, 0, -.029], '#f1ebda')
    for (let i = 0; i < 5; i++) {
      box('paint', [.036, .062, .012], [-.145 + i * .045, .045, -.037], '#fffbee')
      box('paint', [.02, .032, .012], [-.145 + i * .045, .045, -.044], '#e4dcc6', { r: [i % 2 ? .22 : -.22] })
    }
    box('paint', [.07, .07, .01], [-.12, -.05, -.037], '#fffbee')
    for (const [px, py] of [[0, .016], [-.015, -.01], [.015, -.01]]) rod('paint', [.01, .01, .003], [-.12 + px, -.05 + py, -.0425], '#1b1917', { r: [HALF_PI], sides: 8 })
    box('glow', [.012, .012, .008], [-.055, -.05, -.037], '#c81f12')
    for (let i = 0; i < regulators; i++) {
      rod('paint', [.062, .052, .026], [.03 + i * .085, -.05, -.045], '#2b2927', { r: [-HALF_PI], sides: 20 })
      box('paint', [.005, .024, .004], [.03 + i * .085, -.036, -.06], '#ffffff', { bevel: .001 })
    }
    box('paint', [.028, 3.68 - y - .12, .018], [0, (3.68 - y + .12) / 2, .012], PVC)
  })
  switches(4.875, 1.42, 3.72, HALF_PI, 2)
  switches(-3.02, 1.42, 5.875, 0, 1)
  box('paint', [.02, .028, 9.2], [4.89, 3.42, -.9], PVC)

  /* tube lights */
  const tube = (x, y, z, yaw) => within(move(x, y, z, 0, yaw), () => {
    box('paint', [1.3, .07, .045], [0, 0, 0], '#e9e6db', { bevel: .006 })
    for (const side of [-1, 1]) box('paint', [.03, .055, .06], [side * .625, 0, -.045], '#d8d4c5')
    rod('glow', [.027, .027, 1.22], [0, 0, -.052], '#ffffff', { r: [0, 0, HALF_PI], sides: 12 })
  })
  tube(-3.65, 2.95, 5.87, 0)
  tube(4.87, 2.85, 1.4, HALF_PI)
  tube(4.87, 2.85, -2.6, HALF_PI)
  tube(-2.4, 2.85, -5.87, Math.PI)
  tube(2.4, 2.85, -5.87, Math.PI)

  /* student desks */
  const COVERS = ['#b3392f', '#28558c', '#2f7350', '#d49a2a', '#6a3f72', '#a86c43']
  const notebook = (x, y, z, yaw, tint) => {
    box('paint', [.17, .014, .235], [x, y + .007, z], '#efe8d5', { r: [0, yaw], bevel: .001 })
    box('paint', [.176, .003, .241], [x, y + .0155, z], tint, { r: [0, yaw], bevel: .001 })
  }
  const desk = (x, z) => {
    obstacles.push([x, z, DESK_W, DESK_D])
    blob(x, z, DESK_W * 1.28, DESK_D * 1.45)
    within(move(x + spread(.05), 0, z + spread(.06), 0, spread(.035)), () => {
      const leg = .032, tone = pick(['#a8967f', '#968571', '#b5a48c', '#8d7a66'])
      // No two boards quite level, and now and then one replaced with whatever was lying around.
      const plank = (size, [px, py, pz], [rx = 0, ry = 0, rz = 0] = []) => box('wood', size, [px, py + spread(.0012), pz],
        rnd() < .06 ? '#d8c39c' : tone, { ...WOOD, r: [rx + spread(.006), ry + spread(.002), rz + spread(.0012)], bevel: .005, gain: WOOD.gain + spread(.22) })
      const bolt = (x, y, z, r) => rod('steel', [.017, .011, .005], [x, y, z], '#77736b', { r, sides: 10 })
      for (const side of [-1, 1]) {
        const lx = side * .66
        const bar = (size, pos, r) => box('steel', size, pos, STEEL, { r })
        bar([leg, .72, leg], [lx, .36, .41])
        bar([leg, .68, leg], [lx, .34, .1])
        bar([leg, .43, leg], [lx, .215, -.16])
        bar([leg, .84, leg], [lx, .42, -.42])
        bar([leg, leg, .84], [lx, .07, -.005])
        bar([leg, leg, .3], [lx, .42, -.29])
        bar([leg, leg, .33], [lx, .7, .255], [-.1])
        for (const fz of [.41, -.42]) box('paint', [.042, .022, .042], [lx, .011, fz], '#1d1c1b')
      }
      box('steel', [1.3, .028, .028], [0, .09, .41], STEEL)
      box('steel', [1.3, .028, .028], [0, .4, -.42], STEEL)
      plank([1.42, .022, .3], [0, .54, .25])            // book shelf
      plank([DESK_W, .16, .02], [0, .62, .432])         // modesty panel
      plank([1.46, .028, .148], [0, .455, -.218])       // bench slats
      plank([1.46, .028, .148], [0, .455, -.366])
      plank([1.46, .13, .022], [0, .775, -.434], [-.06]) // back rest
      for (const side of [-.66, .66]) {
        for (const bz of [-.17, -.265, -.32, -.415]) bolt(side + spread(.004), .4712, bz)
        for (const y of [.745, .805]) bolt(side + spread(.004), y, -.421 + (.775 - y) * .06, [HALF_PI])
        for (const y of [.59, .66]) bolt(side + spread(.004), y, .4445, [HALF_PI])
        box('steel', [.05, .05, .004], [side * .97, .67, .24], STEEL) // gusset under the top
      }

      within(move(0, .742, .25, -.1), () => {
        plank([DESK_W + spread(.012), .028, .197], [spread(.006), 0, -.1])
        plank([DESK_W + spread(.012), .028, .197], [spread(.006), 0, .1])
        for (const side of [-.66, .66]) for (const bz of [-.15, -.05, .05, .15]) bolt(side + spread(.004), .0162, bz)
        card('scribble', [1.47, .388], [0, .0165, 0], deskCell(Math.floor(rnd() * 8)), FLAT)
        box('paint', [.42, .002, .014], [.35, .0145, .18], '#24160e', { bevel: 0 }) // pencil groove
        for (const seat of [-.37, .37]) {
          const roll = rnd()
          const px = seat + spread(.07), yaw = spread(.16)
          if (roll < .42) {
            // Open notebook.
            for (const page of [-1, 1]) {
              box('paint', [.17, .01, .235], [px + page * .086, .019, -.01], '#efe8d5', { bevel: .002 })
              card('prints', [.166, .23], [px + page * .086, .0246, -.01], cell(NOTEBOOK), FLAT)
            }
          } else if (roll < .74) card('prints', [.21, .297], [px, .0155, -.02], cell(MOCK), [HALF_PI, yaw, 0])
          else notebook(px, .014, 0, yaw, pick(COVERS))
          if (rnd() < .7) rod('paint', [.008, .008, .14], [px + .13 * Math.sign(spread(1)) + spread(.02), .021, .1 + spread(.05)], pick(['#1f3f9a', '#1a1a1a', '#b3261e']), { r: [0, spread(1.2), HALF_PI], sides: 8 })
        }
      })
      for (const seat of [-.4, .4]) {
        if (rnd() < .65) notebook(seat + spread(.1), .551, .24, spread(.2), pick(COVERS))
        if (rnd() < .5) notebook(seat + spread(.06), .57, .25, spread(.25), pick(COVERS))
      }
      if (rnd() < .5) { // backpack under the desk
        const [bag, shape] = pick(BAGS)
        put(bag, shape, move(pick([-.36, .36]), 0, .22, -.1, spread(.5)), pick(['#ffffff', '#c9d6f0', '#f0cfc4', '#d2e6cf', '#b9b9c4']))
      }
      if (rnd() < .35) { // water bottle on the desk's far edge
        const spot = move(pick([-.64, .64]), .772, .36, 0, rnd() * 6)
        const tint = pick(['#c9ced2', '#c9ced2', '#3b86a8', '#b5482c'])
        put('bottle', BOTTLE, spot, tint)
        put('bottle', CAP, spot, pick(['#24282c', '#c9ced2']))
      }
    })
  }
  for (const z of DESK_Z) for (const x of DESK_X) desk(x, z)

  /* teacher's table, chair and register */
  const tx = -3.5, tz = 4.35
  obstacles.push([tx, tz, 1.5, .72], [tx, tz + .82, .5, .55])
  blob(tx, tz, 2, 1.15)
  blob(tx, tz + .82, .75, .75)
  within(move(tx, 0, tz), () => {
    const plank = (size, pos) => box('wood', size, pos, '#a08d78', { ...WOOD, bevel: .007 })
    plank([1.5, .036, .72], [0, .762, 0])
    plank([1.36, .42, .02], [0, .5, -.3])
    for (const x of [-.7, .7]) for (const z of [-.31, .31]) plank([.055, .745, .055], [x, .372, z])
    plank([.42, .15, .6], [.45, .66, .02])
    rod('steel', [.022, .022, .025], [.45, .66, .33], '#c4b06a', { r: [HALF_PI] })
    ;['#28558c', '#a83428', '#e0d9c4', '#2f7350'].forEach((tint, i) => {
      box('paint', [.2, .03, .27], [-.48, .796 + i * .031, .03], '#efe8d5', { r: [0, i * .13 - .2], bevel: .001 })
      box('paint', [.206, .005, .276], [-.48, .812 + i * .031, .03], tint, { r: [0, i * .13 - .2], bevel: .001 })
    })
    card('prints', [.21, .297], [.02, .7815, .02], cell(MOCK), [HALF_PI, Math.PI + .12, 0])
    card('prints', [.21, .297], [.06, .783, .04], cell(MOCK), [HALF_PI, Math.PI - .2, 0])
    box('paint', [.1, .05, .07], [.33, .805, -.16], '#e8dfc3')
    for (let i = 0; i < 5; i++) rod('paint', [.01, .01, .06], [.298 + i * .016, .836, -.16], pick(['#fffdf2', '#f5d76e', '#eda6a0']), { r: [HALF_PI], sides: 8 })
    rod('steel', [.075, .07, .22], [.6, .89, .12], '#c9cfd0', { sides: 24 })
    rod('steel', [.045, .045, .035], [.6, 1.015, .12], '#aab2b4', { sides: 24 })
    within(move(0, 0, .82), () => {
      for (const x of [-.2, .2]) {
        box('steel', [.026, .45, .026], [x, .225, -.2], '#3e4347')
        box('steel', [.026, .95, .026], [x, .475, .21], '#3e4347')
      }
      plank([.45, .028, .44], [0, .46, 0])
      plank([.43, .2, .02], [0, .82, .19])
    })
  })

  /* back wall: steel almirah and a stack of answer sheets */
  obstacles.push([3.9, -5.62, 1, .52])
  blob(3.9, -5.6, 1.4, .95)
  within(move(3.9, 0, -5.62, 0, Math.PI), () => {
    put('almirah', ALMIRAH, move(0, 0, 0), '#ffffff', 1.4)
    for (let i = 0; i < 5; i++) box('paint', [.32, .045, .24], [-.15, 2.003 + i * .046, 0], pick(['#e6d9b6', '#d9c79c', '#eee5cc']), { r: [0, spread(.12)] })
  })
  box('paint', [.3, .3, .26], [2.95, .15, -5.68], '#4d6f58', { bevel: .03 }) // dustbin
  blob(2.95, -5.68, .52, .48)
  obstacles.push([2.95, -5.68, .3, .26])

  /* surface wiring, as retrofitted everywhere: casing along the walls, drops to the tubes and boards */
  const casing = (w, h, d, x, y, z) => box('paint', [w, h, d], [x, y, z], '#d9d3c0', { bevel: .003 })
  casing(9.7, .022, .014, 0, 3.32, 5.893)
  casing(9.7, .022, .014, 0, 3.32, -5.893)
  casing(.014, .022, 11.7, 4.893, 3.32, 0)
  casing(.02, .36, .014, -3.65, 3.15, 5.893)
  for (const z of [1.4, -2.6]) casing(.014, .45, .02, 4.893, 3.1, z)
  for (const x of [-2.4, 2.4]) casing(.02, .45, .014, x, 3.1, -5.893)

  /* sheets nobody picked up */
  for (const [x, z, yaw] of [[-.55, -2.7, .5], [.72, .35, 2.2], [.25, 3.5, -.7], [-2.7, -4.7, 1.2], [2.7, 3.3, 2.9], [-.8, 1.9, 1.7]])
    card('prints', [.21, .297], [x, .006, z], cell(MOCK), [HALF_PI, yaw, 0])

  /* the whole fan turns: its rod is round, so nobody can tell */
  const fanSpots = [[-2.5, -3.2], [2.5, -3.2], [-2.5, 1.2], [2.5, 1.2]], fanY = 3.69
  for (const [x, z] of fanSpots) {
    box('paint', [.16, .02, .16], [x, 3.69, z], '#c9c2ae') // ceiling rose
  }

  const parts = kit.flush(scene, materials, 'room')
  const noShadow = new Set(['contact', 'outside', 'street', 'glow', 'board', 'prints', 'scribble'])
  for (const mesh of parts) {
    const kind = mesh.name.slice(5)
    mesh.receiveShadows = !['contact', 'outside', 'street', 'glow', 'scribble'].includes(kind)
    if (!noShadow.has(kind)) shadows.addShadowCaster(mesh, false)
    mesh.freezeWorldMatrix()
  }

  put('fan', FAN, Matrix.Identity())
  const [hub] = kit.flush(scene, materials, 'fan')
  const fans = fanSpots.map(([x, z], i) => {
    const fan = i ? hub.createInstance(`fan-${i}`) : hub
    fan.position.set(x, fanY, z)
    fan.rotation.y = i * .7
    fan.isPickable = false
    return fan
  })

  return { obstacles, fans }
}
