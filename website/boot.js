// Loading screen: a low-pixel records terminal copies the paper while the walk loads, then crashes and falls away.
// Everything is drawn from the letters below, so there is nothing to download first.
(() => {
  const box = document.querySelector('#boot');
  const quiet = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (quiet || !('createImageBitmap' in window) || location.protocol === 'file:') return; // walk.js stays still in these cases too

  // 5 x 7 letters from space to Z. Each pair of hex digits is one column, top pixel first.
  const LETTERS = '0000000000|00005F0000|0007000700|147F147F14|242A7F2A12|2313086462|3649562050|0008070300|001C224100|0041221C00|2A1C7F1C2A|08083E0808|0080703000|0808080808|0000606000|2010080402|3E5149453E|00427F4000|7249494946|2141494D33|1814127F10|2745454539|3C4A494931|4121110907|3649494936|464949291E|0000140000|0040340000|0008142241|1414141414|0041221408|0201590906|3E415D594E|7C1211127C|7F49494936|3E41414122|7F4141413E|7F49494941|7F09090901|3E41415173|7F0808087F|00417F4100|2040413F01|7F08142241|7F40404040|7F021C027F|7F0408107F|3E4141413E|7F09090906|3E4151215E|7F09192946|2649494932|03017F0103|3F4040403F|1F2040201F|3F4038403F|6314081463|0304780403|6159494D43'
    .split('|').map(hex => hex.match(/../g).map(pair => parseInt(pair, 16)));
  const colour = (r, g, b) => 0xff000000 | b << 16 | g << 8 | r;
  const BLACK = colour(9, 14, 10), GREEN = colour(126, 214, 134), DIM = colour(52, 104, 62), RUST = colour(250, 128, 92), CREAM = colour(244, 226, 189);
  const INTRO = ['SANJEEVANI EXAM OFFICE', 'RECORDS TERMINAL 04', '', 'LOGIN: GUEST', 'PASSWORD: ********', 'ACCESS GRANTED', '', '> COPY FINAL PAPER'];
  const PAGES = 24, CRASH = 2400, LONGEST = 25000;

  const canvas = box.querySelector('canvas'), paint = canvas.getContext('2d');
  const began = performance.now();
  let image, dots, w, h, share = 0, shown = 0, crashed = 0, last = 0, seed = 7, over = false;
  const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;

  let shortest = 2200;
  try {
    if (sessionStorage.getItem('kk-boot')) shortest = 700; // already seen on this visit
    sessionStorage.setItem('kk-boot', '1');
  } catch { /* Storage may be blocked. */ }

  function size() {
    const pixel = innerWidth < 600 ? 2 : Math.max(3, Math.round(innerWidth / 380));
    w = canvas.width = Math.ceil(innerWidth / pixel);
    h = canvas.height = Math.ceil(innerHeight / pixel);
    canvas.style.width = w * pixel + 'px';
    canvas.style.height = h * pixel + 'px';
    image = paint.createImageData(w, h);
    dots = new Uint32Array(image.data.buffer);
  }

  function block(x, y, wide, high, ink) {
    for (let j = Math.max(0, y); j < Math.min(h, y + high); j++)
      dots.fill(ink, j * w + Math.max(0, x), j * w + Math.max(0, Math.min(w, x + wide)));
  }
  function write(words, x, y, ink, big = 1) {
    for (const letter of words) {
      (LETTERS[letter.charCodeAt(0) - 32] ?? LETTERS[0]).forEach((column, i) => {
        for (let bit = 0; bit < 8; bit++) if (column >> bit & 1) block(x + i * big, y + bit * big, big, big, ink);
      });
      x += 6 * big;
    }
  }

  function terminal(now) {
    dots.fill(BLACK);
    const row = 11, left = Math.max(8, Math.round(w * .07)), rows = Math.floor((h - 24) / row);
    const lines = [];
    let typed = Math.floor((now - began) / (shortest > 1000 ? 11 : 3));
    for (const line of INTRO) {
      if (typed <= 0) break;
      lines.push([line.slice(0, typed), line.startsWith('ACCESS') ? CREAM : GREEN]);
      typed -= line.length + 3;
    }
    if (typed > 0) {
      const done = Math.floor(shown * PAGES);
      for (let page = 1; page <= done; page++) lines.push([`PAGE ${String(page).padStart(2, '0')} OF ${PAGES} ... OK`, DIM]);
      const full = Math.round(shown * 14);
      lines.push([`[${'#'.repeat(full)}${'.'.repeat(14 - full)}] ${Math.floor(shown * 100)}%`, GREEN]);
    }
    lines.slice(-rows).forEach(([words, ink], i) => write(words, left, 14 + i * row, ink));
    const end = Math.min(lines.length, rows) - 1, tail = lines.at(-1)?.[0].length ?? 0;
    if (Math.floor(now / 480) % 2) block(left + tail * 6 + 2, 14 + end * row, 5, 7, GREEN);
  }

  // The two stars are a bleeped word. Browsers keep a page silent until the visitor has touched it, so this may stay unheard.
  let sound;
  function listen() {
    try { sound ??= new AudioContext(); return sound.resume(); } catch { return new Promise(() => {}); }
  }
  function beep() {
    const asked = performance.now();
    listen().then(() => {
      if (over || performance.now() - asked > 250) return;
      const tone = sound.createOscillator(), level = sound.createGain(), start = sound.currentTime;
      tone.frequency.value = 1000;
      level.gain.setValueAtTime(0, start);
      level.gain.linearRampToValueAtTime(.07, start + .01);
      level.gain.setValueAtTime(.07, start + .42);
      level.gain.linearRampToValueAtTime(0, start + .45);
      tone.connect(level).connect(sound.destination);
      tone.start(start);
      tone.stop(start + .46);
      box.dataset.beeped = '';
    }, () => {});
  }

  let beeped = false;
  function crash(t) {
    // Rows slip sideways and rubbish spreads. Nothing flashes: each change stays put.
    seed = 41;
    const spread = Math.min(1, t / .45);
    for (let y = 0; y < h; y += 4) {
      const slip = random() < spread * .7 ? Math.round((random() - .5) * w * .5 * spread) : 0;
      if (slip) for (let j = y; j < Math.min(h, y + 4); j++) {
        const line = dots.slice(j * w, j * w + w);
        for (let x = 0; x < w; x++) dots[j * w + x] = line[(x + slip + w) % w];
      }
    }
    for (let i = 0, count = spread * w * h / 260; i < count; i++) {
      const x = Math.floor(random() * w), y = Math.floor(random() * h), kind = random();
      if (kind < .5) write(String.fromCharCode(33 + Math.floor(random() * 57)), x, y, kind < .06 ? RUST : DIM);
      else block(x, y, Math.ceil(random() * 22), 2, kind > .94 ? GREEN : BLACK);
    }
    if (t > .2) {
      if (!beeped) { beeped = true; beep(); }
      const words = '** KAAND HOGYA', big = Math.max(1, Math.floor(w * .86 / (words.length * 6))), wide = words.length * 6 * big;
      const x = Math.round((w - wide) / 2), y = Math.round(h / 2 - 4 * big);
      block(0, y - 5 * big, w, 17 * big, BLACK);
      write(t > .39 ? words : '**', x, y, RUST, big);
    }
    if (t > .68) {
      // Tiles drop out from the bottom up and leave the page behind them.
      const gone = (t - .68) / .32, tile = 10;
      seed = 97;
      for (let y = 0; y < h; y += tile) for (let x = 0; x < w; x += tile)
        if (random() * .55 + (1 - y / h) * .45 < gone * 1.02) block(x, y, tile, tile, 0);
    }
  }

  function close() {
    if (over) return;
    over = true;
    removeEventListener('keydown', keys, true);
    removeEventListener('resize', size);
    document.documentElement.classList.remove('booting');
    removeEventListener('pointerdown', listen);
    box.remove();
    sound?.close();
  }
  function keys(event) {
    if (event.key === 'Escape') close();
    if (event.key === 'Tab') { event.preventDefault(); box.querySelector('button').focus(); } // the page behind is not ready
  }

  function step(now) {
    if (over) return;
    requestAnimationFrame(step);
    if (now - last < 48) return; // about 20 pictures a second suits the machine
    last = now;
    const pace = Math.min(1, (now - began) / shortest);
    shown = Math.max(shown, Math.min(share, pace));
    if (!crashed && (shown >= 1 || now - began > LONGEST)) crashed = now;
    terminal(now);
    if (crashed) {
      const t = (now - crashed) / CRASH;
      if (t >= 1) return close();
      crash(t);
      if (t > .68) box.classList.add('falling');
    }
    paint.putImageData(image, 0, 0);
  }

  window.boot = { progress(value) { share = Math.max(share, Math.min(1, value)); } };
  document.documentElement.classList.add('booting');
  box.hidden = false;
  size();
  addEventListener('resize', size);
  addEventListener('keydown', keys, true);
  addEventListener('pointerdown', listen);
  box.querySelector('button').addEventListener('click', close);
  requestAnimationFrame(step);
  setTimeout(close, LONGEST + CRASH + 1500); // whatever goes wrong, the page opens
})();
