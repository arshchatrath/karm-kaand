import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'
import { HemisphericLight } from '@babylonjs/core/Lights/hemisphericLight.js'
import { CreatePlane } from '@babylonjs/core/Meshes/Builders/planeBuilder.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'
import { loadProp } from './props.js'

// Leaf bounds measured on the Vijay Nagar source scene, in its local metres.
const doors = {
  'north-yellow': [-4.8689, .0165, 1.4384, -4.0649, 2.0855, 1.5797],
  'north-blue': [-10.8679, .0302, 1.4444, -10.0497, 1.9455, 1.5426],
  'south-green': [2.5049, .0165, -1.5797, 3.3089, 2.0855, -1.4384],
  'south-pink': [-3.5103, .0302, -1.5426, -2.6921, 1.9455, -1.4444],
  'south-steel': [-9.4951, .0165, -1.5797, -8.6911, 2.0855, -1.4384],
  'east-flat': [.8203, .0165, 6.0511, .9616, 2.0855, 6.8551],
  'east-tin': [4.5216, .0302, 3.0805, 4.9042, 2.092, 3.8285], // its ridges stand taller than its frame
}

// Who lives behind each door; tools/resident_blender.py makes both. They stand on y = 0 and face -z.
export const residents = {
  'north-yellow': 'brown', 'north-blue': 'yellow', 'south-green': 'yellow', 'south-pink': 'brown',
  'south-steel': 'yellow', 'east-flat': 'brown', 'east-tin': 'yellow',
}
// Out of each house, in the lane's x and z.
const outward = { north: [0, -1], south: [0, 1], east: [-1, 0] }
const EYES = 1.47

/** The talking shot in lane metres above her floor: where she stands, the camera, and what it looks at.
 * It aims below her face, which keeps the face clear of the dialogue box. */
export function doorShot(key, point) {
  const [x, z] = outward[key.split('-')[0]]
  const along = (gap, y) => [point[0] + x * gap, y, point[1] + z * gap]
  return { stand: along(.1, 0), camera: along(1.22, EYES + .04), target: along(.1, EYES - .19), fov: .76 }
}

// The tin door hangs at a slant, so no corner of its box is on the hinge. Lane x and z.
const hinges = { 'east-tin': [4.866, 3.089] }

function turnOver(duration, step) {
  return new Promise(resolve => {
    const started = performance.now()
    const frame = now => {
      const t = Math.max(0, Math.min(1, (now - started) / duration))
      step(t * t * (3 - 2 * t))
      if (t < 1) requestAnimationFrame(frame)
      else resolve()
    }
    requestAnimationFrame(frame)
  })
}

