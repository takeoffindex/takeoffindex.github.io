// Render press/takeoff-line.svg to a 1200x630 PNG with the site fonts. Called by tools/press_chart.py.
// Usage: node tools/press_png.cjs <in.svg> <out.png>
// Needs the playwright package (NODE_PATH may point at a global install) and a Chromium it can start (PLAYWRIGHT_CHROMIUM=<path> to pick one).
const { readFileSync } = require('node:fs');
const { chromium } = require('playwright');

(async () => {

const [, , src, out] = process.argv;
if (!src || !out) { console.error('usage: node tools/press_png.cjs <in.svg> <out.png>'); process.exit(2); }
const svg = readFileSync(src, 'utf8');
const browser = await chromium.launch(process.env.PLAYWRIGHT_CHROMIUM ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM } : {});
try {
  const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
  await page.setContent(`<!doctype html><html><head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600&family=Sofia+Sans+Condensed:wght@600;700&display=swap"><style>body{margin:0}</style></head><body>${svg}</body></html>`, { waitUntil: 'networkidle' });
  const ok = await page.evaluate(async () => {
    await document.fonts.ready;
    return document.fonts.check('600 24px "Instrument Sans"') && document.fonts.check('700 112px "Sofia Sans Condensed"');
  });
  if (!ok) { console.error('site fonts did not load; refusing to render with fallback fonts'); process.exit(3); }
  await page.screenshot({ path: out, clip: { x: 0, y: 0, width: 1200, height: 630 } });
} finally {
  await browser.close();
}
})().catch((e) => { console.error(e.message); process.exit(1); });
