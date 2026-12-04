import { regionCamera, regionProjection } from './region-projection.mjs';
import { createStateGrid, layers, regionSize, ringAt } from './region-grid.js';
import { allSites, footprintOf, plannedSites, primaryStronghold, siteAt, siteById, siteLabel } from './region-sites.mjs';
const select = id => document.getElementById(id);
const region = select('region');
const canvas = select('region-map');
const context = canvas.getContext('2d');
const viewSwitch = select('view-switch');
const span = regionSize;
// My City and every other fixed site resolve from the shared record so the
// painted view and the planning grid cannot drift apart again.
const city = { x: siteById('city').x, y: siteById('city').y };
const camera = { ...city, scale: 2.8 };
const regionOptions = new URLSearchParams(location.search);
const diamondPreview = regionOptions.has('diamond');
const diamond = regionProjection(regionCamera.pitch, regionCamera.yaw, 1);
const inspectFootprints = regionOptions.has('footprints');
const revisedArt = regionOptions.get('region-art') === 'next' || regionOptions.get('region') === 'grid';
const pointers = new Map();
let pending = false;
let moved = false;

function load(source) {
 const image = new Image();
 image.onload = schedule;
 image.src = '/assets/' + source;
 return image;
}

const grounds = ['regionmeadowdetail.webp', 'ground-dry.png', 'ground-arid.png'].map(load);
const terrain = document.createElement('canvas');
terrain.width = terrain.height = span * 2;
const terrainContext = terrain.getContext('2d');
let terrainReady = false;
const riverCourse = 'M 355 -20 C 366 119 305 182 329 265 S 434 317 407 430 S 311 513 350 616 S 502 745 472 857 S 389 1003 450 1220';
const tributaryCourse = 'M 1140 166 C 1000 232 873 192 774 293 S 687 405 572 406 C 506 407 452 369 426 387 Q 419 392 414 408';
const river = new Path2D(riverCourse);
const tributary = new Path2D(tributaryCourse);

function shapeChannel(course, halfWidth, tapers = false) {
 const guide = document.createElementNS('http://www.w3.org/2000/svg', 'path');
 guide.setAttribute('d', course);
 const length = guide.getTotalLength();
 const stations = [];
 for (let distance = 0; distance <= length; distance += 2) {
  const { x, y } = guide.getPointAtLength(distance);
  const next = guide.getPointAtLength(Math.min(length, distance + 1));
  const heading = Math.atan2(next.y - y, next.x - x);
  const width = halfWidth * (1 + .19 * Math.sin(distance / 29) + .1 * Math.sin(distance / 8));
  const taper = tapers ? .57 + .43 * Math.min(1, (length - distance) / 44) : 1;
  stations.push({ x, y, nx: -Math.sin(heading), ny: Math.cos(heading), width: width * taper, distance });
 }
 function band(extra, widthScale = 1, drift = 0) {
  const path = new Path2D();
  function edge(points, side) {
   for (const point of points) {
    const { x, y, nx, ny, width, distance } = point;
    const fringe = extra * (1 + .24 * Math.sin(distance * 1.31 + side));
    const offset = (width * widthScale + fringe) * side + drift * Math.sin(distance / 26);
    path.lineTo(x + nx * offset, y + ny * offset);
   }
  }
  edge(stations, 1);
  edge([...stations].reverse(), -1);
  path.closePath();
  return path;
 }
 return {
  feather: band(4.2), gravel: band(2.4), mud: band(1.1),
  water: band(0),
  current: band(0, .43, halfWidth * -.27), stations
 };
}
const riverArt = revisedArt ? [
 shapeChannel(riverCourse, 5.3), shapeChannel(tributaryCourse, 3.6, true)
] : [];
const trails = new Path2D('M 262 416 C 290 408 317 430 351 442 C 377 479 414 498 468 497 S 518 542 527 545 S 568 589 600 600');
// One world unit is one Region tile. Rivergate resolves from the shared
// fixed-site record: it is the WESTERN stronghold, at (385, 600).
const rivergate = { x: primaryStronghold.x, y: primaryStronghold.y };
// Image-space registration is measured from the ground contact in each sprite.
const buildingSprites = Object.freeze({
 town: { tiles: 2, groundWidth: 978, anchor: [599, 1135] },
 // Rivergate's art is registered to its real 8 x 8 stronghold footprint, which
 // Phillip verified fills the plot at local zoom. No blanket art multiplier is
 // applied: the sprite must not overrun the neighbouring plots.
 rivergate: { tiles: footprintOf('stronghold'), groundWidth: 816.91752, anchor: [424.3300, 479.6044] },
 quarry: { tiles: 2, groundWidth: 246, anchor: [123, 138] },
 iron: { tiles: 2, groundWidth: 252, anchor: [127, 111] },
 wood: { tiles: 2, groundWidth: 750, anchor: [384, 558] },
 food: { tiles: 2, groundWidth: 254, anchor: [127, 126] },
 hall: { tiles: 3, groundWidth: 332, anchor: [166, 188] },
 pillar: { tiles: 1, groundWidth: 242, anchor: [128, 523] },
});
const bridge = { x: 385, y: 490, angle: -.13 };
const crossingRoad = new Path2D('M 262 417 C 270 426 280 429 294 425 C 333 417 333 460 343 483 C 348 494 359 493 369 492 L 401 488 C 429 484 451 485 470 498 C 490 511 507 534 527 545 S 568 589 600 600');
const landscape = [
 { path: 'M -60 212 C 80 134 155 143 255 208 S 260 298 192 300 S 70 273 -60 373 Z', color: '#293c2b80' },
 { path: 'M 20 629 C 137 532 232 562 287 628 S 284 761 176 807 S 57 799 -45 864 Z', color: '#31492989' },
 { path: 'M 725 68 C 804 15 956 60 1048 17 S 1214 11 1240 135 C 1104 115 1014 193 928 175 S 809 126 725 68 Z', color: '#253c2e85' },
 { path: 'M 785 303 C 874 275 979 322 1047 338 S 1171 311 1245 360 L 1242 469 C 1105 434 1114 480 995 433 S 831 404 785 303 Z', color: '#4b472d83' },
 { path: 'M 710 728 C 784 675 886 704 923 791 S 1072 904 1116 1011 C 1000 988 976 975 879 932 S 770 804 710 728 Z', color: '#3d47307d' },
 { path: 'M 470 510 C 559 478 629 475 710 532 S 747 653 679 704 S 510 680 466 617 Z', color: '#cfac676a' }
];
const claim = new Path2D('M 310 372 L 368 372 L 368 395 L 456 395 L 456 455 L 420 455 L 420 483 L 345 483 L 345 453 L 310 453 Z');
// The artwork can rise above the ground, but each Pillar occupies one map tile.
const pillarFootprint = 1;
const poolOutlet = new Path2D('M 213 450 C 233 472 246 469 252 483 S 281 504 306 499 S 346 515 367 512');
const groveCenters = [
 [197, 383, 26], [224, 349, 19], [314, 387, 16],
 [224, 472, 15], [271, 508, 16], [322, 540, 28],
 [374, 397, 20], [425, 468, 17], [383, 543, 23], [462, 447, 24]
];
const groveTrees = groveCenters.flatMap(([x, y, spread], grove) =>
 Array.from({ length: 8 }, (_, index) => {
  const angle = index * 2.4 + grove;
  const radius = spread * Math.sqrt(index / 8);
  return {
   x: x + Math.cos(angle) * radius,
   y: y + Math.sin(angle) * radius * .69,
   width: 5 + ((grove * 7 + index * 11) % 13) / 3
  };
 })
).sort((a, b) => a.y - b.y);
const territoryPillars = [
 { x: 313, y: 423 },
 { x: 340, y: 428 },
 { x: revisedArt ? 348 : 365, y: revisedArt ? 450 : 447 },
 { x: revisedArt ? 419 : 405, y: 449 },
 { x: revisedArt ? 452 : 429, y: revisedArt ? 407 : 418 }
];
const landmarks = [
 { x: 228, y: 365, art: 'trees', width: 22 },
 { x: 218, y: 389, art: 'trees', width: 27 },
 { x: 206, y: 387, art: 'trees', width: 22 },
 { x: 205, y: 454, art: 'pond', width: 27, label: 'Fisher’s Pool' },
 { x: 287, y: 370, art: 'ridge', width: 61 },
 { x: siteById('quarry').x, y: siteById('quarry').y, art: 'quarry', width: revisedArt ? 32 : 17,
   label: revisedArt ? 'Quarry of Resolve' : 'Stone Quarry', regionSite: revisedArt },
 { x: revisedArt ? rivergate.x : 351, y: revisedArt ? rivergate.y : 442, art: revisedArt ? 'rivergate' : 'citadel', width: 23, label: 'Rivergate Stronghold' },
 { x: revisedArt ? siteById('crucible').x : 411, y: siteById('crucible').y, art: 'iron', width: revisedArt ? 35 : 19,
   label: revisedArt ? 'Crucible Vein' : 'Alliance Iron', regionSite: revisedArt },
 ...(revisedArt ? [
  { x: siteById('mill').x, y: siteById('mill').y, art: 'wood', width: 33, label: 'Woodwarden’s Mill', regionSite: true },
  { x: siteById('grove').x, y: siteById('grove').y, art: 'food', width: 39, label: 'Harvest Grove', regionSite: true },
  { x: siteById('hq-middle').x, y: siteById('hq-middle').y, art: 'hall', width: 41, label: 'Alliance Hall of Communion', regionSite: true },
 ] : []),
 { x: 527, y: 545, art: 'grove', width: 22, label: 'Olive Grove' },
 { x: 600, y: 600, art: 'objective', width: 0 },
 { ...city, art: 'town', width: revisedArt ? 43 : 29, label: 'My City' }
].map(item => {
 const registration = revisedArt && buildingSprites[item.art];
 return registration ? { ...item, width: registration.tiles, footprint: registration.tiles } : item;
}).sort((a, b) => a.y - b.y);

