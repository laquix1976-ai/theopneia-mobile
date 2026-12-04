from pathlib import Path
from math import sin,cos,pi,exp
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from random import Random
import bpy
import numpy as np

base=Path(__file__).resolve().parent
helpers=base.parent/'sanctum-facade-study'
scene=bpy.context.scene
rng=Random(7504)
terrain=bpy.data.objects['Stepped Living Waters meadow']
width=301
coords=np.array([v.co[:] for v in terrain.data.vertices]).reshape(width,width,3)
old=coords[:,:,2].copy()
# Blend the hard edge between the industrial benches and the older hill mesh.
for row in range(1,width-1):
    for col in range(1,width-1):
        x,y,_=coords[row,col]
        if -86<x<-42 and 14<y<58:
            blend=.55*max(0,1-abs(x+54)/20)*max(0,1-abs(y-30)/24)
            blend=max(blend,.84*exp(-((x+72)/12)**2-((y-41)/4.6)**2))
            if any(abs(x-a)<4.3 and abs(y-b)<3.5 for a,b in ((-52,34),(-60,44),(-45,22),(-44,45))):
                continue
            y_slice=slice(max(0,row-4),min(width,row+5))
            x_slice=slice(max(0,col-2),min(width,col+3))
            coords[row,col,2]=(1-blend)*old[row,col]+blend*old[y_slice,x_slice].mean()
terrain.data.vertices.foreach_set('co',coords.flatten())
terrain.data.update()
bvh=BVHTree.FromPolygons([v.co for v in terrain.data.vertices],[tuple(p.vertices) for p in terrain.data.polygons])
def ground(x,y):
    hit,*_=bvh.ray_cast(Vector((x,y,60)),Vector((0,0,-1)))
    return hit.z if hit is not None else -.65

forest=bpy.data.collections['Separate scenery | trees']
donors=[o for o in forest.objects if o.get('scenery_species') and o.type=='MESH' and not o.name.startswith('Woodland border ')]
for o in list(forest.objects):
    if o.name.startswith('Woodland border '):bpy.data.objects.remove(o,do_unlink=True)
roads=[o.location.xy for o in bpy.data.collections['District lots | isolated city review'].objects]
roots=[tuple(o.location.xy) for o in forest.objects if not o.hide_render and o.get('scenery_species')]
def tree_at(x,y,scale,spacing=1.24):
    if any(abs(x-r.x)<4.7 and abs(y-r.y)<4.4 for r in roads):return
    if (x-21.2)**2/120+(y+17)**2/58<1.22:return
    if any((x-a)**2+(y-b)**2<spacing**2 for a,b in roots):return
    donor=rng.choice(donors)
    obj=bpy.data.objects.new('Rim grove '+donor['scenery_species'],donor.data)
    forest.objects.link(obj)
    obj.location=(x,y,ground(x,y))
    obj.rotation_euler.z=rng.uniform(0,2*pi)
    obj.scale=tuple(v*scale for v in donor.scale)
    obj['scenery_species']=donor['scenery_species']
    roots.append((x,y))
groves=[(-73,41,9,5),(-62,5,12,14),(-64,-18,13,16),(-55,-35,13,12),(-27,-59,15,10),
        (24,-57,10,8),(47,-47,12,11),(60,-27,13,11),(62,0,13,17),(55,29,10,15),
        (33,52,15,8),(5,57,15,9),(-21,58,13,12),(-49,52,14,11)]
for gx,gy,rx,ry in groves:
    for _ in range(76):
        a=rng.uniform(0,2*pi);r=rng.random()**.58
        x=gx+rx*r*cos(a);y=gy+ry*r*sin(a)
        if abs(x)>79 or abs(y)>80:continue
        tree_at(x,y,rng.uniform(.65,1.12))
for x,y in ((-37,-13),(-20,-18),(-35,10),(13,-37),(37,-23),(29,12),(46,-6),(48,17)):
    tree_at(x,y,rng.uniform(.47,.65),1.8)

# Match the forest floor to the actual canopy grouping, without an artificial dark vignette.
attr=terrain.data.color_attributes['Ground blend']
vals=[]
for v,c in zip(terrain.data.vertices,attr.data):
    x,y,z=v.co
    earth,dark,grass,_=c.color
    floor=max(max(0,1-((x-a)/(w*1.17))**2-((y-b)/(h*1.13))**2) for a,b,w,h in groves)
    shade=floor*(.23+.09*sin(x*.68-y*.48)**2)
    vals.extend((earth,max(dark,shade*(1-earth*.82)),max(grass,.45*floor),1))
attr.data.foreach_set('color',vals)

# Tame bright bare soil on the two industrial lots while preserving the fences and spoil.
for label in ('Quarry of Resolve','Crucible Vein'):
    group=next(o.instance_collection for o in bpy.data.collections['District lots | isolated city review'].objects if o.name==label)
    pad=next(o for o in group.objects if o.name.startswith('Low terrain-ready foundation'))
    mat=pad.data.materials[0].copy()
    mat.name=label+' packed spoil floor'
    mt=mat.node_tree
    n,l=mt.nodes,mt.links
    shader=n.get('Principled BSDF')
    co=n.new('ShaderNodeTexCoord')
    noise=n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=4.3
    noise.inputs['Detail'].default_value=3
    l.new(co.outputs['Object'],noise.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(.061,.054,.038,1)
    ramp.color_ramp.elements[1].color=(.19,.155,.098,1)
    l.new(noise.outputs['Fac'],ramp.inputs[0])
    l.new(ramp.outputs[0],shader.inputs['Base Color'])
    pad.data.materials[0]=mat

for name in ('Indigo dyed linen','Oxblood dyed linen','Forest dyed linen'):
    for mat in [m for m in bpy.data.materials if m.name.startswith(name)]:
        shader=mat.node_tree.nodes.get('Principled BSDF')
        rgba=shader.inputs['Base Color'].default_value[:]
        shader.inputs['Base Color'].default_value=(*(min(.65,c*1.47) for c in rgba[:3]),1)
        shader.inputs['Emission Color'].default_value=rgba
        shader.inputs['Emission Strength'].default_value=.075
# Outdoor fill lifts the contact areas under the Lodge without adding competing cast shadows.
fill=bpy.data.objects['Cool upper sky'].data
fill.energy*=.71
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.63

dusk=(helpers/'finish-dusk.py').read_text()
exec('def grayscale'+dusk.split('def grayscale',1)[1].split('def render',1)[0])
scene.render.filepath=str(base/'living-waters-forest-city.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'living-waters-forest-city.blend'))
scene.cycles.samples=15
bpy.ops.render.render(write_still=True)
scene.render.resolution_x=390
scene.render.resolution_y=440
scene.camera.data.ortho_scale=105
target=Vector((0,-10,4.6))
scene.camera.location=target+2*Vector((34,-42,35))
scene.camera.rotation_euler=(target-scene.camera.location).to_track_quat('-Z','Y').to_euler()
scene.cycles.samples=12
scene.render.filepath=str(base/'living-waters-forest-phone.png')
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-forest-phone.png')

