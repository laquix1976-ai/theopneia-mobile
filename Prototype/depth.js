import * as T from '/public/depth/three.module.min.js';

const stage = document.querySelector('#courtyard');
const status = document.querySelector('#depth-status');
const scene = new T.Scene();
scene.background = new T.Color(0x354743);
scene.fog = new T.FogExp2(0x354743, .012);
const paintedDepth = new URLSearchParams(location.search).has('painted-depth');
const camera = paintedDepth ? new T.OrthographicCamera(-1,1,1,-1,.1,140) : new T.PerspectiveCamera(36, 1, .1, 140);
const renderer = new T.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
renderer.shadowMap.enabled = true;
renderer.toneMapping = T.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
stage.append(renderer.domElement);

const sun = new T.DirectionalLight(0xffd5a0, 3.1);
sun.position.set(-12, 19, 11);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left:-19, right:19, top:19, bottom:-19, near:1, far:53 });
sun.shadow.bias = -.00025;
sun.shadow.normalBias = .027;
scene.add(sun, new T.HemisphereLight(0xb1cef0, 0x675541, 1.9));

const mat = (color, props = {}) => new T.MeshStandardMaterial({ color, roughness:.94, ...props });
const stone = mat(0xb0a088), trim = mat(0xe4c9a1), dark = mat(0x433a37);
const roof = mat(0x3d5368), roofEdge = mat(0x21323a), door = mat(0x453329);
const windowLight = mat(0xd19852, {emissive:0xff840d, emissiveIntensity:.47});
const bronze = mat(0xb78c49, {metalness:.4});
const glass = mat(0x315169, {emissive:0x294d64,emissiveIntensity:.32});
const path = mat(0x665b4e), soil = mat(0x536343);
function masonryTexture(slate) {
 const tile = document.createElement('canvas');
 tile.width = tile.height = 256;
 const brush = tile.getContext('2d');
 brush.fillStyle = slate ? '#363636' : '#777777';
 brush.fillRect(0,0,256,256);
 let seed = slate ? 272 : 193;
 function random() {
  seed = (Math.imul(seed,1664525)+1013904223)>>>0;
  return seed/4294967296;
 }
 const courses = slate ? 16 : 12;
 const columns = slate ? 9 : 7;
 const h = 256/courses, w = 256/columns;
 for(let row=0;row<courses;row++){
  for(let column=-1;column<columns;column++){
   const x=(column+(row%2)*.5)*w, y=row*h;
   const tone=Math.round((slate?176:205)+random()*37);
   brush.fillStyle='rgb('+tone+','+tone+','+tone+')';
   brush.fillRect(x+.7,y+.7,w-1.3,h-1.3);
   brush.fillStyle='#ffffff2b';
   brush.fillRect(x+1,y+1,w-2,1);
   for(let fleck=0;fleck<22;fleck++){
    brush.fillStyle=random()>.5?'#00000015':'#ffffff1c';
    brush.fillRect(x+2+random()*(w-4),y+2+random()*(h-4),.75+random()*1.6,1);
   }
  }
 }
 const texture = new T.CanvasTexture(tile);
 texture.colorSpace = T.SRGBColorSpace;
 texture.anisotropy = Math.min(8,renderer.capabilities.getMaxAnisotropy());
 return texture;
}
stone.map=masonryTexture(false);
roof.map=masonryTexture(true);
const grass = new T.TextureLoader().load('/assets/regionmeadowdetail.webp', () => draw());
grass.colorSpace = T.SRGBColorSpace;
grass.wrapS = grass.wrapT = T.RepeatWrapping;
grass.repeat.set(11,11);
soil.map = grass;

function mesh(parent, geometry, material, x, y, z) {
 const object = new T.Mesh(geometry, material);
 object.position.set(x,y,z);
 object.castShadow = true;
 object.receiveShadow = true;
 parent.add(object);
 return object;
}

function box(parent, material, x,y,z,w,h,d) {
 return mesh(parent,new T.BoxGeometry(w,h,d),material,x,y,z);
}

