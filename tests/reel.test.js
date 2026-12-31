import assert from 'node:assert/strict'
import { readFileSync, statSync } from 'node:fs'
import test from 'node:test'
import { createContext, Script } from 'node:vm'

const pageUrl = new URL('../index.html', import.meta.url)
const stylesheetUrl = new URL('./src/reel/reel.css', pageUrl)
const page = readFileSync(pageUrl, 'utf8')
const css = readFileSync(stylesheetUrl, 'utf8')
const scripts = Array.from(page.matchAll(/<script>([\s\S]*?)<\/script>/g), ([, source]) => new Script(source))

function loadPage(scene, completedMission, readyState = 'complete') {
  const fields = { b: {}, strong: {}, span: {} }
  const reel = { dataset: {}, querySelector: selector => fields[selector] }
  const elements = { '.reel': reel, 'header': {}, 'canvas': { setAttribute() {} }, '#controls': {} }
  const document = {
    readyState,
    body: { dataset: {}, innerHTML: page.match(/<body>([\s\S]*?)<\/body>/)[1] },
    querySelector: selector => elements[selector]
  }
  const window = {}
  const listeners = new Map()
  const context = createContext({
    document, window, URLSearchParams,
    location: { search: scene ? `?scene=${scene}` : '' },
    localStorage: { getItem: key => key === `margin.mission.${completedMission}` ? '{"done":true}' : null },
    addEventListener: (type, listener) => listeners.set(type, listener),
    removeEventListener: type => listeners.delete(type)
  })
  for (const script of scripts) script.runInContext(context)
  return { document, window, listeners, reel, fields }
}

const scenes = [
  [undefined, 'reel-classroom', 1],
  ['classroom', 'reel-classroom', 1],
  ['street', 'street', 1],
  ['basti', 'basti', 1],
  ['basti-night', 'reel-basti-night', 7],
  ['rooftop', 'rooftop', 2],
  ['house', 'reel-house', 2],
  ['site', 'reel-site', 4],
  ['junkyard', 'yard', 3],
  ['office', 'office', 6],
  ['hall', 'hall', 7],
  ['road', 'road', 1],
  ['road', 'road', 3, 'house'],
  ['road', 'road', 5, 'junkyard'],
  ['road', 'road', 7, 'office'],
  ['platform', 'platform', 7],
  ['studio', 'studio', 7],
  ['junkyard', 'yard', 5, 'site'],
  ['basti', 'basti', 7, 'office']
]

test('game loading reels resolve their stills relative to the linked stylesheet', () => {
  assert.match(page, /<link rel="stylesheet" href="\.\/src\/reel\/reel\.css">/)
  const fallback = css.match(/\.reel::before\s*\{[^}]*var\(\s*--still\s*,\s*url\(\s*([^)'"\s]+)\s*\)/)?.[1]
  assert.equal(fallback, 'assets/street.webp')
  const stills = new Map(Array.from(
    css.matchAll(/\.reel\[data-shot=([\w-]+)\]\s*\{\s*--still:\s*url\(\s*([^)'"\s]+)\s*\)/g),
    ([, shot, path]) => [shot, path]
  ))
  for (const [scene, art, , mission] of scenes) {
    const { reel } = loadPage(scene, mission)
    const path = stills.get(reel.dataset.shot) ?? fallback
    assert.equal(path, `assets/${art}.webp`, scene ?? 'default scene')
    assert.ok(statSync(new URL(path, stylesheetUrl)).size > 0, path)
  }
})

test('the loading reel displays all seven chapters, including mission-dependent titles', () => {
  const titles = [
    'The Backbencher', 'Love, Lies & Attendance', 'Everybody Has a Price', 'Dirty Money',
    'The Deal', 'Operation AIR 1', 'The Morning After'
  ]
  for (const [scene, , chapter, mission] of scenes) {
    const { fields } = loadPage(scene, mission)
    const entry = mission ? `${scene} after ${mission}` : scene ?? 'default scene'
    assert.equal(fields.b.textContent, `Case file / 0${chapter}`, entry)
    assert.equal(fields.strong.textContent, titles[chapter - 1], entry)
  }
})

test('the reel is hidden when the game is ready and removed when startup falls back', () => {
  assert.match(css, /body\[data-ready\]\s*>\s*\.reel\s*\{\s*display:\s*none\s*;?\s*\}/)
  for (const readyState of ['loading', 'complete']) {
    const { document, window, listeners } = loadPage('office', undefined, readyState)
    assert.match(document.body.innerHTML, /class="reel"/)
    listeners.get('error')({ target: window, message: 'WebGL2 unavailable' })
    if (readyState === 'loading') {
      assert.match(document.body.innerHTML, /class="reel"/)
      listeners.get('DOMContentLoaded')()
    }
    assert.doesNotMatch(document.body.innerHTML, /class="reel"/)
    assert.match(document.body.innerHTML, /<main id="fallback">[\s\S]*The 3D office could not start/)
    assert.match(document.body.innerHTML, /<a href="">Reload<\/a>/)
  }
})
