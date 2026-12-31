// Survey of the closed roller openings in the local Blender sources. Coordinates
// are the bottom centre, width, height and quarter turns from facing south.
import { mover } from './joins.js'
import { buildings as bendCopies } from './east-bend.js'

function coaching(joined, connected) {
  const doors = [
    [9, .62, -7.79, 5.7, 2.78, 0],
    [-38.85, .17, -7.96, 3.3, 2.68, 0], [-34.95, .17, -7.96, 3.3, 2.68, 0],
    [-34.95, .5, -33.04, 3.3, 2.35, 2],
    [-20.75, .15, -8.17, 2.2, 2.5, 0], [-14.4, .15, -8.17, 2.2, 2.5, 0],
    [-3.85, .15, -32.84, 2.5, 2.5, 2], [-1.1, .15, -32.84, 2.4, 2.5, 2]
  ]
  // The Copy bay is raised. The pink shop becomes a lane and its old
  // frontage is copied across the road when Vijay Nagar is joined.
  if (joined) doors.push([-47.85, .17, -33.04, 3.3, 2.68, 2])
  else doors.push([-27.15, .17, -7.96, 3.3, 2.68, 0])
  for (let i = 0; i < 8; i++) {
    const y = i % 4 === 3 ? .5 : .17
    doors.push([-52.04, y, -33.95 + i * 3.9, 3.3, 2.85 - y, 1])
  }
  if (!connected) {
    doors.push([37.05,.17,-7.96,3.3,2.68,0], [30.35,.17,-33.04,3.3,2.68,2],
      [34.25,.5,-33.04,3.3,2.35,2], [32.2,.15,-8.17,2.8,2.5,0])
    for (const i of [0,1,3,4,5,6,7]) {
      const y = i % 4 === 1 ? .5 : .17
      doors.push([52.04, y, -4.15 - i * 3.9, 3.3, 2.85 - y, 3])
    }
  }
  return doors
}

// Same eight lots and fitted widths as tools/places/bend.py. Leave the
// service pier to the right of each opening, even on the rotated fronts.
const shops = [
  [-2.78,-10.36,2,5.64,5.9], [2.18,-10.36,2,4.27,3.8],
  [-4.36,.36,1,3.98,3.55], [-4.36,6.36,1,7.97,4.7],
  [-1.7,10.36,0,5.28,4.65], [3.58,10.36,0,5.24,5.7],
  [4.36,-7.49,3,5.7,4.4], [4.36,-1.47,3,6.18,4.6]
]

function station(connected, lots, bend) {
  const doors = []
  function row(turn, entries) {
    for (const [x, z, w] of entries) doors.push([x, .19, z, w, 2.33, turn])
  }
  row(0, [[-31.88,8.17,2.44],[-20.03,8.16,4.54],[-7.93,8.22,2.19],[7.87,8.10,3.24],
    [12.82,8.18,3.34],[27.42,8.08,3.29],[33.07,8.22,4.34],[38.57,7.95,3.04]])
  row(2, [[-30.02,-7.92,5.24],[-25.32,-8.33,1.24],[-7.52,-8.2,2.94],[8.63,-8.12,3.19],
    [14.58,-8.05,5.44],[20.33,-8.18,2.89],[34.18,-8.13,3.19],[39.28,-8.21,3.74]])
  const sideDoor = (side, z, turn, at) => {
    const depth = [9.37,15.1,26.2,20.65].includes(Math.abs(z)) ? 6.11 : 5.97
    const [x, b] = mover({ turn, at }).flat(side * depth, z + side * .28)
    doors.push([x, .19, b, 3.99, 2.33, (turn + (side < 0 ? 1 : 3)) % 4])
  }
  for (const [i,z] of [-26.4,-20.65,-15,-9.37,9.3,15.1,20.7,26.2].entries()) {
    if (i !== 1 && i !== 2) sideDoor(-1,z,0,[0,0,0])
    sideDoor(1,z,0,[0,0,0])
  }
  if (!connected) {
    const originals = doors.slice()
    for (const [[a,b,c,d],[dx,dz]] of bendCopies)
      for (const [x,y,z,...size] of originals)
        if (x >= a && x <= b && z >= c && z <= d) doors.push([x+dx,y,z+dz,...size])
  } else {
    for (const [x,z,turn,w,original] of shops) {
      const [a,b] = mover({turn,at:[bend[0]+x,0,bend[2]+z]}).flat(-.28*w/original,.04)
      doors.push([a,.19,b,(original-1.36)*w/original,2.33,turn])
    }
  }
  for (const lot of lots) sideDoor(...lot)
  return doors
}

export function shopOpenings(prefix, data, connected) {
  if (prefix === 'exterior') return coaching(data.join, connected)
  if (prefix === 'road') return station(connected, data.shopLots, data.bendOrigin)
  if (prefix === 'studio') return [[5.04,.055,-13.31,2.84,2.23,0],
    ...[-1,1].flatMap(side => [-3.2,0,3.2].map(dx => [side*13.25+dx,.06,-13.26,2.24,2.12,0]))]
  return []
}

// One hardware instance per shop. All parts share the original 2K atlas.
export function shutterMatrices(doors) {
  // Wide shop bays use paired leaves rather than oversized fittings.
  const leaves = doors.flatMap(([x,y,z,w,h,turn]) => w <= 4.7 ? [[x,y,z,w,h,turn]] :
    [-1,1].map(side => {
      const [a,b] = mover({ turn, at: [x,y,z] }).flat(side*w/4,0)
      return [a,y,b,w/2,h,turn]
    }))
  const buffer = new Float32Array(leaves.length * 16)
  leaves.forEach(([x,y,z,w,h,turn],i) => {
    const c = [1,0,-1,0][turn], s = [0,1,0,-1][turn]
    buffer.set([c*w/3.3,0,s*w/3.3,0, 0,h/2.42,0,0, -s,0,c,0, x,y,z,1],i*16)
  })
  return buffer
}
