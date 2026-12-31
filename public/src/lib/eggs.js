/**
 * Eggs + motion polish (Design 4/4).
 *
 * 1. Konami code (↑↑↓↓←→←→BA) anywhere -> CRT takeover: scanline
 *    flicker overlay, pixel-font swap, WebAudio jingle (visual caption
 *    fallback), 10 seconds, clean restore.
 * 2. Triple-click (or triple-press) the doodle asterisk on the blog
 *    index -> paint-splatter burst + drip down the page (~3s, fixed
 *    overlay — no layout shift).
 * 3. Click the brand logo 5x -> wiggle + toast "hand-built with Astro".
 * 4. Hover the nav brand -> a single paint drip (pure CSS in global.css).
 *
 * Vanilla JS + Astro only, no animation libraries, no image assets.
 * Re-runs after View Transition swaps via astro:page-load.
 */

/* ---------- Konami ---------- */

const KONAMI = [
  'ArrowUp',
  'ArrowUp',
  'ArrowDown',
  'ArrowDown',
  'ArrowLeft',
  'ArrowRight',
  'ArrowLeft',
  'ArrowRight',
  'b',
  'a',
];

function konamiMatch(key) {
  const k = key.toLowerCase();
  for (let i = 0; i < KONAMI.length; i++) {
    const want = KONAMI[i];
    const got = want === 'b' || want === 'a' ? k : key;
    if (want === 'ArrowUp' || want === 'ArrowDown' || want === 'ArrowLeft' || want === 'ArrowRight') {
      if (got !== want) return false;
    } else if (got !== want) {
      return false;
    }
  }
  return true;
}

/* Simple incremental matcher: track progress, reset on mismatch. */
function makeKonamiMatcher() {
  let idx = 0;
  return function feed(key) {
    const lower = key.length === 1 ? key.toLowerCase() : key;
    const want = KONAMI[idx];
    let hit = false;
    if (want === 'b' || want === 'a') {
      hit = lower === want;
    } else {
      hit = key === want;
    }
    if (hit) {
      idx += 1;
      if (idx === KONAMI.length) {
        idx = 0;
        return true;
      }
      return false;
    }
    /* Miss: restart — but a correct first letter may start the new run. */
    idx = 0;
    if ((want === 'b' || want === 'a' ? lower : key) === 'a' || (want === 'b' || want === 'a' ? lower : key) === 'b') {
      /* fall through */
    }
    return false;
  };
}

/* ---------- WebAudio jingle ---------- */

function jingle() {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return false;
    const ctx = new Ctx();
    const notes = [
      [523.25, 0.0],
      [659.25, 0.14],
      [783.99, 0.28],
      [1046.5, 0.42],
    ];
    const master = ctx.createGain();
    master.gain.value = 0.18;
    master.connect(ctx.destination);
    for (const [freq, at] of notes) {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = 'square';
      osc.frequency.value = freq;
      const t = ctx.currentTime + at;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(1, t + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.16);
      osc.connect(g);
      g.connect(master);
      osc.start(t);
      osc.stop(t + 0.2);
    }
    setTimeout(() => ctx.close().catch(() => {}), 1400);
    return true;
  } catch (e) {
    return false;
  }
}

/* ---------- CRT takeover ---------- */

let takeoverTimer = null;
let takeoverActive = false;

function ensurePixelFont() {
  if (document.getElementById('eggs-pixel-font')) return;
  const link = document.createElement('link');
  link.id = 'eggs-pixel-font';
  link.rel = 'stylesheet';
  link.href =
    'https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap';
  document.head.appendChild(link);
}

function crtTakeover() {
  if (takeoverActive) return;
  takeoverActive = true;
  ensurePixelFont();

  const overlay = document.createElement('div');
  overlay.className = 'crt-takeover';
  overlay.setAttribute('aria-hidden', 'true');
  const caption = document.createElement('span');
  caption.className = 'crt-takeover-caption';
  caption.textContent = '♩ crt mode';
  overlay.appendChild(caption);
  document.body.appendChild(overlay);
  document.documentElement.classList.add('crt-takeover');

  const audio = jingle();
  if (!audio) caption.textContent = '♩ crt mode (silent)';

  takeoverTimer = setTimeout(() => {
    overlay.remove();
    document.documentElement.classList.remove('crt-takeover');
    takeoverActive = false;
  }, 10000);
}

/* ---------- Splatter burst ---------- */

const SPLAT_SVG =
  '<svg viewBox="0 0 100 100" width="100%" height="100%" aria-hidden="true" focusable="false">' +
  '<g fill="currentColor">' +
  '<circle cx="50" cy="50" r="16"/>' +
  '<circle cx="24" cy="30" r="6"/><circle cx="78" cy="26" r="5"/>' +
  '<circle cx="84" cy="62" r="7"/><circle cx="30" cy="76" r="5"/>' +
  '<circle cx="12" cy="52" r="3.5"/><circle cx="62" cy="88" r="4"/>' +
  '<circle cx="70" cy="12" r="3"/><circle cx="44" cy="8" r="2.5"/>' +
  '</g></svg>';