function gable(parent,x,y,z,w,h,d) {
 const profile = new T.Shape();
 profile.moveTo(-w/2,0);
 profile.lineTo(w/2,0);
 profile.lineTo(0,h);
 profile.closePath();
 const geometry = new T.ExtrudeGeometry(profile,{depth:d,bevelEnabled:false});
 const uv=geometry.attributes.uv;
 for(let index=0;index<uv.count;index++)uv.setXY(index,uv.getX(index)/4,uv.getY(index)/4);
 roof.map.wrapS=roof.map.wrapT=T.RepeatWrapping;
 const object = mesh(parent,geometry,roof,x,y,z-d/2);
 for(const sign of [-1,1]){
  const edge = box(parent,roofEdge,x+sign*w/2,y+.035,z,.12,.14,d+.12);
  edge.rotation.z = sign * -.16;
 }
 return object;
}

function arch(parent, material,x,y,z,w,h,depth) {
 const shape = new T.Shape();
 shape.moveTo(-w/2,0);
 shape.lineTo(w/2,0);
 shape.lineTo(w/2,h*.63);
 shape.quadraticCurveTo(w/2,h*.82,0,h);
 shape.quadraticCurveTo(-w/2,h*.82,-w/2,h*.63);
 shape.closePath();
 return mesh(parent,new T.ExtrudeGeometry(shape,{depth,bevelEnabled:false}),material,x,y,z);
}

function frontWindow(parent,x,y,z,w,h) {
 arch(parent,trim,x,y-.08,z,w+.14,h+.15,.06);
 arch(parent,windowLight,x,y,z+.065,w,h,.016);
 box(parent,dark,x,y+h*.32,z+.092,.045,h*.62,.024);
}

const oak = mat(0x362a24);
const plaster = mat(0xad9375);
const terracotta = roof.clone();
terracotta.color.setHex(0x805444);

function entranceWall(parent, x, z, w, h, opening, tall, material) {
 const wall = new T.Shape();
 const left=-opening/2, right=opening/2;
 wall.moveTo(-w/2,0);
 wall.lineTo(left,0);
 wall.lineTo(left,tall*.65);
 wall.quadraticCurveTo(left,tall*.84,0,tall);
 wall.quadraticCurveTo(right,tall*.84,right,tall*.65);
 wall.lineTo(right,0);
 wall.lineTo(w/2,0);
 wall.lineTo(w/2,h);
 wall.lineTo(-w/2,h);
 wall.closePath();
 mesh(parent,new T.ExtrudeGeometry(wall,{depth:.24,bevelEnabled:false}),material,x,0,z);
 arch(parent,dark,x,.045,z-.24,opening+.08,tall+.04,.04);
 for(const sign of [-1,1])box(parent,trim,x+sign*(opening/2+.06),tall*.33,z+.28,.12,tall*.66,.10);
}

function outbuilding(parent,{x,z,w,h,d,kind}) {
 const base=new T.Group();
 base.position.set(x,0,z);
 base.userData.outbuilding=true;
 parent.add(base);
 const timber=kind==='lodge';
 const fortified=kind==='refuge';
 const masonry=timber?plaster:stone;
 box(base,trim,0,.10,0,w+.16,.20,d+.18);
 box(base,masonry,0,h/2,-d/2,w,h,.3);
 for(const side of [-1,1])box(base,masonry,side*(w/2-.13),h/2,0,.26,h,d);
 entranceWall(base,0,d/2-.25,w,h,fortified?.69:timber?1.18:.99,1.08,masonry);
 const overhang=timber?.65:.34;
 gable(base,0,h,0,w+overhang,h*(fortified?.26:.55),d+overhang).material=timber?terracotta:roof;
 for(const side of [-1,1]){
  const xx=side*w*.39;
  if(timber){
   box(base,oak,xx,h/2,d/2+.045,.12,h,.12);
   const brace=box(base,oak,side*w*.25,h*.72,d/2+.065,.085,.71,.108);
   brace.rotation.z=side*.72;
  }else {
   box(base,trim,side*(w*.47),h*.43,d/2+.09,.24,h*.86,.22);
  }
  if(!timber)frontWindow(base,side*w*.29,h*.55,d/2,fortified?.15:.27,fortified?.42:.49);
 }
 box(base,timber?oak:trim,0,h-.05,d/2+.07,w+.14,.12,.17);
 if(fortified){
  for(const side of [-1,1]){
   box(base,stone,side*w*.46,.88,d*.45,.58,1.75,.62);
   box(base,trim,side*w*.46,1.75,d*.45,.70,.15,.72);
   for(const offset of [-.24,.24])box(base,stone,side*w*.46+offset,1.92,d*.62,.18,.24,.22);
  }
 }else if(timber){
  box(base,oak,0,.41,d*.82,1.25,.12,.39);
  for(const side of [-1,1])box(base,oak,side*.48,.20,d*.82,.10,.40,.11);
 }else{
  box(base,stone,w*.27,h+.34,-d*.25,.35,1.02,.38);
  box(base,trim,w*.27,h+.87,-d*.25,.45,.13,.47);
 }
}

