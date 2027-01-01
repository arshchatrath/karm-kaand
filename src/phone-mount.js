import { createPhoneFrame } from './phone-frame.js'
import style from './phone-frame.css?inline'

/** Kabir's phone over a film scene. It lives in a shadow root, so the scene's own button and text styles cannot reach it. */
export function mountPhone(parent, options) {
  const host = document.createElement('div'), sheet = document.createElement('style'), room = document.createElement('div')
  host.className = 'phone-host'
  host.style.cssText = 'all:initial;position:absolute;inset:0;pointer-events:none;z-index:1'
  room.style.cssText = 'position:absolute;inset:0'
  sheet.textContent = style
  host.attachShadow({ mode: 'open' }).append(sheet, room)
  parent.append(host)
  const phone = createPhoneFrame(room, options)
  return { ...phone, dispose() { phone.dispose(); host.remove() } }
}
