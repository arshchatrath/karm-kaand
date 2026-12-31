const { readFileSync } = require('node:fs')
const { createHash } = require('node:crypto')

// The chapter card and startup fallback run before Vite's entry module.
// Allow those exact inline scripts and the packaged files on the game origin.
module.exports = function desktopPage(file) {
  const html = readFileSync(file, 'utf8').replace(/\r\n?/g, '\n')
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/gi)].map(([,body]) =>
    "'sha256-" + createHash('sha256').update(body).digest('base64') + "'")
  const policy = [
    "default-src 'self'", "script-src 'self' " + scripts.join(' '),
    "style-src 'self' 'unsafe-inline'", "img-src 'self' data: blob:",
    "worker-src 'self' blob:", "object-src 'none'", "frame-src 'none'",
    "base-uri 'none'", "form-action 'none'"
  ].join('; ')
  return new Response(html, { headers: {
    'Content-Type': 'text/html; charset=utf-8', 'Content-Security-Policy': policy
  } })
}
