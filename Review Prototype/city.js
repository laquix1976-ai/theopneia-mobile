import { courtyard } from './landscape.js?v=sanctum-slice';
const el=id=>document.getElementById(id);
const board=el('city');
const terrain=el('terrain');
const viewOptions=new URLSearchParams(location.search);
const cityPostTints = {
 dawn: 'rgb(222 155 106 / 0.14)',
 dusk: 'rgb(87 112 164 / 0.19)',
 night: 'rgb(43 63 111 / 0.32)',
};
const requestedCityTime = viewOptions.get('city-light');
const requestedVignette = Number(viewOptions.get('city-vignette'));
const cityTint = Object.hasOwn(cityPostTints, requestedCityTime)
 ? cityPostTints[requestedCityTime] : 'transparent';
const vignette = Number.isFinite(requestedVignette)
 ? Math.min(0.4, Math.max(0, requestedVignette)) : 0;
if (cityTint !== 'transparent' || vignette > 0) {
 const post = document.createElement('div');
 post.className = 'city-post';
 post.setAttribute('aria-hidden', 'true');
 post.style.setProperty('--city-tint', cityTint);
 post.style.setProperty('--city-vignette', String(vignette));
 board.insertBefore(post, el('plots'));
}
if(viewOptions.has('art'))board.dataset.art='true';
const slice=viewOptions.has('sanctum');
const painted=slice||viewOptions.has('painted');
if(slice)board.dataset.sanctum='true';
const grab3d=!painted&&viewOptions.has('grab3d');
const region=painted?new Image():null;
const regionGround=painted?new Image():null;
const regionRim=painted?{hills:new Image(),mountains:new Image(),ledge:new Image(),lake:new Image()}:null;
if(painted)board.dataset.painted='true';
const meadowTrees=painted?new Image():null;
const timber=grab3d?new Image():null;
const wall=grab3d?new Image():null;
const crossing=grab3d?new Image():null;
const layout={
 vault:{x:painted?-116:-119,y:painted?-45:-32,w:painted?87:108},
 core:{x:painted?0:-12,y:painted?22:-52,w:painted?105:172},
 hideaway:{x:painted?121:215,y:painted?64:66,w:105}, saw:{x:painted?-122:-112,y:painted?108:111,w:painted?87/1.12:115}
};
const futureBuildings={
 quarry:{name:'Quarry of Resolve',from:'Coal Mine',x:-252,y:186},
 ironworks:{name:'Crucible Vein',from:'Iron Mine',x:-338,y:204},
 hunters:{name:'Harvest Grove',from:'Hunterâ€™s Hut',x:-335,y:102},
 cookhouse:{name:'House of Bread',from:'Cookhouse',x:-224,y:66},
 shelter:{name:'Hearthstead',from:'Shelters',x:229,y:103},
 secondShelter:{name:'Hearthstead II',from:'Shelters',x:322,y:196},
 infirmary:{name:'House of Mercy',from:'Clinic',x:236,y:-48},
 hospital:{name:'Mercy Ward',from:'Military Hospital',x:333,y:-74},
 infantry:{name:'Judicator Hall',from:'Infantry Camp',x:-124,y:247},
 archers:{name:'Pathkeeper Hall',from:'Archer Camp',x:-16,y:294},
 lancers:{name:'Thornsentinel Hall',from:'Lancer Camp',x:100,y:254},
 command:{name:'Citadel of the Covenant',from:'Command Center',x:22,y:175},
 embassy:{name:'Alliance Hall of Communion',from:'Embassy',x:140,y:-68},
 academy:{name:'War College',from:'Research Center',x:34,y:-99},
 heroes:{name:'Hall of the Faithful',from:'Hero Hall',x:81,y:329},
 arena:{name:'Arena of Valor',from:'Arena',x:212,y:311},
 watch:{name:'Watchtower of Vigil',from:'Lighthouse',x:340,y:265},
 gate:{name:'Bulwark of Light',from:'Gate',x:-43,y:423},
 scout:{name:'Windwatcher Lodge',from:'Explorersâ€™ Cabin',x:-294,y:-51},
 steward:{name:'Stewardâ€™s Manse',from:'Chiefâ€™s House and Law Office',x:-190,y:-120},
 enlist:{name:'Chamber of Arms',from:'Enlistment Office',x:-243,y:287},
 alaunt:{name:'Kennels of the Good Shepherd',from:'Beast Cage',x:304,y:339},
 monument:{name:'Memorial of the Faithful',from:'Monument',x:267,y:-123},
 tavern:{name:'Pilgrimâ€™s Rest',from:'Pub',x:406,y:91},
 fishing:{name:'Fisherâ€™s Landing',from:'Fishing Hut asset family',x:428,y:205},
 market:{name:'Hall of Exchange',from:'Market visible in the city clip',x:124,y:193},
 spring:{name:'Spring of Provision',from:'Wish Station visible in the city clip',x:235,y:205},
 foundry:{name:'Refinerâ€™s Kiln',from:'Fire Crystal Alchemist Workshop',x:-403,y:286},
 waracademy:{name:'Pillar of Mysteries',from:'Fire Crystal War Academy asset family',x:328,y:420}
};
const plannedPlots=painted&&!slice?futureBuildings:{};
for(const plot of Object.values(plannedPlots))plot.w=78;
const allPlots={...layout,...plannedPlots};
const buildingArt=painted?{core:'paintedcore',vault:'paintedvault',hideaway:'paintedrefuge'}:{core:'core',vault:'vault',hideaway:'hideaway'};
const millArt=painted?['wood','paintedsawmill']:grab3d?['millstation',viewOptions.has('stock')?'watermill':'weatheredmill']:['wood','saw'];
const camera={x:painted?0:15,y:9,zoom:1};
let focusFrame=0, previousCamera;
const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)');
const points=new Map();
const buttons=new Map();
let width=0,height=0,renderer,city,selected,busy=false,gesture,clock=0,refreshPending=false;