export function residentAtDoor(scene, placeForLane, move, heightAt) {
  const toWorld = (x, y, z) => move ? move.point([x, y, z]) : [x, y, z]
  const turn = yaw => move ? move.yaw(yaw) : yaw
  const saved = new Map(), loading = {}
  let occupied = false
  let recess

  async function resident(who) {
    loading[who] ??= loadProp(scene, { name: 'Vijay Nagar ' + who + ' saree', file: 'props/resident-' + who + '.glb', at: [0, 0, 0] })
      .then(async node => {
        node.setEnabled(false)
        const meshes = node.getChildMeshes()
        const daylight = new HemisphericLight('Doorway fill', Vector3.Up(), scene)
        daylight.includedOnlyMeshes = meshes
        daylight.groundColor = new Color3(.3, .24, .2)
        node.onDisposeObservable.addOnce(() => daylight.dispose())
        // Her picture is inside the file; wait for it, or the door opens on a white statue.
        await Promise.all(meshes.map(mesh => mesh.material.forceCompilationAsync(mesh)))
        return { node, daylight }
      }).catch(error => { loading[who] = null; throw error })
    return loading[who]
  }

  /** Takes the view off the player's eyes and puts it on her face. The player writes the view every
   * frame first, so easing `share` between 0 and 1 moves smoothly there and back. */
  function frameHer(shot, floor, node) {
    const world = ([x, y, z]) => Vector3.FromArray(toWorld(x, floor + y, z))
    const from = world(shot.camera), to = world(shot.target).subtractInPlace(from)
    const pitch = Math.atan2(-to.y, Math.hypot(to.x, to.z)), yaw = Math.atan2(to.x, to.z)
    const state = { share: 0 }
    const watcher = scene.onBeforeRenderObservable.add(() => {
      const view = scene.activeCamera, k = state.share
      Vector3.LerpToRef(view.position, from, k, view.position)
      view.rotation.x += (pitch - view.rotation.x) * k
      view.rotation.y += Math.atan2(Math.sin(yaw - view.rotation.y), Math.cos(yaw - view.rotation.y)) * k
      view.fov += (shot.fov - view.fov) * k
      // Breathing, so she is not a statue while she speaks.
      node.scaling.y = 1 + .003 * Math.sin(performance.now() / 620)
    })
    state.stop = () => scene.onBeforeRenderObservable.remove(watcher)
    return state
  }

  function leaf(key, part, original) {
    const old = saved.get(key)
    if (old?.source === original) return old.mesh
    const box = doors[key], kept = [], extracted = [], data = original.getIndices()
    const { positions, uvs } = part
    for (let i = 0; i < data.length; i += 3) {
      const three = [data[i], data[i + 1], data[i + 2]]
      const onLeaf = three.every(vertex => {
        const at = positions.subarray(vertex * 3, vertex * 3 + 3)
        const local = move ? move.localPoint(at) : at
        return local.every((coordinate, axis) => coordinate >= box[axis] - .002 && coordinate <= box[axis + 3] + .002)
      })
      ;(onLeaf ? extracted : kept).push(...three)
    }
    if (extracted.length < 30) return null
    const hinge = new Mesh('Door leaf · ' + key, scene)
    const index = new Map(), points = [], uv = []
    const indices = extracted.map(vert => {
      if (!index.has(vert)) {
        index.set(vert, index.size)
        points.push(...positions.subarray(vert * 3, vert * 3 + 3))
        uv.push(...uvs.subarray(vert * 2, vert * 2 + 2))
      }
      return index.get(vert)
    })
    Object.assign(new VertexData(), { positions: points, uvs: uv, indices }).applyToMesh(hinge)
    hinge.material = original.material
    hinge.parent = original.parent
    hinge.isPickable = false
    const side = key.split('-')[0], z = (box[2] + box[5]) / 2
    const [px, pz] = hinges[key] ?? [side === 'south' ? box[3] : box[0], side === 'east' ? box[2] : z]
    hinge.setPivotPoint(Vector3.FromArray(toWorld(px, 0, pz)))
    original.setIndices(Uint32Array.from(kept))
    saved.set(key, { mesh: hinge, source: original })
    return hinge
  }

  async function reveal(key, point) {
    if (occupied || !Object.hasOwn(doors, key)) return null
    const partName = key.split('-')[0]
    const place = placeForLane()
    const part = place?.parts?.find(item => item.name === partName)
    const source = part && scene.getMeshByName(partName)
    if (!source) return null
    const door = leaf(key, part, source)
    if (!door) return null
    occupied = true
    let view
    try {
      const { node, daylight } = await resident(residents[key])
      const toward = outward[partName], shot = doorShot(key, point)
      const yaw = turn(Math.atan2(-toward[0], -toward[1]))
      const threshold = toWorld(point[0], 0, point[1])
      const floor = heightAt(threshold[0], threshold[2])
      if (!recess) {
        recess = CreatePlane('Dark interior behind the resident', { width: 1.6, height: 2.5 }, scene)
        recess.isPickable = false
        recess.material = new StandardMaterial('Doorway shadow', scene)
        recess.material.disableLighting = true
        recess.material.backFaceCulling = false
        recess.material.emissiveColor = new Color3(.095, .064, .048)
      }
      const [backX, , backZ] = toWorld(point[0] - toward[0] * .85, 0, point[1] - toward[1] * .85)
      recess.position.set(backX, floor + 1.05, backZ)
      recess.rotation.y = yaw
      recess.setEnabled(true)
      // Light from the lane and above, so her face is lit whichever way the door faces.
      // The night lane is baked from its own pictures; a daytime fill would make her glow in it.
      const night = source.material?.getActiveTextures?.().some(texture => /-night-/.test(texture.name))
      daylight.intensity = night ? .42 : 1.1
      const [lx, , lz] = toWorld(point[0] + toward[0], 0, point[1] + toward[1])
      daylight.direction.set((lx - threshold[0]) * .8, .75, (lz - threshold[2]) * .8).normalize()
      const step = t => {
        const [x, , z] = toWorld(point[0] + toward[0] * (-.28 + .38 * t), 0, point[1] + toward[1] * (-.28 + .38 * t))
        node.position.set(x, floor + .014 * Math.sin(t * Math.PI), z)
        node.rotation.y = yaw + .024 * Math.sin(t * Math.PI)
      }
      step(0)
      view = frameHer(shot, floor, node)
      await turnOver(360, t => { door.rotation.y = -1.37 * t; view.share = t })
      node.setEnabled(true)
      await turnOver(310, step)
      return async () => {
        await turnOver(260, t => step(1 - t))
        node.setEnabled(false)
        await turnOver(330, t => { door.rotation.y = -1.37 * (1 - t); view.share = 1 - t })
        view.stop()
        recess.setEnabled(false)
        occupied = false
      }
    } catch (error) {
      view?.stop()
      occupied = false
      door.rotation.y = 0
      recess?.setEnabled(false)
      console.warn('Resident at the door unavailable', error)
      return null
    }
  }
  return { reveal, busy: () => occupied }
}