function mirroredTexture(image) {
 const tile = document.createElement('canvas');
 const size = image.naturalWidth;
 tile.width = tile.height = size * 2;
 const brush = tile.getContext('2d');
 for (const y of [0, 1]) {
  for (const x of [0, 1]) {
   brush.setTransform(x ? -1 : 1, 0, 0, y ? -1 : 1, x * size * 2, y * size * 2);
   brush.drawImage(image, 0, 0, size, size);
  }
 }
 return tile;
}

function prepareTerrain() {
 if (terrainReady || grounds.some(image => !image.naturalWidth)) return;
 terrainReady = true;
 const ctx = terrainContext;
 function ground(image, inset, feather) {
  const pattern = ctx.createPattern(inset ? image : mirroredTexture(image), 'repeat');
  pattern.setTransform(new DOMMatrix().scale(inset ? .45 : .5));
  if (!inset) {
   ctx.fillStyle = pattern;
   ctx.fillRect(0, 0, terrain.width, terrain.height);
   return;
  }
  const layer = document.createElement('canvas');
  layer.width = layer.height = terrain.width;
  const brush = layer.getContext('2d');
  brush.fillStyle = pattern;
  brush.fillRect(0, 0, layer.width, layer.height);
  brush.globalCompositeOperation = 'destination-in';
  const side = layer.width - inset * 2;
  brush.filter = 'blur(' + feather + 'px)';
  brush.fillStyle = '#fff';
  brush.beginPath();
  brush.roundRect(inset, inset, side, side, 185);
  brush.fill();
  ctx.save();
  if (revisedArt) ctx.globalAlpha = .52;
  ctx.drawImage(layer, 0, 0);
  ctx.restore();
 }
 ground(grounds[0], 0, 0);
 ground(grounds[1], 600, revisedArt ? 125 : 48);
 ground(grounds[2], 900, revisedArt ? 103 : 38);
 ctx.setTransform(2, 0, 0, 2, 0, 0);
 ctx.filter = 'blur(21px)';
 for (const belt of landscape) {
  ctx.fillStyle = belt.color;
  if (revisedArt) ctx.globalAlpha = .62;
  ctx.fill(new Path2D(belt.path));
 }
 ctx.globalAlpha = 1;
 ctx.filter = 'none';
 ctx.lineCap = 'round';
 if (revisedArt) {
  for (let index = 0; index < 96; index++) {
   const x = (index * 197 + 53) % 1200;
   const y = (index * 313 + 79) % 1200;
   const radius = 25 + (index * 73) % 78;
   const meadow = ctx.createRadialGradient(x, y, 0, x, y, radius);
   meadow.addColorStop(0, ['#b7a56756', '#3c59374d', '#8c735749'][index % 3]);
   meadow.addColorStop(1, '#0000');
   ctx.fillStyle = meadow;
   ctx.fillRect(x - radius, y - radius, radius * 2, radius * 2);
  }
 }
}

const terrainPlate=load('region-overview.png');
const detailImages=['lush','transition','dry','arid'].map(name=>load('terrain-'+name+'.png'));
const terrainForest=load('terrain-forest.png');
const terrainLimestone=load('terrain-limestone.png');
let terrainPatterns;

function blendedGroundTile(image) {
 const tile=document.createElement('canvas');
 const patch=document.createElement('canvas');
 tile.width=tile.height=768;
 patch.width=patch.height=340;
 const brush=tile.getContext('2d');
 const stamp=patch.getContext('2d');
 brush.drawImage(image,0,0,768,768);
 for (let row=0;row<4;row++) for (let col=0;col<4;col++) {
  const hash=(Math.imul(row+13,374761393)^Math.imul(col+29,668265263))>>>0;
  stamp.setTransform(1,0,0,1,0,0);
  stamp.clearRect(0,0,340,340);
  stamp.save();
  stamp.translate(170,170);
  stamp.rotate(hash%628/100);
  stamp.drawImage(image,-256+(hash%37)-18,-256+((hash>>>8)%37)-18,512,512);
  stamp.restore();
  stamp.globalCompositeOperation='destination-in';
  const mask=stamp.createRadialGradient(170,170,60,170,170,169);
  mask.addColorStop(0,'#fff');
  mask.addColorStop(1,'#fff0');
  stamp.fillStyle=mask;
  stamp.fillRect(0,0,340,340);
  stamp.globalCompositeOperation='source-over';
  const x=col*192-170+(hash%51)-25;
  const y=row*192-170+((hash>>>11)%51)-25;
  for (const ox of [-768,0,768]) for (const oy of [-768,0,768]) brush.drawImage(patch,x+ox,y+oy);
 }
 return tile;
}

function paintAuthoredTerrain(x,y,width,height) {
 if (!terrainPlate.naturalWidth || detailImages.some(image=>!image.naturalWidth) || width<=0 || height<=0) return false;
 const ratio=terrainPlate.naturalWidth/span;
 context.drawImage(terrainPlate,x*ratio,y*ratio,width*ratio,height*ratio,x,y,width,height);
 terrainPatterns ??= detailImages.map(image=>{
  const tile=blendedGroundTile(image);
  const pattern=context.createPattern(tile,'repeat');
  pattern.setTransform(new DOMMatrix().scale(68/tile.width));
  return pattern;
 });
 const insets=[0,300,450,552,600];
 const blend=.46+Math.min(.22,camera.scale*.045);
 for (let index=0;index<4;index++) {
  const outer=insets[index];
  const inner=insets[index+1];
  const ring=new Path2D();
  ring.rect(outer,outer,span-2*outer,span-2*outer);
  if (inner<600) ring.rect(inner,inner,span-2*inner,span-2*inner);
  context.save();
  context.clip(ring,'evenodd');
  context.globalAlpha=blend;
  context.fillStyle=terrainPatterns[index];
  context.fillRect(x,y,width,height);
  context.restore();
 }
 return true;
}

