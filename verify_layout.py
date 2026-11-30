"""Automated layout check + screenshot capture for the Mobile Breakpoint Layouts task.
Run:  pip install playwright && playwright install chromium && python tests/verify_layout.py
Serves the project over http://127.0.0.1 (like GitHub Pages), asserts the layout at every
breakpoint, tests touch (tap + swipe) and mouse (hover) behaviour, and saves screenshots."""
import functools, http.server, json, pathlib, socketserver, sys, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / 'docs' / 'screenshots'; SHOTS.mkdir(parents=True, exist_ok=True)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_address[1]}'

results = []
def check(name, ok, detail=''):
    results.append({'check': name, 'pass': bool(ok), 'detail': str(detail)})
    print('PASS' if ok else 'FAIL', '-', name, detail)

LAYOUT = """() => {
  const cs = (s) => getComputedStyle(document.querySelector(s));
  const cols = (s) => cs(s).gridTemplateColumns.split(' ').length;
  return { overflow: document.documentElement.scrollWidth - innerWidth, stats: cols('.stats'),
    courses: cs('.courses').display === 'flex' ? 'swipe' : cols('.courses'), grid: cols('.grid'),
    menu: cs('#menu-btn').display, drawer: cs('#drawer').position, bp: document.documentElement.dataset.bp };
}"""
EXPECT = {  # width: (breakpoint, stats cols, courses, grid cols, menu button, drawer position)
    360: ('Mobile', 2, 'swipe', 1, 'flex', 'fixed'), 390: ('Mobile', 2, 'swipe', 1, 'flex', 'fixed'),
    480: ('Large mobile', 2, 'swipe', 1, 'flex', 'fixed'), 768: ('Tablet', 4, 2, 2, 'flex', 'fixed'),
    1024: ('Laptop', 4, 3, 2, 'none', 'sticky'), 1280: ('Desktop', 4, 3, 2, 'none', 'sticky'),
    1440: ('Desktop', 4, 3, 2, 'none', 'sticky')}

