from pathlib import Path
from math import sin,cos,tau
from random import Random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import ast
import bpy
import numpy as np

base=Path(__file__).resolve().parent
scene=bpy.context.scene
terrain=bpy.data.objects['Stepped Living Waters meadow']
tree=terrain.data.materials[0].node_tree
detail=next(n for n in tree.nodes if n.type=='HUE_SAT')
for link in detail.outputs[0].links:
    mix=link.to_node
    if mix.type=='MIX_RGB' and mix.blend_type=='MULTIPLY':
        mix.inputs[0].default_value=0.51
        break
shader=tree.nodes.get('Principled BSDF')
bump=next(n for n in tree.nodes if n.type=='BUMP')
bump.inputs['Strength'].default_value=0.38
bump.inputs['Distance'].default_value=0.108

# Cooler wet ground meanders downhill from the lake without adding a second water plane.
attr=terrain.data.color_attributes['Ground blend']
for i,v in enumerate(terrain.data.vertices):
    x,y,z=v.co
    distance=abs(y+21.2+0.18*(x-15)+0.73*sin(x*0.41))
    length=max(0,1-abs(x-11.7)/7.4)
    wet=max(0,1-distance/0.62)*length*0.63
    if wet>0.02:
        c=attr.data[i].color
        attr.data[i].color=(max(c[0],wet*0.41),max(c[1],wet),0,1)

tree_mats=[m for m in bpy.data.materials if m.name.startswith('Tree canopy ')]
for mat in tree_mats:
    tree=mat.node_tree
    shader=tree.nodes.get('Principled BSDF')
    noise=tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=5.8
    noise.inputs['Detail'].default_value=4
    pos=tree.nodes.new('ShaderNodeNewGeometry')
    tree.links.new(pos.outputs['Position'],noise.inputs['Vector'])
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=0.26
    bump.inputs['Distance'].default_value=0.10
    tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'],shader.inputs['Normal'])

rng=Random(223)
verts=[]
faces=[]
indices=[]
bvh=BVHTree.FromPolygons([v.co for v in terrain.data.vertices],[tuple(p.vertices) for p in terrain.data.polygons])
for cx,cy,w,h in ((0,9,8.5,16),(-31.5,11.8,7.075,5.4),(-17,-10.1,5.65,5.6),(19.5,-0.3,3.875,4.2)):
    for i in range(67):
        if i%2:
            x=cx+w*rng.choice((-1,1))+rng.uniform(-0.10,0.48)
            y=cy+rng.choice((-1,1))*h*rng.uniform(0.68,1.03)
        else:
            x=cx+rng.choice((-1,1))*w*rng.uniform(0.66,1.05)
            y=cy+h*rng.choice((-1,1))+rng.uniform(-0.11,0.46)
        location,_,_,_=bvh.ray_cast(Vector((x,y,25)),Vector((0,0,-1)))
        if not location:continue
        for k in range(rng.randint(3,6)):
            x0=x+rng.uniform(-0.16,0.16)
            y0=y+rng.uniform(-0.16,0.16)
            z=location.z+0.018
            a=rng.uniform(0,tau); width=rng.uniform(0.026,0.053); height=rng.uniform(0.15,0.38)
            j=len(verts)
            verts.extend(((x0-width*cos(a),y0-width*sin(a),z),(x0+width*cos(a),y0+width*sin(a),z),
                          (x0+height*0.42*cos(a),y0+height*0.42*sin(a),z+height)))
            faces.append((j,j+1,j+2))
            indices.append(rng.randrange(3))
mesh=bpy.data.meshes.new('Irregular short plot-edge grass')
mesh.from_pydata(verts,[],faces)
for m in tree_mats[:3]:mesh.materials.append(m)
for p,i in zip(mesh.polygons,indices):p.material_index=i
obj=bpy.data.objects.new('Grass growing into foundation corners',mesh)
bpy.data.collections['Separate scenery | yards and props'].objects.link(obj)

dusk=(base/'finish-dusk.py').read_text()
exec('def grayscale'+dusk.split('def grayscale',1)[1].split('def render',1)[0])
scene.render.filepath=str(base/'living-waters-landscape-refined.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'living-waters-landscape-refined.blend'))
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-landscape-refined.png')
scene.render.resolution_percentage=25
scene.cycles.samples=14
scene.render.filepath=str(base/'living-waters-landscape-phone-width.png')
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-landscape-phone-width.png')

