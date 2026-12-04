from pathlib import Path
import os
import struct
import zlib
import bpy
import numpy as np

base=Path(__file__).resolve().parent
prefix=os.environ.get('THEOPNEIA_BUILDING_REVIEW','cohesive')
source=(base/'review-weathering.py').read_text()
exec(source[source.index('old='):source.index('assets=')])
exec(source[source.index('def load'):source.index('stem=')])
old=(base/'finish-dusk.py').read_text()
exec('def grayscale'+old.split('def grayscale',1)[1].split('def render',1)[0])
grayscale(base/('starter-buildings-'+prefix+'.png'))
sheet=np.full((300,390,3),(0.31,0.33,0.28),dtype=np.float32)
# 390px prototype viewport, default zoom, built plots at level 1.
scale=0.93
for slug,cx,cy,width in (
    ('vault',-116,-45,87),('sanctum',0,22,105),
    ('treasury',121,64,105),('lodge',-122,108,87/1.12)):
    asset=crop(load(base/(prefix+'-alpha-'+slug+'.png')))
    tile=resize(asset,round(width*scale))
    x=round(195+cx*scale-tile.shape[1]/2)
    y=round(100+cy*scale-tile.shape[0]*0.63)
    place(sheet,tile,x,y)
path=base/('starter-buildings-'+prefix+'-city-scale.png')
png(path,np.rint(np.clip(sheet,0,1)*255).astype(np.uint8))
grayscale(path)