with sync_playwright() as p:
    b = p.chromium.launch()
    # ---- 1. Layout at every breakpoint (+ no JS errors, no 404s, no horizontal scroll) ----
    for w, exp in EXPECT.items():
        ctx = b.new_context(viewport={'width': w, 'height': 900}); pg = ctx.new_page()
        errs, bad = [], []
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('response', lambda r: r.status >= 400 and bad.append(r.url))
        pg.goto(BASE + '/index.html'); pg.wait_for_load_state('networkidle')
        r = pg.evaluate(LAYOUT)
        got = (r['bp'], r['stats'], r['courses'], r['grid'], r['menu'] if r['menu'] == 'none' else 'flex', r['drawer'])
        check(f'{w}px layout', got == exp and r['overflow'] <= 0 and not errs and not bad, f'{got} overflow={r["overflow"]} errors={errs} 404s={bad}')
        if w == 1024: pg.screenshot(path=str(SHOTS / '05-laptop-1024.png'), full_page=True)
        ctx.close()

    # ---- 2. Touch device: media queries, tap targets, swipe gestures, tap-to-expand ----
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); pg.goto(BASE + '/index.html'); pg.wait_for_load_state('networkidle')
    check('touch: (hover:none) and (pointer:coarse)', pg.evaluate("matchMedia('(hover: none)').matches && matchMedia('(pointer: coarse)').matches"))
    check('touch: inspector reports touch input', pg.inner_text('#info-input') == 'touch', pg.inner_text('#info-hover'))
    small = pg.evaluate("""() => ['#menu-btn','.nav-link','.btn','.course__head','.schedule__item'].flatMap(s =>
      [...document.querySelectorAll(s)].map(e => { const r = e.getBoundingClientRect(); return [s, Math.round(r.width), Math.round(r.height)]; })).filter(([s,w,h]) => h < 44 || (s === '#menu-btn' && w < 44))""")
    check('touch: every tap target >= 44px', not small, small)
    check('touch: course row is a swipe scroller', pg.evaluate("(() => { const c = document.querySelector('.courses'); return c.scrollWidth > c.clientWidth && getComputedStyle(c).scrollSnapType.includes('x'); })()"))

    def touch_shot(width, name):
        """Full-length screenshot in real touch emulation (a tall viewport keeps hover:none / pointer:coarse intact)."""
        c = b.new_context(viewport={'width': width, 'height': 900}, device_scale_factor=2, is_mobile=True, has_touch=True)
        q = c.new_page(); q.goto(BASE + '/index.html'); q.wait_for_load_state('networkidle')
        q.set_viewport_size({'width': width, 'height': q.evaluate('document.documentElement.scrollHeight')}); q.wait_for_timeout(300)
        check(f'{width}px touch screenshot reports touch input', q.inner_text('#info-input') == 'touch')
        q.screenshot(path=str(SHOTS / name)); c.close()
    touch_shot(390, '01-mobile-390.png'); touch_shot(768, '04-tablet-768.png')
    cdp = ctx.new_cdp_session(pg)
    def swipe(x1, y1, x2, y2, n=8):
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x1, 'y': y1}]})
        for i in range(1, n + 1):
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x1 + (x2 - x1) * i / n, 'y': y1 + (y2 - y1) * i / n}]})
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    state = lambda: pg.evaluate("document.querySelector('#drawer').classList.contains('is-open')")
    swipe(4, 400, 240, 410); pg.wait_for_timeout(450)
    check('touch: swipe from left edge opens drawer', state() and pg.get_attribute('#menu-btn', 'aria-expanded') == 'true')
    pg.screenshot(path=str(SHOTS / '02-mobile-drawer-open.png'))
    swipe(230, 500, 20, 505); pg.wait_for_timeout(450)
    check('touch: swipe left closes drawer', not state())
    swipe(150, 500, 330, 505); pg.wait_for_timeout(300)
    check('touch: swipe NOT from the edge does not open drawer', not state())
    pg.tap('#menu-btn'); pg.wait_for_timeout(400); check('touch: menu button opens drawer', state())
    pg.tap('#backdrop', position={'x': 340, 'y': 400}); pg.wait_for_timeout(400); check('touch: tapping backdrop closes drawer', not state())
    pg.locator('#courses').scroll_into_view_if_needed(); pg.evaluate("window.scrollTo(0, document.querySelector('#courses').offsetTop - 70)")
    pg.tap('.course__head'); pg.wait_for_timeout(250)
    check('touch: tap expands course details', pg.get_attribute('.course__head', 'aria-expanded') == 'true' and pg.evaluate("getComputedStyle(document.querySelector('.course__detail')).display") == 'block')
    pg.screenshot(path=str(SHOTS / '03-mobile-course-tapped.png'))
    ctx.close()

    # ---- 3. Mouse device: hover effects + hover-reveal ----
    ctx = b.new_context(viewport={'width': 1440, 'height': 900}); pg = ctx.new_page()
    pg.goto(BASE + '/index.html'); pg.wait_for_load_state('networkidle')
    check('mouse: (hover:hover) and (pointer:fine)', pg.evaluate("matchMedia('(hover: hover) and (pointer: fine)').matches"))
    d = lambda: pg.evaluate("getComputedStyle(document.querySelector('.course__detail')).display")
    before = d(); pg.hover('.course'); pg.wait_for_timeout(300)
    check('mouse: hover reveals course details', before == 'none' and d() == 'block', f'{before} -> {d()}')
    check('mouse: hover lifts the card', pg.evaluate("getComputedStyle(document.querySelector('.course')).transform") != 'none')
    pg.screenshot(path=str(SHOTS / '06-desktop-1440-hover.png'))
    ctx.close()

    # ---- 4. Side-by-side preview page uses real widths inside iframes ----
    ctx = b.new_context(viewport={'width': 1500, 'height': 900}); pg = ctx.new_page()
    pg.goto(BASE + '/preview.html'); pg.wait_for_load_state('networkidle'); pg.wait_for_timeout(600)
    fr = [f for f in pg.frames if f.url.endswith('index.html')]
    got = [f.evaluate("document.documentElement.dataset.bp") for f in fr]
    check('preview.html: iframes show Mobile / Tablet / Desktop', got == ['Mobile', 'Tablet', 'Desktop'], got)
    pg.screenshot(path=str(SHOTS / '07-preview-all-breakpoints.png'))
    ctx.close(); b.close()

(ROOT / 'docs' / 'test-results.json').write_text(json.dumps(results, indent=2))
failed = [r for r in results if not r['pass']]
print(f'\n{len(results) - len(failed)}/{len(results)} checks passed')
sys.exit(1 if failed else 0)
