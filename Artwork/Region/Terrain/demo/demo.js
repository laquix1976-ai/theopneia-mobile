// Theopneia region demo - fixed-camera 2.5D renderer.
// Billboards + sprite sheets + light stack. No 3D, no camera rotation.
//
// Controls: drag to pan, wheel to zoom, Space toggles Lahmi walk/attack,
// F toggles the fog, G toggles god rays.  Open index.html next to this file.

const W = 1280, H = 720;
const canvas = document.getElementById("view");
const ctx = canvas.getContext("2d");
const blit = document.createElement("canvas");
blit.width = W; blit.height = H;
const bctx = blit.getContext("2d");

const camera = { x: 120, y: 150, zoom: 1.25 };
let dragging = false, lastX = 0, lastY = 0, mode = "walk", showFog = true, showRays = true;
let cityState = (location.hash || "#idle").slice(1);
const particles = [];
let t = 0;

// ---------------------------------------------------------------- assets
const A = {};
function img(src) {
  const i = new Image();
  i.src = src;
  return i;
}
const FILES = {
  ground: "../ground/ground-lush-512.png",
  steel: "../assets-polished/steel-foundry.png",
  iron: "../assets-polished/iron-vein.png",
  wood: "../assets-polished/woodland-grove.png",
  pond: "../assets-polished/provision-pond.png",
  citadel: "../assets-polished/citadel.png",
  tree0: "../scatter/tree-00.png",
  tree1: "../scatter/tree-01.png",
  tree2: "../scatter/tree-02.png",
  tree3: "../scatter/tree-03.png",
  rock0: "../scatter/rock-00.png",
  rock1: "../scatter/rock-01.png",
  shrub0: "../scatter/shrub-00.png",
  lahmiWalk: "lahmi-walk-left.webp",
  lahmiAttack: "lahmi-attack-left.webp",
  nephilim: "nephilim-attack-left.webp",
  infantry: "infantry.webp",
  cart: "cart.webp",
  dust: "march-dust-v2.webp",
  impact: "attack-impact-v2.webp",
};
let loaded = 0;
const total = Object.keys(FILES).length;
for (const [k, src] of Object.entries(FILES)) {
  A[k] = img(src);
  A[k].onload = () => { loaded++; if (loaded === total) requestAnimationFrame(loop); };
  A[k].onerror = () => { loaded++; if (loaded === total) requestAnimationFrame(loop); };
}

// sheet helpers: Lahmi/Nephilim are 5x5, infantry/cart 5x5, dust 12x1, impact 12x1
function frame(img, i, cols, rows) {
  const fw = img.width / cols, fh = img.height / rows;
  const n = i % (cols * rows);
  return [img, (n % cols) * fw, Math.floor(n / cols) * fh, fw, fh];
}

// ---------------------------------------------------------------- world
const wx = (x) => (x - camera.x) * camera.zoom + W / 2;
const wy = (y) => (y - camera.y) * camera.zoom + H / 2;

const trees = [];
let seed = 12345;
function rnd() { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed / 0x7fffffff; }
for (let i = 0; i < 90; i++) {
  trees.push({ x: rnd() * 2400 - 600, y: rnd() * 1600 - 300, s: 90 + rnd() * 90,
               k: "tree" + Math.floor(rnd() * 4), sway: rnd() * 6.28 });
}
for (let i = 0; i < 30; i++) {
  trees.push({ x: rnd() * 2400 - 600, y: rnd() * 1600 - 300, s: 70 + rnd() * 60,
               k: "rock" + Math.floor(rnd() * 2), sway: 0 });
}

const sites = [
  { k: "pond", x: -260, y: 470, s: 210 },
  { k: "iron", x: 560, y: 60, s: 200 },
];

// march column
const column = [];
for (let i = 0; i < 5; i++) column.push({ t: i * 0.055 });

// ---------------------------------------------------------------- render
function drawSheet(fr, cx, cy, w, alpha = 1, shadow = 0.45) {
  const [im, sx, sy, sw, sh] = fr;
  const h = w * sh / sw;
  if (shadow) {
    ctx.save();
    ctx.globalAlpha = 0.30 * shadow;
    ctx.fillStyle = "#0a0c08";
    ctx.beginPath();
    ctx.ellipse(cx + w * 0.06, cy - h * 0.02, w * 0.46, h * 0.14, 0, 0, 6.283);
    ctx.fill();
    ctx.restore();
  }
  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.drawImage(im, sx, sy, sw, sh, cx - w / 2, cy - h, w, h);
  ctx.restore();
}

