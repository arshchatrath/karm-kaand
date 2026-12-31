const soundButton = document.querySelector('#sound');
const sounds = Object.fromEntries(
  Object.entries({ click: .24, stamp: .30, slide: .34 }).map(([name, volume]) => {
    const audio = new Audio();
    audio.preload = 'none';
    audio.src = 'assets/' + name + '.ogg';
    audio.volume = volume;
    return [name, audio];
  })
);
let soundOn = false;
let audioContext;

function synthesize(name) {
  if (!soundOn || !audioContext) return;
  const now = audioContext.currentTime;
  const oscillator = audioContext.createOscillator();
  const gain = audioContext.createGain();
  const duration = name === 'click' ? .075 : name === 'stamp' ? .68 : .32;
  oscillator.type = name === 'slide' ? 'triangle' : 'sine';
  oscillator.frequency.setValueAtTime({stamp: 122, slide: 98, click: 310}[name], now);
  oscillator.frequency.exponentialRampToValueAtTime({stamp: 43, slide: 64, click: 145}[name], now + duration);
  gain.gain.setValueAtTime(.13, now);
  gain.gain.exponentialRampToValueAtTime(.001, now + duration);
  oscillator.connect(gain).connect(audioContext.destination);
  oscillator.start(now);
  oscillator.stop(now + duration);
}

function play(name) {
  if (!soundOn) return;
  const sample = sounds[name];
  if (name !== 'click') synthesize(name);
  sample.currentTime = 0;
  sample.play().catch(error => {
    if (name === 'click' && error.name !== 'AbortError') synthesize(name);
  });
}

soundButton.hidden = false;
soundButton.addEventListener('click', () => {
  soundOn = !soundOn;
  soundButton.setAttribute('aria-pressed', String(soundOn));
  soundButton.querySelector('span').textContent = soundOn ? 'Sound on' : 'Sound off';
  if (soundOn) {
    const AudioEngine = window.AudioContext || window.webkitAudioContext;
    if (AudioEngine) {
      try {
        audioContext ||= new AudioEngine();
        audioContext.resume().catch(() => {});
      } catch {
        audioContext = null;
      }
    }
    play('click');
  } else {
    Object.values(sounds).forEach(sample => sample.pause());
    audioContext?.suspend().catch(() => {});
  }
});

const choices = document.querySelector('#choices');
const replies = {
  truth: '“Yaar, 180 mein se 38. Mood off hai.” Manu offers to go through Kabir’s mistakes over chai.',
  lie: '“Mock mast gaya, bhai. Around 142.” Manu asks Kabir to teach him Rotation.'
};
choices.hidden = false;
choices.addEventListener('click', event => {
  const decision = event.target.closest('[data-answer]');
  if (!decision) return;
  for (const button of choices.querySelectorAll('button')) {
    button.setAttribute('aria-pressed', String(button === decision));
  }
  document.querySelector('#reply').textContent = replies[decision.dataset.answer];
  const docket = choices.closest('.docket');
  docket.classList.remove('stamped');
  requestAnimationFrame(() => requestAnimationFrame(() => docket.classList.add('stamped')));
  play('stamp');
});

const gallery = [...document.querySelectorAll('.shot')];
const dialog = document.querySelector('#lightbox');
const shotImage = document.querySelector('#shot-image');
let activeShot = 0;
let opener;

function showShot(index) {
  activeShot = (index + gallery.length) % gallery.length;
  const shot = gallery[activeShot];
  shotImage.src = shot.href;
  shotImage.alt = shot.querySelector('img').alt;
  document.querySelector('#shot-name').textContent = shot.querySelector('b').textContent;
  document.querySelector('#shot-note').textContent = shot.dataset.note;
  document.querySelector('#shot-count').textContent = (activeShot + 1) + ' / ' + gallery.length;
  play('slide');
}

