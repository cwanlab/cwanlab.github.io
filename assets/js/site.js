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
// When the cursor comes near a part, that part fades into its dots, which drift a few pixels
// away from the cursor and settle back when it leaves. Every dot eases towards a target
// offset (no springs, so nothing overshoots or jitters); the push fades smoothly to zero at
// RADIUS. A part turns solid again once its dots are home.
document.querySelectorAll('.logo-cw').forEach((svg) => {
  if (calm) return;
  const RADIUS = 22, PUSH = 5, EASE = 0.12;   // screen px, px, share of the way per frame
  const parts = [...svg.querySelectorAll('.part')].map((el) => {
    const cells = [...el.querySelectorAll('circle.d')].map((c) => (
      { el: c, hx: +c.getAttribute('cx'), hy: +c.getAttribute('cy'), ox: 0, oy: 0 }));
    return { el, cells, live: false };
  });
  let px = 1, cx = 1e4, cy = 1e4, running = false;   // px: screen px per viewBox unit
  const setLive = (p, on) => { if (p.live !== on) { p.live = on; p.el.classList.toggle('live', on); } };

  const tick = () => {
    const r = RADIUS / px, push = PUSH / px;
    let moving = false;
    parts.forEach((p) => {
      let near = false, away = 0;
      p.cells.forEach((c) => {
        const dx = c.hx - cx, dy = c.hy - cy, d = Math.hypot(dx, dy);
        let tx = 0, ty = 0;
        if (d < r) {
          near = true;
          const k = push * (1 - (d / r) ** 2) ** 2 / (d + 0.6 / px);   // smooth bump, 0 at the edge
          tx = dx * k; ty = dy * k;
        }
        if (Math.hypot(tx - c.ox, ty - c.oy) * px > 0.03) moving = true;   // still settling
        c.ox += (tx - c.ox) * EASE; c.oy += (ty - c.oy) * EASE;
        const m = Math.hypot(c.ox, c.oy) * px;
        if (m > away) away = m;
        if (m > 0.03) c.el.setAttribute('transform', `translate(${c.ox.toFixed(2)} ${c.oy.toFixed(2)})`);
        else { c.ox = c.oy = 0; c.el.removeAttribute('transform'); }
      });
      setLive(p, near || away > 0.25);
    });
    if (moving) requestAnimationFrame(tick); else running = false;
  };

  const point = (x, y) => {
    cx = x; cy = y;
    if (!running) { running = true; requestAnimationFrame(tick); }
  };
  const local = (e) => {
    const m = svg.getScreenCTM();
    px = m.a;
    return new DOMPoint(e.clientX, e.clientY).matrixTransform(m.inverse());
  };

  const host = svg.closest('a') || svg;
  host.addEventListener('pointermove', (e) => { const p = local(e); point(p.x, p.y); });
  host.addEventListener('pointerdown', (e) => { const p = local(e); point(p.x, p.y); });
  host.addEventListener('pointerout', () => point(1e4, 1e4));
});