function splatterBurst() {
  const layer = document.createElement('div');
  layer.className = 'splat-layer';
  layer.setAttribute('aria-hidden', 'true');

  const hues = ['var(--terracotta)', 'var(--sage)', '#5b7fa6', 'var(--ochre)', '#7a5b8e'];
  const spots = [
    { left: '12%', top: '10%', size: 90, hue: 0, delay: 0 },
    { left: '46%', top: '4%', size: 70, hue: 1, delay: 0.25 },
    { left: '74%', top: '14%', size: 110, hue: 2, delay: 0.5 },
    { left: '26%', top: '26%', size: 60, hue: 3, delay: 0.75 },
    { left: '60%', top: '32%', size: 80, hue: 4, delay: 1.0 },
  ];

  for (const s of spots) {
    const blob = document.createElement('span');
    blob.className = 'splat-blob';
    blob.style.left = s.left;
    blob.style.top = s.top;
    blob.style.width = s.size + 'px';
    blob.style.height = s.size + 'px';
    blob.style.color = hues[s.hue];
    blob.style.animationDelay = s.delay + 's';
    blob.innerHTML = SPLAT_SVG;
    layer.appendChild(blob);

    /* A drip falls from each blob */
    const drip = document.createElement('span');
    drip.className = 'splat-drip';
    drip.style.left = s.left;
    drip.style.top = s.top;
    drip.style.animationDelay = s.delay + 0.3 + 's';
    drip.style.background = hues[s.hue];
    layer.appendChild(drip);
  }

  document.body.appendChild(layer);
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  setTimeout(() => layer.remove(), reduce ? 1200 : 3400);
}

/* ---------- Toast ---------- */

function showToast(text) {
  let toast = document.getElementById('egg-toast');
  if (!toast) {
    toast = document.createElement('div');
    toast.id = 'egg-toast';
    toast.setAttribute('role', 'status');
    toast.setAttribute('aria-live', 'polite');
    document.body.appendChild(toast);
  }
  toast.textContent = text;
  toast.classList.add('show');
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => toast.classList.remove('show'), 2600);
}

/* ---------- Brand logo 5x ---------- */

/* Delegation on document so the counter survives View Transition swaps
   (a VT swap replaces <main>; the header brand is re-created). Every
   counted click preventDefaults so the first of five fast clicks doesn't
   navigate away — the counter resets after 1.6s idle, and the next click
   then navigates normally. */
function brandEgg() {
  if (document.documentElement.dataset.eggBrand) return;
  document.documentElement.dataset.eggBrand = '1';
  let count = 0;
  let resetTimer = null;
  /* Capture phase so this runs before Astro's View Transition click
     handler (also on document): preventDefault() here stops VT from
     navigating on the first of five fast clicks. */
  document.addEventListener(
    'click',
    (e) => {
      const brand =
        e.target instanceof Element
          ? e.target.closest('.site-header .brand')
          : null;
      if (!brand) return;
      count += 1;
      e.preventDefault();
      clearTimeout(resetTimer);
      resetTimer = setTimeout(() => {
        count = 0;
      }, 1600);
      if (count >= 5) {
        count = 0;
        brand.classList.remove('wiggle');
        void brand.offsetWidth; /* restart animation */
        brand.classList.add('wiggle');
        showToast('hand-built with Astro ✎');
      }
    },
    true
  );
}

/* ---------- Doodle asterisk triple ---------- */

function asteriskEgg() {
  const star = document.querySelector('.doodle-star');
  if (!star || star.dataset.eggBound) return;
  star.dataset.eggBound = '1';
  /* Keyboard accessibility: the span becomes a button-ish target. */
  if (!star.hasAttribute('role')) {
    star.setAttribute('role', 'button');
    star.tabIndex = 0;
    star.setAttribute(
      'aria-label',
      'Doodle asterisk — triple-click or press three times for a paint splatter'
    );
  }
  let hits = 0;
  let resetTimer = null;
  const bump = () => {
    hits += 1;
    clearTimeout(resetTimer);
    resetTimer = setTimeout(() => {
      hits = 0;
    }, 1400);
    if (hits >= 3) {
      hits = 0;
      splatterBurst();
    }
  };
  star.addEventListener('click', bump);
  star.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      bump();
    }
  });
}

/* ---------- Squiggle hover-draw ---------- */

/* Inline SVG squiggles get their path drawn on hover via stroke-dashoffset.
   Static (fully drawn) under prefers-reduced-motion — handled in CSS. */
function squiggleDraw() {
  const squiggles = document.querySelectorAll('.squiggle-path');
  squiggles.forEach((path) => {
    const len = path.getTotalLength ? path.getTotalLength() : 220;
    path.style.setProperty('--squiggle-len', String(Math.ceil(len)));
  });
}

/* ---------- init ---------- */

export function initEggs() {
  /* Konami listener binds once on <html> (survives VT swaps; the feed
     closure must not be re-created per page-load). */
  if (!document.documentElement.dataset.eggKonami) {
    document.documentElement.dataset.eggKonami = '1';
    const feed = makeKonamiMatcher();
    document.addEventListener('keydown', (e) => {
      if (feed(e.key)) crtTakeover();
    });
  }
  brandEgg();
  asteriskEgg();
  squiggleDraw();
}