from pathlib import Path
import bpy
import numpy as np
import struct
import zlib

base = Path(__file__).resolve().parent
image = bpy.data.images.load(str(base/'sanctum-city-transparent.png'))
width, height = image.size
pixels = np.empty(width*height*4,dtype=np.float32)
image.pixels.foreach_get(pixels)
rgba = np.ascontiguousarray(np.rint(np.clip(pixels.reshape(height,width,4)[::-1],0,1)*255).astype(np.uint8))
alpha = rgba[:,:,3].copy()
rgb = rgba[:,:,:3]
# Prefer opaque samples as donors so a mixed edge pixel is never spread outward.
filled = alpha==255
donors = rgb.copy()
for _ in range(12):
    pending = ~filled
    previous = filled.copy()
    for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
        ys = slice(max(0,dy),height+min(0,dy))
        xs = slice(max(0,dx),width+min(0,dx))
        yd = slice(max(0,-dy),height+min(0,-dy))
        xd = slice(max(0,-dx),width+min(0,-dx))
        mask = previous[ys,xs]&pending[yd,xd]
        donors[yd,xd][mask] = donors[ys,xs][mask]
        filled[yd,xd] |= mask
        pending[yd,xd] &= ~mask
rgb[(alpha==0)&filled] = donors[(alpha==0)&filled]

def chunk(kind, data):
    return struct.pack('!I',len(data))+kind+data+struct.pack('!I',zlib.crc32(kind+data))

def png(path, array):
    mode = 6 if array.shape[-1]==4 else 2
    header=struct.pack('!2I5B',array.shape[1],array.shape[0],8,mode,0,0,0)
    data=zlib.compress(b''.join(b'\0'+row.tobytes() for row in array),6)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',header)+chunk(b'sRGB',b'\0')+chunk(b'IDAT',data)+chunk(b'IEND',b''))

assert np.array_equal(rgba[:,:,3],alpha)
png(base/'sanctum-city-edge-bleed.png',rgba)
# Both backdrops at half scale are a quick visual inspection sheet.
opacity=alpha[::2,::2,None].astype(np.float32)/255
fg=rgb[::2,::2].astype(np.float32)
light=np.rint(fg*opacity+(1-opacity)*232).astype(np.uint8)
dark=np.rint(fg*opacity+(1-opacity)*24).astype(np.uint8)
png(base/'sanctum-city-fringe-review.png',np.concatenate((light,dark),axis=1))

