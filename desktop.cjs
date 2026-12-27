const { app, BrowserWindow, net, protocol, session } = require('electron')
const path = require('node:path')
const { pathToFileURL } = require('node:url')

const root = path.join(__dirname, 'dist')
app.commandLine.appendSwitch('force_high_performance_gpu')
const smoke = process.argv.includes('--smoke-test')
const entry = 'game://margin/index.html'
protocol.registerSchemesAsPrivileged([{
  scheme: 'game',
  privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true }
}])

// A stable local origin keeps saves available after extracting an updated build.
function serve({ url }) {
  const request = new URL(url)
  let file
  try {
    file = decodeURIComponent(request.pathname.slice(1))
  } catch {
    return new Response(null, { status: 400 })
  }
  if (request.host !== 'margin' || /[:\\\0]/.test(file) || file.split('/').includes('..')) {
    return new Response(null, { status: 403 })
  }
  return net.fetch(pathToFileURL(path.join(root, file)).href)
}

app.whenReady().then(async () => {
  protocol.handle('game', serve)
  const allowed = permission => permission === 'pointerLock' || permission === 'fullscreen'
  session.defaultSession.setPermissionRequestHandler((_contents, permission, reply) => reply(allowed(permission)))
  session.defaultSession.setPermissionCheckHandler((_contents, permission) => allowed(permission))
  // Offline game: cancel every network request.
  session.defaultSession.webRequest.onBeforeRequest(
    { urls: ['http://*/*', 'https://*/*', 'ws://*/*', 'wss://*/*'] },
    (_details, reply) => reply({ cancel: true })
  )
  const window = new BrowserWindow({
    width: 1440, height: 900, backgroundColor: '#101010',
    show: !smoke, autoHideMenuBar: true,
    webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false }
  })
  window.removeMenu()
  const page = window.webContents
  page.setWindowOpenHandler(() => ({ action: 'deny' }))
  page.on('will-navigate', (event, url) => {
    if (![entry+'?quality=base',entry+'?quality=cinema'].includes(url)) event.preventDefault()
  })
  page.on('before-input-event', (event, key) => {
    if (key.type === 'keyDown' && !key.isAutoRepeat && key.key === 'F11') {
      event.preventDefault()
      window.setFullScreen(!window.isFullScreen())
    }
  })
  if (smoke) {
    setTimeout(() => app.exit(2), 90000)
    page.on('console-message', details => console.log(details.message))
  }
  await window.loadURL(entry)
  if (smoke) {
    await page.executeJavaScript("new Promise(resolve => { const check = () => document.querySelector('body > footer')?.textContent.includes('Move') ? requestAnimationFrame(() => resolve(true)) : setTimeout(check, 100); check() })")
    const result = await page.executeJavaScript(`({
      renderer: (() => {
        const gl = document.querySelector('#room').getContext('webgl2')
        const ext = gl.getExtension('WEBGL_debug_renderer_info')
        return gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER)
      })(),
      title: document.title, text: document.body.innerText.slice(0, 240),
      canvas: !!document.querySelector('#room')?.getContext('webgl2'), storage: !!window.localStorage,
      resources: performance.getEntriesByType('resource').length
    })`)
    console.log(JSON.stringify(result))
    app.exit(result.title && result.canvas && result.storage ? 0 : 1)
  }
}).catch(error => {
  console.error(error)
  app.exit(1)
})

app.on('window-all-closed', () => app.quit())
