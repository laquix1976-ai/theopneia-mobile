// Acceptance checks for the fixed-site-record patch.
//
// Everything here goes through the real UI: URL parameters, buttons and real
// mouse input dispatched by Chrome. Nothing reaches into module internals, so a
// pass means the shipped page behaves, not that a private function returns the
// right object.
import { launch } from './browser.mjs';
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';

const PATCHED = 'http://127.0.0.1:4250';
const BASELINE = 'http://127.0.0.1:4251';
const SHOTS = 'D:\\Theopneia\\work\\region-site-record\\review-shots';
mkdirSync(SHOTS, { recursive: true });

const results = [];
function check(name, pass, detail = '') {
 results.push({ name, pass, detail });
 console.log(`${pass ? 'PASS' : 'FAIL'}  ${name}${detail ? '  — ' + detail : ''}`);
}

// Builds the state grid inside the page and returns its site list. This is the
// only place a module is imported directly; it is a pure function, and it is
// the most trustworthy way to compare two builds' layouts.
const GRID_DUMP = `(async () => {
 const module = await import('/region-grid.js');
 const river = new Path2D('M 355 -20 C 366 119 305 182 329 265 S 434 317 407 430 S 311 513 350 616 S 502 745 472 857 S 389 1003 450 1220');
 const tributary = new Path2D('M 1140 166 C 1000 232 873 192 774 293 S 687 405 572 406 C 506 407 452 369 426 387 Q 419 392 414 408');
 const grid = module.createStateGrid([[river, 10.6], [tributary, 7.2]]);
 return JSON.stringify(grid.sites.map(site => ({ k: site.kind, x: site.x, y: site.y, s: site.size, l: site.label })));
})()`;

const CANVAS_STATS = (offsetX, offsetY, size) => `(() => {
 const canvas = document.getElementById('region-map');
 const ctx = canvas.getContext('2d');
 const dpr = Math.min(devicePixelRatio, 2);
 const side = Math.round(${size} * dpr);
 const x = Math.round(canvas.width / 2 + ${offsetX} * dpr - side / 2);
 const y = Math.round(canvas.height / 2 + ${offsetY} * dpr - side / 2);
 const data = ctx.getImageData(x, y, side, side).data;
 let warm = 0, sum = 0, hash = 2166136261;
 for (let i = 0; i < data.length; i += 4) {
  const r = data[i], g = data[i + 1], b = data[i + 2];
  sum += (r * 299 + g * 587 + b * 114) / 1000;
  // The survey mark's ink is a pale warm sand; terrain here is olive-green.
  if (r > 140 && g > 128 && b > 96 && r - b > 26) warm++;
  hash = Math.imul(hash ^ (r + g * 3 + b * 7), 16777619) >>> 0;
 }
 return { warm, mean: sum / (data.length / 4), hash, pixels: data.length / 4 };
})()`;

async function wheelZoom(page, notches) {
 const rect = await page.evaluate(`(() => {
  const r = document.getElementById('region-map').getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
 })()`);
 for (let i = 0; i < notches; i++) {
  await page.wheel(rect.x, rect.y, -250);
  await page.pause(140);
 }
 return rect;
}