function drawWaterways(ctx) {
 ctx.save();
 ctx.lineCap = 'round';
 if (revisedArt) {
  ctx.strokeStyle = '#554c3970';
  ctx.lineWidth = 5;
  ctx.stroke(poolOutlet);
  ctx.strokeStyle = '#426a5d';
  ctx.lineWidth = 2.9;
  ctx.stroke(poolOutlet);
  ctx.strokeStyle = '#77968b80';
  ctx.lineWidth = .75;
  ctx.stroke(poolOutlet);
  // Round the trail into the ramp and break up the shoulders like worn earth.
  const approach = new Path2D('M 350.1 486 Q 351 484.9 352.1 485.7 C 352.7 487.7 351.5 490.3 351.7 491 Q 349.7 492 347.6 490.5 C 349 490.5 350.2 488.7 350.1 486 Z');
  ctx.strokeStyle = '#7764406b';
  ctx.lineWidth = 1.5;
  ctx.stroke(approach);
  ctx.fillStyle = '#9d8358';
  ctx.fill(approach);
  ctx.strokeStyle = '#705a3b70';
  ctx.lineWidth = .55;
  ctx.stroke(new Path2D('M 351 486 Q 351.2 489 349.8 491'));
  ctx.strokeStyle = '#68543675';
  ctx.lineWidth = 1.65;
  ctx.stroke(crossingRoad);
  ctx.strokeStyle = '#ac9165';
  ctx.lineWidth = 1.15;
  ctx.stroke(crossingRoad);
  ctx.strokeStyle = '#66503688';
  ctx.lineWidth = .22;
  ctx.stroke(crossingRoad);
 } else {
  ctx.strokeStyle = '#b29d636d';
  ctx.lineWidth = 4;
  ctx.stroke(trails);
 }
 if (revisedArt) {
  const layers = [
   ['feather', '#79694b38'], ['gravel', '#8a795a67'], ['mud', '#6c6047a8'],
   ['water', '#426d64'], ['current', '#38635d']
  ];
  for (const [layer, color] of layers) {
   ctx.fillStyle = color;
   for (const channel of riverArt) ctx.fill(channel[layer]);
  }
  for (const { stations } of riverArt) {
   for (let index = 8; index + 7 < stations.length; index += 11) {
    const start = stations[index];
    const end = stations[index + 7];
    const side = Math.sin(index / 13) > 0 ? 1 : -1;
    const light = ctx.createLinearGradient(start.x, start.y, end.x, end.y);
    light.addColorStop(0, '#93b5a400');
    light.addColorStop(.5, '#93b5a447');
    light.addColorStop(1, '#93b5a400');
    ctx.strokeStyle = light;
    ctx.lineWidth = .48 + .7 * Math.abs(Math.sin(index));
    ctx.beginPath();
    for (let step = index; step <= index + 7; step++) {
     const { x, y, nx, ny, width } = stations[step];
     ctx.lineTo(x + nx * width * .65 * side, y + ny * width * .65 * side);
    }
    ctx.stroke();
   }

   for (let index = 5; index < stations.length; index += 4) {
    const { x, y, nx, ny, width } = stations[index];
    const side = index % 3 === 0 ? 1 : -1;
    const offset = (width + 1.1 + .8 * Math.sin(index * 2.1)) * side;
    const bankX = x + nx * offset;
    const bankY = y + ny * offset;
    if (Math.hypot(bankX - bridge.x, bankY - bridge.y) < 12) continue;
    ctx.fillStyle = index % 5 === 0 ? '#ad966988' : '#494b3690';
    ctx.beginPath();
    ctx.ellipse(bankX, bankY, .7, .38, index, 0, Math.PI * 2);
    ctx.fill();
    if (index % 7 < 2) {
     ctx.strokeStyle = '#6f713dba';
     ctx.lineWidth = .42;
     ctx.stroke(new Path2D(`M ${bankX - .8} ${bankY} q .1 -1.8 -.7 -2.9 M ${bankX} ${bankY} q .3 -2.2 .9 -3.1 M ${bankX + .6} ${bankY} l 1.2 -1.7`));
    }
   }
  }
  ctx.fillStyle = '#9c8a60';
  ctx.fill(new Path2D('M 424 388 Q 417 395 415 402 Q 415 395 418 391 Z'));

 } else {
  ctx.strokeStyle = '#beac775b';
  ctx.lineWidth = 15;
  ctx.stroke(tributary);
  ctx.strokeStyle = '#375c59';
  ctx.lineWidth = 6;
  ctx.stroke(tributary);
  ctx.strokeStyle = '#aa98634a';
  ctx.lineWidth = 20;
  ctx.lineCap = 'round';
  ctx.stroke(river);
  ctx.strokeStyle = '#294e51';
  ctx.lineWidth = 10;
  ctx.stroke(river);
  ctx.strokeStyle = '#456e6c';
  ctx.lineWidth = 5;
  ctx.stroke(river);
 }
 if (revisedArt) {
  ctx.save();
  ctx.translate(bridge.x, bridge.y);
  ctx.rotate(bridge.angle);
  ctx.scale(.64,.34);
  // The terrain cache composites the water shadow before the masonry.
  const shadow = ctx.createRadialGradient(1, 3, 1, 1, 3, 13);
  shadow.addColorStop(0, '#12252bd9');
  shadow.addColorStop(1, '#142d3200');
  ctx.fillStyle = shadow;
  ctx.fillRect(-13, -10, 28, 27);
  ctx.fillStyle = '#524b3d';
  ctx.fillRect(-16, -4, 5, 10);
  ctx.fillRect(11, -4, 5, 10);
  ctx.fillStyle = '#474d49';
  ctx.fill(new Path2D('M -15 2 Q 0 -3 15 2 L 15 7 Q 0 0 -15 7 Z'));
  ctx.fillStyle = '#515b55';
  ctx.fill(new Path2D('M -15 -4 Q 0 -8 15 -4 L 15 2 Q 0 -2 -15 2 Z'));
  ctx.strokeStyle = '#6d7064';
  ctx.lineWidth = 1.4;
  ctx.stroke(new Path2D('M -15 -4 Q 0 -8 15 -4 M -15 2 Q 0 -2 15 2'));
  ctx.strokeStyle = '#abc9b5cf';
  ctx.lineWidth = .85;
  ctx.stroke(new Path2D('M -6 8 q 2 1 4 0 M 4 8 q 2 1 4 0'));
  ctx.restore();
 }

 ctx.restore();
}
const trees = load('meadowtrees.webp');
const hills = load('regionhills.webp');
const pillarArt = load('regionpillar.webp');
const artwork = { trees, hills, ridge: load('limestoneridge.webp'), town: load('regiongothicsanctum.webp'), citadel: load('citadel.png'),
 quarry: load('quarry-site.png'), iron: load('iron-vein.png'),
 grove: load('woodland-grove.png'), pond: load('provision-pond.png') };
const nextArt = {
 trees: load('region-next-woodland.png'),
 town: load('region-next-fortress.png'),
 rivergate: load('region-rivergate-grounded.png'),
 wood: load('regionsitewood.webp'),
 quarry: load('region-site-stone.png'),
 iron: load('region-site-iron.png'),
 food: load('region-site-food.png'),
 hall: load('region-site-hall.png'),
};

function regionArtwork(item) {
 const replacement = revisedArt ? nextArt[item.art] : null;
 return replacement?.naturalWidth ? replacement : artwork[item.art === 'rivergate' ? 'citadel' : item.art];
}

function fit() {
 const [width,height] = diamondPreview && gridMode
  ? [Math.abs(diamond.xAxis[0])+Math.abs(diamond.yAxis[0]), diamond.xAxis[1]+diamond.yAxis[1]]
  : [1,1];
 return Math.min(canvas.clientWidth/width, (canvas.clientHeight-116)/height) / span;
}

function mapDelta(x,y) {
 const dx=x/camera.scale;
 const dy=y/camera.scale;
 return diamondPreview && gridMode ? diamond.unproject(dx,dy) : [dx,dy];
}

function coordinates(point) {
 const [x,y]=mapDelta(point.x-canvas.clientWidth/2,point.y-canvas.clientHeight/2);
 return {x:x+camera.x,y:y+camera.y};
}

function constrain() {
 camera.x = Math.max(0, Math.min(span, camera.x));
 camera.y = Math.max(0, Math.min(span, camera.y));
}

function zoom(factor, from = center(), to = from) {
 const anchor = coordinates(from);
 camera.scale = Math.max(fit() * .95, Math.min(inspectFootprints ? 22 : 14, camera.scale * factor));
 const next = coordinates(to);
 camera.x += anchor.x - next.x;
 camera.y += anchor.y - next.y;
 constrain();
 schedule();
}

function center() {
 return { x: canvas.clientWidth / 2, y: canvas.clientHeight / 2 };
}

function sprite(image, x, y, width) {
 if (!image?.naturalWidth) return;
 const height = width * image.naturalHeight / image.naturalWidth;
 context.drawImage(image, x - width / 2, y - height, width, height);
}

function drawFittedSprite(image, x, y, { tiles, groundWidth, anchor }) {
 if (!image?.naturalWidth) return;
 const scale = tiles / groundWidth;
 context.drawImage(image, x - anchor[0] * scale, y - anchor[1] * scale,
   image.naturalWidth * scale, image.naturalHeight * scale);
}

// Preview heraldry shared by the physical flag and the tactical icon.
function allianceFlag(x, y, width) {
 const height = width * 1.35;
 context.save();
 context.translate(x, y);
 context.scale(width, height);
 context.beginPath();
 context.moveTo(-.5, 0);
 context.lineTo(.5, 0);
 context.lineTo(.5, 1);
 context.lineTo(0, .81);
 context.lineTo(-.5, 1);
 context.closePath();
 context.fillStyle = '#21666c';
 context.fill();
 context.lineWidth = .09;
 context.strokeStyle = '#ebca90';
 context.stroke();
 context.fillStyle = '#fff0cc';
 context.beginPath();
 context.moveTo(0, .17);
 context.lineTo(.25, .41);
 context.lineTo(0, .65);
 context.lineTo(-.25, .41);
 context.closePath();
 context.fill();
 context.restore();
}