async function request(path,options){
 const response=await fetch(path,options);
 const data=await response.json();
 if(!response.ok)throw Error(data.error);
 data.catalog.saw.name='Woodwarden\u2019s Lodge';
 city=data;
 clock=data.now-performance.now();
 render();
}

function layoutScale(){return Math.min(1.35,Math.max(.93,width/590))*camera.zoom;}
function horizon(){return Math.max(height*(width<600?.42:.49),250);}
function at(x,y){const scale=layoutScale();return {x:width/2+(x-camera.x)*scale,y:horizon()+(y-camera.y)*scale};}
const paintedPitch={core:{tilt:Math.tan(Math.atan(-.13)+Math.PI/36),height:.67},vault:{tilt:Math.tan(Math.atan(-.17)+Math.PI/18),height:.70},saw:{tilt:Math.tan(Math.atan(-.18)+Math.PI/18),height:.69},hideaway:{tilt:0,height:.94}};
function display(id,plot){
 const level=city?.plots[id].level??Number(id!=='saw');
 if(!level)return null;
 const {x,y,w}=plot,p=at(x,y);
 return {...p,verticalScale:painted?paintedPitch[id].height:1,tilt:painted?paintedPitch[id].tilt:0,width:w*layoutScale()*(1+.12*(level-1)),art:id==='saw'?millArt[level>1?1:0]:buildingArt[id]};
}