function drawSprite(key, cx, cy, w, alpha = 1, shadow = 0.45, sway = 0) {
  const im = A[key];
  if (!im || !im.width) return;
  const h = w * im.height / im.width;
  if (shadow) {
    ctx.save();
    ctx.globalAlpha = 0.32 * shadow;
    ctx.fillStyle = "#0b0d09";
    ctx.beginPath();
    ctx.ellipse(cx + w * 0.07, cy - h * 0.02, w * 0.46, h * 0.13, 0, 0, 6.283);
    ctx.fill();
    ctx.restore();
  }
  ctx.save();
  ctx.globalAlpha = alpha;
  if (sway) {
    ctx.translate(cx, cy);
    ctx.transform(1, 0, Math.sin(t * 1.2 + sway) * 0.03, 1, 0, 0);
    ctx.drawImage(im, -w / 2, -h, w, h);
  } else {
    ctx.drawImage(im, cx - w / 2, cy - h, w, h);
  }
  ctx.restore();
}

function ground() {
  const tile = A.ground;
  if (!tile.width) return;
  const z = 256 * camera.zoom * 0.5;
  const ox = ((-camera.x * camera.zoom) % z + z) % z - z;
  const oy = ((-camera.y * camera.zoom) % z + z) % z - z;
  for (let y = oy; y < H + z; y += z)
    for (let x = ox; x < W + z; x += z) ctx.drawImage(tile, x, y, z, z);
}

