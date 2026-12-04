from pathlib import Path
from math import sin,cos,tau
from random import Random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy
import numpy as np

base=Path(__file__).resolve().parent
terrain=bpy.data.objects['Stepped Living Waters meadow']
scene=bpy.context.scene
verts=[v.co.copy() for v in terrain.data.vertices]
bvh=BVHTree.FromPolygons(verts,[tuple(p.vertices) for p in terrain.data.polygons])
mask=terrain.data.color_attributes['Ground blend']
rng=Random(20)
points=[];faces=[];indices=[]
for _ in range(28600):
    x,y=rng.uniform(-50,49),rng.uniform(-42,43)
    i=round(x/.48)+150
    j=round((y-5.5)/.48)+150
    if not (1<i<299 and 1<j<299):continue
    r,g,grass,_=mask.data[j*301+i].color
    if r>.24 or g>.32 or grass<.15:continue
    p,normal,_,_=bvh.ray_cast(Vector((x,y,30)),Vector((0,0,-1)))
    if not p or p.z<-1.64:continue
    patch=sin(x*.43+y*.31)*sin(y*.39-x*.24)
    if rng.random()>(.29+.42*max(0,patch))*min(1,grass+.2):continue
    variant=2 if patch>.44 else (1 if patch<-.24 else 0)
    for k in range(3):
        a=rng.uniform(0,tau);w=rng.uniform(.018,.038)
        dx,dy=w*cos(a),w*sin(a)
        x1,y1=x+rng.uniform(-.1,.1),y+rng.uniform(-.1,.1)
        z=p.z+0.013
        h=rng.uniform(.07,.19)*(0.7+grass*.43)
        c=len(points)
        points.extend(((x1-dx,y1-dy,z),(x1+dx,y1+dy,z),(x1+h*.36*cos(a),y1+h*.39*sin(a),z+h)))
        faces.append((c,c+1,c+2));indices.append(variant)
mesh=bpy.data.meshes.new('Low meadow blade clusters')
mesh.from_pydata(points,[],faces)
for i,color in enumerate(((.16,.205,.059),(.089,.155,.075),(.244,.225,.090))):
    m=bpy.data.materials.new('Meadow tuft subtle '+str(i))
    m.use_nodes=True
    shader=m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Roughness'].default_value=.94
    mesh.materials.append(m)
for p,i in zip(mesh.polygons,indices):p.material_index=i
obj=bpy.data.objects.new('Low meadow grass for terrain bake',mesh)
bpy.data.collections['Ground bake | meadow paths and water'].objects.link(obj)
obj.visible_shadow=False

dusk=(base/'finish-dusk.py').read_text()
exec('def grayscale'+dusk.split('def grayscale',1)[1].split('def render',1)[0])
scene.cycles.samples=18
scene.render.filepath=str(base/'living-waters-grown-city.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'living-waters-grown-city.blend'))
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-grown-city.png')
scene.render.resolution_percentage=25
scene.cycles.samples=15
scene.render.filepath=str(base/'living-waters-grown-city-phone.png')
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-grown-city-phone.png')

