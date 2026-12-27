// Pause and settings. Settings are driven through the game's own G, T and P keys.
const tap = code => { for (const type of ['keydown', 'keyup']) dispatchEvent(new KeyboardEvent(type, { code, bubbles: true })) }

export function mountMenu() {
  document.body.insertAdjacentHTML('beforeend', `
    <button type="button" id="pause-trigger" aria-haspopup="dialog" aria-keyshortcuts="Escape"><kbd>Esc</kbd> Menu</button>
    <dialog id="pause-menu" aria-labelledby="pause-title">
      <h2 id="pause-title">Paused</h2>
      <p>The room will wait.</p>
      <button type="button" data-act="resume"><span>Resume</span><em>Esc</em></button>
      <button type="button" data-act="KeyG"><span>Graphics<small>Changing it reloads the room</small></span><em data-value="graphics"></em></button>
      <button type="button" data-act="KeyT"><span>Transparency<small>Glass or solid panels</small></span><em data-value="panels"></em></button>
      <details>
        <summary><span>Controls</span><em></em></summary>
        <dl>
          <dt>W A S D</dt><dd>Move</dd>
          <dt>Drag or arrows</dt><dd>Look around</dd>
          <dt>P</dt><dd>Phone</dd>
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
  const value = name => menu.querySelector(`[data-value="${name}"]`)

  // The 3D models are CC BY: their authors must be named in the game itself.
  fetch(`${import.meta.env.BASE_URL}CREDITS.txt`).then(r => r.text())
    .then(text => { menu.querySelector('#pause-credits').textContent = text }, () => {})

  const render = () => {
    value('graphics').textContent = new URLSearchParams(location.search).get('quality') === 'base' ? 'Base' : 'Cinema'
    value('panels').textContent = document.body.classList.contains('solid-panels') ? 'Solid' : 'Glass'
  }
  const open = () => {
    if (document.querySelector('dialog[open]')) return
    render()
    for (const d of menu.querySelectorAll('details')) d.open = false
    menu.showModal()
  }

  trigger.addEventListener('click', open)
  menu.addEventListener('click', e => {
    const act = e.target.closest('[data-act]')?.dataset.act
    if (!act) return
    if (act !== 'KeyT') menu.close() // T is safe while paused; G and P need the game unpaused
    if (act !== 'resume') tap(act)
  })
  // Capture phase: runs before the game's own window listeners.
  addEventListener('keydown', e => {
    if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return
    // A real P while paused closes the menu, then the phone opens as usual.
    if (e.code === 'KeyP' && menu.open) return menu.close()
    if (e.key !== 'Escape') return
    if (menu.open) { e.preventDefault(); menu.close() }
    else if (!document.querySelector('dialog[open]')) { e.preventDefault(); open() } // otherwise Escape belongs to that dialog
  }, true)
  new MutationObserver(render).observe(document.body, { attributeFilter: ['class'] })

  return function isPaused() { return menu.open }
}