const court = new T.Group();
scene.add(court);
const ground = mesh(court,new T.PlaneGeometry(100,100),soil,0,0,0);
ground.rotation.x = -Math.PI/2;
ground.castShadow = false;
box(court,path,0,.035,1.4,12.4,.07,9.6);
box(court,path,0,.025,9,2.5,.05,8);
for(let row=0;row<17;row++){
 for(let col=0;col<22;col++){
  const variation=(row*19+col*23)%11;
  if(variation<2)continue;
  const material=variation<8?path:variation<10?stone:dark;
  const x=-5.85+col*.55+(row%2)*.22;
  box(court,material,x,.076,-3.15+row*.55,.50,.018,.48);
 }
}

const sanctum = new T.Group();
court.add(sanctum);
const leadRoof = roof.clone();
leadRoof.color.setHex(0x41646a);
const socket = mat(0x232c2f);
const tracery = mat(0xddc49b);
box(sanctum,trim,0,.13,-.9,5.28,.26,6.18);
box(sanctum,stone,0,1.63,-1.13,3.55,3.24,5.75);
gable(sanctum,0,3.21,-1.22,3.83,1.29,5.79).material=leadRoof;
box(sanctum,stone,0,1.77,1.47,4.94,3.54,1.33);
for(const side of [-1,1]){
 const x=side*1.70;
 box(sanctum,stone,x,2.28,1.34,1.50,4.56,1.60);
 for(const y of [1.32,2.29,3.13,4.48,4.62]){
  box(sanctum,trim,x,y,1.34,1.62,.10,1.72);
 }
 for(const offset of [-.36,0,.36]){
  arch(sanctum,tracery,x+offset,3.20,2.149,.32,1.16,.065);
  arch(sanctum,socket,x+offset,3.25,2.216,.22,1.03,.015);
  box(sanctum,trim,x+offset-.16,3.75,2.235,.047,1.12,.07);
 }
 const belfrySide=new T.Group();
 belfrySide.position.set(x+side*.75,0,1.34);
 belfrySide.rotation.y=side*Math.PI/2;
 sanctum.add(belfrySide);
 for(const offset of [-.39,0,.39]){
  arch(belfrySide,tracery,offset,3.20,.005,.33,1.16,.055);
  arch(belfrySide,socket,offset,3.25,.065,.24,1.04,.02);
 }
 mesh(sanctum,new T.ConeGeometry(1.06,.54,4),leadRoof,x,4.89,1.34).rotation.y=Math.PI/4;
 for(const dx of [-.68,.68])for(const dz of [-.72,.72]){
  mesh(sanctum,new T.ConeGeometry(.13,.57,4),trim,x+dx,4.87,1.34+dz).rotation.y=Math.PI/4;
 }
}
for(const x of [-1.69,0,1.69]){
 const width=x===0?1.28:.99;
 for(const [index,offset] of [0,.105,.21].entries()){
  arch(sanctum,index===1?stone:trim,x,.18+offset*.18,2.15+index*.056,width-offset,1.53-offset*.93,.057);
 }
 arch(sanctum,door,x,.21,2.33,width-.36,1.20,.028);
}
for(let i=0;i<23;i++){
 const x=(i-11)*.202;
 arch(sanctum,tracery,x,1.74,2.16,.17,.32,.058);
 arch(sanctum,socket,x,1.78,2.226,.095,.23,.015);
}
mesh(sanctum,new T.CircleGeometry(.48,40),glass,0,2.65,2.15);
mesh(sanctum,new T.TorusGeometry(.48,.049,8,40),trim,0,2.65,2.184);
mesh(sanctum,new T.TorusGeometry(.16,.025,8,24),bronze,0,2.65,2.203);
for(let i=0;i<12;i++){
 const angle=i*Math.PI/6;
 const rib=box(sanctum,tracery,Math.sin(angle)*.30,2.65+Math.cos(angle)*.30,2.204,.028,.29,.035);
 rib.rotation.z=-angle;
}
for(const side of [-1,1]){
 box(sanctum,stone,side*2.067,.92,-1.46,.58,1.82,5.05);
 for(const z of [-3.60,-2.50,-1.40,-.30]){
  const bay=new T.Group();
  bay.position.set(side*1.78,1.96,z+.31);
  bay.rotation.y=side*Math.PI/2;
  sanctum.add(bay);
  arch(bay,tracery,0,0,0,.56,.95,.07);
  arch(bay,glass,0,.055,.075,.41,.80,.025);
  box(bay,tracery,0,.39,.105,.035,.67,.031);
  box(sanctum,stone,side*2.61,.88,z,.32,1.76,.31);
  box(sanctum,trim,side*2.61,1.79,z,.39,.14,.37);
  mesh(sanctum,new T.ConeGeometry(.20,.56,4),trim,side*2.61,2.11,z).rotation.y=Math.PI/4;
  const brace=new T.Shape();
  brace.moveTo(side*1.78,3.01);
  brace.quadraticCurveTo(side*2.29,2.86,side*2.68,1.91);
  brace.lineTo(side*2.54,1.81);
  brace.quadraticCurveTo(side*2.20,2.63,side*1.78,2.74);
  brace.closePath();
  mesh(sanctum,new T.ExtrudeGeometry(brace,{depth:.19,bevelEnabled:false}),trim,0,0,z-.095);
 }
}
box(sanctum,stone,0,4.15,-1.43,.62,.67,.61);
mesh(sanctum,new T.ConeGeometry(.49,2.09,8),leadRoof,0,5.40,-1.43);
box(sanctum,bronze,0,6.56,-1.43,.045,.37,.046);
box(sanctum,bronze,0,6.60,-1.43,.23,.042,.045);
for(let i=0;i<4;i++)box(sanctum,trim,0,.055+i*.029,2.78-i*.12,5.16-i*.09,.11+i*.058,1.13-i*.12);
outbuilding(court,{x:-5.1,z:-1.8,w:3.3,h:2.10,d:2.9,kind:'vault'});
outbuilding(court,{x:5.0,z:-2.65,w:2.60,h:2.12,d:2.52,kind:'refuge'});
outbuilding(court,{x:5.30,z:3.35,w:2.75,h:1.62,d:2.36,kind:'lodge'});
for(const side of [-1,1]){
 box(court,stone,side*6.8,.47,-5,4.7,.94,.6);
 for(let i=0;i<8;i++)box(court,trim,side*(4.68+i*.61),1.08,-5,.32,.31,.59);
}
const foliage = [mat(0x384737),mat(0x4e6244),mat(0x627549)];
for(let i=0;i<35;i++){
 const angle=i*2.39996;
 const radius=10+(i%8)*1.73;
 const x=Math.cos(angle)*radius,z=Math.sin(angle)*radius;
 mesh(court,new T.CylinderGeometry(.10,.15,1.36,7),door,x,.68,z);
 for(let layer=0;layer<3;layer++){
  mesh(court,new T.ConeGeometry(1.02-layer*.19,1.62-layer*.15,7),foliage[layer],x,1.25+layer*.53,z);
 }
}

