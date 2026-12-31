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
  'east-tin': [4.5216, .0302, 3.0805, 4.9042, 1.9455, 3.8285],
}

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
  const saved = new Map()
  let loading, occupied = false
  let recess

  async function resident() {
    loading ??= loadProp(scene, { name: 'Vijay Nagar resident', file: 'props/vijay-nagar-resident.glb', at: [0, 0, 0] })
      .then(node => {
        node.setEnabled(false)
        const meshes = node.getChildMeshes()
        const daylight = new HemisphericLight('Doorway fill', new Vector3(-.38, 1, -.27), scene)
        daylight.includedOnlyMeshes = meshes
        daylight.intensity = .89
        node.onDisposeObservable.addOnce(() => daylight.dispose())
        node.scaling.setAll(.85)
        return node
      }).catch(error => { loading = null; throw error })
    return loading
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
    hinge.setPivotPoint(Vector3.FromArray(toWorld(side === 'south' ? box[3] : box[0], 0, side === 'east' ? box[2] : z)))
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
    try {
      const node = await resident()
      const toward = partName === 'north' ? [0, -1] : partName === 'south' ? [0, 1] : [-1, 0]
      const yaw = turn(Math.atan2(-toward[0], -toward[1]))
      const threshold = toWorld(point[0], 0, point[1])
      const floor = heightAt(threshold[0], threshold[2])
      if (!recess) {
        recess = CreatePlane('Dark interior behind the resident', { width: .85, height: 2.1 }, scene)
        recess.isPickable = false
        recess.material = new StandardMaterial('Doorway shadow', scene)
        recess.material.disableLighting = true
        recess.material.backFaceCulling = false
        recess.material.emissiveColor = new Color3(.095, .064, .048)
      }
      const [backX, , backZ] = toWorld(point[0] - toward[0] * .59, 0, point[1] - toward[1] * .59)
      recess.position.set(backX, floor + 1.05, backZ)
      recess.rotation.y = yaw
      recess.setEnabled(true)
      const step = t => {
        const [x, , z] = toWorld(point[0] + toward[0] * (-.28 + .38 * t), 0, point[1] + toward[1] * (-.28 + .38 * t))
        node.position.set(x, floor + .811 + .014 * Math.sin(t * Math.PI), z)
        node.rotation.y = yaw + .024 * Math.sin(t * Math.PI)
      }
      step(0)
      await turnOver(360, t => { door.rotation.y = -1.37 * t })
      node.setEnabled(true)
      await turnOver(310, step)
      return async () => {
        await turnOver(260, t => step(1 - t))
        node.setEnabled(false)
        await turnOver(330, t => { door.rotation.y = -1.37 * (1 - t) })
        recess.setEnabled(false)
        occupied = false
      }
    } catch (error) {
      occupied = false
      door.rotation.y = 0
      recess?.setEnabled(false)
      console.warn('Resident at the door unavailable', error)
      return null
    }
  }
  return { reveal, busy: () => occupied }
}
