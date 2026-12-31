// Triangle ranges in the shipped rooftop fixtures bake, before index triplets
// are expanded. The atlas splits both sides of each drape into many UV islands.
// The long ropes, posts and the short insert's own wire lie outside these ranges.
const lines = [
  {
    x: 1.3, posts: [-3.3, 1.4], strip: [1.3, -.95, .32, 4.94], firstPeg: 11862, pegCount: 12,
    garments: [
      { first: 9023, end: 9223, centre: -2.65, width: .62 }, // towel
      { first: 9443, end: 9613, centre: -2.02, width: .5 }, // kurta
      { first: 7541, end: 9023, centre: -.95, width: 2.3 }, // bedsheet
      { first: 9223, end: 9443, centre: .75, width: .6 } // gamcha
    ]
  },
  {
    x: 3.2, posts: [-1, 2.25], strip: [3.2, .625, .32, 3.49], firstPeg: 11982, pegCount: 5,
    garments: [
      { first: 10685, end: 11862, centre: -.34, width: 1 }, // short insert and its integral clips
      { first: 9613, end: 10621, centre: 1.35, width: 1.6 } // blue sheet
    ]
  }
]

const clearance = .43 // player radius plus the baked shader's maximum Z sway
const spacing = .035
const postWidth = .26 // the baked tin feet extend up to .125 m from the post centre
const clamp = (value, min, max) => Math.min(max, Math.max(min, value))
const smooth = value => {
  const t = clamp(value, 0, 1)
  return t * t * (3 - 2 * t)
}
const idle = () => ({ side: 1, amount: 0 })

function verticesBetween(indices, first, end) {
  return [...new Set(indices.slice(first * 3, end * 3))].map(index => index * 3)
}

function readLaundry(positions, indices) {
  const moving = new Map()
  function claim(offsets, first, end) {
    for (const offset of offsets) {
      if (moving.has(offset)) return false
      moving.set(offset, [first * 3, end * 3])
    }
    return true
  }

  const rows = []
  for (const line of lines) {
    const garments = []
    for (const { first, end, centre, width } of line.garments) {
      const offsets = verticesBetween(indices, first, end)
      if (!offsets.length || offsets.some(i =>
        Math.abs(positions[i] - line.x) > .31 || positions[i + 1] < .54 || positions[i + 1] > 2.08 ||
        Math.abs(positions[i + 2] - centre) > width * .53 + .02
      ) || !claim(offsets, first, end)) return null
      const depths = offsets.map(i => positions[i + 2])
      const low = Math.min(...depths)
      const high = Math.max(...depths)
      garments.push({ offsets, low, high, width: high - low, centre, pegs: [] })
    }

    for (let n = 0; n < line.pegCount; n++) {
      const first = line.firstPeg + n * 10
      const end = first + 10
      const offsets = verticesBetween(indices, first, end)
      const z = (Math.min(...offsets.map(i => positions[i + 2])) + Math.max(...offsets.map(i => positions[i + 2]))) / 2
      if (offsets.length !== 20 || offsets.some(i =>
        Math.abs(positions[i] - line.x) > .01 || Math.abs(positions[i + 2] - z) > .006 ||
        positions[i + 1] < 2.019 || positions[i + 1] > 2.091
      ) || !claim(offsets, first, end)) return null
      const nearest = garments.reduce((best, garment) =>
        Math.abs(z - garment.centre) / garment.width < Math.abs(z - best.centre) / best.width ? garment : best)
      nearest.pegs.push({ offsets, z })
    }
    rows.push({ ...line, garments, split: null, weight: 0, layout: null, z: null, reach: 0, direction: 1 })
  }
  // Abort on a different bake if any selected point also belongs to a fixture.
  for (let i = 0; i < indices.length; i++) {
    const range = moving.get(indices[i] * 3)
    if (range && (i < range[0] || i >= range[1])) return null
  }
  return rows
}

// Pack towards a rail end. In signed coordinates both sides use the same
// layout. Keep the resting positions where room permits, then take up slack.
function pack(garments, start, end, sign) {
  if (!garments.length) return []
  const total = garments.reduce((sum, garment) => sum + garment.width, 0) + spacing * (garments.length - 1)
  const scale = Math.min(1, (end - start) / total)
  const packed = new Array(garments.length)
  let cursor = end
  for (let i = garments.length - 1; i >= 0; i--) {
    const garment = garments[i]
    const width = garment.width * scale
    const low = Math.min(sign === 1 ? garment.low : -garment.high, cursor - width)
    packed[i] = { garment, low, width }
    cursor = low - spacing * scale
  }
  cursor = start
  for (const item of packed) {
    item.low = Math.max(item.low, cursor)
    cursor = item.low + item.width + spacing * scale
  }
  return packed.map(({ garment, low, width }) => ({
    garment, low: sign === 1 ? low : -low - width, scale
  }))
}

function openGap(row, z) {
  const { garments, posts } = row
  const low = posts[0] + .14
  const high = posts[1] - .14
  const left = clamp(z - clearance, low, high)
  const right = clamp(z + clearance, low, high)
  const fits = split => (!split || left - low >= .12 * split) &&
    (split === garments.length || high - right >= .12 * (garments.length - split))
  const layoutAt = split => [
    ...pack(garments.slice(0, split), low, left, 1),
    ...pack(garments.slice(split).reverse(), -high, -right, -1)
  ]
  // Keep the chosen split through contact so a sheet doesn't jump across
  // Kabir when he reverses or changes direction in the gap.
  if (row.split !== null && fits(row.split)) return layoutAt(row.split)
  let best = Infinity
  let chosen
  for (let split = 0; split <= garments.length; split++) {
    if (!fits(split)) continue
    const layout = layoutAt(split)
    const cost = layout.reduce((sum, item) => {
      const { garment, low, scale } = item
      const travel = Math.abs(low - garment.low + garment.width * (scale - 1) / 2)
      return sum + travel + garment.width * (1 - scale)
    }, 0)
    if (cost >= best) continue
    best = cost
    row.split = split
    chosen = layout
  }
  return chosen
}

