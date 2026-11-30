# Day 7 - Task 2: Mobile Breakpoint Layouts

A student dashboard built with **plain HTML, CSS and JavaScript (no build step, no npm)**, so it opens straight from GitHub Pages or by double-clicking `index.html`.

## Live demo
Enable GitHub Pages once: **Settings > Pages > Deploy from a branch > `main` / `(root)`**. The site is then served at
`https://<your-github-username>.github.io/<repo-name>/`. `preview.html` on the same site shows phone, tablet and desktop widths side by side.

## Mobile-first breakpoints (`css/styles.css`)
Base styles are for phones; larger screens are added with `min-width` queries.

| Breakpoint | Layout |
|---|---|
| < 480px (phone) | 2-col stats, course cards in a swipeable scroll-snap row, off-canvas menu |
| >= 480px (large phone) | larger padding, wider course cards |
| >= 768px (tablet) | 4-col stats, 2-col course grid, 2-col schedule/inspector row |
| >= 1024px (laptop) | menu becomes a fixed sidebar, 3-col course grid |
| >= 1280px (desktop) | extra spacing and padding |

Also: fluid heading size with `clamp()`, landscape-phone rules, safe-area insets (notches), `prefers-reduced-motion`.

## Touch gesture and hover adaptations
| Mouse / trackpad `(hover: hover) and (pointer: fine)` | Touch `(hover: none)` |
|---|---|
| Hover lifts cards, highlights links | `:active` press feedback instead (hover would "stick" after a tap) |
| Hovering a course shows its details | Tapping a course toggles its details (`aria-expanded`) |
| Menu button / sidebar | Swipe from the left edge opens the menu, swipe left closes it |
| - | Course row is a swipe carousel (`scroll-snap`), 44px minimum tap targets, no 300ms tap delay |

The **Device Inspector** card on the page shows the active breakpoint, viewport width and input type live.

## Test it yourself
- Browser DevTools > device toolbar (Ctrl+Shift+M) > pick iPhone / iPad / responsive and drag the width.
- Automated check (23 assertions: layout at 7 widths, no overflow, tap targets, swipe, tap, hover, no 404s):
  ```bash
  pip install playwright && playwright install chromium
  python tests/verify_layout.py
  ```
  Results are saved in `docs/test-results.json`, screenshots in `docs/screenshots/`.

## Structure
```
index.html  preview.html  .nojekyll
css/styles.css   js/app.js
tests/verify_layout.py
docs/screenshots/  docs/test-results.json  docs/Day7_Task2_Report.pdf
```
