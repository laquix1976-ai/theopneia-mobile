import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_paths import prototype as prototype_root
import struct
import sys
import zlib
import bpy
import numpy as np

base=Path(__file__).resolve().parent
old=(base/'bleed-city-edges.py').read_text()
exec(old[old.index('def chunk'):old.index('assert np.array_equal')])
assets=(prototype_root / 'assets')

def load(path):
    image=bpy.data.images.load(str(path),check_existing=False)
    width,height=image.size
    pixels=np.empty(width*height*4,dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(height,width,4)[::-1].copy()

def crop(asset):
    ys,xs=np.where(asset[:,:,3]>0.025)
    return asset[ys.min():ys.max()+1,xs.min():xs.max()+1]

def place(sheet,asset,x,y):
    area=sheet[y:y+asset.shape[0],x:x+asset.shape[1]]
    alpha=asset[:,:,3:4]
    area[:]=asset[:,:,:3]*alpha+area*(1-alpha)

def resize(asset,width,height=None):
    sy,sx=asset.shape[:2]
    height=height or round(sy*width/sx)
    # Average source samples in premultiplied space for a static minification proof.
    xs=np.linspace(0,sx,width+1).astype(int)
    ys=np.linspace(0,sy,height+1).astype(int)
    premult=asset.copy()
    premult[:,:,:3]*=asset[:,:,3:4]
    summed=np.pad(premult,((1,0),(1,0),(0,0))).cumsum(0,dtype=np.float64).cumsum(1,dtype=np.float64)
    result=summed[ys[1:,None],xs[1:]]-summed[ys[:-1,None],xs[1:]]-summed[ys[1:,None],xs[:-1]]+summed[ys[:-1,None],xs[:-1]]
    result/=np.diff(ys)[:,None,None]*np.diff(xs)[None,:,None]
    result[:,:,:3]/=np.maximum(result[:,:,3:4],1e-8)
    return result

stem=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'sanctum-weathering'
raw=load(base/(stem+'-alpha.png'))
core=crop(raw)
vault=crop(load(assets/'paintedvault.webp'))
sheet=np.full((240,390,3),(0.30,0.32,0.27),dtype=np.float32)
# 390 CSS px at level 1 and default zoom: painted layout clamps to 0.93.
# Align the neighbors by their visible bases for this static comparison.
core_width=round(105*0.93)
vault_width=round(87*0.93)
a=resize(core,core_width)
b=resize(vault,vault_width,round(vault.shape[0]*vault_width/vault.shape[1]*0.70))
place(sheet,b,round(195-116*0.93)-vault_width//2,110-b.shape[0])
place(sheet,a,195-core_width//2,172-a.shape[0])
png(base/(stem+'-city-scale.png'),np.rint(np.clip(sheet,0,1)*255).astype(np.uint8))

# Unscaled crops show the spire against both backgrounds and the rose detail below it.
h,w=raw.shape[:2]
ys,xs=np.where(raw[:,:,3]>0.025)
tip_y=int(ys.min())
tip_x=int(xs[ys<tip_y+15].mean())
rose_y,rose_x = round(h*0.606),round(w*0.393)
regions=(raw[tip_y-12:tip_y+218,tip_x-116:tip_x+124],
         raw[rose_y-120:rose_y+120,rose_x-120:rose_x+120])
rows=[]
for region in regions:
    variants=[]
    for value in (0.91,0.085):
        canvas=np.full((*region.shape[:2],3),value,dtype=np.float32)
        place(canvas,region,0,0)
        variants.append(canvas)
    rows.append(np.concatenate(variants,axis=1))
png(base/(stem+'-edge-check.png'),np.rint(np.clip(np.concatenate(rows,axis=0),0,1)*255).astype(np.uint8))

