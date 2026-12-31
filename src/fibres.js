import { Mesh } from '@babylonjs/core/Meshes/mesh.js'
import { VertexData } from '@babylonjs/core/Meshes/mesh.vertexData.js'
import { PBRMaterial } from '@babylonjs/core/Materials/PBR/pbrMaterial.js'
import { Vector3 } from '@babylonjs/core/Maths/math.vector.js'

// A guide stores root, bend and tip in tenths of a millimetre, in rig space.
// Tapered ribbons use the same head bone as the scalp. No per-frame simulation.
export function hairGeometry(encoded, head, silverBeard = false) {
  const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0))
  if (head < 0 || !bytes.length || bytes.length % 18) throw new Error('Invalid hair guides')
  const coords = new DataView(bytes.buffer)
  const data = new VertexData()
  const fields = ['positions','normals','colors','indices','matricesWeights','matricesIndices']
  for (const field of fields) data[field] = []
  const point = i => new Vector3(...[0,2,4].map(j => coords.getInt16(i+j,true)/10000))
  for (let i=0; i<bytes.length; i+=18) {
    const a=point(i), b=point(i+6), c=point(i+12)
    const tangent = c.subtract(a)
    const short = tangent.lengthSquared() < .000016
    if (tangent.lengthSquared() < 1e-9) continue
    const axis = Math.abs(tangent.normalize().z) > .84 ? Vector3.Up() : Vector3.Forward()
    const side = Vector3.Cross(tangent,axis).normalize()
    const normal = Vector3.Cross(tangent,side)
    const width = short ? .00012 : .00026
    const light = .018 + .026*((i*37)%137)/137
    // Match the Studio look under the lower lip. Hash the guide rather than
    // the animation frame so these silver strands never sparkle on movement.
    const grey = silverBeard && a.y < 1.5152 && ((i*131)%541)/541 < (Math.abs(a.x)<.031 ? .49 : .095)
    const base=data.positions.length/3
    for (const [p,scale] of [[a,1],[b,.7],[c,.06]]) {
      for (const sign of [-1,1]) {
        data.positions.push(...p.add(side.scale(width*scale*sign)).asArray())
        data.normals.push(...normal.asArray())
        if (grey) data.colors.push(.28+light,.26+light,.22+light,1)
        else data.colors.push(light, light*.57, light*.36, 1)
        data.matricesIndices.push(head,0,0,0)
        data.matricesWeights.push(1,0,0,0)
      }
    }
    for (const v of [base,base+2]) data.indices.push(v,v+1,v+2,v+1,v+3,v+2)
  }
  return data
}

export function addFibres(scene, skeleton, scalp) {
  if (!scalp || !skeleton.metadata?.fibres) return null
  const head = skeleton.bones.find(b=>b.name==='look') ?? skeleton.bones.find(b=>b.name==='head')
  const data = hairGeometry(skeleton.metadata.fibres, skeleton.bones.indexOf(head), skeleton.name==='ira-father')
  const mesh = new Mesh('fine hair', scene)
  data.applyToMesh(mesh)
  mesh.position.copyFrom(scalp.position)
  mesh.parent = scalp.parent
  mesh.skeleton = skeleton
  mesh.isPickable = false
  mesh.alwaysSelectAsActiveMesh = true
  const material = new PBRMaterial('fine hair', scene)
  material.backFaceCulling = false
  material.twoSidedLighting = true
  material.metallic = 0
  material.roughness = .56
  material.specularIntensity = .24
  mesh.material = material
  // Avoid distant subpixel flicker and skip these draws across the street.
  const handle = scene.onBeforeRenderObservable.add(() => {
    mesh.isVisible = !!scene.activeCamera && Vector3.DistanceSquared(mesh.parent.position, scene.activeCamera.globalPosition) < 12.25
  })
  mesh.onDisposeObservable.addOnce(() => {
    scene.onBeforeRenderObservable.remove(handle)
    material.dispose()
  })
  return mesh
}