function nearWater(x, y) {
 context.save();
 context.resetTransform();
 context.lineWidth = 31;
 const blocked = context.isPointInStroke(river, x, y) || context.isPointInStroke(tributary, x, y);
 context.restore();
 return blocked;
}

let grid;
let gridMode = diamondPreview || regionOptions.get('region') === 'grid';
let selectedTile;
// The planned site picked by tapping the painted map. Selection is the only
// time a planned site shows its name, which keeps the painted view clean.
let selectedSite = null;

// Identity for the inspection reading. Both views call this, so a position
// means the same thing whether you arrived from the painted map or the grid.
function describeSite(x, y) {
 const site = siteAt(Math.floor(x), Math.floor(y));
 if (!site) return null;
 return site.status === 'planned' ? siteLabel(site) + ' · unraised' : siteLabel(site);
}

// Names of fixed sites that have no artwork of their own. Read from the shared
// record so the grid and the painted view agree on which sites are unfinished.
const plannedByName = new Set(plannedSites.map(site => site.name));

// Prepared ground must stay clear of scatter, or trees drop onto a surveyed
// plot and the mark reads as a hole rather than a site. Applied to every
// record site, not only the unarted ones: Rivergate's footprint grew from 6 to
// 8 tiles and the legacy hand-tuned disc no longer covers it.
function onReservedGround(x, y, margin = 0) {
 for (const site of allSites) {
  const half = footprintOf(site.kind) / 2 + margin;
  if (Math.abs(x - site.x) < half && Math.abs(y - site.y) < half) return true;
 }
 return false;
}

// A restrained survey mark for a site that has no artwork yet: a soft ground
// patch, a small hollow diamond, and — only once the plot is legible on screen
// — four corner ticks. Deliberately no fill, no dashed box and no always-on
// label, so the painted view still reads as a place rather than an overlay.
// Unfinished sites read as PREPARED GROUND, not as badges: a pale warm plate
// with no edge and no cast shadow, plus survey pegs that resolve out of a pip
// as the plot grows. Keeping the mark ground-plane and shadowless is what
// separates it from a finished sprite at a glance: if it has no height and no
// shadow, nothing is built there.

// Parameters only — the symbol is one primitive shared by every kind.
// `minPip` is a radius floor in CSS px, so rank survives the overview where
// every kind otherwise clamps to the same dot.
const plannedShapes = {
 castle: { inset: .18, padScale: .20, pip: 1.25, minPip: 2.60, pegs: [[-1, -1], [1, -1], [1, 1], [-1, 1]] },
 fortress: { inset: .20, padScale: .16, pip: 1.00, minPip: 1.75, pegs: [[-1, -1], [1, -1], [1, 1], [-1, 1]] },
 facility: { inset: .24, padScale: .18, pip: .75, minPip: 1.55, pegs: [[-1, -1], [1, 1]] },
 // An open arc, never a square: a gathering, not a place.
 rally: { inset: .30, padScale: .14, pip: .75, minPip: 1.55, pegs: [[-.72, .58], [.30, -.86], [.94, .36]] },
};
const plannedShape = kind => plannedShapes[kind] ?? plannedShapes.facility;
const smoothstep = (edge0, edge1, value) => {
 const t = Math.max(0, Math.min(1, (value - edge0) / (edge1 - edge0)));
 return t * t * (3 - 2 * t);
};

// Chamfered block, so a peg reads as a cut stone rather than a UI square.
function pegPath(x, y, halfWidth, halfHeight, chamfer) {
 const cut = Math.min(chamfer, Math.min(halfWidth, halfHeight) * .55);
 const bevel = cut * .72;
 context.beginPath();
 context.moveTo(x - halfWidth + cut, y - halfHeight);
 context.lineTo(x + halfWidth - cut, y - halfHeight);
 context.lineTo(x + halfWidth, y - halfHeight + bevel);
 context.lineTo(x + halfWidth, y + halfHeight - bevel);
 context.lineTo(x + halfWidth - cut, y + halfHeight);
 context.lineTo(x - halfWidth + cut, y + halfHeight);
 context.lineTo(x - halfWidth, y + halfHeight - bevel);
 context.lineTo(x - halfWidth, y - halfHeight + bevel);
 context.closePath();
}

function paintPlannedSite(site, selected = selectedSite === site) {
 // The diamond preview applies a sheared CTM; pixel-constant sizing assumes a
 // uniform one, so the mark is not drawn there.
 if (diamondPreview) return;
 const footprint = footprintOf(site.kind);
 const extent = footprint * camera.scale; // nominal screen width of the plot
 const px = 1 / camera.scale;             // one CSS pixel in world units
 const ink = selected ? '255,225,165' : '230,211,166';
 const boost = selected ? 1.25 : 1;
 const shape = plannedShape(site.kind);

 // Plate: wide enough that the corner pegs land ON its bright band rather than
 // outside its rim, and lifted above the terrain's own mottle.
 context.save();
 context.translate(site.x, site.y);
 context.scale(1, .8);
 const radius = footprint * .72;
 const plate = context.createRadialGradient(0, 0, 0, 0, 0, radius);
 plate.addColorStop(0, 'rgba(230,211,166,' + (selected ? .14 : .10) + ')');
 plate.addColorStop(.66, 'rgba(230,211,166,' + (selected ? .26 : .20) + ')');
 plate.addColorStop(1, 'rgba(230,211,166,0)');
 context.fillStyle = plate;
 context.beginPath();
 context.arc(0, 0, radius, 0, Math.PI * 2);
 context.fill();
 context.restore();

 // One continuous ramp between pegs and pip. Each kind crosses over on its own
 // size, so no whole category appears or vanishes at a zoom threshold.
 const pads = smoothstep(14, 26, extent);
 const pip = 1 - pads;

 if (pads > .01) {
  const corner = (0.5 - shape.inset) * footprint;
  const side = Math.max(3.5, Math.min(extent * shape.padScale, 18));
  const halfWidth = side * .5 * px;
  const halfHeight = side * .5 * .72 * px;
  const chamfer = side * .22 * px;
  const offset = Math.max(1, side * .09) * px;
  context.save();
  context.translate(site.x, site.y);
  for (const [cx, cy] of shape.pegs) {
   const x = cx * corner;
   const y = cy * corner;
   // One-pixel dark support is the whole "physical marker" read.
   context.fillStyle = 'rgba(27,36,24,' + (.22 * pads * boost) + ')';
   pegPath(x + offset, y + offset, halfWidth, halfHeight, chamfer);
   context.fill();
   context.fillStyle = 'rgba(' + ink + ',' + (.42 * pads * boost) + ')';
   pegPath(x, y, halfWidth, halfHeight, chamfer);
   context.fill();
   // A thin bottom shade stops the face reading as flat fill.
   context.fillStyle = 'rgba(27,36,24,' + (.28 * pads * boost) + ')';
   context.fillRect(x - halfWidth, y + halfHeight - px, halfWidth * 2, px);
  }
  context.restore();
 }

 // At pip scale category is not encoded — only presence and rank, by radius.
 if (pip > .01) {
  const pipRadius = Math.max(shape.minPip,
   Math.min((1.2 + .10 * extent) * shape.pip, 3.6)) * px;
  context.save();
  context.translate(site.x, site.y);
  context.fillStyle = 'rgba(27,36,24,' + (.40 * pip * boost) + ')';
  context.beginPath();
  context.arc(0, 0, pipRadius + px, 0, Math.PI * 2);
  context.fill();
  context.fillStyle = 'rgba(' + ink + ',' + (.62 * pip * boost) + ')';
  context.beginPath();
  context.arc(0, 0, pipRadius, 0, Math.PI * 2);
  context.fill();
  context.restore();
 }
}
const layerSettings = new Map(Object.entries(layers).map(([kind,[label,color]]) =>
 [kind,{label,color,visible:true}]));
const gridToggle = select('region-plan-toggle');
const gridTools = select('region-plan-tools');
const artToggle = select('region-plan-art');
artToggle.checked = regionOptions.has('art') && !diamondPreview;
artToggle.disabled = diamondPreview;
artToggle.onchange = schedule;
const tileGridToggle = select('region-plan-tile-grid');
tileGridToggle.checked = regionOptions.has('tile-grid');
tileGridToggle.onchange = schedule;


for (const [kind,settings] of layerSettings) {
 const label = document.createElement('label');
 const visible = document.createElement('input');
 visible.type = 'checkbox';
 visible.checked = true;
 visible.onchange = () => { settings.visible = visible.checked; schedule(); };
 const color = document.createElement('input');
 color.type = 'color';
 color.value = settings.color;
 color.setAttribute('aria-label',settings.label+' color');
 color.oninput = () => { settings.color = color.value; schedule(); };
 label.append(visible,settings.label,color);
 select('region-plan-layers').append(label);
}