if (typeof dialog.showModal === 'function') {
  gallery.forEach((shot, index) => {
    shot.setAttribute('aria-haspopup', 'dialog');
    shot.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      opener = shot;
      hideCursor();
      showShot(index);
      dialog.showModal();
    });
  });
  document.querySelector('#close-shot').addEventListener('click', () => dialog.close());
  let touch = null;
  dialog.addEventListener('touchstart', event => { touch = event.touches.length === 1 ? event.touches[0] : null; }, { passive: true });
  dialog.addEventListener('touchend', event => {
    if (!touch) return;
    const across = event.changedTouches[0].clientX - touch.clientX, down = event.changedTouches[0].clientY - touch.clientY;
    touch = null;
    if (Math.abs(across) > 50 && Math.abs(across) > Math.abs(down) * 1.5) showShot(activeShot + (across < 0 ? 1 : -1));
  });
  document.querySelector('#previous').addEventListener('click', () => showShot(activeShot - 1));
  document.querySelector('#next').addEventListener('click', () => showShot(activeShot + 1));
  dialog.addEventListener('close', () => opener?.focus({ preventScroll: true }));
  dialog.addEventListener('click', event => {
    if (event.target !== dialog) return;
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
  });
  dialog.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      showShot(activeShot + (event.key === 'ArrowLeft' ? -1 : 1));
    }
  });
}

document.addEventListener('click', event => {
  if (event.target.closest('a[href^="#"]:not(.skip)')) play('click');
});

// Smooth scrolling is slow to catch up with the Tab key, so a control off screen or under the bar is brought straight into view.
document.addEventListener('focusin', ({ target }) => {
  if (!target.matches(':focus-visible') || target.closest('.beat, .topbar, .skip, dialog')) return;
  const box = target.getBoundingClientRect(), bar = document.querySelector('.topbar').offsetHeight;
  if (box.top < bar || box.bottom > innerHeight) target.scrollIntoView({ behavior: 'instant', block: 'center' });
});

const reel = document.querySelector('#reel');
const reelButton = document.querySelector('#open-reel');
const reelImage = reel.querySelector('img');
const reelCaption = document.querySelector('#reel-caption');
const reelLine = document.querySelector('#reel-line');
const reelToggle = document.querySelector('#reel-toggle');
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const frames = [
  { image: 'reel-classroom.webp', caption: 'Margin Coaching Centre', line: 'The mock result is out. 38 out of 180.' },
  { image: 'first-date.webp', caption: 'Chai Point / 5 PM', line: 'A first date and a classroom they already share.' },
  { image: 'reel-house.webp', caption: 'Ira’s house', line: 'An invitation to compare mock papers.' },
  { image: 'reel-site.webp', caption: 'The unfinished building', line: 'Everybody has a price.' },
  { image: 'office.webp', caption: 'The exam office', line: 'One paper could change everything.' },
  { image: 'reel-basti-night.webp', caption: 'Kabir’s room / late night', line: 'Tomorrow, the exam starts on time.' }
];
let frame = 0;
let reelTimer;
let reelPlaying = false;

function stopReel() {
  clearInterval(reelTimer);
  reelPlaying = false;
  reelToggle.textContent = 'Play';
}

function showFrame() {
  const current = frames[frame];
  reelImage.src = 'assets/' + current.image;
  reelCaption.textContent = current.caption + ' / ' + (frame + 1) + ' of ' + frames.length;
  reelLine.textContent = current.line;
  reelImage.classList.remove('cut');
  requestAnimationFrame(() => requestAnimationFrame(() => reelImage.classList.add('cut')));
}

function nextFrame() {
  frame = (frame + 1) % frames.length;
  showFrame();
  play('slide');
  if (frame === frames.length - 1) stopReel();
}

function startReel() {
  if (frame === frames.length - 1) {
    frame = 0;
    showFrame();
  }
  reelPlaying = true;
  reelToggle.textContent = 'Pause';
  reelTimer = setInterval(nextFrame, 3200);
}

if (typeof reel.showModal === 'function') {
  reelButton.hidden = false;
  reelButton.addEventListener('click', () => {
    hideCursor();
    frame = 0;
    showFrame();
    reel.showModal();
    play('slide');
    if (!motion.matches) startReel();
    else stopReel();
  });
  document.querySelector('#reel-close').addEventListener('click', () => reel.close());
  document.querySelector('#reel-next').addEventListener('click', () => {
    stopReel();
    nextFrame();
  });
  reelToggle.addEventListener('click', () => {
    if (reelPlaying) stopReel();
    else startReel();
  });
  reel.addEventListener('close', () => {
    stopReel();
    reelButton.focus({ preventScroll: true });
  });
  motion.addEventListener?.('change', event => {
    if (event.matches) stopReel();
  });
}

