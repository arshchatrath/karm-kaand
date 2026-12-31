const { app, BrowserWindow, net, protocol, session } = require('electron')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const desktopPage = require('./desktop-page.cjs')

const root = path.join(__dirname, 'dist')
app.commandLine.appendSwitch('force_high_performance_gpu')
const smoke = process.argv.includes('--smoke-test')
if (smoke) app.setPath('userData', require('node:fs').mkdtempSync(path.join(app.getPath('temp'), 'karm-test-')))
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
  if (file === 'index.html') return desktopPage(path.join(root, file))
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
    webPreferences: {
      sandbox: true, contextIsolation: true, nodeIntegration: false,
      ...(smoke ? {offscreen:true, backgroundThrottling:false} : {})
    }
  })
  window.removeMenu()
  const page = window.webContents
  page.setWindowOpenHandler(() => ({ action: 'deny' }))
  page.on('will-navigate', (event, url) => {
    // Travel, story and quality settings all change the same local page's query.
    const destination = new URL(event.url ?? url)
    destination.search = ''
    destination.hash = ''
    if (destination.href !== entry) event.preventDefault()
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
  // A new game opens on the chapter title and waits for Start. The smoke test checks the classroom behind it.
  await window.loadURL(smoke ? entry + '?level=classroom' : entry)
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
    const manual = await page.executeJavaScript(`(() => {
      document.querySelector('#pause-trigger').click()
      document.querySelector('[data-checkpoint-action="save"]').click()
      const checkpoint = JSON.parse(localStorage.getItem('karm-kaand:checkpoints')).entries[0]
      return checkpoint.manual && checkpoint.scene === 'classroom' && checkpoint.id
    })()`)
    if (!manual) throw new Error('Classroom manual checkpoint failed')
    const arrived = new Promise(resolve => page.once('did-finish-load', resolve))
    await page.executeJavaScript("setTimeout(() => location.replace('?scene=street&quality=cinema&via=classroom:0'), 0); true")
    await arrived
    await page.executeJavaScript("new Promise(resolve => { const check = () => document.body.dataset.ready ? resolve(true) : setTimeout(check, 100); check() })")
    const street = new URL(page.getURL()).searchParams.get('scene') === 'street'
    console.log('Street travel:', street)
    const restored = new Promise(resolve => page.once('did-finish-load', resolve))
    await page.executeJavaScript(`(() => {
      document.querySelector('#pause-trigger').click()
      const rows = document.querySelectorAll('[data-checkpoint-action="restore"]')
      if (rows.length < 2) throw new Error('Missing city checkpoint')
      rows[1].click()
      setTimeout(() => document.querySelector('[data-checkpoint-action="confirm"]').click(), 0)
      return true
    })()`)
    await restored
    await page.executeJavaScript("new Promise(resolve => { const check = () => document.body.dataset.ready ? resolve(true) : setTimeout(check, 100); check() })")
    const latest = await page.executeJavaScript("JSON.parse(localStorage.getItem('karm-kaand:checkpoints')).entries[0].id")
    const ok = latest === manual && new URL(page.getURL()).searchParams.get('scene') === 'classroom'
    console.log('Checkpoint restored:', ok)
    app.exit(result.title && result.canvas && result.storage && street && ok ? 0 : 1)
  }
}).catch(error => {
  console.error(error)
  app.exit(1)
})

app.on('window-all-closed', () => app.quit())
