// Run npm run build first. Bundle only the local runtime and production files.
const fs = require('node:fs')
const path = require('node:path')
const { execFileSync } = require('node:child_process')
const { name, version } = require('../package.json')

if (process.platform !== 'win32') throw new Error('Build this portable edition on Windows.')
const root = path.resolve(__dirname, '..')
// A worker's Vite build may replace dist during a release.
const candidate = process.argv.includes('--candidate')
const dist = path.join(root, process.argv.includes('--isolated') ? 'node_modules/.margin-release' : 'dist')
fs.accessSync(path.join(dist, 'index.html'))
const electron = require('electron')
const runtime = path.dirname(electron)
const product = 'Project-Margin'
const folder = product + '-win32-' + process.arch
const release = candidate ? fs.mkdtempSync(path.join(root, 'qa/release-')) : path.join(root, 'release')
const output = path.join(release, folder)
const app = path.join(output, 'resources', 'app')
const archive = output + '.zip'

// Refuse to clear a directory unless it is an earlier output of this packager.
if (fs.existsSync(output)) {
  const manifest = JSON.parse(fs.readFileSync(path.join(app, 'package.json'), 'utf8'))
  if (manifest.name !== name || manifest.main !== 'desktop.cjs' || fs.lstatSync(output).isSymbolicLink()) {
    throw new Error('Unexpected contents at ' + output)
  }
  fs.rmSync(output, { recursive: true })
}
fs.cpSync(runtime, output, {
  recursive: true, filter: source => path.basename(source) !== 'default_app.asar'
})
fs.renameSync(path.join(output, path.basename(electron)), path.join(output, product + '.exe'))
fs.mkdirSync(app, { recursive: true })
fs.writeFileSync(path.join(app, 'package.json'), JSON.stringify({ name, version, main: 'desktop.cjs' }))
fs.copyFileSync(path.join(root, 'desktop-page.cjs'), path.join(app, 'desktop-page.cjs'))
fs.copyFileSync(path.join(root, 'desktop.cjs'), path.join(app, 'desktop.cjs'))
fs.cpSync(dist, path.join(app, 'dist'), { recursive: true })
// Windows bsdtar by full path: Git Bash's GNU tar on PATH cannot write zip.
execFileSync(path.join(process.env.SystemRoot, 'System32', 'tar.exe'), ['-a', '-cf', archive, '-C', release, folder], { windowsHide: true })
console.log(archive, fs.statSync(archive).size, 'bytes')
const web = path.join(release, product + '-web.zip')
execFileSync(path.join(process.env.SystemRoot, 'System32', 'tar.exe'),
  ['-a', '-cf', web, '-C', dist, ...fs.readdirSync(dist)], { windowsHide: true })
console.log(web, fs.statSync(web).size, 'bytes')