async function createRenderer(){
 const names=[...Object.values(buildingArt),...millArt];
 if(globalThis.PIXI){
  const preferences=slice&&viewOptions.get('renderer')!=='webgl'&&navigator.gpu?['webgpu','webgl']:['webgl'];
  for(const preference of preferences)try{
   const app=new PIXI.Application();
   await app.init({preference,backgroundAlpha:0,antialias:true,resolution:Math.min(devicePixelRatio,2),autoDensity:true,autoStart:false});
   const textures=await Promise.all(names.map(id=>PIXI.Assets.load('/assets/'+id+'.webp')));
   const sprites=new Map(names.map((id,i)=>[id,new PIXI.Sprite(textures[i])]));
   for(const sprite of sprites.values()){sprite.anchor.set(.5,.62);app.stage.addChild(sprite);}
   el('scene').append(app.canvas);
   board.dataset.renderer=app.renderer.name??String(app.renderer.type);
   return buildings=>{
    if(app.screen.width!==width||app.screen.height!==height)app.renderer.resize(width,height);
    for(const s of sprites.values())s.visible=false;
    for(const item of buildings){
     const s=sprites.get(item.art);s.visible=true;s.position.set(item.x,item.y);app.stage.setChildIndex(s,app.stage.children.length-1);
     s.skew.y=Math.atan(item.tilt);s.width=item.width;s.height=item.width*s.texture.height/s.texture.width*item.verticalScale;
    }
    app.render();
   };
  }catch(error){console.warn(preference+' initialization failed',error);}
 }
 const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
 const assets=await Promise.all(names.map(async id=>{const img=new Image();img.src='/assets/'+id+'.webp';await img.decode();return [id,img];}));
 const images=new Map(assets);
 el('scene').append(canvas);
 board.dataset.renderer='canvas';
 return buildings=>{
  const scale=Math.min(devicePixelRatio,2);
  if(canvas.width!==Math.round(width*scale)||canvas.height!==Math.round(height*scale)){
   canvas.width=Math.round(width*scale);canvas.height=Math.round(height*scale);
   Object.assign(canvas.style,{width:width+'px',height:height+'px'});
  }
  ctx.setTransform(scale,0,0,scale,0,0);
  ctx.clearRect(0,0,width,height);
  for(const item of buildings){
   const img=images.get(item.art),h=item.width*img.height/img.width*item.verticalScale;
   ctx.save();
   ctx.transform(1,item.tilt,0,1,item.x,item.y);
   ctx.drawImage(img,-item.width/2,-h*.62,item.width,h);
   ctx.restore();
  }
 };
}