const page = await launch({ port: 9333 });
try {
 // ---------------------------------------------------------------- layout
 await page.viewport(1440, 900);
 await page.goto(BASELINE + '/index.html');
 const baselineSites = await page.evaluate(GRID_DUMP);
 await page.goto(PATCHED + '/index.html');
 const patchedSites = await page.evaluate(GRID_DUMP);

 // Layout is kind/x/y/size; identity is the label. They are checked separately
 // so a deliberate rename cannot hide a moved footprint, or vice versa.
 const layoutOf = raw => JSON.stringify(JSON.parse(raw).map(s => [s.k, s.x, s.y, s.s]));
 const baselineLayout = layoutOf(baselineSites);
 const patchedLayout = layoutOf(patchedSites);
 check('grid layout identical to baseline (no approved footprint moved)',
  baselineLayout === patchedLayout,
  baselineLayout === patchedLayout ? `${JSON.parse(patchedSites).length} sites` : 'LAYOUT DRIFT');

 const baseLabels = JSON.parse(baselineSites).map(s => s.l);
 const patchLabels = JSON.parse(patchedSites).map(s => s.l);
 const renamed = patchLabels
  .map((label, index) => ({ before: baseLabels[index], after: label }))
  .filter(entry => entry.before !== entry.after);
 check('only the intended identity change was made (Alliance HQ unified)',
  renamed.length === 1 && renamed[0].before === 'Middle Alliance HQ' &&
  renamed[0].after === 'Alliance Hall of Communion',
  JSON.stringify(renamed));

 const sites = JSON.parse(patchedSites);
 const rivergateSites = sites.filter(s => s.k === 'stronghold');
 check('grid has four strongholds', rivergateSites.length === 4, `${rivergateSites.length}`);
 const west = rivergateSites.find(s => s.l.startsWith('Rivergate'));
 check('grid Rivergate is the western stronghold at (385, 600)',
  Boolean(west) && west.x === 381 && west.y === 596 && west.s === 8,
  west ? `top-left ${west.x},${west.y} size ${west.s} => center ${west.x + west.s / 2},${west.y + west.s / 2}` : 'missing');
 check('grid fortress footprint is 6 x 6 (not the stronghold 8)',
  sites.filter(s => s.k === 'fortress').every(s => s.s === 6), '');
 check('grid castle is 12 x 12', sites.filter(s => s.k === 'castle').every(s => s.s === 12), '');

 // ---------------------------------------------------- Rivergate agreement
 // Grid mode.
 await page.goto(PATCHED + '/index.html?painted&region=grid&art', { settle: 1400 });
 await page.click('#region-rivergate');
 await page.pause(500);
 const gridReading = await page.evaluate(`document.getElementById('region-reading').textContent`);
 check('grid: Rivergate button resolves the shared record',
  gridReading.includes('385, 600') && gridReading.includes('Rivergate Stronghold · 8 × 8'), gridReading);

 // Painted mode.
 await page.goto(PATCHED + '/index.html?region-art=next&region=1', { settle: 1400 });
 await page.click('#region-rivergate');
 await page.pause(500);
 const paintedReading = await page.evaluate(`document.getElementById('region-reading').textContent`);
 check('painted: Rivergate button resolves the shared record',
  paintedReading.includes('385, 600') && paintedReading.includes('Rivergate Stronghold · 8 × 8'), paintedReading);
 check('both modes agree after jumping to Rivergate', gridReading === paintedReading,
  `grid="${gridReading}" painted="${paintedReading}"`);

 await page.screenshot(join(SHOTS, 'rivergate-painted-1440.png'));

 // Same two checks on a 390 px phone.
 await page.viewport(390, 844, { deviceScaleFactor: 2, mobile: true });
 await page.goto(PATCHED + '/index.html?painted&region=grid&art', { settle: 1400 });
 await page.click('#region-rivergate');
 await page.pause(500);
 const gridReadingPhone = await page.evaluate(`document.getElementById('region-reading').textContent`);
 await page.goto(PATCHED + '/index.html?region-art=next&region=1', { settle: 1400 });
 await page.click('#region-rivergate');
 await page.pause(500);
 const paintedReadingPhone = await page.evaluate(`document.getElementById('region-reading').textContent`);
 check('phone 390px: both modes agree after jumping to Rivergate',
  gridReadingPhone === paintedReadingPhone && paintedReadingPhone.includes('Rivergate Stronghold · 8 × 8'),
  `grid="${gridReadingPhone}" painted="${paintedReadingPhone}"`);
 await page.screenshot(join(SHOTS, 'rivergate-painted-390.png'));

 // --------------------------------------------- footprint inspection overlay
 await page.viewport(1440, 900);
 await page.goto(PATCHED + '/index.html?region-art=next&region=1&footprints&site=rivergate', { settle: 1700 });
 const footprintReading = await page.evaluate(`document.getElementById('region-reading').textContent`);
 check('footprint inspection resolves Rivergate at its 8 x 8 footprint',
  footprintReading.includes('Rivergate Stronghold · 8 × 8'), footprintReading);
 await page.screenshot(join(SHOTS, 'rivergate-footprint-1440.png'));
 await page.viewport(390, 844, { deviceScaleFactor: 2, mobile: true });
 await page.goto(PATCHED + '/index.html?region-art=next&region=1&footprints&site=rivergate', { settle: 1700 });
 await page.screenshot(join(SHOTS, 'rivergate-footprint-390.png'));

 // ------------------------------------------------- unfinished-site discovery
 await page.viewport(1440, 900);
 await page.goto(PATCHED + '/index.html?region-art=next&region=overview', { settle: 1600 });
 await wheelZoom(page, 4);
 const zoomedReading = await page.evaluate(`document.getElementById('region-reading').textContent`);
 check('painted close view names the unfinished castle via the inspection reading',
  zoomedReading.includes('Central Castle Site') && zoomedReading.includes('unraised'), zoomedReading);

 const before = await page.evaluate(CANVAS_STATS(0, 0, 110));
 const controlBefore = await page.evaluate(CANVAS_STATS(260, 200, 110));
 const rect = await page.evaluate(`(() => {
  const r = document.getElementById('region-map').getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
 })()`);
 await page.clickAt(rect.x, rect.y);
 await page.pause(420);
 const after = await page.evaluate(CANVAS_STATS(0, 0, 110));
 const controlAfter = await page.evaluate(CANVAS_STATS(260, 200, 110));

 check('unfinished castle renders visible survey ink in the painted close view',
  before.warm > 0, `${before.warm} warm-ink px of ${before.pixels}`);
 check('selecting the castle changes the symbol (tap inspection works)',
  after.warm > before.warm && after.hash !== before.hash,
  `warm ${before.warm} -> ${after.warm}`);
 check('selection is localised (control area unchanged)',
  controlAfter.hash === controlBefore.hash,
  `control warm ${controlBefore.warm} -> ${controlAfter.warm}`);

 const selectedReading = await page.evaluate(`document.getElementById('region-reading').textContent`);
 check('reading still names the selected site', selectedReading.includes('Central Castle Site'), selectedReading);
 await page.screenshot(join(SHOTS, 'castle-unfinished-close-1440.png'));

 // A fortress too, to prove the language is not castle-only.
 await page.goto(PATCHED + '/index.html?region-art=next&region=1', { settle: 1500 });
 const fortressInk = await page.evaluate(CANVAS_STATS(0, 0, 140));
 check('fortress symbols also render at close zoom', fortressInk.warm > 0, `${fortressInk.warm} warm-ink px`);

 // ------------------------------------------------------------ painted clean
 await page.goto(PATCHED + '/index.html?region-art=next&region=overview', { settle: 1600 });
 const gridDefault = await page.evaluate(`(() => {
  const toggle = document.getElementById('region-plan-tile-grid');
  const canvas = document.getElementById('region-map');
  return { checked: toggle.checked, art: document.getElementById('region-plan-art').checked };
 })()`);
 check('painted view hides tile lines by default', gridDefault.checked === false,
  `tile-grid checked=${gridDefault.checked}`);
 await page.screenshot(join(SHOTS, 'painted-overview-1440.png'));

 await page.viewport(390, 844, { deviceScaleFactor: 2, mobile: true });
 await page.goto(PATCHED + '/index.html?region-art=next&region=overview', { settle: 1600 });
 await page.screenshot(join(SHOTS, 'painted-overview-390.png'));
 await page.goto(PATCHED + '/index.html?painted&region=grid&art', { settle: 1600 });
 await page.screenshot(join(SHOTS, 'grid-390.png'));

 // --------------------------------------------------------- city entry
 await page.viewport(1440, 900);
 await page.goto(PATCHED + '/index.html', { settle: 1600 });
 const cityState = await page.evaluate(`(() => ({
  plots: document.querySelectorAll('#plots > *').length,
  status: document.getElementById('status').textContent,
  cityHidden: document.getElementById('city').hidden,
 }))()`);
 check('city renders at desktop width', cityState.plots > 0 && !cityState.cityHidden,
  `${cityState.plots} plots, status="${cityState.status}"`);

 await page.click('#view-switch');
 await page.pause(500);
 const regionOpen = await page.evaluate(`!document.getElementById('region').hidden`);
 check('desktop: can navigate from city into the Region', regionOpen, '');
 await page.click('#region-home');
 await page.pause(300);
 await page.click('#view-switch');
 await page.pause(500);
 const backInCity = await page.evaluate(`!document.getElementById('city').hidden`);
 check('desktop: can navigate back into the city from the Region', backInCity, '');

 await page.viewport(390, 844, { deviceScaleFactor: 2, mobile: true });
 await page.goto(PATCHED + '/index.html', { settle: 1600 });
 const phoneCity = await page.evaluate(`(() => ({
  plots: document.querySelectorAll('#plots > *').length,
  cityHidden: document.getElementById('city').hidden,
 }))()`);
 check('city renders at 390 px phone width', phoneCity.plots > 0 && !phoneCity.cityHidden,
  `${phoneCity.plots} plots`);
 await page.click('#view-switch');
 await page.pause(500);
 const phoneRegion = await page.evaluate(`!document.getElementById('region').hidden`);
 check('phone: can navigate from city into the Region', phoneRegion, '');
 await page.screenshot(join(SHOTS, 'city-390.png'));

 // The browser requests /favicon.ico on its own and the prototype has never
 // served one; that 404 is pre-existing and unrelated to this patch.
 const errors = page.errors().filter(line => !line.includes('/favicon.ico'));
 check('no page errors during the run', errors.length === 0, errors.slice(0, 4).join(' | '));
} finally {
 await page.close();
}

const failed = results.filter(result => !result.pass);
console.log(`\n${results.length - failed.length}/${results.length} checks passed`);
if (failed.length) {
 console.log('\nFAILED:');
 for (const failure of failed) console.log(' - ' + failure.name + ' :: ' + failure.detail);
 process.exitCode = 1;
}