// Project the original painting through the reference camera onto shallow relief.
const referenceAngle=.60;
const forward=new T.Vector3(Math.sin(referenceAngle),.70,Math.cos(referenceAngle)).normalize();
const across=new T.Vector3().crossVectors(new T.Vector3(0,1,0),forward).normalize();
const up=new T.Vector3().crossVectors(forward,across);
const paintedBuildings=new T.Group();
court.add(paintedBuildings);
function paintedRelief(source,x,z,w,h,strength){
 const geometry=new T.PlaneGeometry(w,h,48,48);
 const positions=geometry.attributes.position;
 const uvs=geometry.attributes.uv;
 const center=new T.Vector3(x,h*up.y/2+.085,z);
 const point=new T.Vector3();
 for(let i=0;i<positions.count;i++){
  const u=uvs.getX(i),v=uvs.getY(i);
  const depth=strength*(Math.sin(Math.PI*u)*.65-.30+Math.sin(v*Math.PI)*.34);
  point.copy(center).addScaledVector(across,positions.getX(i))
   .addScaledVector(up,positions.getY(i)).addScaledVector(forward,depth);
  positions.setXYZ(i,point.x,point.y,point.z);
 }
 geometry.computeVertexNormals();
 const texture=new T.TextureLoader().load('/assets/'+source+'.webp',()=>draw());
 texture.colorSpace=T.SRGBColorSpace;
 texture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
 const material=new T.MeshBasicMaterial({map:texture,alphaTest:.35,toneMapped:false});
 const relief=mesh(paintedBuildings,geometry,material,0,0,0);
 relief.receiveShadow=false; // The painting already contains surface light.
 return relief;
}
let paintedSanctum;
if(paintedDepth){
 sanctum.visible=false;
 for(const child of court.children.slice())if(child.userData.outbuilding)child.visible=false;
 paintedSanctum=paintedRelief('paintedcore',0,0,6.0,5.5,1.55);
 paintedRelief('paintedvault',-5.15,-1.5,3.45,2.59,.65);
 paintedRelief('paintedrefuge',5.10,-2.40,3.15,2.35,.60);
 paintedRelief('paintedsawmill',5.25,3.40,3.23,2.90,.65);
 document.querySelector('h1').textContent='Painted Sanctum';
 const link=document.querySelector('header a');
 link.href='/depth.html';
 link.textContent='Mesh comparison';
}
let width=0,height=0,angle=.60,focus=false;
function draw() {
 if(!width || !height)return;
 if(paintedDepth){
  const halfWidth=focus?4.4:width<600?7.0:12.1;
  const halfHeight=halfWidth*height/width;
  Object.assign(camera,{left:-halfWidth,right:halfWidth,top:halfHeight,bottom:-halfHeight});
  camera.updateProjectionMatrix();
 }
 const distance = focus ? (width<600?24:19) : (width<600?33:29);
 const center = new T.Vector3(0,focus?2.35:1.50,focus?.68:0);
 camera.position.set(Math.sin(angle)*distance, distance*.70, Math.cos(angle)*distance);
 camera.position.add(center);
 camera.lookAt(center);
 renderer.render(scene,camera);
}
function resize() {
 width=stage.clientWidth;
 height=stage.clientHeight;
 camera.aspect=width/height;
 camera.updateProjectionMatrix();
 renderer.setSize(width,height,false);
 draw();
}
function toggleFocus(){
 focus=!focus;
 document.querySelector('#focus').setAttribute('aria-pressed',String(focus));
 draw();
}
document.querySelector('#turn-left').onclick=()=>{angle=paintedDepth?Math.max(referenceAngle-.14,angle-.07):angle-.32;draw();};
document.querySelector('#turn-right').onclick=()=>{angle=paintedDepth?Math.min(referenceAngle+.14,angle+.07):angle+.32;draw();};
document.querySelector('#focus').onclick=toggleFocus;
const ray=new T.Raycaster();
renderer.domElement.addEventListener('click',event=>{
 const bounds=renderer.domElement.getBoundingClientRect();
 ray.setFromCamera(new T.Vector2((event.clientX-bounds.left)/width*2-1,1-(event.clientY-bounds.top)/height*2),camera);
 if(ray.intersectObject(paintedSanctum??sanctum,true).length)toggleFocus();
});
new ResizeObserver(resize).observe(stage);
status.hidden=true;
resize();

