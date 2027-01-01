import { mountCheckpointMenu } from './checkpoint-menu.js'
import { createLevelSession, currentLevel, levels, levelsEnabled } from './levels.js'
import './checkpoint-menu.css'
import { chapterTitle } from './chapters.js'

// Pause and settings. Settings are driven through the game's own G, T and P keys.
const tap = code => { for (const type of ['keydown', 'keyup']) dispatchEvent(new KeyboardEvent(type, { code, bubbles: true })) }

function levelPanel(current) {
  const button = (id, label, name = '', active = false) =>
    `<button type="button" data-level="${id ?? ''}" ${id ? '' : 'disabled'} ${active ? 'aria-current="true"' : ''}><span>${label}${name ? `<small>${name}</small>` : ''}</span></button>`
  const next = current && levels[levels.indexOf(current) + 1]
  const chapters = new Set(levels.map(entry => entry.chapter))
  return `<details id="pause-levels">
    <summary><span>Play any level</span><em></em></summary>
    ${button(next?.id, 'Next level', next?.label)}
    ${button(current?.id, 'Restart this level', current?.label)}
    <button type="button" data-level-restore><span>Back to my story</span></button>
    <p class="checkpoint-status" role="status"></p>
    ${[...chapters].map(chapter => `
      <section aria-labelledby="level-chapter-${chapter}">
        <h3 id="level-chapter-${chapter}">Chapter ${chapter} · ${chapterTitle(chapter)}</h3>
        ${levels.filter(entry => entry.chapter === chapter)
          .map(entry => button(entry.id, entry.label, '', entry === current)).join('')}
      </section>`).join('')}
  </details>`
}