function setGrid(open) {
 gridMode = open;
 gridToggle.setAttribute('aria-pressed',String(open));
 gridTools.hidden = !open;
 if (open) {
  grid ??= createStateGrid([[river,10.6],[tributary,7.2]]);
  Object.assign(camera,{x:600,y:600,scale:fit()});
 }
 schedule();
}

gridToggle.onclick = () => setGrid(!gridMode);
select('region-jump').onsubmit = event => {
 event.preventDefault();
 const fields = event.currentTarget.elements;
 const x = fields.x.valueAsNumber;
 const y = fields.y.valueAsNumber;
 if (!Number.isInteger(x) || !Number.isInteger(y) || x<0 || y<0 || x>=span || y>=span) return;
 selectedTile={x,y};
 Object.assign(camera,{x:x+.5,y:y+.5,scale:10});
 gridTools.open=false;
 schedule();
};

const gridSpriteKeys = {city:'town',hq:'hall',timber:'wood',stone:'quarry',iron:'iron',food:'food',stronghold:'rivergate',pillar:'pillar'};

function paintGridSite(site) {
 const key=gridSpriteKeys[site.kind];
 const registration=buildingSprites[key];
 const image=key==='pillar' ? pillarArt : nextArt[key];
 if (!registration || !image?.naturalWidth) return false;
 const x=site.x+site.size/2;
 const y=site.y+site.size/2;
 if (key==='rivergate') {
  context.save();
  context.translate(x-.65,y+.65);
  context.scale(1,.69);
  const apron=context.createRadialGradient(-.85,1,.4,-.85,1,7.5);
  apron.addColorStop(0,'#a98b59ef');
  apron.addColorStop(1,'#a98b5900');
  context.fillStyle=apron;
  context.fillRect(-9,-9,18,18);
  for (let i=0;i<18;i++) {
   const a=i*2.399;
   const distance=3.15+(i%5)*.31;
   context.fillStyle=i%3===0 ? '#a696796b' : '#6f644e65';
   context.beginPath();
   context.ellipse(Math.cos(a)*distance,Math.sin(a)*distance,.13+i%4*.075,.09+i%3*.062,a,0,Math.PI*2);
   context.fill();
  }
  context.translate(-1.3,1.1);
  context.rotate(-.33);
  context.scale(1.8,.95);
  const shadow=context.createRadialGradient(0,0,.24,0,0,1.55);
  shadow.addColorStop(0,'#17120cdb');
  shadow.addColorStop(.53,'#1e170f88');
  shadow.addColorStop(1,'#17151100');
  context.fillStyle=shadow;
  context.fillRect(-2,-2,4,4);
  context.restore();
  drawRivergateAtZoom(image,x,y,{...registration,tiles:site.size});
 } else {
  drawFittedSprite(image,x,y,{...registration,tiles:site.size});
 }
 if (key==='pillar') allianceFlag(x,y-1.58,.65);
 return true;
}

let rivergateSizes;
function drawRivergateAtZoom(image,x,y,registration) {
 if (!rivergateSizes) {
  rivergateSizes=[64,72,96,128,192,384].map(width=>{
   const canvas=document.createElement('canvas');
   const ratio=width/image.naturalWidth;
   canvas.width=width;
   canvas.height=Math.round(image.naturalHeight*ratio);
   const brush=canvas.getContext('2d');
   brush.imageSmoothingQuality='high';
   brush.drawImage(image,0,0,width,canvas.height);
   return canvas;
  });
 }
 const {tiles,groundWidth,anchor}=registration;
 const scale=tiles/groundWidth;
 const width=image.naturalWidth*scale;
 const pixelWidth=width*camera.scale*Math.min(devicePixelRatio,2);
 const texture=rivergateSizes.find(mip=>mip.width>=pixelWidth) ?? image;
 context.drawImage(texture,x-anchor[0]*scale,y-anchor[1]*scale,width,image.naturalHeight*scale);
}

function paintBattleScars() {
 for (const {x,y,size} of grid.scars) {
  const half=size/2;
  context.save();
  context.translate(x,y);
  const edgePoints=[];
  const outline=new Path2D();
  for (let edge=0;edge<4;edge++) {
   let distance=0;
   let index=0;
   while (distance<size) {
    const along=distance-half;
    const phase=edge*29+index*17+x*.15+y*.31;
    const reach=half+Math.sin(phase*.7)*1.55+Math.sin(phase*.27)*.74;
    edgePoints.push([[along,-reach],[reach,along],[-along,reach],[-reach,-along]][edge]);
    distance+=1.6+2.9*(.5+.5*Math.sin(phase*2.13));
    index++;
   }
  }
  const midpoint=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2];
  outline.moveTo(...midpoint(edgePoints.at(-1),edgePoints[0]));
  edgePoints.forEach((point,index)=>outline.quadraticCurveTo(...point,...midpoint(point,edgePoints[(index+1)%edgePoints.length])));
  outline.closePath();
  const soil=context.createLinearGradient(-half,-half,half,half);
  soil.addColorStop(0,'#625343');
  soil.addColorStop(.56,'#584a3d');
  soil.addColorStop(1,'#655444');
  context.lineJoin='round';
  context.strokeStyle='#79634a29';
  context.lineWidth=4;
  context.stroke(outline);
  context.strokeStyle='#6e594344';
  context.lineWidth=2.1;
  context.stroke(outline);
  context.fillStyle=soil;
  context.shadowColor='#796449a5';
  context.shadowBlur=5*camera.scale;
  context.fill(outline);
  context.shadowBlur=0;
  if (camera.scale>=.65) {
   for (const [index,[px,py]] of edgePoints.entries()) {
    if (index%7===0 || index%5===1) continue;
    const angle=Math.atan2(py,px);
    context.fillStyle=index%3===0 ? '#77774755' : '#8b765236';
    context.beginPath();
    context.ellipse(px,py,.6+index%7*.14,.25+index%4*.1,angle+Math.sin(index*3)*.8,0,Math.PI*2);
    context.fill();
   }
   context.clip(outline);
   if (terrainReady) {
    context.save();
    context.globalCompositeOperation='soft-light';
    context.globalAlpha=.47;
    context.drawImage(terrain,(x-half-3)*2,(y-half-3)*2,(size+6)*2,(size+6)*2,-half-3,-half-3,size+6,size+6);
    context.restore();
   }
   for (let i=0;i<25;i++) {
    const dx=((i*41+x)%89)/89*size-half;
    const dy=((i*23+y)%97)/97*size-half;
    const radius=2+i%5;
    const wash=context.createRadialGradient(dx,dy,0,dx,dy,radius);
    wash.addColorStop(0,i%2 ? '#a491682c' : '#33271b31');
    wash.addColorStop(1,'#79634a00');
    context.fillStyle=wash;
    context.fillRect(dx-radius,dy-radius,radius*2,radius*2);
   }
   for (let i=0;i<230;i++) {
    const dx=((i*73+x)%229)/229*size-half;
    const dy=((i*41+y)%233)/233*size-half;
    const angle=i*2.399+Math.sin(i*i*.43)*1.75;
    context.fillStyle=i%3===0 ? '#ad957022' : '#29241c22';
    context.beginPath();
    context.ellipse(dx,dy,i%9===0 ? .48 : .1+i%5*.047,.07+i%4*.037,angle,0,Math.PI*2);
    context.fill();
   }
  }
  context.restore();
 }
}