const cursor = document.querySelector('.cursor');
const root = document.documentElement;
const cursorQuery = matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)');
let cursorFrame = 0;
let pointer;
function hideCursor() {
  cancelAnimationFrame(cursorFrame);
  cursorFrame = 0;
  root.classList.remove('cursor-on');
  cursor.classList.remove('pressed');
}
// A named pointer, as if the cast were on the page too: the arrow stays under the hand, the name tag swings after it.
const tag = cursor.querySelector('b');
const people = { story: 'Manu', bench: 'Ira', office: 'Guard' };
const swing = { x: 0, y: 0, vx: 0, vy: 0 };
let cursorTime = 0;
function name() {
  const under = document.elementFromPoint(pointer.clientX, pointer.clientY);
  const who = root.classList.contains('booting') ? 'Guest' : people[under?.closest('section')?.id] ?? 'Kabir';
  if (tag.textContent !== who) cursor.dataset.who = tag.textContent = who;
  cursor.classList.toggle('hot', Boolean(under?.closest('a, button')));
}
function moveCursor(now) {
  const { clientX: x, clientY: y } = pointer;
  // The tag flips to the other side where it would leave the window.
  const goalX = x + 16 + tag.offsetWidth * 1.12 > innerWidth ? x - tag.offsetWidth - 8 : x + 16;
  const goalY = y + 50 > innerHeight ? y - 34 : y + 20;
  let left = Math.min(.05, (now - cursorTime) / 1000);
  cursorTime = now;
  for (; left > 0; left -= .008) {
    const dt = Math.min(.008, left);
    swing.vx += ((goalX - swing.x) * 420 - swing.vx * 30) * dt;
    swing.vy += ((goalY - swing.y) * 420 - swing.vy * 30) * dt;
    swing.x += swing.vx * dt;
    swing.y += swing.vy * dt;
  }
  cursor.style.transform = `translate3d(${x}px,${y}px,0)`;
  cursor.style.setProperty('--lean', Math.max(-14, Math.min(14, swing.vx / 90)).toFixed(1) + 'deg');
  tag.style.transform = `translate(${(swing.x - x).toFixed(1)}px,${(swing.y - y).toFixed(1)}px)`;
  const still = Math.hypot(swing.vx, swing.vy) < 4 && Math.hypot(goalX - swing.x, goalY - swing.y) < .4;
  cursorFrame = still ? 0 : requestAnimationFrame(moveCursor);
}
document.addEventListener('pointermove', event => {
  if (event.pointerType !== 'mouse' || !cursorQuery.matches) return;
  if (document.querySelector('dialog[open]')) return hideCursor(); // dialogs sit above the page, so the normal pointer returns
  pointer = event;
  if (!root.classList.contains('cursor-on')) {
    root.classList.add('cursor-on');
    Object.assign(swing, { x: event.clientX + 16, y: event.clientY + 20, vx: 0, vy: 0 });
  }
  name();
  if (!cursorFrame) { cursorTime = performance.now(); cursorFrame = requestAnimationFrame(moveCursor); }
}, { passive: true });
window.addEventListener('scroll', () => { if (root.classList.contains('cursor-on')) name(); }, { passive: true });
document.addEventListener('pointerdown', () => cursor.classList.add('pressed'));
window.addEventListener('pointerup', () => cursor.classList.remove('pressed'));
window.addEventListener('pointercancel', hideCursor);
root.addEventListener('pointerleave', hideCursor);
window.addEventListener('blur', hideCursor);
document.addEventListener('keydown', hideCursor);
cursorQuery.addEventListener?.('change', hideCursor);

// The game sits on this same address, so its saves can be seen from here.
try {
  if (JSON.parse(localStorage.getItem('karm-kaand:checkpoints'))?.entries?.length) {
    for (const label of document.querySelectorAll('[data-play] span')) label.textContent = 'Continue game';
  }
} catch { /* No storage: the button keeps saying Play now. */ }
