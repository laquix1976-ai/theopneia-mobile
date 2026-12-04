import { createServer } from 'node:http';
import { readFileSync, writeFileSync, renameSync } from 'node:fs';
import { extname } from 'node:path';

const save = new URL('./city-save.json', import.meta.url);
const nextSave = new URL('./city-save.next', import.meta.url);
const catalog = {
 core: {name:'Sanctum Core', detail:'Stores the settlement\u2019s first supplies.', cost:120},
 vault: {name:'Vault of Provisions', detail:'Expands the main supply store. Resource boosters increase its capacity.', cost:100},
 hideaway: {name:'Treasury of Refuge', detail:'Protects a limited supply of timber and stone.', cost:90},
 saw: {name:'Woodwarden\u2019s Lodge', detail:'Produces timber for city construction.', cost:80}
};
const initial = { timber: 240, stone: 160, plots:{core:{level:1},vault:{level:1},hideaway:{level:1},saw:{level:0}}, job:null };
let city;
try { city = JSON.parse(readFileSync(save,'utf8')); }
catch(e) { if(e.code !== 'ENOENT') throw e; city=initial; }
function saveCity(value) {
 writeFileSync(nextSave, JSON.stringify(value), {mode:0o600});
 renameSync(nextSave,save);
 city=value;
}
function settle(now) {
 if(city.job?.endsAt <= now) {
  const update=structuredClone(city);
  update.plots[update.job.plot].level++;
  update.job=null;
  saveCity(update);
 }
}
function snapshot(now) {
 return { ...city, catalog, now, capacity: 300+city.plots.vault.level*200,
  protected:city.plots.hideaway.level*50 };
}
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.webp':'image/webp','.png':'image/png'};
const server=createServer(async(req,res)=>{
 const path=new URL(req.url,'http://localhost').pathname;
 const reply=(status,data)=>res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'}).end(JSON.stringify(data));
 try{
  if(req.method==='GET'&&path==='/city'){const now=Date.now(); settle(now); return reply(200,snapshot(now));}
  if(req.method==='POST'&&path==='/build'){
   if(req.headers.origin!==`http://${req.headers.host}`) return reply(403,{error:'Open the prototype directly to build.'});
   let body=''; for await(const chunk of req){body+=chunk;if(body.length>1024)return reply(413,{error:'Request too large.'});}
   let data;try{data=JSON.parse(body);}catch{return reply(400,{error:'Choose a building plot.'});}
   const id=data?.plot,now=Date.now(); settle(now);
   if(typeof id!=='string'||!Object.hasOwn(catalog,id))return reply(400,{error:'Choose a building plot.'});
   const level=city.plots[id].level, cost=catalog[id].cost*(level+1), stone=Math.ceil(cost/2);
   if(city.job||data.level!==level||level>=3)return reply(409,{error:'This construction order is no longer available.'});
   if(city.timber<cost||city.stone<stone)return reply(409,{error:'You need more supplies.'});
   const update=structuredClone(city);
   update.timber-=cost;update.stone-=stone;
   update.job={plot:id,endsAt:now+(level===0?6000:9000)};
   saveCity(update);
   return reply(200,snapshot(now));
  }
  const file=path==='/'?'/index.html':path;
 if(req.method!=='GET'||!/^\/(index\.html|depth\.(?:html|js|css)|public\/depth\/three\.(?:module|core)\.min\.js|(?:city|region)\.(js|css)|landscape\.js|region-grid\.js|region-projection\.mjs|region-sites\.mjs|public\/pixi\.js|assets\/(?:[a-z]+\.webp|(?:region-overview|terrain-(?:lush|transition|dry|arid|limestone|forest)|region-rivergate-grounded|region-site-(?:stone|iron|food|hall|watch)|region-next-(?:woodland|settlement|fortress|citadel|sanctum)|ground-(?:lush|dry|arid)|citadel|quarry-site|iron-vein|woodland-grove|provision-pond)\.png))$/.test(file))return reply(404,{error:'Page not found.'});
  const bytes=readFileSync(new URL('.'+file,import.meta.url));
  res.writeHead(200,{'Content-Type':mime[extname(file)],'X-Content-Type-Options':'nosniff'}).end(bytes);
 }catch(e){if(e.code!=='ENOENT')console.error(e);if(!res.headersSent)reply(e.code==='ENOENT'?404:500,{error:'The city could not be loaded.'});}
});
server.listen(Number(process.env.PROTOTYPE_PORT||4240),'127.0.0.1',()=>console.log('Realm of Living Waters prototype ready.'));

