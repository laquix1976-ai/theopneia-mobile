// Minimal Chrome DevTools Protocol driver: launch headless Chrome, evaluate in
// the page, and capture screenshots. No third-party dependencies — Node 24
// ships a global WebSocket, which is all the protocol needs.
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';

const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

export async function launch({ port = 9333 } = {}) {
 const profile = mkdtempSync(join(tmpdir(), 'dsh-chrome-'));
 const child = spawn(CHROME, [
  '--headless=new',
  `--remote-debugging-port=${port}`,
  `--user-data-dir=${profile}`,
  '--no-first-run',
  '--no-default-browser-check',
  '--disable-extensions',
  '--disable-background-networking',
  '--disable-sync',
  '--hide-scrollbars',
  '--force-device-scale-factor=1',
  'about:blank',
 ], { stdio: 'ignore' });

 let target = null;
 for (let attempt = 0; attempt < 120 && !target; attempt++) {
  try {
   const response = await fetch(`http://127.0.0.1:${port}/json/list`);
   target = (await response.json()).find(entry => entry.type === 'page') ?? null;
  } catch { /* not up yet */ }
  if (!target) await sleep(100);
 }
 if (!target) throw new Error('Chrome did not expose a page target');

 const ws = new WebSocket(target.webSocketDebuggerUrl);
 let sequence = 0;
 const pending = new Map();
 await new Promise((resolve, reject) => {
  ws.onopen = resolve;
  ws.onerror = () => reject(new Error('WebSocket failed'));
 });
 ws.onmessage = event => {
  const message = JSON.parse(event.data);
  const slot = message.id && pending.get(message.id);
  if (!slot) return;
  pending.delete(message.id);
  if (message.error) slot.reject(new Error(message.error.message ?? JSON.stringify(message.error)));
  else slot.resolve(message.result);
 };

 const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = ++sequence;
  pending.set(id, { resolve, reject });
  ws.send(JSON.stringify({ id, method, params }));
 });

 await send('Page.enable');
 await send('Runtime.enable');

 // Console and page errors are surfaced rather than swallowed: a silent
 // module failure would make every assertion below meaningless.
 const logs = [];
 await send('Log.enable').catch(() => {});
 ws.addEventListener('message', event => {
  const message = JSON.parse(event.data);
  if (message.method === 'Log.entryAdded' && message.params.entry.level === 'error') {
   const entry = message.params.entry;
   logs.push('log: ' + entry.text + (entry.url ? ' <' + entry.url + '>' : ''));
  }
  if (message.method === 'Runtime.exceptionThrown') {
   logs.push('exception: ' + (message.params.exceptionDetails.exception?.description
    ?? message.params.exceptionDetails.text));
  }
 });

 async function viewport(width, height, { deviceScaleFactor = 1, mobile = false } = {}) {
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor, mobile });
 }

 async function goto(url, { settle = 900 } = {}) {
  const loaded = new Promise(resolve => {
   const onMessage = event => {
    const message = JSON.parse(event.data);
    if (message.method === 'Page.loadEventFired') {
     ws.removeEventListener('message', onMessage);
     resolve();
    }
   };
   ws.addEventListener('message', onMessage);
  });
  await send('Page.navigate', { url });
  await Promise.race([loaded, sleep(6000)]);
  await sleep(settle); // images decode, rAF renders
 }

 async function evaluate(expression) {
  const { result, exceptionDetails } = await send('Runtime.evaluate', {
   expression,
   awaitPromise: true,
   returnByValue: true,
   userGesture: true,
  });
  if (exceptionDetails) {
   throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
  }
  return result.value;
 }

 async function screenshot(path) {
  const { data } = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
  writeFileSync(path, Buffer.from(data, 'base64'));
  return path;
 }

 async function click(selector) {
  return evaluate(`(() => {
   const node = document.querySelector(${JSON.stringify(selector)});
   if (!node) return 'missing';
   node.click();
   return 'clicked';
  })()`);
 }

 // Real input, not synthetic events: only trusted input reaches the pointer
 // capture path the canvas relies on.
 async function clickAt(x, y) {
  await send('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1, buttons: 1 });
  await sleep(40);
  await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x, y, button: 'left', clickCount: 1, buttons: 0 });
 }

 async function wheel(x, y, deltaY) {
  await send('Input.dispatchMouseEvent', { type: 'mouseWheel', x, y, deltaX: 0, deltaY, buttons: 0 });
 }

 const pause = ms => sleep(ms);

 function errors() {
  return logs.slice();
 }

 async function close() {
  try { ws.close(); } catch {}
  try { child.kill(); } catch {}
 }

 return { viewport, goto, evaluate, screenshot, click, clickAt, wheel, pause, errors, close };
}
