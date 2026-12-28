import test from 'node:test'
import assert from 'node:assert/strict'
import { needsBase, rendererName } from '../src/quality.js'

test('only a software renderer starts in base, unless cinema is asked for', () => {
  const swift = 'ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)'
  for (const slow of [swift, 'llvmpipe (LLVM 15.0.7, 256 bits)', 'ANGLE (Microsoft, Microsoft Basic Render Driver Direct3D11 vs_5_0 ps_5_0)']) {
    for (const search of ['', '?scene=street', '?quality=base']) assert.equal(needsBase(search, slow), true, slow)
    assert.equal(needsBase('?scene=street&quality=cinema', slow), false)
  }
  for (const name of ['ANGLE (NVIDIA, NVIDIA GeForce RTX 3050 Direct3D11)', 'ANGLE (Intel, Intel(R) UHD Graphics)', 'WebKit WebGL', '', null, undefined])
    assert.equal(needsBase('', name), false, String(name))
})

test('a hidden renderer name falls back to the public one', () => {
  const gl = { RENDERER: 1, getExtension: () => null, getParameter: key => key === 1 ? 'WebKit WebGL' : 'secret' }
  assert.equal(rendererName(gl), 'WebKit WebGL')
  assert.equal(rendererName({ ...gl, getExtension: () => ({ UNMASKED_RENDERER_WEBGL: 2 }) }), 'secret')
})
