// Scrolling walks a camera through frames photographed in the game. Without it the beats are plain stacked sections.
(() => {
  const walk = document.querySelector('#walk');
  const canvas = walk.querySelector('canvas');
  const paint = canvas.getContext('2d', { alpha: false });
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  if (!paint || still.matches || !('createImageBitmap' in window) || location.protocol === 'file:') return;

  const blocks = [...walk.querySelectorAll('.beat')];
  const phone = Math.min(screen.width, screen.height) < 600;
  const KEEP = phone ? 8 : 14; // decoded pictures held either side of the camera; the rest stay compressed
  let set, at = 0, goal = 0, running = false, before = 0;

  const portrait = () => canvas.clientWidth / canvas.clientHeight < .9; // not the window: an open keyboard shrinks that
  const place = mark => {
    const [leg, share] = mark.split(':');
    const [first, last] = set.marks[leg];
    return first + (last - first) * share;
  };

  function measure() {
    // Where the reader is, as a frame: each block of the page covers its own stretch of the walk.
    const view = innerHeight;
    let shade = 0;
    goal = 0;
    blocks.forEach((block, i) => {
      const box = block.getBoundingClientRect();
      const length = i === blocks.length - 1 ? box.height - view : box.height;
      if (box.top <= 0) goal = place(block.dataset.from) + (place(block.dataset.to) - place(block.dataset.from)) * Math.min(1, -box.top / length);
      const words = block.firstElementChild;
      if (!words) return;
      const seen = Math.max(0, Math.min(1, 1.35 - box.top / view * 2.2, i === blocks.length - 1 ? 1 : box.bottom / view * 2.2 - .87));
      words.style.opacity = seen.toFixed(3);
      shade = Math.max(shade, seen);
    });
    canvas.parentElement.style.setProperty('--shade', shade.toFixed(3));
    if (!running) { running = true; before = performance.now(); requestAnimationFrame(step); }
  }

  function nearest(list, index) {
    for (let d = 0; d < set.count; d++) {
      if (list[index - d]) return index - d;
      if (list[index + d]) return index + d;
    }
    return -1;
  }

  function decode(index) {
    const { files, pictures } = set, mine = set;
    if (!files[index] || pictures[index] || mine.busy.has(index)) return;
    mine.busy.add(index);
    createImageBitmap(files[index]).then(picture => {
      mine.busy.delete(index);
      if (mine !== set || Math.abs(index - at) > KEEP * 2) return picture.close();
      pictures[index] = picture;
      draw();
    }, () => { mine.busy.delete(index); files[index] = null; });
  }

  let shown = null;
  function draw() {
    const index = nearest(set.pictures, Math.round(at));
    if (index < 0) return;
    const picture = set.pictures[index];
    if (picture === shown) return;
    shown = picture;
    const { width: w, height: h } = canvas, scale = Math.max(w / picture.width, h / picture.height);
    paint.drawImage(picture, (w - picture.width * scale) / 2, (h - picture.height * scale) / 2, picture.width * scale, picture.height * scale);
    canvas.classList.add('ready');
  }

  function step(now) {
    at += (goal - at) * (1 - Math.exp(-(now - before) / 110));
    before = now;
    if (Math.abs(goal - at) < .05) at = goal;
    const middle = Math.round(at), way = Math.sign(goal - at) || 1;
    set.pictures.forEach((picture, i) => {
      if (picture && Math.abs(i - middle) > KEEP && picture !== shown) { picture.close(); delete set.pictures[i]; }
    });
    const near = nearest(set.files, middle);
    if (near >= 0) decode(near);
    for (let d = 1; d <= KEEP / 2; d++) decode(middle + d * way);
    draw();
    running = at !== goal;
    if (running) requestAnimationFrame(step);
  }

  async function load(mine) {
    // A rough walk first, then the frames between.
    const light = navigator.connection?.saveData || /2g|3g/.test(navigator.connection?.effectiveType ?? '');
    const order = [];
    for (const gap of light ? [8, 4] : phone && mine.name === 'wide' ? [16, 8, 4, 2] : [16, 8, 4, 2, 1])
      for (let i = 0; i < mine.count; i += gap) if (!order.includes(i)) order.push(i);
    // The loading screen waits until the walk is smooth: every second frame, or the light set on a slow line. The rest arrive behind it.
    const smooth = light ? order.length : Math.ceil(mine.count / 2);
    let fetched = 0;
    const worker = async () => {
      while (order.length && mine === set) {
        const i = order.shift();
        try {
          const reply = await fetch(`walk/${mine.name}/${String(i).padStart(3, '0')}.webp`);
          if (reply.ok) mine.files[i] = await reply.blob();
        } catch { /* A missing frame is stepped over. */ }
        if (mine === set) window.boot?.progress(++fetched / smooth);
        if (mine === set && Math.abs(i - at) < KEEP) decode(i);
      }
    };
    await Promise.all(Array.from({ length: 6 }, worker));
  }

  function resize() {
    const name = portrait() ? 'tall' : 'wide';
    if (set?.name !== name) {
      set?.pictures.forEach(picture => picture.close());
      set = { name, ...sizes[name], files: [], pictures: [], busy: new Set() };
      shown = null;
      measure();
      at = goal;
      load(set);
    }
    const dense = Math.min(devicePixelRatio || 1, 1.5);
    const w = Math.round(canvas.clientWidth * dense), h = Math.round(canvas.clientHeight * dense);
    if (w !== canvas.width || h !== canvas.height) { canvas.width = w; canvas.height = h; shown = null; draw(); }
    measure();
  }

  let sizes;
  fetch('walk/walk.json').then(reply => reply.json()).then(data => {
    sizes = data;
    document.documentElement.classList.add('walking');
    resize();
    addEventListener('scroll', measure, { passive: true });
    addEventListener('resize', resize);
    // Words out of view are see-through, so tabbing to a control brings its whole beat into place.
    walk.addEventListener('focusin', event => {
      const beat = event.target.closest('.beat');
      if (beat && event.target.matches(':focus-visible') && event.target.closest('.beat-in').style.opacity < 1) beat.scrollIntoView({ behavior: 'instant' });
    });
    // A link straight to a later part was measured before the page grew.
    if (location.hash) document.querySelector(location.hash)?.scrollIntoView();
  }).catch(() => window.boot?.progress(1)); // The still version of the page stands.
})();