function paintGrid(cx,cy) {
 context.save();
 context.beginPath();
 context.rect(0,0,span,span);
 context.clip();
 const scale=camera.scale;
 const corners=[coordinates({x:0,y:0}),coordinates({x:2*cx,y:0}),
  coordinates({x:0,y:2*cy}),coordinates({x:2*cx,y:2*cy})];
 const left=Math.max(0,Math.floor(Math.min(...corners.map(p=>p.x))));
 const right=Math.min(span,Math.ceil(Math.max(...corners.map(p=>p.x))));
 const top=Math.max(0,Math.floor(Math.min(...corners.map(p=>p.y))));
 const bottom=Math.min(span,Math.ceil(Math.max(...corners.map(p=>p.y))));
 for (const [x,y,size,color] of [[0,0,span,'#39493c'],[300,300,600,'#536047'],[450,450,300,'#667151']]) {
  context.fillStyle=color;
  context.fillRect(x,y,size,size);
 }
 const art=artToggle.checked;
 if (art) {
  prepareTerrain();
  if (!paintAuthoredTerrain(left,top,right-left,bottom-top) && terrainReady) context.drawImage(terrain,left*2,top*2,(right-left)*2,(bottom-top)*2,left,top,right-left,bottom-top);
  paintBattleScars();
 }
 const reserve=layerSettings.get('reserve');
 if (reserve.visible && !art) {
  context.fillStyle=reserve.color;
  context.fillRect(grid.reserve.x,grid.reserve.y,grid.reserve.size,grid.reserve.size);
 }
 for (const kind of ['water','mountain']) {
  const settings=layerSettings.get(kind);
  if (!settings.visible) continue;
  context.fillStyle=context.strokeStyle=settings.color;
  context.fill(grid.terrainPaths[kind]);
  if (kind==='water') {
   context.lineWidth=10.6;
   context.stroke(river);
   context.lineWidth=7.2;
   context.stroke(tributary);
  }
 }
 if (art && scale>=.58) {
  if (layerSettings.get('mountain').visible) {
   for (const [kind,x,y,rx,ry] of grid.terrainShapes) {
    if (kind==='mountain' && x+rx>=left && x-rx<=right && y+ry>=top && y-ry<=bottom) {
     sprite(terrainLimestone.naturalWidth ? terrainLimestone : artwork.ridge,x,y+ry,rx*2);
    }
   }
  }
  for (let row=Math.floor(top/24);row<=Math.floor(bottom/24);row++) {
   for (let col=Math.floor(left/24);col<=Math.floor(right/24);col++) {
    const hash=(Math.imul(col+1,374761393)^Math.imul(row+1,668265263))>>>0;
    if (hash%4===0) continue;
    const x=col*24+4+hash%16;
    const y=row*24+4+(hash>>>12)%16;
    if (grid.scars.some(area=>Math.abs(x-area.x)<area.size/2+8 && Math.abs(y-area.y)<area.size/2+8)) continue;
    if (grid.at(x,y)!=='Open ground' || grid.sites.some(site=>
      Math.abs(x-site.x-site.size/2)<site.size/2+5 && Math.abs(y-site.y-site.size/2)<site.size/2+5)) continue;
    sprite(terrainForest.naturalWidth ? terrainForest : nextArt.trees,x,y,4+(hash%7)*.5);
   }
  }
 }
 const showTileGrid = !art || tileGridToggle.checked;
 if (showTileGrid) {
  const step=scale>=12 ? 1 : scale>=4 ? 4 : scale>=1 ? 10 : 100;
  context.strokeStyle=step===4 ? '#ffffff1c' : '#ffffff27';
  context.lineWidth=1/scale;
  context.beginPath();
  for (let x=Math.ceil(left/step)*step;x<=right;x+=step) {
   context.moveTo(x,top);
   context.lineTo(x,bottom);
  }
  for (let y=Math.ceil(top/step)*step;y<=bottom;y+=step) {
   context.moveTo(left,y);
   context.lineTo(right,y);
  }
  context.stroke();
 }
 const territory=layerSettings.get('territory');
 if (territory.visible) {
  context.fillStyle=territory.color;
  context.globalAlpha=.28;
  for (const site of grid.sites) {
   if (site.kind!=='hq' && site.kind!=='pillar') continue;
   const claim=site.kind==='hq' ? 15 : 7;
   const inset=(claim-site.size)/2;
   context.fillRect(site.x-inset,site.y-inset,claim,claim);
  }
  context.globalAlpha=1;
 }
 if (!art) for (const site of grid.sites) {
  if (site.kind!=='stronghold' && site.kind!=='fortress') continue;
  const settings=layerSettings.get(site.kind);
  if (!settings.visible) continue;
  const radius=30;
  const x=site.x+site.size/2-radius;
  const y=site.y+site.size/2-radius;
  context.fillStyle=settings.color;
  context.globalAlpha=.12;
  context.fillRect(x,y,radius*2,radius*2);
  context.globalAlpha=.65;
  context.strokeStyle=settings.color;
  context.lineWidth=1/scale;
  context.setLineDash([3/scale,3/scale]);
  context.strokeRect(x,y,radius*2,radius*2);
  context.setLineDash([]);
  context.globalAlpha=1;
 }
 for (const site of grid.sites) {
  const settings=layerSettings.get(site.kind);
  if (!settings.visible || site.x+site.size<left || site.y+site.size<top || site.x>right || site.y>bottom) continue;
  const picks = Boolean(selectedTile && selectedTile.x>=site.x && selectedTile.x<site.x+site.size &&
   selectedTile.y>=site.y && selectedTile.y<site.y+site.size);
  if (art) {
   // The art view never falls back to an opaque planning chip: a site without
   // artwork of its own gets the same restrained mark as in the painted view.
   if (plannedByName.has(site.label) || !gridSpriteKeys[site.kind]) {
    paintPlannedSite({ kind:site.kind, x:site.x+site.size/2, y:site.y+site.size/2 }, picks);
    continue;
   }
   if (scale>=1.9 && paintGridSite(site)) continue;
   // Art exists but did not draw yet (image still loading): no chip either.
   if (scale>=1.9) continue;
  }
  const overview = scale<2;
  const marker = overview ? Math.max(site.size,(['castle','stronghold','fortress'].includes(site.kind) ? 6 : 2)/scale) : site.size;
  const offset=(site.size-marker)/2;
  context.fillStyle=settings.color;
  context.fillRect(site.x+offset,site.y+offset,marker,marker);
 }
 if (selectedTile && showTileGrid) {
  context.strokeStyle='#fff3c4';
  context.lineWidth=2/scale;
  const site=grid.sites.find(item=>selectedTile.x>=item.x && selectedTile.x<item.x+item.size &&
   selectedTile.y>=item.y && selectedTile.y<item.y+item.size);
  context.strokeRect(site?.x ?? selectedTile.x,site?.y ?? selectedTile.y,site?.size ?? 1,site?.size ?? 1);
 }
 context.restore();
 const x=selectedTile?.x ?? Math.min(span-1,Math.floor(camera.x));
 const y=selectedTile?.y ?? Math.min(span-1,Math.floor(camera.y));
 const resolved=describeSite(x,y) ?? grid.at(x,y);
 const narrow = window.matchMedia('(max-width: 600px)').matches;
 select('region-reading').textContent=(narrow && describeSite(x,y) ? '' : ringAt(x,y)+' · ')+x+', '+y+' · '+resolved;
}

