// Stale-page guard: browsers keep each page for ten minutes. If the site has been rebuilt
// since this copy was saved, reload once so the visitor sees the current version.
(() => {
  const meta = document.querySelector('meta[name="build"]');
  if (!meta || location.hostname === 'localhost') return;
  fetch(meta.dataset.url + '?' + Date.now(), { cache: 'no-store' })
    .then((r) => (r.ok ? r.text() : ''))
    .then((latest) => {
      latest = latest.trim();
      if (!/^\d+$/.test(latest) || latest === meta.content) return;
      try {
        if (sessionStorage.getItem('reloaded-for') === latest) return;
        sessionStorage.setItem('reloaded-for', latest);
      } catch (e) { return; }
      location.reload();
    })
    .catch(() => {});
})();

// Light / dark theme toggle (the choice is remembered per browser).
document.querySelector('.theme-toggle')?.addEventListener('click', () => {
  const dark = document.documentElement.dataset.theme !== 'dark';
  if (dark) document.documentElement.dataset.theme = 'dark';
  else delete document.documentElement.dataset.theme;
  try { localStorage.setItem('theme', dark ? 'dark' : 'light'); } catch (e) {}
});

// Home: research directions and recent papers in one carousel (_includes/showcase.html).
// The slides are a scroll-snap strip, so swiping and trackpads work natively; this adds the
// arrows, dots, direction tabs and a slow auto-advance that stops while the visitor is
// pointing at, focused in, or scrolled away from it.
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
document.querySelectorAll('.showcase').forEach((root) => {
  const track = root.querySelector('.slides'), slides = [...track.children];
  const tabs = [...root.querySelectorAll('.dir')], dots = [...root.querySelectorAll('.dot')];
  const play = root.querySelector('.play');
  if (slides.length < 2) return;
  let i = 0, paused = calm, hold = false, seen = true, timer = 0;
  root.classList.add('js');

  const mark = (k) => {
    i = k;
    const theme = slides[k].dataset.theme;
    dots.forEach((d, j) => { if (j === k) d.setAttribute('aria-current', 'true'); else d.removeAttribute('aria-current'); });
    tabs.forEach((t) => t.setAttribute('aria-pressed', String(t.dataset.theme === theme)));
  };
  const go = (k) => {
    k = (k + slides.length) % slides.length;
    track.scrollTo({ left: k * track.clientWidth, behavior: calm ? 'auto' : 'smooth' });
    mark(k);
  };
  const restart = () => {
    clearInterval(timer);
    timer = setInterval(() => { if (!paused && !hold && seen && !document.hidden) go(i + 1); }, 6500);
  };
  const by = (k) => { go(k); restart(); };

  let settle = 0;
  track.addEventListener('scroll', () => {
    clearTimeout(settle);
    settle = setTimeout(() => {
      const k = Math.round(track.scrollLeft / track.clientWidth);
      if (k !== i && slides[k]) mark(k);
    }, 90);
  }, { passive: true });
  root.querySelector('.prev').addEventListener('click', () => by(i - 1));
  root.querySelector('.next').addEventListener('click', () => by(i + 1));
  dots.forEach((d, k) => d.addEventListener('click', () => by(k)));
  tabs.forEach((t) => t.addEventListener('click', () => by(slides.findIndex((s) => s.dataset.theme === t.dataset.theme))));
  track.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight') { e.preventDefault(); by(i + 1); }
    if (e.key === 'ArrowLeft') { e.preventDefault(); by(i - 1); }
  });
  const setPaused = (on) => { paused = on; play.textContent = on ? 'Play' : 'Pause'; };
  play.addEventListener('click', () => { setPaused(!paused); restart(); });
  setPaused(paused);
  root.addEventListener('pointerenter', () => { hold = true; });
  root.addEventListener('pointerleave', () => { hold = false; });
  root.addEventListener('focusin', () => { hold = true; });
  root.addEventListener('focusout', () => { hold = false; });
  if ('IntersectionObserver' in window) new IntersectionObserver((es) => { seen = es[0].isIntersecting; }, { threshold: 0.4 }).observe(root);
  addEventListener('resize', () => track.scrollTo({ left: i * track.clientWidth }));
  mark(0); restart();
});

