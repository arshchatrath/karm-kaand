const software = /swiftshader|llvmpipe|softpipe|microsoft basic render/i

/** True when the address does not ask for cinema and the renderer draws without a graphics card. Unknown names are not slow. */
export const needsBase = (search, renderer) =>
  software.test(renderer ?? '') && new URLSearchParams(search).get('quality') !== 'cinema'

export function rendererName(gl) {
  const info = gl.getExtension('WEBGL_debug_renderer_info')
  return gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER)
}
