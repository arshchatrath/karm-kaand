/** Shows a set of reply buttons with none of them picked. The down and up arrows or Tab move onto one; the mouse works as usual. */
export function offerChoices(container) {
  container.tabIndex = -1 // it can hold the keyboard, so the arrows work before anything is picked
  container.onkeydown = event => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[event.code]
    if (!step) return
    const buttons = [...container.querySelectorAll('button')]
    if (!buttons.length) return
    event.preventDefault()
    event.stopPropagation()
    const now = buttons.indexOf(document.activeElement)
    buttons[now < 0 ? step > 0 ? 0 : buttons.length - 1 : (now + step + buttons.length) % buttons.length].focus()
  }
  container.focus({ preventScroll: true })
}
