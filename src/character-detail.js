const fields = ['position', 'normal', 'uv', 'matricesIndices', 'matricesWeights']
const strides = [3, 3, 2, 4, 4]
const refinable = new Set(['face', 'solid', 'eyes'])

function positionGroups(positions, normals) {
  const count = positions.length / 3
  const representative = new Uint32Array(count)
  const crease = new Uint8Array(count)
  const groups = new Map()
  for (let i = 0; i < count; i++) {
    const a = i * 3
    const key = positions[a] + '/' + positions[a + 1] + '/' + positions[a + 2]
    const first = groups.get(key)
    if (first === undefined) {
      groups.set(key, i)
      representative[i] = i
      continue
    }
    representative[i] = first
    const b = first * 3
    const similarity = normals[a] * normals[b] + normals[a + 1] * normals[b + 1] + normals[a + 2] * normals[b + 2]
    const length = Math.hypot(normals[a], normals[a + 1], normals[a + 2]) *
      Math.hypot(normals[b], normals[b + 1], normals[b + 2])
    // The exported normals are rounded. Compare direction, so length error
    // alone cannot turn a smooth UV seam into a hard edge.
    if (similarity < length * .9999) crease[first] = 1
  }
  return { representative, crease }
}

function blendWeights(joints, weights, outputJoints, outputWeights, a, b, dest, ids, amounts) {
  let used = 0
  for (let slot = 0; slot < 8; slot++) {
    const index = (slot < 4 ? a * 4 : b * 4 - 4) + slot
    if (weights[index] <= 0) continue
    const id = joints[index]
    let i = 0
    while (i < used && ids[i] !== id) i++
    if (i === used) {
      ids[used] = id
      amounts[used++] = weights[index]
    } else {
      amounts[i] += weights[index]
    }
  }

  if (!used) {
    outputJoints[dest] = joints[a * 4]
    outputWeights[dest] = 1
    return
  }

  let sum = 0
  const slots = Math.min(used, 4)
  for (let slot = 0; slot < slots; slot++) {
    let best = 0
    for (let i = 1; i < used; i++) {
      if (amounts[i] > amounts[best] || (amounts[i] === amounts[best] && ids[i] < ids[best])) best = i
    }
    outputJoints[dest + slot] = ids[best]
    outputWeights[dest + slot] = amounts[best]
    sum += amounts[best]
    amounts[best] = -1
  }
  for (let slot = 0; slot < slots; slot++) outputWeights[dest + slot] /= sum
}

function subdivide(input, source, holdBoundary) {
  const [positions, normals, uv, joints, weights] = input
  const count = positions.length / 3
  const { representative, crease } = positionGroups(positions, normals)
  const edgeKey = (a, b) => Math.min(a, b) * count + Math.max(a, b)
  const pairs = [], edges = new Map()
  const incidence = holdBoundary ? new Map() : null
  const indices = new Uint32Array(source.length * 4)

  function split(a, b) {
    const key = edgeKey(a, b)
    if (incidence) {
      const geometric = edgeKey(representative[a], representative[b])
      incidence.set(geometric, (incidence.get(geometric) ?? 0) + 1)
    }
    let mid = edges.get(key)
    if (mid === undefined) {
      mid = count + pairs.length / 2
      edges.set(key, mid)
      pairs.push(a, b)
    }
    return mid
  }

  for (let i = 0; i < source.length; i += 3) {
    const a = source[i], b = source[i + 1], c = source[i + 2]
    const ab = split(a, b), bc = split(b, c), ca = split(c, a)
    indices.set([a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca], i * 4)
  }

  const total = count + pairs.length / 2
  const buffers = input.map((values, i) => {
    const buffer = new Float32Array(total * strides[i])
    buffer.set(values)
    return buffer
  })
  const [p, n, t, bones, w] = buffers
  const ids = new Uint32Array(8), amounts = new Float64Array(8)
  for (let offset = 0; offset < pairs.length; offset += 2) {
    const i = count + offset / 2
    const a = pairs[offset], b = pairs[offset + 1]
    const ra = representative[a], rb = representative[b]
    const A = 3 * Math.min(ra, rb), B = 3 * Math.max(ra, rb)
    let da = 0, db = 0, similarity = 0
    for (let axis = 0; axis < 3; axis++) {
      const d = positions[B + axis] - positions[A + axis]
      da += d * normals[A + axis]
      db += d * normals[B + axis]
      similarity += normals[A + axis] * normals[B + axis]
    }
    // Curve interior edges using the representative endpoint normals. Open
    // face rims follow the original edges, including when a blink closes them.
    // UV cuts keep separate attributes and share the exact same midpoint.
    const boundary = incidence?.get(edgeKey(ra, rb)) === 1
    const curved = !boundary && !crease[ra] && !crease[rb] && similarity > .55
    const na = 3 * a, nb = 3 * b
    const length = Math.hypot(normals[na] + normals[nb], normals[na + 1] + normals[nb + 1], normals[na + 2] + normals[nb + 2])
    for (let axis = 0; axis < 3; axis++) {
      const bend = curved ? (db * normals[B + axis] - da * normals[A + axis]) / 8 : 0
      p[3 * i + axis] = (positions[A + axis] + positions[B + axis]) / 2 + Math.max(-.002, Math.min(.002, bend))
      n[3 * i + axis] = length > 1e-6 ? (normals[na + axis] + normals[nb + axis]) / length : normals[na + axis]
    }
    for (let axis = 0; axis < 2; axis++) t[2 * i + axis] = (uv[2 * a + axis] + uv[2 * b + axis]) / 2
    blendWeights(joints, weights, bones, w, a, b, 4 * i, ids, amounts)
  }
  return { buffers, indices, count, pairs: Uint32Array.from(pairs) }
}

function refine(mesh, rounds) {
  if (!refinable.has(mesh.name)) return null
  let buffers = fields.map(key => mesh.getVerticesData(key))
  let indices = mesh.getIndices()
  if (!indices?.length || buffers.some(values => !values)) return null
  const recipes = []
  for (let round = 0; round < rounds; round++) {
    const step = subdivide(buffers, indices, rounds > 1 && mesh.name === 'face')
    buffers = step.buffers
    indices = step.indices
    recipes.push({ count: step.count, pairs: step.pairs })
  }
  const positions = buffers[0]
  fields.forEach((key, i) => mesh.setVerticesData(key, buffers[i]))
  mesh.setIndices(indices, positions.length / 3)

  return delta => {
    const target = new Float32Array(positions.length)
    for (let i = 0; i < delta.length; i++) target[i] = delta[i] / 100000
    // Keep displacements separate from the curved rest shape. The second
    // level interpolates the first level's offsets, including fractional ones.
    for (const { count, pairs } of recipes) {
      for (let edge = 0; edge < pairs.length; edge += 2) {
        const mid = (count + edge / 2) * 3
        const a = pairs[edge] * 3, b = pairs[edge + 1] * 3
        for (let axis = 0; axis < 3; axis++) target[mid + axis] = (target[a + axis] + target[b + axis]) / 2
      }
    }
    for (let i = 0; i < target.length; i++) target[i] += positions[i]
    return target
  }
}

// Keep the one-argument entry point safe to pass directly to Array.forEach.
export function refinePerson(mesh) {
  return refine(mesh, 1)
}

export function refinePortrait(mesh) {
  return refine(mesh, 2)
}
