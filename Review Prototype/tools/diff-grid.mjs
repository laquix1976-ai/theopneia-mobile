import { launch } from './browser.mjs';
const DUMP = `(async () => {
 const module = await import('/region-grid.js');
 const river = new Path2D('M 355 -20 C 366 119 305 182 329 265 S 434 317 407 430 S 311 513 350 616 S 502 745 472 857 S 389 1003 450 1220');
 const tributary = new Path2D('M 1140 166 C 1000 232 873 192 774 293 S 687 405 572 406 C 506 407 452 369 426 387 Q 419 392 414 408');
 const grid = module.createStateGrid([[river, 10.6], [tributary, 7.2]]);
 return JSON.stringify(grid.sites.map(s => [s.kind, s.x, s.y, s.size, s.label]));
})()`;
const page = await launch({ port: 9334 });
await page.viewport(1440, 900);
await page.goto('http://127.0.0.1:4251/index.html');
const a = JSON.parse(await page.evaluate(DUMP));
await page.goto('http://127.0.0.1:4250/index.html');
const b = JSON.parse(await page.evaluate(DUMP));
console.log('baseline', a.length, 'patched', b.length);
let shown = 0;
for (let i = 0; i < Math.max(a.length, b.length); i++) {
  const x = JSON.stringify(a[i]), y = JSON.stringify(b[i]);
  if (x !== y && shown < 25) { console.log(`#${i}\n  base: ${x}\n  patch: ${y}`); shown++; }
}
console.log('total differing rows:', a.reduce((n, row, i) => n + (JSON.stringify(row) === JSON.stringify(b[i]) ? 0 : 1), 0));
await page.close();

