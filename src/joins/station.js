// The platform entrance at [.55, -21.35] faces south. Turn it so that its
// entrance meets the brick station front at [42.25, 0], just past the road marker.
const threshold = 41.78
const back = 46.54
const halfPassage = 1.86

export default {
  to: 'platform',
  turn: 3,
  at: [63.6, .105, .55],
  arrive: [.55, -18.6, 0],
  open: [
    // Step and glazing in the recess, then the solid back of the facade.
    [41.77, .104, -2.151, 43.13, .201, 2.151],
    [42.68, .201, -2.16, back + .01, 3.29, 2.16],
    // The road's backdrop would cut across the railway beyond the building.
    [back + .001, -10, -100, 150, 100, 100]
  ],
  trim: [
    // The road supplies the approach. Keep only platform tiles in the tunnel.
    [-100, -10, -100, threshold, 100, 100],
    [threshold - .01, -10, -100, back, 100, -2.16],
    [threshold - .01, -10, 2.16, back, 100, 100],
    [threshold - .01, .12, -2.17, back, 100, 2.17],
    [threshold - .01, -10, -2.17, back, .09, 2.17]
  ],
  walk: [-41.83, 87.2, -30.83, 30.83],
  // The original obstacle covered the whole brick station front. The two
  // returns now constrain the passage, then open onto the platform walk bounds.
  remove: [[44.4, 0, 4.5, 11.2]],
  blocks: [
    [44.295, -16.43, 4.49, 29.14], [44.295, 16.43, 4.49, 29.14],
    [67.09, -17.145, 41.1, 27.71], [67.09, 18.71, 41.1, 24.58]
  ],
  lit: [-41.83, threshold, -30.83, 30.83],
  frame: [
    [42.31, .085, -2.21, back, 3.29, -halfPassage],
    [42.31, .085, halfPassage, back, 3.29, 2.21],
    [43.10, 2.9, -2.21, back, 3.29, 2.21],
    [threshold, -.01, -2.16, threshold + .03, .104, 2.16],
    [42.247, -.175, -5.6, 42.49, .142, -2.15],
    [42.247, -.175, 2.15, 42.49, .142, 5.6],
    // The road bake has no rear face on the station or its lot walls.
    [46.43, -1.35, -5.6, 46.56, 6.5, -halfPassage - .01],
    [46.43, -.17, halfPassage + .01, 46.56, 6.5, 5.6],
    [46.43, 2.91, -halfPassage - .01, 46.56, 6.5, halfPassage + .01],
    [42.31, 6.629, -5.6, 46.56, 6.64, 5.6],
    [46.48, -1.35, -22, 46.67, 2.46, -5.6],
    [46.48, -.25, 5.6, 46.67, 2.46, 16]
  ],
  patch: { part: 'fronts', wall: [43.08, .12, -5.6, 46.45, 6.6, -5.6] },
  inside: (x, z) => x >= threshold && (x >= back || Math.abs(z) <= 2.16)
}