// Logo: the lab mark in three parts (C, molecule, W). Each part is a solid outline at rest.
// Its dots behave like the idl.uw.edu mark, a tiny d3-force simulation: the cursor is a fixed
// node with charge -100 (acting between 10 and 40 screen px) and every dot is tied to its home
// spot by a zero-length link of strength 0.3. Constants and integration follow d3-force
// defaults. A part wakes when the cursor comes within NEAR of one of its dots, and it shows
// its dots in proportion to how far they have moved (--mix), so solid and dots blend with no
// jump. It rests again once its dots are home and the cursor has moved off.
document.querySelectorAll('.logo-cw').forEach((svg) => {
  if (calm) return;
  const CHARGE = -100, DMIN = 10, DMAX = 40, LINK = 0.3;   // px, as on idl.uw.edu
  const ALPHA_MIN = 0.001, ALPHA_DECAY = 1 - ALPHA_MIN ** (1 / 300), KEEP = 0.6;
  const NEAR = 9;                      // px: how close the cursor must come to wake a part
  const FULL = 2;                      // px moved at which a part shows only its dots
  const parts = [...svg.querySelectorAll('.part')].map((el) => {
    // v2: each dot is a cell (membrane + nucleus) at data-h; edges join neighbouring cells
    const cells = [...el.querySelectorAll('.d')].map((c) => {
      const [hx, hy] = c.dataset.h.split(' ').map(Number);
      return { el: c, hx, hy, x: hx, y: hy, vx: 0, vy: 0 };
    });
    const path = el.querySelector('.edges');
    const edges = path && path.dataset.e ? path.dataset.e.split(',').map((e) => e.split(' ').map(Number)) : [];
    const draw = () => { if (path) path.setAttribute('d', edges.map(([i, j]) =>
      `M${cells[i].x.toFixed(2)} ${cells[i].y.toFixed(2)}L${cells[j].x.toFixed(2)} ${cells[j].y.toFixed(2)}`).join('')); };
    draw();
    return { el, cells, draw, on: false, mix: -1 };
  });
  let px = 1;                          // screen px per viewBox unit
  let cx = 1e4, cy = 1e4, alpha = 0, running = false;

  // is the cursor within NEAR of any dot of this part (its home spot)?
  const reach = (p) => p.cells.some((c) => Math.hypot(c.hx - cx, c.hy - cy) * px <= NEAR);
  const setMix = (p, v) => { v = Math.round(v * 100) / 100; if (v !== p.mix) { p.mix = v; p.el.style.setProperty('--mix', v); } };

  const tick = () => {
    alpha += -alpha * ALPHA_DECAY;
    const s = CHARGE / (px * px), dmin2 = (DMIN / px) ** 2, dmax2 = (DMAX / px) ** 2;
    let moving = false;
    parts.forEach((p) => {
      if (!p.on) return;
      let away = 0;
      p.cells.forEach((c) => {
        // charge: only the cursor repels
        let x = cx - c.x, y = cy - c.y, l = x * x + y * y;
        if (l < dmax2) {
          if (l < dmin2) l = Math.sqrt(dmin2 * l) || 1e-6;
          const w = s * alpha / l;
          c.vx += x * w; c.vy += y * w;
        }
        // link: spring back to the home spot (fixed node, bias 0.5)
        x = c.hx - c.x - c.vx; y = c.hy - c.y - c.vy;
        if (x || y) { c.vx += x * alpha * LINK * 0.5; c.vy += y * alpha * LINK * 0.5; }
        c.x += (c.vx *= KEEP); c.y += (c.vy *= KEEP);
        const dx = c.x - c.hx, dy = c.y - c.hy, d = Math.hypot(dx, dy) * px;
        if (d > away) away = d;
        c.el.setAttribute('transform', `translate(${c.x.toFixed(3)} ${c.y.toFixed(3)})`);
      });
      p.draw();
      setMix(p, Math.min(1, away / FULL));
      // back home and the cursor has moved off: this part rests again
      if (away < 0.03 && !reach(p)) {
        p.cells.forEach((c) => { c.x = c.hx; c.y = c.hy; c.vx = c.vy = 0; c.el.setAttribute('transform', `translate(${c.hx} ${c.hy})`); });
        p.draw(); setMix(p, 0); p.on = false;
      } else moving = true;
    });
    if (moving && alpha >= ALPHA_MIN) requestAnimationFrame(tick); else running = false;
  };

  const point = (x, y) => {
    cx = x; cy = y; alpha = 1;
    parts.forEach((p) => { if (!p.on && reach(p)) p.on = true; });
    if (!running && parts.some((p) => p.on)) { running = true; requestAnimationFrame(tick); }
  };
  const local = (e) => {
    const m = svg.getScreenCTM();
    px = m.a;
    return new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse());
  };

  // pointerleave, not pointerout: moving from one dot to the next must not count as leaving
  const host = svg.closest('a') || svg;
  host.addEventListener('pointermove', (e) => { const p = local(e); point(p.x, p.y); });
  host.addEventListener('pointerdown', (e) => { const p = local(e); point(p.x, p.y); });
  host.addEventListener('pointerleave', () => point(1e4, 1e4));
});