export function mountMenu({ checkpoints, sound, motionBlur, levelPlay } = {}) {
  const href = location.href
  const picker = levelPlay && levelsEnabled(new URL(href).searchParams)
    ? createLevelSession({ storage: levelPlay.device, href, navigate: url => location.replace(url) })
    : null
  document.body.insertAdjacentHTML('beforeend', `
    <button type="button" id="pause-trigger" aria-haspopup="dialog" aria-keyshortcuts="Escape"><kbd>Esc</kbd> Menu</button>
    <dialog id="pause-menu" aria-labelledby="pause-title">
      <h2 id="pause-title">Paused</h2>
      <p>The room will wait.</p>
      <button type="button" data-act="resume"><span>Resume</span><em>Esc</em></button>
      ${picker ? levelPanel(currentLevel(href, levelPlay)) : ''}
      ${sound ? '<button type="button" data-act="sound"><span>Sound<small>Footsteps and city ambience</small></span><em data-value="sound"></em></button>' : ''}
      <button type="button" data-act="KeyG"><span>Graphics<small>Changing it reloads the room</small></span><em data-value="graphics"></em></button>
      ${motionBlur ? '<button type="button" data-act="blur"><span>Motion blur<small>Camera movement in Cinema</small></span><em data-value="blur"></em></button>' : ''}
      <button type="button" data-act="KeyT"><span>Transparency<small>Glass or solid panels</small></span><em data-value="panels"></em></button>
      <button type="button" data-act="characters" aria-haspopup="dialog"><span>Characters<small>Everyone in the story</small></span></button>
      <details>
        <summary><span>Controls</span><em></em></summary>
        <dl>
          <dt>W A S D</dt><dd>Move</dd>
          <dt>Space</dt><dd>Jump or vault marked debris</dd>
          <dt>Shift</dt><dd>Walk quietly</dd>
          <dt>V</dt><dd>Shoulder or first-person view</dd>
          <dt>Drag or arrows</dt><dd>Look around</dd>
          <dt>P</dt><dd>Phone</dd>
          <dt>M</dt><dd>City guide and next objective</dd>
          <dt>E</dt><dd>Interact or use an exit</dd>
          <dt>F</dt><dd>Talk to Shamsher in the junkyard</dd>
          <dt>N</dt><dd>Continue the exam story</dd>
          <dt>G</dt><dd>Graphics</dd>
          <dt>T</dt><dd>Transparency</dd>
          <dt>Esc</dt><dd>Menu</dd>
        </dl>
      </details>
      <details>
        <summary><span>Credits</span><em></em></summary>
        <pre id="pause-credits"></pre>
      </details>
      <button type="button" data-act="KeyP"><span>Open phone</span><em>P</em></button>
    </dialog>`)
  const trigger = document.querySelector('#pause-trigger')
  const menu = document.querySelector('#pause-menu')
  const checkpointMenu = mountCheckpointMenu(menu.querySelector('[data-act="resume"]'), checkpoints)
  const levelMenu = menu.querySelector('#pause-levels')
  if (levelMenu) {
    const back = levelMenu.querySelector('[data-level-restore]')
    const status = levelMenu.querySelector('[role="status"]')
    const refresh = () => { back.disabled = !picker.hasBackup() }
    levelMenu.addEventListener('toggle', () => { if (levelMenu.open) refresh() })
    levelMenu.addEventListener('click', event => {
      const button = event.target.closest('button')
      if (!button) return
      if (!document.body.dataset.ready) {
        status.textContent = 'Wait for the room to load and try again.'
        return
      }
      const ok = button === back ? picker.restore() : picker.jump(button.dataset.level)
      status.textContent = ok ? 'Loading…' : 'Could not change levels. Check your browser storage and try again.'
      refresh()
    })
  }
  let castMenu
  const value = name => menu.querySelector(`[data-value="${name}"]`)
  let audible = true
  try { audible = localStorage.getItem('margin.sound') !== 'off' } catch {}
  if (!audible) sound?.setEnabled(false)
  const renderSound = () => {
    if (!sound) return
    value('sound').textContent = audible ? 'On' : 'Off'
    value('sound').parentElement.setAttribute('aria-pressed', String(audible))
  }

  // The 3D models are CC BY: their authors must be named in the game itself.
  fetch(`${import.meta.env.BASE_URL}CREDITS.txt`).then(r => r.text())
    .then(text => { menu.querySelector('#pause-credits').textContent = text }, () => {})

  const render = () => {
    renderSound()
    if (motionBlur) {
      const label = value('blur')
      label.textContent = motionBlur.enabled ? 'On' : 'Off'
      label.parentElement.disabled = !motionBlur.supported
      label.parentElement.setAttribute('aria-pressed', String(motionBlur.enabled))
    }
    value('graphics').textContent = new URLSearchParams(location.search).get('quality') === 'base' ? 'Base' : 'Cinema'
    value('panels').textContent = document.body.classList.contains('solid-panels') ? 'Solid' : 'Glass'
  }
  const open = () => {
    if (document.querySelector('dialog[open]')) return
    render()
    for (const d of menu.children) if (d.tagName === 'DETAILS') d.open = false
    checkpointMenu.refresh()
    menu.showModal()
    menu.scrollTop = 0
  }

  trigger.addEventListener('click', open)
  menu.addEventListener('click', e => {
    const button = e.target.closest('button[data-act]')
    if (button?.parentElement !== menu) return
    const act = button.dataset.act
    if (act === 'characters') {
      if (button.disabled) return
      button.disabled = true
      Promise.all([import('./cast-menu.js'), import('./cast-menu.css')]).then(([{ mountCastMenu }]) => {
        castMenu ??= mountCastMenu(menu)
        if (menu.open) castMenu.open()
      }).catch(() => {
        button.querySelector('small').textContent = 'Could not open. Try again.'
      }).finally(() => {
        button.disabled = false
        if (menu.open && !castMenu?.isOpen()) button.focus()
      })
      return
    }
    if (act === 'blur') {
      motionBlur.toggle()
      render()
      return
    }
    if (act === 'sound') {
      audible = !audible
      sound.setEnabled(audible)
      try { localStorage.setItem('margin.sound', audible ? 'on' : 'off') } catch {}
      renderSound()
      return
    }
    if (!act) return
    if (act !== 'KeyT') menu.close() // T is safe while paused; G and P need the game unpaused
    if (act !== 'resume') tap(act)
  })
  menu.addEventListener('keydown', e => {
    e.stopPropagation()
    if (e.repeat && (e.key === 'Enter' || e.key === ' ') && e.target.closest('button, summary')) {
      e.preventDefault()
    }
  })
  // Capture Escape before the browser's dialog cancellation and the game's window listeners.
  addEventListener('keydown', e => {
    if (castMenu?.isOpen()) {
      if (e.key === 'Escape') {
        e.preventDefault()
        e.stopImmediatePropagation()
        if (!e.repeat) castMenu.close()
      }
      return
    }
    if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return
    // Keep the phone shortcut in the main pause controls.
    const inLevels = e.target instanceof Node && levelMenu?.contains(e.target)
    if (e.code === 'KeyP' && !e.repeat && menu.open && !inLevels && !checkpointMenu.contains(e.target)) {
      menu.close()
      return
    }
    if (e.key !== 'Escape') return
    if (!menu.open && document.querySelector('dialog[open]')) return
    e.preventDefault()
    e.stopImmediatePropagation()
    if (e.repeat) return
    if (!menu.open) open()
    else if (!checkpointMenu.dismissConfirmation()) {
      if (levelMenu?.open && inLevels) {
        levelMenu.open = false
        levelMenu.querySelector('summary').focus()
      } else menu.close()
    }
  }, true)
  new MutationObserver(render).observe(document.body, { attributeFilter: ['class'] })

  return Object.assign(() => menu.open, { playerAccount: checkpointMenu.playerAccount })
}
