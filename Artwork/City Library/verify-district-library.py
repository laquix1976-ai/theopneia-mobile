import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_paths import prototype as prototype_root
import json
import re
import struct
import zlib
import bpy
import numpy as np

base=Path(__file__).resolve().parent
starter=base.parent/'sanctum-facade-study'
prototype=(prototype_root / 'city.js')
js=prototype.read_text(encoding='utf-8')
source=(starter/'review-weathering.py').read_text()
old=(starter/'bleed-city-edges.py').read_text()
exec(old[old.index('def chunk'):old.index('assert np.array_equal')])
exec(source[source.index('def load'):source.index('stem=')])

planned=js.split('const futureBuildings={',1)[1].split('};',1)[0]
positions={m[1]:(int(m[2]),int(m[3])) for m in re.finditer(r'(?m)^\s*(\w+):\{[^\n]*,x:(-?\d+),y:(-?\d+)\}',planned)}
items=json.loads((base/'district-index.json').read_text(encoding='utf-8'))
assert set(positions)=={i['id'] for i in items}
assert len(items)==len(positions)==29
sheet=np.full((620,950,3),(0.27,0.29,0.25),dtype=np.float32)
placed=[]
for item in items:
    img=load(base/item['image'])
    assert img.shape==(384,384,4) and img[:,:,3].min()==0 and img[:,:,3].max()>.98, item['id']
    assert all(edge.max()<.03 for edge in (img[0,:,3],img[-1,:,3],img[:,0,3],img[:,-1,3])), item['id']
    x,y=positions[item['id']]
    placed.append((x,y,round(78*.93),img))
for slug,x,y,w in (('vault',-116,-45,87),('sanctum',0,22,105),
                   ('treasury',121,64,105),('lodge',-122,108,87/1.12)):
    placed.append((x,y,round(w*.93),load(starter/f'weathered-alpha-{slug}.png')))
for x,y,w,asset in sorted(placed,key=lambda record:record[1]):
    tile=resize(crop(asset),w)
    place(sheet,tile,round(460+x*.93-w/2),round(177+y*.93-tile.shape[0]*.62))
png(base/'city-plot-scale.png',np.rint(np.clip(sheet,0,1)*255).astype(np.uint8))
print('Verified 29 declared plots with transparent, unclipped images and all 33 buildings in the plot-scale proof.')

