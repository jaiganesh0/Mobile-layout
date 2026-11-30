// Plain script (no modules / no build) so index.html also works on GitHub Pages and file://
(() => {
  const $ = (s) => document.querySelector(s);
  const drawer = $('#drawer'), backdrop = $('#backdrop'), menuBtn = $('#menu-btn');
  const isDrawerMode = () => window.innerWidth < 1024;   // keep in sync with the 1024px CSS breakpoint

  // ----- Drawer -----
  const open = () => { drawer.classList.add('is-open'); backdrop.classList.add('is-open'); menuBtn.setAttribute('aria-expanded', 'true'); };
  const close = () => { drawer.classList.remove('is-open'); backdrop.classList.remove('is-open'); menuBtn.setAttribute('aria-expanded', 'false'); };
  menuBtn.addEventListener('click', () => (drawer.classList.contains('is-open') ? close() : open()));
  backdrop.addEventListener('click', close);
  document.addEventListener('keydown', (e) => e.key === 'Escape' && close());
  drawer.addEventListener('click', (e) => {
    const link = e.target.closest('.nav-link');
    if (!link) return;
    drawer.querySelectorAll('.nav-link').forEach((l) => l.classList.remove('is-active'));
    link.classList.add('is-active');
    close();
  });
  window.addEventListener('resize', () => { if (!isDrawerMode()) close(); });

  // ----- Touch adaptation: tap a course card to show its details (mouse users just hover) -----
  document.querySelectorAll('.course__head').forEach((btn) => {
    btn.addEventListener('click', () => {
      const card = btn.closest('.course');
      const on = !card.classList.contains('is-open');
      card.classList.toggle('is-open', on);
      btn.setAttribute('aria-expanded', String(on));
    });
  });

  // ----- Touch gesture: swipe right from the left edge opens, swipe left closes -----
  let sx = 0, sy = 0;
  document.addEventListener('touchstart', (e) => { sx = e.touches[0].clientX; sy = e.touches[0].clientY; }, { passive: true });
  document.addEventListener('touchend', (e) => {
    if (!isDrawerMode()) return;
    const dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
    if (Math.abs(dx) < 60 || Math.abs(dx) < Math.abs(dy) * 1.5) return;   // must be a clear horizontal swipe
    const isOpen = drawer.classList.contains('is-open');
    if (dx > 0 && sx < 28 && !isOpen) open();
    else if (dx < 0 && isOpen) close();
  }, { passive: true });

  // ----- Device inspector: proves which breakpoint / input type is active -----
  const BP = [[1280, 'Desktop'], [1024, 'Laptop'], [768, 'Tablet'], [480, 'Large mobile'], [0, 'Mobile']];
  const mq = (q) => window.matchMedia(q).matches;
  function refresh() {
    const w = window.innerWidth, name = BP.find(([min]) => w >= min)[1];
    const hover = mq('(hover: hover) and (pointer: fine)');
    document.documentElement.dataset.bp = name;
    $('#bp-badge').textContent = name;
    $('#info-bp').textContent = name;
    $('#info-vw').textContent = `${w}px`;
    $('#info-orient').textContent = mq('(orientation: landscape)') ? 'landscape' : 'portrait';
    $('#info-input').textContent = hover ? 'mouse / trackpad' : 'touch';
    $('#info-hover').textContent = hover ? 'hover effects on' : 'tap (:active) feedback';
  }
  refresh();
  window.addEventListener('resize', refresh);
})();