function render() {
 pending = false;
 if (region.hidden) return;
 const { x: cx, y: cy } = center();
 const ratio = Math.min(devicePixelRatio, 2);
 const width = Math.round(cx * 2 * ratio);
 const height = Math.round(cy * 2 * ratio);
 if (canvas.width !== width || canvas.height !== height) {
  canvas.width = width;
  canvas.height = height;
 }
 context.setTransform(ratio, 0, 0, ratio, 0, 0);
 context.fillStyle = revisedArt && !gridMode ? '#263e42' : '#233329';
 context.fillRect(0, 0, cx * 2, cy * 2);
 context.translate(cx, cy);
 context.scale(camera.scale, camera.scale);
 if (diamondPreview && gridMode) context.transform(...diamond.xAxis,...diamond.yAxis,0,0);
 context.translate(-camera.x, -camera.y);
 if (gridMode) {
  paintGrid(cx,cy);
  return;
 }
 context.fillStyle = '#747c53';
 context.fillRect(0, 0, span, span);
 prepareTerrain();
 if (terrainReady) {
  const x = Math.max(0, Math.floor(camera.x - cx / camera.scale));
  const y = Math.max(0, Math.floor(camera.y - cy / camera.scale));
  const width = Math.min(span, Math.ceil(camera.x + cx / camera.scale)) - x;
  const height = Math.min(span, Math.ceil(camera.y + cy / camera.scale)) - y;
  if (!revisedArt || !paintAuthoredTerrain(x,y,width,height)) context.drawImage(terrain,x*2,y*2,width*2,height*2,x,y,width,height);
 }
 context.save();
 context.beginPath();
 context.rect(0, 0, span, span);
 context.clip();
 drawWaterways(context);
 context.fillStyle = '#50989734';
 if (revisedArt) context.fillStyle = '#b8964512';
 context.fill(claim);
 // The claim fill carries the territory; the dashed outline was planning
 // language sitting in the painted view, so it is drawn only without art.
 if (!revisedArt) {
  context.strokeStyle = '#bddebb82';
  context.lineWidth = 1 / camera.scale;
  context.stroke(claim);
 }
 context.globalAlpha = Math.min(1, .12 + camera.scale / 2);
 const left = Math.max(0, Math.floor((camera.x - cx / camera.scale - 40) / 64));
 const top = Math.max(0, Math.floor((camera.y - cy / camera.scale - 40) / 64));
 const right = Math.min(18, Math.floor((camera.x + cx / camera.scale + 40) / 64));
 const bottom = Math.min(18, Math.floor((camera.y + cy / camera.scale + 40) / 64));
 for (let row = top; row <= bottom; row++) {
  for (let col = left; col <= right; col++) {
   const hash = (Math.imul(col + 1, 374761393) ^ Math.imul(row + 1, 668265263)) >>> 0;
   const x = col * 64 + 15 + (hash % 34);
   const y = row * 64 + 18 + ((hash >>> 12) % 38);
   if (Math.hypot(x - city.x, y - city.y) < 38 || Math.hypot(x - 600, y - 600) < 65) continue;
   if (Math.hypot(x - (rivergate.x - 13), y - (rivergate.y - 16)) < 20) continue;
   if (nearWater(x, y) || onReservedGround(x, y, 3) || landmarks.some(item => Math.hypot(item.x - x, item.y - y) < item.width)) continue;
   const distance = Math.max(Math.abs(x - 600), Math.abs(y - 600));
   if (revisedArt && groveCenters.some(([gx, gy]) => Math.hypot(gx - x, gy - y) < 36)) continue;
   if (hash % 7 < (distance > 300 ? 5 : 3)) {
    const woodland = nextArt.trees?.naturalWidth ? nextArt.trees : trees;
    const natural = hash % 7 === 0 ? hills : woodland;
    if (revisedArt && natural === woodland) {
     const size = 6 + ((hash >>> 19) % 12) / 3;
     sprite(woodland, x, y, size);
     if (distance > 300 && hash % 3 === 0 && y + 9 < span &&
         !nearWater(x + 12, y + 9) &&
         !landmarks.some(item => Math.hypot(item.x - x - 12, item.y - y - 9) < item.width)) {
      sprite(woodland, x + 12, y + 9, size * .77);
     }
    } else {
     sprite(natural, x, y, natural === hills ? 34 : 14);
     if (natural === trees && distance > 300) sprite(trees, x + 9, y + 5, 11);
    }
   }
  }
 }
 if (revisedArt && camera.scale >= .7) {
  const woodland = nextArt.trees?.naturalWidth ? nextArt.trees : trees;
  for (const tree of groveTrees) {
   const { x, y, width } = tree;
   if (Math.abs(x - camera.x) * camera.scale > cx + 80 ||
       Math.abs(y - camera.y) * camera.scale > cy + 80) continue;
   if (Math.hypot(x - (rivergate.x - 13), y - (rivergate.y - 16)) < 20) continue;
   if (nearWater(x, y) || onReservedGround(x, y, 3) || landmarks.some(item => Math.hypot(item.x - x, item.y - y) < item.width * .67)) continue;
   context.save();
   context.resetTransform();
   context.lineWidth = width + 1.65;
   const blocksTrail = context.isPointInStroke(crossingRoad, x, y) ||
      context.isPointInStroke(poolOutlet, x, y);
   context.restore();
   if (!blocksTrail) sprite(woodland, x, y, width);
  }
 }
 context.restore();
 if (camera.scale >= .7) {
  if (inspectFootprints && revisedArt && camera.scale >= 5) {
   const halfWidth = cx / camera.scale;
   const halfHeight = cy / camera.scale;
   const minX = Math.max(0, Math.floor(camera.x-halfWidth));
   const maxX = Math.min(span, Math.ceil(camera.x+halfWidth));
   const minY = Math.max(0, Math.floor(camera.y-halfHeight));
   const maxY = Math.min(span, Math.ceil(camera.y+halfHeight));
   context.lineWidth = 1 / camera.scale;
   context.strokeStyle = '#fff8dc64';
   context.beginPath();
   for (let x=minX; x<=maxX; x++) { context.moveTo(x,minY); context.lineTo(x,maxY); }
   for (let y=minY; y<=maxY; y++) { context.moveTo(minX,y); context.lineTo(maxX,y); }
   context.stroke();
   context.fillStyle = '#ffd28240';
   context.strokeStyle = '#ffdc91';
   for (const item of landmarks) {
    if (!item.footprint) continue;
    const half = item.footprint / 2;
    context.fillRect(item.x-half,item.y-half,item.footprint,item.footprint);
    context.strokeRect(item.x-half,item.y-half,item.footprint,item.footprint);
   }
   for (const {x,y} of territoryPillars) context.strokeRect(x,y,pillarFootprint,pillarFootprint);
  }
  for (const item of landmarks) {
   if (Math.abs(item.x - camera.x) * camera.scale > cx + 160 ||
       Math.abs(item.y - camera.y) * camera.scale > cy + 160) continue;
   if (item.art === 'objective') continue;
   const isRivergate = item.art === 'rivergate';
   if (isRivergate) {
    const size=footprintOf(primaryStronghold.kind);
    if (paintGridSite({...primaryStronghold,x:primaryStronghold.x-size/2,y:primaryStronghold.y-size/2,size})) continue;
   }
   const depth = context.createRadialGradient(0, 0, 0, 0, 0, item.width * (isRivergate ? .62 : .56));
   depth.addColorStop(0, isRivergate ? '#22291bc9' : revisedArt ? '#252a219b' : '#242b1e59');
   depth.addColorStop(1, '#242b1e00');
   context.save();
   context.translate(item.x + (isRivergate ? 1.5 : revisedArt ? item.width * .08 : 0),
      item.y - (isRivergate ? -.5 : item.width * .09));
   context.scale(1, isRivergate ? .39 : .32);
   context.fillStyle = depth;
   context.fillRect(-item.width, -item.width, item.width * 2, item.width * 2);
   context.restore();
   context.save();
   const image = regionArtwork(item);
   if (item.art === 'town' && image === artwork.town) context.filter = 'brightness(.86) contrast(1.22) saturate(.83)';
   if (item.regionSite) context.filter = 'brightness(1.22)';
   if (revisedArt && item.art === 'pond') context.filter = 'saturate(.62) brightness(.83)';
   const fittedImage = nextArt[item.art];
   if (item.footprint && image === fittedImage) {
    drawFittedSprite(image, item.x, item.y, buildingSprites[item.art]);
   } else {
    sprite(image, item.x, item.y, item.width);
   }
   if (revisedArt && item.art === 'ridge') {
    for (let index = 0; index < 16; index++) {
     const x = item.x + (index / 15 - .5) * item.width * .88;
     const y = item.y - 4 + 3.8 * Math.sin(index * 2.4);
     context.fillStyle = index % 3 === 0 ? '#676649a8' : '#9b916c8c';
     context.beginPath();
     context.ellipse(x, y, 1.1 + index % 3 * .44, .62, index, 0, Math.PI * 2);
     context.fill();
    }
   }
   context.restore();
  }
 }
 // Sites whose artwork does not exist yet stay discoverable at every zoom.
 // Restrained marks only: the painted view must still read as a place.
 for (const site of plannedSites) {
  if (Math.abs(site.x - camera.x) * camera.scale > cx + 80 ||
      Math.abs(site.y - camera.y) * camera.scale > cy + 80) continue;
  paintPlannedSite(site);
 }
 if (camera.scale >= 5) {
  for (const { x, y } of territoryPillars) {
   const centerX = x + pillarFootprint / 2;
   const centerY = y + pillarFootprint / 2;
   drawFittedSprite(pillarArt, centerX, centerY, buildingSprites.pillar);
   if (pillarArt.naturalWidth) allianceFlag(centerX, centerY - 1.58, .65);
  }
 }
 context.setTransform(ratio, 0, 0, ratio, 0, 0);
 if (camera.scale >= .7 && camera.scale < 5) {
  for (const { x, y } of territoryPillars) {
   const left = cx + (x + pillarFootprint / 2 - camera.x) * camera.scale;
   const top = cy + (y + pillarFootprint / 2 - camera.y) * camera.scale;
   if (revisedArt) {
    context.fillStyle = '#222b2090';
    context.beginPath();
    context.ellipse(left + 2, top + 1, 6, 2.5, .15, 0, Math.PI * 2);
    context.fill();
    context.fillStyle = '#82765d';
    context.fillRect(left - 3, top - 3, 6, 4);
    context.fillStyle = '#65513a';
    context.fillRect(left - 1, top - 16, 2, 14);
   }
   allianceFlag(left, top - (revisedArt ? 18 : 10), 11);
  }
 }
 for (const item of landmarks) {
  if (!item.label || (revisedArt && camera.scale<1.2)) continue;
  if (item.art === 'rivergate' && Math.round(camera.x) === primaryStronghold.x &&
      Math.round(camera.y) === primaryStronghold.y) continue;
  const keyLocation = item.art === 'town' || item.art === 'objective';
  if (!keyLocation && camera.scale < (['citadel', 'rivergate'].includes(item.art) ? 1.35 : item.regionSite ? 2.5 : 3.5)) continue;
  marker(item, inspectFootprints && item.footprint ? item.label + ' · ' + item.footprint + ' × ' + item.footprint : item.label, keyLocation ? '#ffe1a5' : '#d3e7c8', cx, cy);
 }
 if (revisedArt && camera.scale<1.2) {
  for (const site of allSites) {
   if (!['city','castle','stronghold','fortress'].includes(site.kind)) continue;
   const x=cx+(site.x-camera.x)*camera.scale;
   const y=cy+(site.y-camera.y)*camera.scale;
   const size=site.kind==='castle' ? 8 : site.kind==='fortress' ? 3 : 5;
   context.fillStyle='#202d26';
   context.strokeStyle=site.kind==='castle' ? '#f9d690' : site.kind==='stronghold' ? '#f0bd82' : '#ddd8b5';
   context.lineWidth=1.4;
   context.beginPath();
   context.moveTo(x-size,y+size*.5);
   context.lineTo(x-size,y-size*.48);
   context.lineTo(x,y-size);
   context.lineTo(x+size,y-size*.48);
   context.lineTo(x+size,y+size*.5);
   context.closePath();
   context.fill();
   context.stroke();
  }
 }
 // The only label an unfinished site ever shows, and only while selected.
 if (selectedSite && selectedSite.status === 'planned') {
  const top = (0.5 - plannedShape(selectedSite.kind).inset) * footprintOf(selectedSite.kind);
  marker({ x: selectedSite.x, y: selectedSite.y - top }, selectedSite.name, '#ffe1a5', cx, cy, true);
 }
 const distance = Math.max(Math.abs(camera.x - 600), Math.abs(camera.y - 600));
 const ring = camera.scale <= fit() * 1.02 ? 'Full Region' : distance < 150 ? 'Inner ring' : distance < 300 ? 'Middle ring' : 'Outer ring';
 const readingX = Math.min(1199, Math.round(camera.x));
 const readingY = Math.min(1199, Math.round(camera.y));
 const resolved = describeSite(readingX, readingY);
 // On a phone the ring prefix is what has to go, so the site name survives.
 const narrow = window.matchMedia('(max-width: 600px)').matches;
 select('region-reading').textContent =
  (narrow && resolved ? '' : ring + ' · ') + readingX + ', ' + readingY + (resolved ? ' · ' + resolved : '');
}

