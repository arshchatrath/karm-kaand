// Liquid glass (glass.css) for every box that floats over the game. To give a new box the look, add it to GLASS.
// Boxes made later (menus, the date's dialogue box) get the class as soon as they enter the page.

/** [selector, variant]. 'pane' is a tall side panel. */
export const GLASS = [
  ['#story-prompt'], ['#story-toast'], ['#door-prompt'],
  ['#pause-trigger'], ['#city-guide-trigger'],
  ['#pause-menu', 'pane'], ['#ride-menu', 'pane'], ['#cast-menu', 'pane'],
  ['#ira-meet section'], ['#ira-meet .date-shak']
]

const live = new Set()

/** Puts the class on every listed box under root that does not have it yet. */
export function glaze(root = document) {
  for (const [selector, variant] of GLASS) {
    for (const box of root.querySelectorAll(selector)) {
      if (live.has(box)) continue
      box.classList.add('glass')
      if (variant) box.dataset.glass = variant
      live.add(box)
    }
  }
}

// Layer 3: the sheen follows the pointer across a box.
function follow(event) {
  const box = event.target instanceof Element && event.target.closest('.glass')
  if (!box) return
  const { left, top, width, height } = box.getBoundingClientRect()
  if (!width || !height) return
  box.style.setProperty('--gx', ((event.clientX - left) / width * 100).toFixed(1) + '%')
  box.style.setProperty('--gy', ((event.clientY - top) / height * 100).toFixed(1) + '%')
}

// Layer 2: the caustics drift. Twice a second is enough; the stylesheet eases between steps.
function drift() {
  // Two slow waves out of step, so the light wanders rather than swinging back and forth.
  const t = performance.now() / 1000
  const flow = (18 + 18 * Math.sin(t / 1.3)).toFixed(1) + '%', swell = (12 * Math.sin(t / 1.9 + 1)).toFixed(1) + '%'
  for (const box of live) {
    if (!box.isConnected) live.delete(box)
    else if (box.checkVisibility?.() ?? true) {
      box.style.setProperty('--flow', flow)
      box.style.setProperty('--swell', swell)
    }
  }
}

if (typeof document !== 'undefined') {
  glaze()
  new MutationObserver(() => glaze()).observe(document.documentElement, { childList: true, subtree: true })
  addEventListener('pointermove', follow, { passive: true })
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) setInterval(drift, 500)
}