function shiftLaundry(row, original, positions) {
  const sag = z => {
    const [a, b] = row.posts
    const t = clamp((z - a) / (b - a), 0, 1)
    return -.2 * t * (1 - t)
  }
  for (const { garment, low, scale } of row.layout) {
    const shift = z => row.weight * (low - garment.low + (z - garment.low) * (scale - 1))
    const move = (offsets, slide) => {
      for (const i of offsets) {
        const z = original[i + 2]
        const next = z + slide(z)
        positions[i + 2] = next
        positions[i + 1] = original[i + 1] + sag(next) - sag(z)
      }
    }
    move(garment.offsets, shift)
    for (const peg of garment.pegs) {
      // Move each clip as a solid piece while the fabric gathers.
      const slide = shift(clamp(peg.z, garment.low, garment.high))
      move(peg.offsets, () => slide)
    }
  }
}

/** Install after installBakedPlace. Call update with Kabir's centre and facing every movement tick. */
export function installLaundry(scene, place) {
  const obstacles = place?.obstacles ?? []
  const fixture = place?.parts?.find(part => part.texture === 'rooftop-fixtures.webp')
  const mesh = fixture && scene.getMeshByName(fixture.name)
  const positions = mesh?.getVerticesData('position')
  const indices = mesh?.getIndices()
  if (!positions || !(indices?.length >= 12032 * 3)) return { obstacles, update: idle }
  const rows = readLaundry(positions, indices)
  if (!rows) return { obstacles, update: idle }

  const original = Float32Array.from(positions)
  const animated = original.slice()
  mesh.setVerticesData('position', animated, true)
  // Let the shoulder camera test the actual opening, not the original sheet.
  // Garments slide along Z and remain between their own line's posts.
  fixture.cameraPositions = animated
  fixture.cameraSpan = new Map()
  for (const line of lines) for (const {first,end} of line.garments) {
    for (let i=first;i<end;i++) fixture.cameraSpan.set(i,line.posts)
  }
  const rowFor = obstacle => rows.find(({ strip }) =>
    obstacle.length === 4 && strip.every((value, i) => Math.abs(value - obstacle[i]) < .001))
  const passable = obstacles.some(rowFor) ? obstacles.flatMap(obstacle => {
    const row = rowFor(obstacle)
    return row ? row.posts.map(z => [row.x, z, postWidth, postWidth]) : [obstacle]
  }) : obstacles
  let side = 1
  let amount = 0

  function update(x, z, yaw, dt, cameraYaw) {
    if (mesh.isDisposed() || ![x, z, yaw, dt].every(Number.isFinite) || dt <= 0) return { side, amount }
    const across = Math.sin(yaw)
    let wanted = 0
    let wantedSide = side
    let changed = false
    for (const row of rows) {
      const distance = Math.abs(x - row.x)
      const restDistance = Math.min(...row.garments.map(({ low, high }) => Math.max(low - z, z - high, 0)))
      const drive = smooth((1.15 - distance) / .54) * smooth((clearance + .34 - restDistance) / .34)
      const previous = row.weight
      // After passing through, let the trailing camera clear the same gap
      // before the sheet swings back. The hand only reacts to nearby cloth.
      const behind = (x - row.x) / Math.sin(cameraYaw)
      const inView = previous > .1 && behind > 0 && behind < 2.9 &&
        Math.abs(z - behind*Math.cos(cameraYaw) - row.z) < .64
      row.weight = Math.max(drive, previous * Math.exp(-(inView ? .12 : 7) * dt))
      if (row.weight < .001) row.weight = 0
      const replan = row.weight > 0 && drive > 0 && row.z !== z
      if (replan) {
        row.z = z
        row.layout = openGap(row, z)
        row.reach = 0
        for (const { garment, low, scale } of row.layout) {
          const overlap = Math.min(garment.high, z + clearance) - Math.max(garment.low, z - clearance)
          const reach = smooth(overlap / .4)
          if (reach <= row.reach) continue
          row.reach = reach
          row.direction = Math.sign(low + garment.width * scale / 2 - z)
        }
      }
      if (replan || previous !== row.weight) {
        shiftLaundry(row, original, animated)
        changed = true
      }
      if (!row.weight) {
        row.split = null
        row.z = null
      }
      const reach = drive * row.reach * smooth((Math.abs(across) - .15) / .55)
      if (reach > wanted) {
        wanted = reach
        wantedSide = -Math.sign(across) * row.direction
      }
    }
    if (changed) mesh.updateVerticesData('position', animated)
    // Pass through a relaxed pose when handedness changes.
    if (amount < .06) side = wantedSide
    const target = wantedSide === side ? wanted : 0
    amount += (target - amount) * -Math.expm1(-(target > amount ? 19 : 10) * dt)
    if (!target && amount < .001) amount = 0
    return { side, amount }
  }

  return { obstacles: passable, update }
}