function fogAndRays() {
  if (showRays) {
    const g = ctx.createRadialGradient(W * 0.20, -H * 0.10, 10, W * 0.20, -H * 0.10, H * 1.5);
    g.addColorStop(0, "rgba(255,244,210,0.22)");
    g.addColorStop(0.35, "rgba(255,238,196,0.06)");
    g.addColorStop(1, "rgba(255,238,196,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, W, H);
  }
  if (showFog) {
    const drift = Math.sin(t * 0.06) * 40;
    const f = ctx.createRadialGradient(W * 0.35 + drift, H * 0.22, 40, W * 0.35 + drift, H * 0.22, W * 0.55);
    f.addColorStop(0, "rgba(208,216,212,0.30)");
    f.addColorStop(1, "rgba(208,216,212,0)");
    ctx.fillStyle = f;
    ctx.fillRect(0, 0, W, H);
  }
}

function grade() {
  // vignette
  const v = ctx.createRadialGradient(W / 2, H * 0.52, H * 0.25, W / 2, H * 0.52, H * 0.95);
  v.addColorStop(0, "rgba(0,0,0,0)");
  v.addColorStop(1, "rgba(0,0,0,0.42)");
  ctx.fillStyle = v;
  ctx.fillRect(0, 0, W, H);
  // warm/cool split
  ctx.save();
  ctx.globalCompositeOperation = "overlay";
  const w = ctx.createLinearGradient(0, 0, W, H);
  w.addColorStop(0, "rgba(255,226,170,0.12)");
  w.addColorStop(1, "rgba(90,140,190,0.12)");
  ctx.fillStyle = w;
  ctx.fillRect(0, 0, W, H);
  ctx.restore();
}

function bloom() {
  bctx.clearRect(0, 0, W, H);
  bctx.filter = "brightness(1.25) contrast(1.2) blur(14px)";
  bctx.drawImage(canvas, 0, 0);
  bctx.filter = "none";
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  ctx.globalAlpha = 0.22;
  ctx.drawImage(blit, 0, 0);
  ctx.restore();
}

function shadowPass() {
  // drifting cloud shadows
  ctx.save();
  ctx.globalAlpha = 0.10;
  ctx.fillStyle = "#0d1210";
  for (let i = 0; i < 3; i++) {
    const x = ((t * 6 + i * 520) % (W + 900)) - 450;
    ctx.beginPath();
    ctx.ellipse(x, H * (0.28 + i * 0.22), 420, 150, 0, 0, 6.283);
    ctx.fill();
  }
  ctx.restore();
}

function dottedRoute(p0, p1, t0) {
  ctx.save();
  ctx.strokeStyle = "rgba(255,236,178,0.42)";
  ctx.lineWidth = Math.max(1.5, 2.4 * camera.zoom * 0.7);
  ctx.setLineDash([9 * camera.zoom, 9 * camera.zoom]);
  ctx.lineDashOffset = -t0 * 26;
  ctx.beginPath();
  ctx.moveTo(wx(p0.x), wy(p0.y));
  ctx.lineTo(wx(p1.x), wy(p1.y));
  ctx.stroke();
  ctx.restore();
}

function drawCity(cx, cy, w) {
  const im = A.citadel;
  if (!im.width) return;
  const h = w * im.height / im.width;
  const top = cy - h;
  drawSprite("citadel", cx, cy, w, 1, 0.75);

  if (cityState === "shielded") {
    const rx = w * 0.62, ry = h * 0.54;
    const pulse = 1 + Math.sin(t * 1.6) * 0.015;
    const g = ctx.createRadialGradient(cx, top + h * 0.56, rx * 0.15,
                                       cx, top + h * 0.56, rx * pulse);
    g.addColorStop(0, "rgba(120,190,240,0.06)");
    g.addColorStop(0.75, "rgba(96,170,235,0.20)");
    g.addColorStop(1, "rgba(150,210,250,0.02)");
    ctx.save();
    ctx.beginPath();
    ctx.ellipse(cx, top + h * 0.56, rx * pulse, ry * pulse, 0, 0, 6.283);
    ctx.closePath();
    ctx.fillStyle = g;
    ctx.fill();
    ctx.strokeStyle = "rgba(178,224,252,0.42)";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();
  }

  if (cityState === "attack") {
    const fx = cx + w * 0.10, fy = top + h * 0.30;
    const flick = 0.82 + Math.sin(t * 13) * 0.10 + Math.sin(t * 27.3) * 0.05;
    const g = ctx.createRadialGradient(fx, fy, 2, fx, fy, 60 * flick);
    g.addColorStop(0, "rgba(255,246,214,0.92)");
    g.addColorStop(0.28, "rgba(255,178,76,0.85)");
    g.addColorStop(0.7, "rgba(255,120,36,0.32)");
    g.addColorStop(1, "rgba(255,90,20,0)");
    ctx.save();
    ctx.beginPath();
    ctx.ellipse(fx, fy - 14 * flick, 22 * flick, 42 * flick, 0, 0, 6.283);
    ctx.fillStyle = g;
    ctx.fill();
    ctx.restore();
    if (Math.random() < 0.8) {
      particles.push({ x: fx + (Math.random() - 0.5) * 10, y: fy - 14,
                       vy: -0.45 - Math.random() * 0.35, vx: (Math.random() - 0.5) * 0.5,
                       r: 7 + Math.random() * 8, a: 0.26, kind: "smoke" });
    }
    if (Math.random() < 0.05) {
      particles.push({ x: cx - w * 0.24 + (Math.random() - 0.5) * 30,
                       y: top + h * 0.26 + (Math.random() - 0.5) * 26,
                       kind: "spark", a: 0.9, r: 7 + Math.random() * 5 });
    }
  }
}

function stepParticles() {
  for (let i = particles.length - 1; i >= 0; i--) {
    const p = particles[i];
    if (p.kind === "spark") {
      p.a -= 0.06;
      if (p.a <= 0) { particles.splice(i, 1); continue; }
      ctx.save();
      ctx.globalAlpha = p.a;
      ctx.strokeStyle = "rgba(255,214,150,0.95)";
      ctx.lineWidth = 2;
      for (let k = 0; k < 7; k++) {
        const ang = (k / 7) * 6.283 + p.r;
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(p.x + Math.cos(ang) * p.r * 1.35, p.y + Math.sin(ang) * p.r * 1.35);
        ctx.stroke();
      }
      ctx.restore();
      continue;
    }
    p.x += p.vx || 0;
    p.y += p.vy || 0;
    p.r += p.kind === "smoke" ? 0.55 : 0.08;
    p.a -= p.kind === "smoke" ? 0.0075 : 0.012;
    if (p.a <= 0) { particles.splice(i, 1); continue; }
    ctx.save();
    ctx.globalAlpha = p.a;
    ctx.fillStyle = p.kind === "smoke" ? "rgba(96,92,86,1)" : "rgba(255,176,86,1)";
    ctx.beginPath();
    ctx.arc(p.x, p.y, p.r, 0, 6.283);
    ctx.fill();
    ctx.restore();
  }
}

function loop() {
  t += 1 / 60;
  ctx.clearRect(0, 0, W, H);
  ground();

  const items = [];
  for (const tr of trees) {
    const sx = wx(tr.x), sy = wy(tr.y);
    if (sx < -400 || sx > W + 400 || sy < -400 || sy > H + 400) continue;
    items.push({ y: tr.y, draw: () => drawSprite(tr.k, sx, sy, tr.s * camera.zoom, 1, 0.4, tr.sway) });
  }
  for (const s of sites) {
    const sx = wx(s.x), sy = wy(s.y);
    items.push({ y: s.y, draw: () => drawSprite(s.k, sx, sy, s.s * camera.zoom, 1, 0.6) });
  }
  const p0 = { x: -320, y: 340 }, p1 = { x: 250, y: 300 };
  dottedRoute(p0, p1, t);

  {
    const sx = wx(120), sy = wy(300);
    items.push({ y: 300, draw: () => drawCity(sx, sy, 300 * camera.zoom) });
  }
  column.forEach((c, i) => {
    const p = (c.t + t * 0.035 + i * 0.02) % 1;
    const x = p0.x + (p1.x - p0.x) * p;
    const y = p0.y + (p1.y - p0.y) * p;
    const sx = wx(x), sy = wy(y);
    const fr = frame(A.infantry, Math.floor(t * 10 + i * 3), 5, 5);
    const frD = frame(A.dust, Math.floor(t * 10 + i * 2), 12, 1);
    items.push({ y: y - 1, draw: () => {
      drawSheet(frD, sx - 12 * camera.zoom, sy + 5, 48 * camera.zoom, 0.5, 0);
      drawSheet(fr, sx, sy, 95 * camera.zoom, 1, 0.4);
    }});
  });
  // Lahmi
  {
    const sx = wx(470), sy = wy(430);
    const sheet = mode === "walk" ? A.lahmiWalk : A.lahmiAttack;
    const fr = frame(sheet, Math.floor(t * 9), 5, 5);
    items.push({ y: 430, draw: () => {
      drawSheet(fr, sx, sy, 190 * camera.zoom, 1, 0.7);
      if (mode === "attack" && Math.floor(t * 9) % 25 === 20) {
        const imp = frame(A.impact, Math.floor(t * 20), 12, 1);
        drawSheet(imp, sx + 150 * camera.zoom, sy - 90 * camera.zoom, 220 * camera.zoom, 0.9, 0);
      }
    }});
  }

  items.sort((a, b) => a.y - b.y);
  for (const it of items) it.draw();
  stepParticles();

  fogAndRays();
  shadowPass();
  grade();
  bloom();
  requestAnimationFrame(loop);
}

// ---------------------------------------------------------------- input
canvas.addEventListener("mousedown", (e) => { dragging = true; lastX = e.clientX; lastY = e.clientY; });
window.addEventListener("mouseup", () => { dragging = false; });
window.addEventListener("mousemove", (e) => {
  if (!dragging) return;
  camera.x -= (e.clientX - lastX) / camera.zoom;
  camera.y -= (e.clientY - lastY) / camera.zoom;
  lastX = e.clientX; lastY = e.clientY;
});
canvas.addEventListener("wheel", (e) => {
  e.preventDefault();
  camera.zoom = Math.min(3.2, Math.max(0.8, camera.zoom * (e.deltaY > 0 ? 0.92 : 1.08)));
}, { passive: false });
const stateEl = document.getElementById("state");
if (stateEl) stateEl.textContent = cityState;
window.addEventListener("keydown", (e) => {
  if (e.code === "Space") { mode = mode === "walk" ? "attack" : "walk"; e.preventDefault(); }
  if (e.key === "c" || e.key === "C") {
    cityState = cityState === "idle" ? "shielded" : cityState === "shielded" ? "attack" : "idle";
    const el = document.getElementById("state");
    if (el) el.textContent = cityState;
  }
  if (e.key === "f") showFog = !showFog;
  if (e.key === "g") showRays = !showRays;
});
