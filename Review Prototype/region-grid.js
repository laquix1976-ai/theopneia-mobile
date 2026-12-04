import { anchoredSites, fixedSites, footprintOf, regionSize, siteById } from './region-sites.mjs';

export { regionSize };

export const layers = {
 castle: ['Central castle', '#f1cc79'],
 stronghold: ['Strongholds', '#e47770'],
 fortress: ['Fortresses', '#b69bdc'],
 facility: ['Facilities', '#79c7c5'],
 city: ['City', '#a5d9ff'],
 hq: ['Alliance HQ', '#84a5fa'],
 pillar: ['Pillars', '#f6aa78'],
 rally: ['Lahmi rally site', '#ef98bd'],
 timber: ['Alliance timber', '#95cf82'],
 stone: ['Alliance stone', '#c1ccd1'],
 iron: ['Alliance iron', '#e7a66e'],
 food: ['Alliance food', '#e5d481'],
 reserve: ['Castle reserve', '#343037'],
 water: ['Water', '#426c80'],
 mountain: ['Mountains', '#737777'],
 territory: ['Alliance territory', '#82adf0'],
};

// Footprints are defined once, in region-sites.mjs. No local copy is allowed
// to exist: the painted view registers its sprites against the same table.
const sizeOf = kind => footprintOf(kind);
const facilityRoles = ['Construction','Defense','Research','Production','Gathering','Attack','Training'];
const terrainShapes = [
 ['water',202,453,14,9], ['water',708,187,30,16], ['water',1010,775,44,21],
 ['water',789,927,29,16], ['water',129,929,31,20], ['water',926,412,18,10],
 ['mountain',280,359,37,15], ['mountain',740,276,57,20], ['mountain',1003,219,49,29],
 ['mountain',1001,583,45,18], ['mountain',895,947,52,25], ['mountain',253,830,42,19],
 ['mountain',145,629,28,14], ['mountain',490,124,48,18], ['mountain',540,1005,41,22],
];

