export function courtyard(canvas, width, height, scale, origin, buildings, timber, wall, crossing, region, meadowTrees, regionGround, regionRim, emptyPlots, sanctumSlice) {
 const density = Math.min(devicePixelRatio, 2);
 if (canvas.width !== Math.round(width*density) || canvas.height !== Math.round(height*density)) {
  canvas.width = Math.round(width*density);
  canvas.height = Math.round(height*density);
 }
 const ctx = canvas.getContext('2d');
 ctx.setTransform(density,0,0,density,0,0);
 ctx.clearRect(0,0,width,height);
 ctx.translate(origin.x,origin.y);
 ctx.scale(scale,scale);
 const path = (definition, color, weight) => {
  ctx.lineJoin='round'; ctx.lineCap='round'; ctx.strokeStyle=color; ctx.lineWidth=weight;
  ctx.stroke(new Path2D(definition));
 };
 const fill = (definition, color) => {ctx.fillStyle=color;ctx.fill(new Path2D(definition));};
 if(region){
  const cover=regionGround?.naturalWidth?ctx.createPattern(regionGround,'repeat'):null;
  cover?.setTransform(new DOMMatrix().scale(317/regionGround.naturalWidth));
  ctx.fillStyle=cover??'#6f7152';
  ctx.fillRect(-2200,-1600,4400,3300);
  if(region.naturalWidth){
   const mapWidth=1420,mapHeight=mapWidth*region.naturalHeight/region.naturalWidth;
   ctx.drawImage(region,-mapWidth/2,-mapHeight*.84,mapWidth,mapHeight);
  }
  const shelves=[
   {y:-9},
   {y:151},
   {y:374}
  ];
  for(const [index,{y}] of shelves.entries()){
   const ledge=regionRim.ledge;
   if(!ledge.naturalWidth){
    path('M -1400 '+y+' H 1400','#56533d',12);
    continue;
   }
   for(let tile=-12;tile<=12;tile++){
    const x=tile*102+index*29;
    const bend=Math.sin(x/129+index*.85)*5+Math.sin(x/57)*2;
    const flipped=(tile+index)%2!==0;
    ctx.save();
    ctx.translate(x,y+bend);
    ctx.rotate(Math.cos(x/129+index*.85)*.038);
    ctx.scale(flipped?-1:1,1);
    ctx.drawImage(ledge,-65,-21,130,42+(Math.abs(tile+index)%3)*4);
    ctx.restore();
   }
  }
  const perimeter=[
   ['mountains',-610,-151,345],['hills',-465,-94,190],['hills',-523,113,226],
   ['mountains',-644,331,330],['hills',-483,407,208],['hills',-351,555,243],
   ['mountains',-179,680,350],['hills',-49,612,210],['hills',154,584,180],
   ['mountains',408,674,352],['hills',436,566,206],['hills',663,474,205],
   ['mountains',803,244,330],['hills',641,93,206],['hills',464,-67,192],
   ['mountains',616,-144,335]
  ];
  for(const [kind,x,y,w] of perimeter.sort((a,b)=>a[2]-b[2])){
   const sprite=regionRim[kind];
   if(!sprite.naturalWidth)continue;
   const h=w*sprite.naturalHeight/sprite.naturalWidth;
   ctx.save();
   ctx.translate(x,y);
   ctx.scale(x<0?-1:1,1);
   ctx.globalAlpha=kind==='mountains'?.8:.93;
   ctx.drawImage(sprite,-w/2,-h*.86,w,h);
   ctx.restore();
  }
  const shore='M 452 233 C 461 218 473 220 489 212 S 506 189 528 186 C 545 183 561 196 575 192 S 600 177 626 186 C 650 194 653 207 674 214 C 694 221 688 241 676 251 S 652 266 665 277 C 682 291 666 309 643 315 C 626 320 614 310 597 319 S 590 345 563 347 C 540 349 531 326 510 324 S 475 332 462 311 C 455 298 472 288 463 275 S 440 254 452 233 Z';
  path(shore,'#59603b45',23);
  path(shore,'#514e33a0',11);
  path(shore,'#776e4d9e',4);
  fill(shore,'#315e60');
  if(regionRim.lake.naturalWidth){
   ctx.save();
   ctx.clip(new Path2D(shore));
   ctx.drawImage(regionRim.lake,437,172,274,190);
   ctx.restore();
  }
  path(shore,'#a6a98035',1.5);
  for(const [x,y,wide] of [[489,209,13],[573,189,11],[657,265,16],[608,315,12],[517,325,12],[462,285,10]]){
   const reeds=ctx.createRadialGradient(x,y,1,x,y,wide);
   reeds.addColorStop(0,'#626b3b94');
   reeds.addColorStop(1,'#626b3b00');
   ctx.fillStyle=reeds;
   ctx.fillRect(x-wide,y-wide,wide*2,wide*2);
  }
  ctx.save();
  ctx.translate(447,214);
  ctx.rotate(.64);
  fill('M 0 1 H 44 V 13 H 0 Z','#322c24a0');
  fill('M 0 -4 H 43 V 8 H 0 Z','#8a6c47');
  for(let plank=3;plank<43;plank+=4)path('M '+plank+' -4 v 12','#58452e',.7);
  for(const post of [2,21,41])path('M '+post+' -6 v 2 M '+post+' 7 v 3','#3d3325',2);
  ctx.restore();
 }else{
 const river = 'M 162 -650 C 215 -275 128 -223 127 -120 S 198 8 149 80 S 65 157 79 229 S 213 333 253 650';
 path(river,'#4a593d',69);
 path(river,'#a29167',59);
 path(river,'#244e50',49);
 const water = ctx.createLinearGradient(61,0,181,0);
 water.addColorStop(0,'#508b76');
 water.addColorStop(.5,'#347977');
 water.addColorStop(1,'#4f8c82');
 path(river,water,39);
 const dashed = (definition,color,weight,pattern) => {
  ctx.setLineDash(pattern);path(definition,color,weight);ctx.setLineDash([]);
 };
 dashed('M 155 -620 C 195 -270 119 -220 117 -120 S 187 8 138 79 S 53 157 68 232 S 197 330 242 643','#9ac8b673',1.3,[14,33,8,38]);
 dashed('M 172 -620 C 226 -272 140 -219 140 -120 S 209 8 161 81 S 79 157 91 226 S 228 332 264 649','#6ea49c80',1,[25,43,9,34]);
 {
 const lane = 'M -141 -345 C -155 -220 -52 -222 -49 -12 L -105 45 L -113 127 L -35 183 L 60 161 L 106 153 L 248 103 L 352 142 M -105 45 L -218 15 L -325 42 M 38 30 L 20 79 L -32 105 L -96 130';
 path(lane,'#63583c',28);
 path(lane,'#ab966c',24);

 const court='M -191 -27 L -63 -77 L 54 -35 L 93 13 L 21 64 L -121 43 Z';
 const front='M -191 -27 L -121 43 L 21 64 L 93 13 L 93 27 L 21 81 L -121 59 L -191 -10 Z';
 fill('M -195 -24 L -126 66 L 24 88 L 101 31 L 91 24 L 20 67 Z','#293a286b');
 fill(front,'#72644d');
 fill('M 21 64 L 93 13 L 93 27 L 21 81 Z','#514b3e');
 path('M -190 -21 L -121 49 L 21 70 L 93 19 M -190 -15 L -121 54 L 21 76 L 93 24','#aa98746b',1);
 if(wall){
  for(const [x,y,length,rise] of [[-190,-26,70,70],[-121,43,142,21],[21,64,72,-51]]){
   ctx.save();
   ctx.clip(new Path2D(front));
   ctx.globalAlpha=.72;
   ctx.transform(1,rise/length,0,1,x,y);
   for(let offset=0;offset<length;offset+=24){
    ctx.drawImage(wall,130,70,245,90,offset,0,24,17);
   }
   ctx.restore();
  }
 }
 fill(court,'#85745a');
 fill(court,'#b6a17b');
 ctx.save();
 ctx.clip(new Path2D(court));
 ctx.transform(1,.15,-.44,1,0,0);
 for(let y=-92;y<96;y+=9) {
  path('M -200 '+y+' H 105','#76674c65',.8);
  for(let x=-200+(y%2)*7;x<105;x+=13)path('M '+x+' '+y+' v 8','#75664d53',.7);
 }
 ctx.restore();
 for(let i=0;i<5;i++){
  const x=20+i*3,y=64+i*3;
  path('M '+(x-12)+' '+y+' l 24 -12','#c4ad85',3);
 }
 }
 if(crossing){
  ctx.save();
  ctx.translate(129,112);
  ctx.shadowColor='#182b2866';
  ctx.shadowBlur=5;
  ctx.shadowOffsetY=3;
  ctx.scale(-1,1);
  ctx.drawImage(crossing,0,0,97,56);
  ctx.restore();
 }else{
 const bridge='M 40 155 L 106 136 L 120 155 L 51 175 Z';
 fill(bridge,'#4e4332');
 fill('M 43 154 L 105 137 L 116 151 L 51 170 Z','#98724c');
 for(let i=0;i<7;i++)path('M '+(47+i*9)+' '+(153-i*2.5)+' l 7 13','#644d35',1);
 path('M 44 152 L 106 135 M 50 174 L 120 155','#d4af74',3);
 }
 {
 fill('M -178 133 L -130 163 L -55 143 L -49 156 L -127 182 L -179 154 Z','#534738');
 fill('M -178 119 L -102 97 L -49 131 L -56 149 L -129 170 L -179 146 Z','#9e8055');
 path('M -178 149 L -129 174 L -55 152','#c1a27a',1.5);
 for(let i=0;i<6;i++){
  const x=-171+i*10,y=154+i*2.8;
  path('M '+x+' '+y+' v 5','#ba98725e',1);
 }
 }
 if(wall){
  ctx.drawImage(wall,-183,119,37,16);
  ctx.drawImage(wall,-63,139,31,14);
 }
 if(timber){
  ctx.drawImage(timber,-172,141,33,17.5);
 }else for(let i=0;i<4;i++){
  const x=-163+i*5,y=141+i*3;
  path('M '+x+' '+y+' l 19 -7','#533c29',4.5);
  path('M '+x+' '+(y-1)+' l 19 -7','#a6784a',2.25);
 }
 {
 fill('M 169 70 L 223 52 L 257 70 L 265 92 L 215 109 L 178 93 Z','#8e7957');
 fill('M 172 69 L 224 54 L 252 68 L 261 89 L 214 104 L 179 91 Z','#ad976f');
 path('M 215 100 L 224 124','#ab966c',13);
 }
 for(const [x,y,r] of [[-250,-109,16],[-232,-89,13],[-202,-125,18],[-282,84,18],[-254,103,15],[-204,166,12],[-236,196,17],[-183,213,18],[19,-151,16],[44,-134,11],[242,-67,24],[257,-34,19],[293,-46,16],[255,174,15],[223,186,17],[211,211,14],[-66,262,16],[9,226,10]]) {
  ctx.fillStyle='#26392677';ctx.beginPath();ctx.ellipse(x+6,y+3,r,r*.42,.2,0,Math.PI*2);ctx.fill();
  path('M '+x+' '+y+' v '+(-r*.65),'#4a3626',4);
  for(let layer=0;layer<3;layer++){
   const sy=y-r*.52-layer*r*.43, spread=r*(1-layer*.21);
   fill('M '+x+' '+(sy-r*.94)+' L '+(x+spread)+' '+sy+' Q '+x+' '+(sy+r*.55)+' '+(x-spread)+' '+sy+' Z',['#2f4935','#405a3b','#567047'][layer]);
  }
 }
 }
 if(meadowTrees?.naturalWidth){
  const groves=[
   [-441,19,39],[-400,42,24],[-421,195,36],[-367,244,27],[-323,350,40],
   [-260,421,31],[-198,449,41],[-155,433,24],[-89,479,39],[41,449,26],
   [123,462,42],[202,403,27],[273,463,34],[396,428,37],[442,370,26],
   [427,318,34],[392,259,27],[491,167,32],[470,115,24],[434,-15,43],
   [376,-92,29],[301,-161,35],[168,-154,32],[-55,-135,28],[-227,-156,35],
   [-166,-35,27],[-65,17,19],[-60,58,26],[77,27,25],[107,-25,31],
   [163,36,24],[178,122,35],[24,118,23],[-52,139,20],[-185,117,30],
   [-164,154,24],[-171,203,26],[61,221,34],[258,268,26],[-294,375,35]
  ];
  for(const [x,y,size] of groves){
   ctx.save();
   ctx.translate(x,y);
   ctx.scale(x%2?-1:1,1);
   ctx.drawImage(meadowTrees,-size/2,-size*.83,size,size);
   ctx.restore();
  }
 }
 if(sanctumSlice){
  const walks='M -116 -19 Q -84 -8 -53 43 Q -29 59 3 50 Q 62 47 121 86 M 3 50 Q -31 90 -122 130 M 3 50 Q 9 95 22 145';
  path(walks,'#51493245',14);
  path(walks,'#baa37275',9);
  path(walks,'#d0ba8642',4);
  ctx.save();
  ctx.translate(0,42);
  ctx.scale(1,.47);
  const court=ctx.createRadialGradient(0,0,14,0,0,65);
  court.addColorStop(0,'#cead7270');
  court.addColorStop(.58,'#bb996359');
  court.addColorStop(1,'#bb996300');
  ctx.fillStyle=court;
  ctx.fillRect(-65,-65,130,130);
  ctx.restore();
 }
 for(const plot of emptyPlots){
  ctx.save();
  ctx.translate(plot.x,plot.y+9);
  const half=plot.w*.53;
  const corners=[[-half,1],[-half*.18,-23],[half,-5],[half*.25,23]];
  const border=new Path2D();
  for(const [i,[x,y]] of corners.entries()){
   if(i===0)border.moveTo(x,y);
   else border.lineTo(x,y);
  }
  border.closePath();
  ctx.fillStyle='#967b4d77';
  ctx.fill(border);
  ctx.strokeStyle='#b49a683e';
  ctx.lineWidth=3;
  ctx.stroke(border);
  for(const [i,[x,y]] of corners.entries()){
   const [nx,ny]=corners[(i+1)%corners.length];
   for(const progress of [0,.32,.67]){
    const startX=x+(nx-x)*progress,startY=y+(ny-y)*progress;
    const endX=startX+(nx-x)*.20,endY=startY+(ny-y)*.20;
    const rail='M '+startX+' '+(startY-4)+' L '+endX+' '+(endY-4);
    path(rail,'#3c3023',2.5);
    path('M '+startX+' '+(startY+1)+' v -8','#59442e',3.4);
    path('M '+endX+' '+(endY+1)+' v -8','#59442e',3.4);
    path(rail,'#a18258',1);
   }
  }
  ctx.restore();
 }
 for(const building of buildings){
  if(region){
   // Match the direction of the shadows baked into the meadow render.
   const ratio={core:.917,vault:.75,hideaway:.747,saw:building.level>1?.896:1}[building.id];
   const size=building.w*(1+.12*(building.level-1));
   const foot=building.y+size*ratio*building.pitch*.28;
   ctx.save();
   ctx.translate(building.x,foot);
   ctx.rotate(.16);
   ctx.scale(1,.24);
   const shade=ctx.createRadialGradient(size*.08,0,0,size*.14,0,size*.63);
   shade.addColorStop(0,'#1d231baf');
   shade.addColorStop(.52,'#242b2260');
   shade.addColorStop(1,'#252d2400');
   ctx.fillStyle=shade;
   ctx.fillRect(-size,-size,size*2,size*2);
   ctx.restore();
   continue;
  }
  const shadow=ctx.createRadialGradient(building.x+10,building.y+17,2,building.x+10,building.y+17,39);
  shadow.addColorStop(0,'#18261c88');
  shadow.addColorStop(1,'#18261c00');
  ctx.save();
  ctx.translate(building.x+10,building.y+17);
  ctx.scale(1,.38);
  ctx.translate(-building.x-10,-building.y-17);
  ctx.fillStyle=shadow;
  ctx.fillRect(building.x-35,building.y-26,90,86);
  ctx.restore();
 }
}
































