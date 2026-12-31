import { framePart } from './joins.js'

// Measured in the lane's local coordinates. Each flight ends in a flat landing.
const run = .28
const rise = .19
const flightRise = 1.63

export function vijayStairHeight(z) {
  if (z < 9) return 0
  if (z >= 15) return 2 * flightRise
  const upper = z >= 12
  const distance = z - (upper ? 12 : 9)
  const step = Math.min(8, 1 + Math.floor(distance / run))
  return (upper ? flightRise : 0) + step * rise
}

// Both flights use the same concrete flight from Slum Alley. Select the
// horizontal tops without picking up the risers, cheeks or yellow handrail.
function isTread(positions, a, b, c, upper) {
  const base = upper ? flightRise : 0
  const step = Math.round((positions[3 * a + 1] - base) / rise)
  if (step < 1 || step > 8) return false
  const surface = base + step * rise
  const front = (upper ? 12 : 9) + (step - 1) * run
  const back = step === 8 ? (upper ? 15 : 12) : front + run
  return [a, b, c].every(i =>
    positions[3 * i] >= 1.18 && positions[3 * i] <= 3.02 &&
    Math.abs(positions[3 * i + 1] - surface) < .02 &&
    positions[3 * i + 2] >= front - .01 && positions[3 * i + 2] < back + .02)
}

function expanded(source, extra) {
  const result = new Float32Array(source.length + extra.length)
  result.set(source)
  result.set(extra, source.length)
  return result
}

// The street-level visibility bake kept both flights' risers, but culled most
// upper treads. Copy the matching lower treads with their original light UVs.
function restoreTreads(part, additions) {
  const { positions, uvs, indices } = part
  const faces = [], copies = [], copiedUVs = []
  const remap = new Map()
  function copyVertex(i) {
    if (remap.has(i)) return remap.get(i)
    const target = (positions.length + copies.length) / 3
    copies.push(positions[3 * i], positions[3 * i + 1] + flightRise, positions[3 * i + 2] + 3)
    copiedUVs.push(uvs[2 * i], uvs[2 * i + 1])
    remap.set(i, target)
    return target
  }
  for (let offset = 0; offset < indices.length; offset += 3) {
    const a = indices[offset], b = indices[offset + 1], c = indices[offset + 2]
    const z = positions[a * 3 + 2]
    if (z >= 8.99 && z < 15) {
      const upper = z >= 11.99
      if (isTread(positions, a, b, c, upper)) {
        // Replace the surviving top fragments too, avoiding coplanar overlap.
        if (upper) continue
        faces.push(copyVertex(a), copyVertex(b), copyVertex(c))
      }
    }
    faces.push(a, b, c)
  }
  // The returns already use the east atlas, so keep them in the same draw call.
  for (const extra of additions) {
    if (!extra) continue
    const start = (positions.length + copies.length) / 3
    copies.push(...extra.positions)
    copiedUVs.push(...extra.uvs)
    for (const index of extra.indices) faces.push(start + index)
  }
  part.positions = expanded(positions, copies)
  part.uvs = expanded(uvs, copiedUVs)
  part.indices = Uint32Array.from(faces)
}

export function restoreVijayStairs(data) {
  const east = data.parts.find(part => part.name === 'east')
  // Reuse the lane's existing concrete finish for the upper slab and its returns.
  const landing = framePart(data.parts, {
    patch: { part: 'east', wall: [-12.646, 2.15, 9.5, -11.258, 3.95] },
    frame: [
      [1.17, 1.39, 11.2, 3.04, 1.50, 12.02],
      [1.17, 3.02, 14.2, 3.04, 3.13, 15.02],
      [1, 3.10, 15, 4.4, 3.26, 17.4],
      [.92, 3.14, 13.94, 1.15, 5.97, 17.4],
      [4.2, 3.14, 14.2, 4.44, 5.97, 17.4],
      [3.1, 3.14, 14.93, 4.25, 4.28, 15.11],
      [3.15, 2.56, 12.09, 4.4, 2.68, 14.99],
      [3.15, .93, 9.09, 4.4, 1.05, 11.99]
    ]
  })
  // The old street-level bake cut away the wall backs and the joint below
  // the second flight. Use the shaded face of the side plinth behind those seams.
  const backing = framePart(data.parts, {
    patch: { part: 'east', wall: [3.16, 0, 12.1, 4.4, 2.68] },
    frame: [
      [.72, -.1, 8.1, .96, 6.2, 17.35],
      [4.46, -.1, 8.1, 4.74, 6.2, 17.35],
      [1.03, 1.41, 12.01, 3.22, 1.75, 12.27],
      [3.04, 1.25, 12.08, 3.17, 2.66, 15.06],
      [3.12, 2.59, 14.91, 4.49, 3.22, 15.06],
      [1.02, 2.99, 15.01, 3.16, 3.24, 15.17]
    ]
  })
  restoreTreads(east, [landing, backing])
  data.walk = [data.walk[0], data.walk[1], data.walk[2], 16.9]
}
