// Puts a sculpted smiling mask on every person in the scene, black and white only, each with its own pattern.
// For the website's pictures only: the capture tools run this inside the page. The shape and paint are our own.
window.__maskEveryone = (scene, first = 0, own = {}) => {
  const W = .083, UP = .112, DOWN = .094, COLS = 360, ROWS = 440 // 316,800 triangles a mask
  const WHITE = '#bdbbb7', BLACK = '#161617'
  // Which side is white: whole face, or split down the nose, across the eyes, or in a painted band.
  const PATTERNS = ['white', 'black', 'left', 'right', 'low', 'band', 'high', 'stripe', 'diamonds', 'tears']
  const bump = (x, y, cx, cy, sx, sy) => Math.exp(-(((x - cx) / sx) ** 2) - ((y - cy) / sy) ** 2)
  const X = (x, S) => (x / (W * 2) + .5) * S, Y = (y, S) => (1 - (y + DOWN) / (UP + DOWN)) * S
  const trace = (g, S, points) => { g.beginPath(); g.moveTo(X(points[0][0], S), Y(points[0][1], S)); for (let i = 1; i < points.length; i += 2) g.quadraticCurveTo(X(points[i][0], S), Y(points[i][1], S), X(points[i + 1][0], S), Y(points[i + 1][1], S)); g.closePath() }
  const EYE = [[.013, .029], [.03, .046], [.052, .034], [.034, .024], [.013, .029]]
  const HAIR = [[[.010, .052], [.034, .08], [.064, .056], [.036, .069], [.010, .052]],
    [[.001, -.024], [.02, -.020], [.036, -.034], [.052, -.044], [.066, -.018], [.055, -.058], [.032, -.045], [.016, -.034], [.001, -.032]]]
  const GOATEE = [[-.0075, -.066], [0, -.062], [.0075, -.066], [.006, -.084], [0, -.0935], [-.006, -.084], [-.0075, -.066]]
  const SMILE = [[-.037, -.039], [0, -.0585], [.037, -.039], [0, -.0625], [-.037, -.039]]
  const flip = (list, m) => list.map(([x, y]) => [x * m, y])
  const field = (shapes, blur) => {
    const S = 1024, canvas = document.createElement('canvas'); canvas.width = canvas.height = S
    const g = canvas.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, S, S); g.filter = `blur(${blur}px)`; g.fillStyle = '#fff'
    for (const shape of shapes) { trace(g, S, shape); g.fill() }
    const data = g.getImageData(0, 0, S, S).data
    return (x, y) => {
      const u = Math.min(S - 1.01, Math.max(0, X(x, S) - .5)), v = Math.min(S - 1.01, Math.max(0, Y(y, S) - .5)), i = u | 0, j = v | 0, a = u - i, b = v - j
      const at = (p, q) => data[(q * S + p) * 4]
      return ((at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b) / 255
    }
  }
  const both = shape => [flip(shape, 1), flip(shape, -1)]
  const hair = field([...HAIR.flatMap(both), GOATEE], 7), eyes = field(both(EYE), 6), lids = field(both(EYE), 22), smile = field([SMILE], 5)
  const half = y => y > 0 ? W * Math.sqrt(1 - (y / (UP * 1.12)) ** 2.8 * .95) : W * (1 - (-y / DOWN) ** 2.3 * .62)
  // Metres out from the face at a point: the big planes first, then the features, then the hair standing proud.
  const depth = (x, y) => {
    const u = Math.min(1, Math.abs(x) / (W * 1.03)), s = Math.abs(x)
    let z = -.012 - .078 * (1 - Math.sqrt(1 - u ** 2.2 * .97)) - (y > .06 ? (y - .06) ** 2 * 6 : 0) - (y < -.03 ? (-.03 - y) ** 2 * 1.5 : 0)
    const bridge = Math.min(1, Math.max(0, (.052 - y) / .05)), foot = Math.min(1, Math.max(0, (y + .021) / .013))
    z += .027 * bridge * Math.exp(-((x / (.0075 + .005 * bridge)) ** 2)) * foot * foot * (3 - 2 * foot)
    z += .0075 * bump(s, y, .0125, -.0085, .0062, .0075) - .004 * bump(s, y, .0062, -.0165, .0032, .0026) // wings, nostrils
    z += .010 * bump(s, y, .043, -.010, .021, .019) + .006 * bump(s, y, .032, .057, .028, .009)          // cheeks, brow bone
    z -= .008 * bump(s, y, .031, .036, .019, .011) + .0045 * bump(s, y, .053, -.043, .008, .018)         // sockets, hollows
    z -= .0022 * Math.exp(-(((s - .022 - (.004 - y) * .62) / .0028) ** 2)) * bump(y, 0, -.018, 0, .02, 1) // laugh lines
    z -= .0016 * bump(x, y, 0, -.027, .0028, .006)                                                       // philtrum
    z += .0048 * bump(s, y, .009, -.0445, .014, .0045) + .0062 * bump(x, y, 0, -.0625 + s * s * 9, .021, .0052) // lips
    z += .010 * bump(x, y, 0, -.083, .019, .015)                                                         // chin
    z += .0034 * lids(x, y) - .0085 * eyes(x, y) - .0042 * smile(x, y) + .0030 * hair(x, y)
    return z + .00035 * hair(x, y) * Math.sin(s * 2600 + y * 1500)                                       // carved strands
  }
  const shape = () => {
    const across = COLS + 1, positions = new Float32Array(across * (ROWS + 1) * 3), uvs = new Float32Array(across * (ROWS + 1) * 2), normals = new Float32Array(positions.length), indices = new Uint32Array(COLS * ROWS * 6), colors = new Float32Array(across * (ROWS + 1) * 4)
    let k = 0
    for (let j = 0; j <= ROWS; j++) for (let i = 0; i <= COLS; i++) {
      const v = j / ROWS * 2 - 1, w = i / COLS * 2 - 1, flat = -DOWN + (UP + DOWN) * j / ROWS, x = w * half(flat), y = flat - .02 * w * w * Math.max(0, v) ** 3, n = j * across + i, e = .0005
      // The rim rolls back, so the shell reads as thick, not as paper.
      const edge = Math.max(0, Math.max(Math.abs(w) - .965, (Math.abs(v) - .972) * 1.2) / .035), roll = .007 * Math.min(1, edge) ** 2
      positions.set([x, y, depth(x, y) - roll], n * 3); uvs.set([x / (W * 2) + .5, (y + DOWN) / (UP + DOWN)], n * 2)
      const nx = (depth(x - e, y) - depth(x + e, y)) / (2 * e) + Math.sign(w) * Math.min(1, edge) * 1.6, ny = (depth(x, y - e) - depth(x, y + e)) / (2 * e), l = Math.hypot(nx, ny, 1)
      normals.set([nx / l, ny / l, 1 / l], n * 3)
      // Creases hold shadow and grime; raised edges catch a little more light.
      const c = .004, dip = (depth(x - c, y) + depth(x + c, y) + depth(x, y - c) + depth(x, y + c)) / 4 - depth(x, y), shade = Math.min(1.12, Math.max(.35, 1 - dip * 620)) * (1 - .3 * Math.min(1, edge))
      colors.set([shade, shade, shade, 1], n * 4)
      if (i < COLS && j < ROWS) { indices.set([n, n + 1, n + across, n + 1, n + across + 1, n + across], k); k += 6 }
    }
    return { positions, uvs, indices, normals, colors }
  }
  const paint = pattern => {
    const S = 2048, sheet = () => { const c = document.createElement('canvas'); c.width = c.height = S; return c }
    // Drawn twice, black on white and white on black, and joined through the pattern: paint always contrasts with its ground.
    const face = (ground, ink) => {
      const canvas = sheet(), g = canvas.getContext('2d'); g.fillStyle = ground; g.fillRect(0, 0, S, S); g.fillStyle = ink
      for (const m of [1, -1]) for (const h of HAIR) { trace(g, S, flip(h, m)); g.fill() }
      trace(g, S, GOATEE); g.fill(); trace(g, S, SMILE); g.fill()
      g.strokeStyle = ink; g.lineWidth = 16; g.lineJoin = 'round'; for (const m of [1, -1]) { trace(g, S, flip(EYE, m)); g.stroke() }
      return canvas
    }
    const dark = sheet(), d = dark.getContext('2d'), box = (x0, y0, x1, y1) => d.fillRect(X(x0, S), Y(y1, S), X(x1, S) - X(x0, S), Y(y0, S) - Y(y1, S))
    const area = {
      white() {}, black() { box(-1, -1, 1, 1) }, left() { box(-1, -1, 0, 1) }, right() { box(0, -1, 1, 1) },
      low() { box(-1, -1, 1, -.012) }, high() { box(-1, .012, 1, 1) }, band() { box(-1, .014, 1, .058) }, stripe() { box(-.013, -1, .013, 1) },
      diamonds() { for (const m of [-1, 1]) { trace(d, S, flip([[.031, .094], [.036, .055], [.048, .034], [.036, .012], [.031, -.030], [.026, .012], [.014, .034], [.026, .055], [.031, .094]], m)); d.fill() } },
      cheeks() { for (const m of [-1, 1]) { d.beginPath(); d.arc(X(.047 * m, S), Y(-.004, S), S * .075, 0, 7); d.fill() } },
      tears() { for (const m of [-1, 1]) { trace(d, S, flip([[.024, .03], [.026, -.02], [.030, -.09], [.036, -.02], [.041, .03], [.032, .036], [.024, .03]], m)); d.fill() } }
    }
    area[pattern]()
    const canvas = face(WHITE, BLACK), g = canvas.getContext('2d')
    d.globalCompositeOperation = 'source-in'; d.drawImage(face(BLACK, WHITE), 0, 0); g.drawImage(dark, 0, 0)
    g.fillStyle = '#020202'
    for (const m of [1, -1]) { trace(g, S, flip(EYE, m)); g.fill() }
    // Handling: grey dust at the rim and fine scratches. No colour anywhere.
    const rim = g.createRadialGradient(S / 2, S * .52, S * .34, S / 2, S * .52, S * .66)
    rim.addColorStop(0, 'rgba(0,0,0,0)'); rim.addColorStop(1, 'rgba(12,12,12,.42)'); g.fillStyle = rim; g.fillRect(0, 0, S, S)
    let seed = 7 + PATTERNS.indexOf(pattern); const r = () => (seed = seed * 16807 % 2147483647) / 2147483647
    g.lineWidth = 1.4
    for (let i = 0; i < 150; i++) { const x = r() * S, y = r() * S; g.strokeStyle = `rgba(${r() < .5 ? '255,255,255' : '0,0,0'},${.04 + r() * .12})`; g.beginPath(); g.moveTo(x, y); g.lineTo(x + (r() - .5) * 110, y + (r() - .5) * 110); g.stroke() }
    return canvas.toDataURL('image/png')
  }
  const lights = scene.lights.filter(light => /^people/.test(light.name)), data = shape(), report = []
  const bodies = scene.skeletons.map(skeleton => scene.meshes.find(mesh => mesh.skeleton === skeleton && mesh.name === 'solid'))
    // Kabir is never in these pictures, so he takes no pattern. Sorted, so a person keeps theirs from one run to the next.
    .filter(body => body && body.parent?.name !== 'Kabir' && body.skeleton.bones.some(bone => bone.name === 'head'))
    .map(body => ({ body, key: body.parent.name + body.material.name + Math.round(body.getAbsolutePosition().x * 10) })).sort((a, b) => a.key < b.key ? -1 : 1)
  bodies.forEach(({ body }, index) => {
    const skeleton = body.skeleton, named = name => skeleton.bones.findIndex(bone => bone.name === name), joint = named('look') < 0 ? named('head') : named('look'), Matrix = body.getWorldMatrix().constructor
    // Fit to the rest pose, where every head is upright and looks along -z; the head bone then carries the mask.
    // Ira's face is a mesh of its own, moved by small bones under the head.
    const face = scene.meshes.find(mesh => mesh.skeleton === skeleton && mesh.name === 'face') ?? body
    const under = skeleton.bones.map(bone => { while (bone && bone !== skeleton.bones[joint]) bone = bone.getParent(); return Boolean(bone) })
    const which = face.getVerticesData('matricesIndices'), weight = face.getVerticesData('matricesWeights'), rest = face.getVerticesData('position'), points = []
    for (let i = 0; i < rest.length / 3; i++) {
      let w = 0
      for (let k = 0; k < 4; k++) if (under[which[i * 4 + k]]) w += weight[i * 4 + k]
      if (w > .9) points.push(rest.slice(i * 3, i * 3 + 3))
    }
    const mean = k => points.reduce((sum, p) => sum + p[k], 0) / points.length, cx = mean(0), cy = mean(1)
    // Nose tip: furthest forward on the middle line, below any cap peak.
    const nose = points.filter(p => Math.abs(p[0] - cx) < .012 && p[1] < cy + .015 && p[1] > cy - .06).reduce((a, p) => p[2] < a[2] ? p : a)
    const place = Matrix.FromValues(-1, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1, 0, cx, nose[1], nose[2] - .009, 1)
    const mask = new body.constructor('mask', scene), pattern = own[body.parent.name] ?? PATTERNS[(index + first) % PATTERNS.length]
    mask.setVerticesData('position', data.positions); mask.setVerticesData('normal', data.normals); mask.setVerticesData('uv', data.uvs); mask.setVerticesData('color', data.colors); mask.setIndices(data.indices)
    const material = new body.material.constructor('mask', scene)
    material.albedoTexture = new body.material.albedoTexture.constructor(paint(pattern), scene)
    material.albedoTexture.anisotropicFilteringLevel = 16
    material.metallic = 0; material.roughness = .36; material.backFaceCulling = false; material.twoSidedLighting = true
    material.environmentIntensity = body.material.environmentIntensity; material.directIntensity = body.material.directIntensity
    material.imageProcessingConfiguration = body.material.imageProcessingConfiguration
    mask.material = material; mask.layerMask = body.layerMask; mask.alwaysSelectAsActiveMesh = true
    for (const light of lights) light.includedOnlyMeshes.push(mask)
    scene.onBeforeRenderObservable.add(() => {
      mask.setEnabled(body.isEnabled())
      skeleton.prepare(); body.computeWorldMatrix(true)
      mask.freezeWorldMatrix(place.multiply(Matrix.FromArray(skeleton.getTransformMatrices(body), joint * 16)).multiply(body.getWorldMatrix()))
    })
    report.push([body.parent.name, pattern, mask.getTotalIndices() / 3])
  })
  // The painted sheets load a moment later: no picture before every mask can be drawn.
  return scene.whenReadyAsync(true).then(() => report)
}