function draw(){
 if(!renderer||!width||!height)return;
 courtyard(terrain,width,height,layoutScale(),at(0,0),Object.entries(layout).filter(([id])=>city?.plots[id].level).map(([id,plot])=>({...plot,id,pitch:paintedPitch[id].height,level:city.plots[id].level})),timber?.naturalWidth?timber:null,wall?.naturalWidth?wall:null,crossing?.naturalWidth?crossing:null,region,meadowTrees,regionGround,regionRim,Object.entries(allPlots).filter(([id])=>city&&(plannedPlots[id]||city.plots[id]?.level===0)).map(([,plot])=>plot),slice);
 renderer(Object.entries(layout).map(([id,plot])=>display(id,plot)).filter(Boolean).sort((a,b)=>a.y-b.y));
 if(slice){
  const core=at(layout.core.x,layout.core.y);
  const light=el('sanctum-light');
  light.hidden=false;
  light.style.transform='translate3d('+core.x+'px,'+core.y+'px,0) translate(-50%,-85%) scale('+layoutScale()+')';
 }
 for(const [id,button] of buttons){
  const {x,y,w}=allPlots[id],level=city?.plots[id]?.level||0;
  const p=at(x,y+(level?1:9));
  Object.assign(button.style,{transform:'translate3d('+p.x+'px,'+p.y+'px,0) translate(-50%,-50%)',width:Math.max(68,w*layoutScale()*.84)+'px',height:(level?Math.max(67,w*layoutScale()*.86):44)+'px'});
 }
}
function render(){
 if(!city)return;
 const remaining=Math.max(0,Math.ceil(((city.job?.endsAt??0)-(clock+performance.now()))/1000));
 el('supplies').textContent=city.timber+' timber \u00b7 '+city.stone+' stone\n'+city.capacity+' storage \u00b7 '+city.protected+' protected';
 el('status').textContent=city.job?(city.catalog[city.job.plot].name+' \u00b7 '+remaining+'s remaining'):'';
 el('status').hidden=!city.job;
 for(const [id,button] of buttons){
  const planned=plannedPlots[id];
  const level=city.plots[id]?.level??0;
   const activeJob=city.job?.plot===id;
  const label=planned?planned.name:level?city.catalog[id].name:'Build '+city.catalog[id].name;
  const name=button.querySelector('.plot-name');
  const badge=button.querySelector('.plot-level');
  const progress=button.querySelector('progress');
  name.textContent=label;
  badge.hidden=!!planned;
  badge.textContent=level||'+';
  progress.hidden=!activeJob;
  if(activeJob){
   const duration=level?9:6;
   progress.value=Math.max(0,Math.min(1,1-(city.job.endsAt-clock-performance.now())/(duration*1000)));
  }
  button.setAttribute('aria-label',label+(level?' \u00b7 Level '+level:'')+(activeJob?' \u00b7 Under construction':''));
  button.dataset.empty=String(!level);
  button.dataset.planned=String(!!planned);
  button.setAttribute('aria-pressed',String(selected===id));
 }
 el('detail').hidden=!selected;
 const planned=plannedPlots[selected];
 const requirements=el('requirements');
 requirements.hidden=true;
 if(planned){
  el('name').textContent=planned.name;
  el('description').textContent='Reserved building site.';
  el('cost').textContent='';
  el('build').hidden=true;
 }else if(selected){
  el('build').hidden=false;
  const level=city.plots[selected].level,def=city.catalog[selected],cost=def.cost*(level+1),stone=Math.ceil(cost/2);
  el('name').textContent=def.name;
  el('description').textContent=def.detail;
  if(slice){
   const missing=[];
   if(city.timber<cost)missing.push((cost-city.timber)+' more timber');
   if(city.stone<stone)missing.push((stone-city.stone)+' more stone');
   const condition=city.job?'Construction is in progress.':missing.length?'Still needed: '+missing.join(' and ')+'.':'Ready to build.';
   requirements.hidden=level>=3;
   requirements.textContent=condition;
   if(selected==='core')el('description').textContent='Level '+level+' \u00b7 '+def.detail+(level<3?' Next level: larger Sanctum.':'');
  }
  el('cost').textContent=level>=3?'Maximum prototype level.':cost+' timber \u00b7 '+stone+' stone \u00b7 '+(level?9:6)+'s';
  el('build').textContent=city.job?(city.job.plot===selected?'Under construction':'Construction in progress'):level>=3?'Fully upgraded':level?'Upgrade to level '+(level+1):'Build';
  el('build').disabled=busy||!!city.job||level>=3||city.timber<cost||city.stone<stone;
 }
 draw();
}

