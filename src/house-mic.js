import { CreateBox } from '@babylonjs/core/Meshes/Builders/boxBuilder.js'
import { CreateGround } from '@babylonjs/core/Meshes/Builders/groundBuilder.js'
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial.js'
import { DynamicTexture } from '@babylonjs/core/Materials/Textures/dynamicTexture.js'
import { Color3 } from '@babylonjs/core/Maths/math.color.js'

export function houseMic(scene, parent) {
  const body = new StandardMaterial('mic casing', scene)
  body.diffuseColor = Color3.FromHexString('#302b28')
  body.emissiveColor = body.diffuseColor.scale(.55)
  const paperMaterial = new StandardMaterial('mock paper', scene)
  paperMaterial.disableLighting = true
  const ink = new DynamicTexture('marked mock', { width: 256, height: 352 }, scene, false)
  ink.hasAlpha = true
  paperMaterial.emissiveTexture = ink
  paperMaterial.opacityTexture = ink
  const paper = CreateGround("Kabir's marked mock", { width: .215, height: .296 }, scene)
  paper.parent = parent
  paper.position.set(7.88, .823, 2.12)
  paper.rotation.y = -.23
  paper.material = paperMaterial
  paper.isPickable = false

  const mic = CreateBox('planted microphone', { width: .058, height: .025, depth: .044 }, scene)
  mic.parent = parent
  mic.position.set(9.73, .684, .57)
  mic.material = body
  mic.isPickable = false
  const shim = CreateBox('torn paper shim', { width: .025, height: .006, depth: .036 }, scene)
  shim.parent = mic
  shim.position.set(.016, -.015, 0)
  shim.isPickable = false
  parent.onDisposeObservable.addOnce(() => {
    body.dispose()
    paperMaterial.dispose(false, true)
  })

  const ctx = ink.getContext()
  let torn
  function markPaper(next) {
    if (next === torn) return
    torn = next
    ctx.clearRect(0, 0, 256, 352)
    ctx.save()
    ctx.beginPath()
    ctx.moveTo(0, 0)
    ctx.lineTo(256, 0)
    ctx.lineTo(256, torn ? 313 : 352)
    if (torn) for (const [x, y] of [[243, 320], [241, 332], [223, 339], [221, 352]]) ctx.lineTo(x, y)
    ctx.lineTo(0, 352)
    ctx.closePath()
    ctx.clip()
    ctx.fillStyle = '#efe4cd'
    ctx.fillRect(0, 0, 256, 352)
    ctx.fillStyle = '#473d34'
    ctx.font = 'bold 19px serif'
    ctx.fillText('MOCK TEST - 14', 28, 38)
    for (let row = 0; row < 11; row++) {
      const y = 67 + row * 19
      ctx.fillRect(24, y, 6, 3)
      ctx.fillRect(43, y, 143 - (row % 3) * 21, 2)
      if (row < 6) {
        ctx.strokeStyle = '#9b3126'
        ctx.lineWidth = 2
        ctx.beginPath()
        ctx.moveTo(198, y)
        ctx.lineTo(202, y + 5)
        ctx.lineTo(212, y - 7)
        ctx.stroke()
      }
    }
    ctx.fillStyle = '#9b3126'
    ctx.font = 'italic 17px serif'
    ctx.fillText('Ladka mehnati hai.', 42, 293)
    ctx.fillText('Madad karna.', 58, 317)
    ctx.restore()
    ink.update()
  }
  const shimMaterial = new StandardMaterial('paper corner', scene)
  shimMaterial.diffuseColor = Color3.FromHexString('#e0d5bd')
  shimMaterial.emissiveColor = shimMaterial.diffuseColor.scale(.55)
  shim.material = shimMaterial
  parent.onDisposeObservable.addOnce(() => shimMaterial.dispose())

  return state => {
    const planted = state.progress >= 3
    const holding = state.progress === 2 && state.hold > 0
    markPaper(planted)
    mic.setEnabled(holding || planted)
    shim.setEnabled(planted)
    mic.rotation.z = holding ? Math.sin(state.hold * 23) * .16 * Math.max(0, 1 - state.hold) : 0
  }
}
