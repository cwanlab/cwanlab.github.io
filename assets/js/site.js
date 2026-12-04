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

// Home: the strip of selected papers drifts left at SPEED px per second and loops (the cards
// are written twice, so the offset x is drawn modulo one copy's width). The arrows move it
// one card at a time. Pointing at or focusing the strip holds the drift; with reduced motion
// it does not drift and the arrows jump without easing.
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
document.querySelectorAll('.strip-wrap').forEach((wrap) => {
  const track = wrap.querySelector('.strip-track');
  const SPEED = 34, EASE_MS = 450;
  let x = 0, last = 0, hold = false, anim = null;
  const loop = () => track.scrollWidth / 2;
  const step = () => {
    const card = track.querySelector('.card');
    return card ? card.offsetWidth + (parseFloat(getComputedStyle(card.parentElement).columnGap) || 0) : 0;
  };
  const frame = (now) => {
    const dt = last ? Math.min(now - last, 100) / 1000 : 0;
    last = now;
    if (anim) {
      const k = Math.min(1, (now - anim.t0) / EASE_MS);
      x = anim.from + (anim.to - anim.from) * (1 - (1 - k) ** 3);
      if (k === 1) anim = null;
    } else if (!calm && !hold) x += SPEED * dt;
    const w = loop();
    if (w) track.style.transform = `translateX(${-(((x % w) + w) % w)}px)`;
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
  const go = (dir) => {
    const s = step(); if (!s) return;
    const base = anim ? anim.to : x;   // a click during a move goes on from where that move ends
    const to = dir > 0 ? (Math.floor(base / s + 1e-3) + 1) * s : (Math.ceil(base / s - 1e-3) - 1) * s;
    if (calm) x = to; else anim = { from: x, to, t0: performance.now() };
  };
  wrap.querySelector('.strip-btn.prev').addEventListener('click', () => go(-1));
  wrap.querySelector('.strip-btn.next').addEventListener('click', () => go(1));
  wrap.addEventListener('pointerenter', () => { hold = true; });
  wrap.addEventListener('pointerleave', () => { hold = false; });
  wrap.addEventListener('focusin', () => { hold = true; });
  wrap.addEventListener('focusout', () => { hold = false; });
});

// Logo: the lab mark in three parts (C, molecule, W). Each part is a solid outline at rest.
// Its dots behave as a tiny d3-force simulation: the cursor is a fixed
// node with charge -100 (acting between 10 and 40 screen px) and every dot is tied to its home
// spot by a zero-length link of strength 0.3. Constants and integration follow d3-force
// defaults. A part wakes when the cursor comes within NEAR of one of its dots, and it shows
// its dots in proportion to how far they have moved (--mix), so solid and dots blend with no
// jump. It rests again once its dots are home and the cursor has moved off.
document.querySelectorAll('.logo-cw').forEach((svg) => {
  if (calm) return;
  const CHARGE = -100, DMIN = 10, DMAX = 40, LINK = 0.3;   // px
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