function marker(point, label, color, cx, cy, above = false) {
 const x = cx + (point.x - camera.x) * camera.scale;
 const labelOffset = !revisedArt ? 0 : point.art === 'town' ? 28 :
  point.x === rivergate.x && point.y === rivergate.y ? -point.width * 1.16 * camera.scale : 0;
 const y = cy + (point.y - camera.y) * camera.scale + labelOffset;
 context.font = '600 12px system-ui';
 const width = context.measureText(label).width + 14;
 // `above` hangs the chip clear of the mark instead of over it.
 const top = above ? y - 26 : y + 6;
 context.fillStyle = '#16251dea';
 context.fillRect(x - width / 2, top, width, 20);
 context.fillStyle = color;
 context.beginPath();
 if (!revisedArt) context.arc(x, y, 4, 0, Math.PI * 2);
 context.fill();
 context.textAlign = 'center';
 context.fillText(label, x, above ? y - 12 : y + 20);
}

function schedule() {
 if (pending || region.hidden) return;
 pending = true;
 requestAnimationFrame(render);
}

function showRegion(open) {
 region.hidden = !open;
 document.body.toggleAttribute('data-region', open);
 select('city').hidden = open;
 viewSwitch.textContent = open ? 'City' : 'Region';
 if (open) {
  schedule();
  canvas.focus({ preventScroll: true });
 } else {
  pointers.clear();
  viewSwitch.focus();
 }
}

function point(event) {
 const bounds = canvas.getBoundingClientRect();
 return { x: event.clientX - bounds.left, y: event.clientY - bounds.top };
}

function gesture() {
 const [a, b] = pointers.values();
 if (!b) return { point: a, distance: 1 };
 return { point: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, distance: Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)) };
}

viewSwitch.onclick = () => showRegion(region.hidden);
select('region-in').onclick = () => zoom(1.6);
select('region-out').onclick = () => zoom(1 / 1.6);
select('region-overview').onclick = () => {
 Object.assign(camera, { x: 600, y: 600, scale: fit() });
 schedule();
};
const rivergateButton = select('region-rivergate');
rivergateButton.hidden = !revisedArt;
// Both modes resolve the same fixed-site record: the western stronghold at
// (385, 600). The old bridge composition is deliberately not involved here; it
// stays a separate art-review concern.
rivergateButton.onclick = () => {
 const site = primaryStronghold;
 Object.assign(camera, {
  x: site.x,
  y: site.y,
  scale: inspectFootprints ? 22 : 14,
 });
 if (gridMode) selectedTile = { x: Math.floor(site.x), y: Math.floor(site.y) };
 schedule();
};
select('region-home').onclick = () => {
 Object.assign(camera, city, { scale: 2.8 });
 schedule();
};
canvas.addEventListener('wheel', event => {
 event.preventDefault();
 zoom(Math.exp(-Math.max(-250, Math.min(250, event.deltaY)) * .003), point(event));
}, { passive: false });
canvas.onpointerdown = event => {
 if (!pointers.size) moved = false;
 if (pointers.size >= 2) return;
 if (pointers.size) moved = true;
 canvas.setPointerCapture(event.pointerId);
 pointers.set(event.pointerId, point(event));
};
canvas.onpointermove = event => {
 if (!pointers.has(event.pointerId)) return;
 const before = gesture();
 const next = point(event);
 const previous = pointers.get(event.pointerId);
 if (Math.hypot(next.x - previous.x, next.y - previous.y) > 2) moved = true;
 if (!moved) return;
 pointers.set(event.pointerId, next);
 const after = gesture();
 zoom(after.distance / before.distance, before.point, after.point);
};
canvas.onpointerup = event => {
 if (!pointers.delete(event.pointerId) || moved) return;
 const selected = coordinates(point(event));
 if (gridMode) {
  selectedTile={x:Math.floor(selected.x),y:Math.floor(selected.y)};
  schedule();
  return;
 }
 // Tapping an unfinished site selects it for inspection; tapping My City still
 // enters the city. Selection is the only time a planned site shows its name.
 if (revisedArt && camera.scale<1.2) {
  const target=allSites.find(site=>['city','castle','stronghold','fortress'].includes(site.kind) &&
   Math.hypot(site.x-selected.x,site.y-selected.y)*camera.scale<10);
  if (target) {
   if (target.kind==='city') showRegion(false);
   else {
    selectedSite=target;
    Object.assign(camera,{x:target.x,y:target.y,scale:target.kind==='stronghold'?14:8});
    schedule();
   }
   return;
  }
 }
 const tapped = siteAt(Math.floor(selected.x), Math.floor(selected.y));
 if (tapped && tapped.status === 'planned') {
  selectedSite = selectedSite === tapped ? null : tapped;
  schedule();
  return;
 }
 selectedSite = null;
 schedule();
 if (Math.abs(selected.x - city.x) * camera.scale < 25 &&
     Math.abs(selected.y - city.y) * camera.scale < 25) showRegion(false);
};
canvas.onpointercancel = canvas.onlostpointercapture = event => pointers.delete(event.pointerId);
canvas.onkeydown = event => {
 const offsets = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
 if (event.key === '+' || event.key === '=') zoom(1.6);
 else if (event.key === '-') zoom(1 / 1.6);
 else if (offsets[event.key]) {
  const [x, y] = offsets[event.key];
  const [dx,dy]=mapDelta(x*80,y*80);
  camera.x += dx;
  camera.y += dy;
  constrain();
  schedule();
 } else return;
 event.preventDefault();
};
new ResizeObserver(schedule).observe(canvas);
if (gridMode) {
 showRegion(true);
 setGrid(true);
} else if (revisedArt && regionOptions.has('region')) {
 if (regionOptions.get('region') === 'overview') {
  showRegion(true);
  select('region-overview').click();
 } else {
  showRegion(true);
  if (inspectFootprints) {
   const focus = landmarks.find(item => item.footprint && item.art === regionOptions.get('site'));
   const pillar = regionOptions.get('site') === 'pillar' ? territoryPillars[0] : null;
   if (focus || pillar) {
    Object.assign(camera, focus
     ? { x: focus.x, y: focus.y - 1, scale: 22 }
     : { x: pillar.x + .5, y: pillar.y - .5, scale: 22 });
    schedule();
   }
  }
 }
}