function clamp(){camera.x=Math.max(painted?-420:-220,Math.min(painted?570:220,camera.x));camera.y=Math.max(-180,Math.min(painted?405:230,camera.y));}
function moveCamera(target){
 cancelAnimationFrame(focusFrame);
 const start={...camera}, began=performance.now();
 function step(now){
  const fraction=reducedMotion.matches?1:Math.min(1,(now-began)/320);
  const eased=1-(1-fraction)**3;
  for(const key of ['x','y','zoom'])camera[key]=start[key]+(target[key]-start[key])*eased;
  draw();
  if(fraction<1)focusFrame=requestAnimationFrame(step);
 }
 focusFrame=requestAnimationFrame(step);
}
function selectPlot(id){
 if(slice&&id==='core'){
  previousCamera??={...camera};
  const zoom=width<600?1.55:1.75;
  const scale=Math.min(1.35,Math.max(.93,width/590))*zoom;
  moveCamera({x:layout.core.x,y:layout.core.y+(horizon()-height*.34)/scale,zoom});
 }
 selected=id;
 render();
}
function changeZoom(factor,x,y){
 cancelAnimationFrame(focusFrame);
 const old=layoutScale();
 camera.zoom=Math.max(.62,Math.min(2,camera.zoom*factor));
 const scale=layoutScale();
 camera.x+=(x-width/2)*(1/old-1/scale);
 camera.y+=(y-horizon())*(1/old-1/scale);
 clamp();draw();
}
function point(e){return {x:e.clientX,y:e.clientY};}
function getGesture(){const [a,b]=points.values();return b?{x:(a.x+b.x)/2,y:(a.y+b.y)/2,span:Math.hypot(a.x-b.x,a.y-b.y)||1}:{...a,span:0};}
board.addEventListener('wheel',e=>{e.preventDefault();changeZoom(Math.exp(-e.deltaY*.0014),e.clientX,e.clientY);},{passive:false});
board.addEventListener('pointerdown',e=>{
 if(e.button!==0||e.target.closest('button'))return;
 cancelAnimationFrame(focusFrame);
 board.setPointerCapture(e.pointerId);points.set(e.pointerId,point(e));gesture=getGesture();
});
board.addEventListener('pointermove',e=>{
 if(!points.has(e.pointerId))return;
 points.set(e.pointerId,point(e));const next=getGesture();
 camera.x+=(gesture.x-next.x)/layoutScale();camera.y+=(gesture.y-next.y)/layoutScale();
 if(next.span&&gesture.span)changeZoom(next.span/gesture.span,next.x,next.y);
 clamp();gesture=next;draw();
});
for(const event of ['pointerup','pointercancel','lostpointercapture']) board.addEventListener(event,e=>{
 if(!points.delete(e.pointerId))return;
 gesture=points.size?getGesture():null;
});
el('close').onclick=()=>{const button=buttons.get(selected);selected=null;render();if(previousCamera){moveCamera(previousCamera);previousCamera=null;}button?.focus();};
el('build').onclick=async()=>{
 const plot=selected,level=city.plots[plot].level;
 busy=true;render();
 try{await request('/build',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({plot,level})});}
 catch(error){busy=false;render();el('cost').textContent=error.message;return;}
 busy=false;render();
};
for(const id of Object.keys(allPlots)){
 const button=document.createElement('button');button.className='plot';button.hidden=true;
 button.innerHTML='<span class="plot-plate"><span class="plot-name"></span><span class="plot-level" aria-hidden="true"></span><progress max="1" aria-label="Construction progress" hidden></progress></span>';
 button.onclick=()=>selectPlot(id);el('plots').append(button);buttons.set(id,button);
}
new ResizeObserver(entries=>{width=Math.round(entries[0].contentRect.width);height=Math.round(entries[0].contentRect.height);draw();}).observe(board);
try{
 renderer=await createRenderer();
 await request('/city');
 for(const button of buttons.values())button.hidden=false;
 async function refresh(){
  if(refreshPending||busy)return;
  refreshPending=true;
  try{await request('/city');}catch(error){console.warn(error.message);}finally{refreshPending=false;}
 }
 setInterval(()=>{if(city.job&&city.job.endsAt<=clock+performance.now())refresh();else if(city.job)render();},250);
 setInterval(refresh,3000);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
}catch(error){el('status').hidden=false;el('status').textContent=error.message;}











if(grab3d){
 timber.onload=draw;
 timber.src='/assets/timber.webp';
 wall.onload=draw;
 wall.src='/assets/stonewall.webp';
 crossing.onload=draw;
 crossing.src='/assets/stonebridge.webp';
}










if(region){
 region.onload=draw;
 region.src='/assets/regionbackdrop.webp';
 regionGround.onload=draw;
 regionGround.src=slice?'/assets/regionmeadowdetail.webp':'/assets/grassdetail.webp';
 for(const [name,image] of Object.entries(regionRim)){image.onload=draw;image.src=name==='lake'?'/assets/lakewater.webp':name==='ledge'?'/assets/hillledge.webp':'/assets/region'+name+'.webp';}
 meadowTrees.onload=draw;
 meadowTrees.src='/assets/meadowtrees.webp';
}
