export function createStateGrid(rivers) {
 const raster = document.createElement('canvas');
 raster.width = raster.height = regionSize;
 const brush = raster.getContext('2d', { willReadFrequently:true });
 const terrainPaths = { water:new Path2D(), mountain:new Path2D() };
 for (const [kind,x,y,rx,ry] of terrainShapes) {
  terrainPaths[kind].moveTo(x+rx,y);
  terrainPaths[kind].ellipse(x,y,rx,ry,0,0,Math.PI*2);
 }
 for (const [channel,width] of rivers) {
  brush.lineWidth=width;
  brush.stroke(channel);
 }
 for (const shape of Object.values(terrainPaths)) brush.fill(shape);
 const pixels=brush.getImageData(0,0,regionSize,regionSize).data;
 const cells=new Uint16Array(regionSize*regionSize);
 const sites=[];
 const scars=[];
 function scar(x,y,size) { scars.push({x,y,size}); }
 function onScar(x,y) {
  return scars.some(area=>Math.abs(x-area.x)<area.size/2 && Math.abs(y-area.y)<area.size/2);
 }
 const reserve={x:552,y:552,size:96};
 const inReserve=(x,y)=>x>=reserve.x && y>=reserve.y && x<reserve.x+reserve.size && y<reserve.y+reserve.size;
 function place(kind,cx,cy,label) {
  const size=sizeOf(kind);
  const x=Math.floor(cx-size/2), y=Math.floor(cy-size/2);
  if (x<0 || y<0 || x+size>regionSize || y+size>regionSize) return false;
  for (let row=y;row<y+size;row++) {
   for (let col=x;col<x+size;col++) {
    const index=row*regionSize+col;
    if (cells[index] || pixels[index*4+3]>64 || (!['castle','fortress','stronghold'].includes(kind) && onScar(col+.5,row+.5))) return false;
   }
  }
  sites.push({kind,x,y,size,label});
  for (let row=y;row<y+size;row++) cells.fill(sites.length,row*regionSize+x,row*regionSize+x+size);
  return true;
 }
 function placeNear(kind,x,y,label) {
  for (let distance=0;distance<=40;distance+=4) {
   for (const [dx,dy] of [[distance,0],[0,distance],[-distance,0],[0,-distance]]) {
    if (place(kind,x+dx,y+dy,label)) return;
   }
  }
  throw new Error('No open land for '+label);
 }
 // Record-backed sites must land exactly where the record says. placeNear()
 // silently shifts up to 40 tiles, which would desync the grid from the record
 // and reintroduce exactly the drift this module exists to remove.
 function placeRecorded(id) {
  const site=siteById(id);
  if (!place(site.kind,site.x,site.y,site.name)) throw new Error('Blocked '+site.name+' at '+site.x+','+site.y);
  return site;
 }
 const castle = placeRecorded('castle');
 scar(castle.x,castle.y,reserve.size);
 for (const site of fixedSites.filter(item => item.kind === 'stronghold')) {
  if (!place('stronghold',site.x,site.y,site.name)) throw new Error('Blocked stronghold '+site.name);
  scar(site.x,site.y,60);
 }
 for (const site of fixedSites.filter(item => item.kind === 'fortress')) {
  if (!place('fortress',site.x,site.y,site.name)) throw new Error('Blocked '+site.name);
  scar(site.x,site.y,60);
 }
 placeRecorded('city');
 // The outer Alliance HQ exists only in the planning grid; it has no painted
 // counterpart, so it is the one site not carried by the shared record.
 placeNear('hq',236.5,416.5,'Outer Alliance HQ');
 placeRecorded('hq-middle');
 placeRecorded('rally');
 [[473,368],[475,373],[479,378],[483,383]].forEach(([x,y],i)=>placeNear('pillar',x+.5,y+.5,'Pillar '+(i+1)));
 for (const site of anchoredSites.filter(item => ['stone','iron','timber','food'].includes(item.kind))) {
  placeNear(site.kind,site.x,site.y,site.name);
 }
 let seed=41738;
 function random() {
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  return seed/4294967296;
 }
 function distribute(kind,count,include,label) {
  let next=0;
  for (let attempts=0;next<count && attempts<10000;attempts++) {
   const x=18+Math.floor(random()*1164), y=18+Math.floor(random()*1164);
   if (include(ringAt(x,y)) && place(kind,x,y,label(next))) next++;
  }
  if (next!==count) throw new Error('Could not populate '+kind);
 }
 distribute('facility',73,ring=>ring!=='Outer ring',i=>facilityRoles[i%facilityRoles.length]+' Facility '+(i+1));
 for (const kind of ['timber','stone','food']) {
  distribute(kind,71,()=>true,i=>layers[kind][0]+' '+(i+2));
 }
 // Crucible Vein already takes one of the middle-ring allocations.
 for (const [ring,count] of [['Outer ring',4],['Middle ring',35],['Inner ring',32]]) {
  distribute('iron',count,zone=>zone===ring,i=>ring+' iron '+(i+1));
 }
 return {
  terrainPaths,terrainShapes,reserve,sites,scars,onScar,
  at(x,y) {
   x=Math.floor(x);
   y=Math.floor(y);
   if (x<0 || y<0 || x>=regionSize || y>=regionSize) return 'Outside the state';
   const index=y*regionSize+x;
   const item=sites[cells[index]-1];
   if (item) return item.label+' · '+item.size+' × '+item.size;
   if (pixels[index*4+3]>64) return 'Blocked terrain';
   return inReserve(x,y) ? 'Castle reserve' : onScar(x+.5,y+.5) ? 'Battle-scarred ground' : 'Open ground';
  },
 };
}

export function ringAt(x,y) {
 const distance=Math.max(Math.abs(x-600),Math.abs(y-600));
 return distance<150 ? 'Inner ring' : distance<300 ? 'Middle ring' : 'Outer ring';
}
