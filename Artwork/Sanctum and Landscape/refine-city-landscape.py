from pathlib import Path
from math import sin,cos,exp,tau,sqrt,atan2
from random import Random
from mathutils import Vector
import ast
import bpy

base=Path(__file__).resolve().parent
source=(base/'build-vault.py').read_text()
exec(source[source.index('def reuse'):source.index("reuse('build.py'")])
reuse('build.py',{'finish','prism','material','aim','tube'})
reuse('build-full.py',{'block'})
weather=(base/'finish-weathering.py').read_text()
exec(weather[weather.index('def math_node'):weather.index("stone=bpy.data.materials")])
dusk=(base/'finish-dusk.py').read_text()
exec(dusk[dusk.index('def multiply'):dusk.index('def finish_stone')])
rng=Random(79)
scene=bpy.context.scene
terrain=bpy.data.objects['Stepped Living Waters meadow']
layout=(base/'build-city-landscape.py').read_text()
exec(layout[layout.index('def smooth'):layout.index('def terrain_material')])
paths=(
    ((-5,-34),(-4,-23),(-3.1,-15.8),(-3.6,-10.8),(0,-7.0),(0,-3.45)),
    ((-3.6,-10.8),(-10,-8.0),(-16,-4),(-22.5,0.7),(-27.5,3.3),(-31.5,6.4)),
    ((-3.1,-15.8),(-9.5,-18.0),(-14,-18.1),(-17,-15.7)),
    ((-3.6,-10.8),(3.2,-10),(9,-8.4),(14,-6.1),(19.5,-5.12)),
    ((9,-8.4),(12,-10.5),(15,-12.0),(17,-12.4)),
)
segments=[pair for line in paths for pair in zip(line,line[1:])]
plates=((0,9,8.5,16.0),(-31.5,11.8,7.075,5.40),(-17,-10.1,5.65,5.60),(19.5,-0.3,3.875,4.20))
def plate_clearance(x,y):
    return min(max(abs(x-px)-wx,abs(y-py)-wy) for px,py,wx,wy in plates)
def relief(x,y):
    keep=smooth((plate_clearance(x,y)-0.68)/2.0)
    path=0.36+0.64*smooth((trail_distance(x,y)-0.55)/1.9)
    mounds=0.86*max(0,1-((x+9.6)**2+(y+11)**2)/24)**2
    mounds+=1.13*max(0,1-((x-8.9)**2+(y-23.9)**2)/48)**2
    mounds+=0.56*max(0,1-((x-11.3)**2+(y+16.6)**2)/20)**2
    gully=0.41*max(0,1-abs(y+22.5+1.1*sin(x*0.16))/3.0)*max(0,1-abs(x-2.0)/16)
    return grade(x,y)+keep*(mounds*path-gully)

values=[]
for v in terrain.data.vertices:
    x,y=v.co.xy
    v.co.z=relief(x,y)
    distance=trail_distance(x,y)
    edge=plate_clearance(x,y)
    track=(1-smooth((distance-0.87-0.16*sin(x*2.3+y*3.5))/0.66))
    apron=(1-smooth(max(0,edge-0.05)/0.97)) if edge>-0.20 else 0
    joint=(1-smooth(abs(edge)/0.47))*0.86
    bank=(1-smooth(abs(v.co.z+1.89)/0.75)) if lake_dist(x,y)<1.25 else 0
    wet=(1-smooth(abs(v.co.z+1.89)/0.26)) if lake_dist(x,y)<1.22 else 0
    rut=(1-smooth(abs(distance-0.47)/0.24))*track
    values.extend((max(track,apron*0.69,bank*0.94),max(wet,joint,rut*0.47),0,1))
terrain.data.color_attributes['Ground blend'].data.foreach_set('color',values)
terrain.data.update()
mat=terrain.data.materials[0]
tree=mat.node_tree
n,l=tree.nodes,tree.links
shader=n.get('Principled BSDF')
geo=n.new('ShaderNodeNewGeometry')
scaled=n.new('ShaderNodeVectorMath')
scaled.operation='MULTIPLY'
scaled.inputs[1].default_value=(0.73,0.88,2.3)
l.new(geo.outputs['Position'],scaled.inputs[0])
patch=n.new('ShaderNodeTexNoise')
patch.inputs['Scale'].default_value=0.13
patch.inputs['Detail'].default_value=4
l.new(scaled.outputs[0],patch.inputs['Vector'])
palette=ramp(tree,patch.outputs['Fac'],[(0.22,(0.095,0.153,0.091,1)),
 (0.43,(0.19,0.265,0.108,1)),(0.62,(0.35,0.37,0.143,1)),
 (0.80,(0.43,0.348,0.177,1)),(0.91,(0.315,0.226,0.131,1))])
detail=next(node for node in n if node.type=='HUE_SAT')
grass=multiply(tree,palette,detail.outputs[0],0.30)
small=n.new('ShaderNodeTexNoise')
small.inputs['Scale'].default_value=3.8
l.new(geo.outputs['Position'],small.inputs['Vector'])
earth=ramp(tree,small.outputs['Fac'],[(0.21,(0.25,0.17,0.10,1)),(0.75,(0.38,0.28,0.16,1))])
weights=next(node for node in n if node.type=='VERTEX_COLOR')
channels=n.new('ShaderNodeSeparateColor')
l.new(weights.outputs['Color'],channels.inputs[0])
mix=n.new('ShaderNodeMixRGB')
l.new(channels.outputs['Red'],mix.inputs[0])
l.new(grass,mix.inputs[1])
l.new(earth,mix.inputs[2])
shade=n.new('ShaderNodeMixRGB')
l.new(channels.outputs['Green'],shade.inputs[0])
l.new(mix.outputs[0],shade.inputs[1])
shade.inputs[2].default_value=(0.095,0.077,0.052,1)
l.new(shade.outputs[0],shader.inputs['Base Color'])
next(node for node in n if node.type=='BUMP').inputs['Strength'].default_value=0.21
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=0.46
bpy.data.objects['Cool upper sky'].data.size=36

for o in list(bpy.data.objects):
    if o.name.startswith(('Grove from existing artwork','Weathered limestone outcrop','Bank stones')):
        bpy.data.objects.remove(o,do_unlink=True)

def collection(name):
    group=bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group
ground=collection('Ground bake | meadow paths and water')
trees=collection('Separate scenery | trees')
rocks=collection('Separate scenery | rocks')
props=collection('Separate scenery | yards and props')
def put(obj,group):
    for owner in list(obj.users_collection):
        owner.objects.unlink(obj)
    group.objects.link(obj)
put(terrain,ground)
lake=bpy.data.objects['Lake surface']
put(lake,ground)
tree=lake.data.materials[0].node_tree
shader=tree.nodes.get('Principled BSDF')
shader.inputs['Roughness'].default_value=0.24
shader.inputs['Metallic'].default_value=0.10
shader.inputs['Coat Weight'].default_value=0.36
geo=tree.nodes.new('ShaderNodeNewGeometry')
radius=tree.nodes.new('ShaderNodeVectorMath')
radius.operation='DISTANCE'
radius.inputs[1].default_value=(21.2,-17,-1.88)
tree.links.new(geo.outputs['Position'],radius.inputs[0])
fade=tree.nodes.new('ShaderNodeMapRange')
fade.inputs['From Min'].default_value=1
fade.inputs['From Max'].default_value=8
tree.links.new(radius.outputs['Value'],fade.inputs[0])
water=ramp(tree,fade.outputs[0],[(0,(0.037,0.080,0.088,1)),(0.72,(0.075,0.133,0.123,1)),
                              (1,(0.119,0.140,0.102,1))])
tree.links.new(water,shader.inputs['Base Color'])
# Reflected sky card affects glossy rays only and stays outside camera coverage.
sky=material('Pond reflected sky',(0.31,0.41,0.50),0.8)
sh=sky.node_tree.nodes.get('Principled BSDF')
sh.inputs['Emission Color'].default_value=(0.38,0.53,0.67,1)
sh.inputs['Emission Strength'].default_value=0.66
card=block('Pond sky reflection card',21,-17,32,38,25,0.05,sky,0)
card.visible_camera=card.visible_shadow=card.visible_diffuse=False
put(card,ground)

bark=material('Oak trunks',(0.112,0.074,0.039),0.91)
foliage=[material('Tree canopy '+str(i),c,0.88) for i,c in enumerate(
    ((0.084,0.153,0.052),(0.17,0.248,0.082),(0.241,0.292,0.102),
     (0.29,0.259,0.079),(0.227,0.187,0.058)))]
# Reuse one subdivided mesh across crowns while varying contour at the tree level.
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1)
sample=bpy.context.object
unit=[v.co.copy() for v in sample.data.vertices]
polygons=[tuple(p.vertices) for p in sample.data.polygons]
bpy.data.objects.remove(sample,do_unlink=True)
def tree_shape(x,y,h,autumn):
    z=relief(x,y)
    vertices=[]; faces=[]; indices=[]
    for i in range(8):
        theta=i*tau/7+0.25
        offset=Vector((cos(theta)*h*0.20,sin(theta)*h*0.20,h*(0.64+0.17*rng.random())))
        if i==7: offset=Vector((0,0,h*0.91))
        side=h*rng.uniform(0.22,0.33)
        first=len(vertices)
        for v in unit:
            freckle=1+0.11*sin(v.x*30+theta)*sin(v.y*24+v.z*31)
            vertices.append(tuple(offset+Vector((v.x*side,v.y*side,v.z*side*0.74))*freckle))
        for poly in polygons:
            faces.append(tuple(first+j for j in poly))
            center=sum(unit[j].z for j in poly)/len(poly)
            indices.append((3 if center>0.08 else 4) if autumn else (0 if center<-.23 else (2 if center>0.42 else 1)))
    mesh=bpy.data.meshes.new('Rounded clumped foliage')
    mesh.from_pydata(vertices,[],faces)
    for m in foliage: mesh.materials.append(m)
    for p,i in zip(mesh.polygons,indices):
        p.material_index=i
        p.use_smooth=True
    obj=bpy.data.objects.new('Clumped woodland tree',mesh)
    trees.objects.link(obj)
    obj.location=(x,y,z)
    bpy.ops.mesh.primitive_cone_add(vertices=10,radius1=h*0.057,radius2=h*0.023,depth=h*0.65,
                                  location=(x,y,z+h*0.29))
    trunk=bpy.context.object
    trunk.data.materials.append(bark)
    put(trunk,trees)
    trunk.parent=obj
    trunk.location=(0,0,h*0.29)

samples=[]
for cx,cy,width,count in ((-36,-16,8,19),(-39,24,11,23),(-11,34,13,23),
                          (20,33,11,27),(39,14,9,21),(34,-24,8,15)):
    for i in range(count):
        x=cx+rng.gauss(0,width*0.53)
        y=cy+rng.gauss(0,width*0.53)
        if plate_clearance(x,y)<2.4 or trail_distance(x,y)<1.8 or lake_dist(x,y)<1.22:
            continue
        if any((x-a)**2+(y-b)**2<3.0 for a,b in samples): continue
        samples.append((x,y))
        tree_shape(x,y,rng.uniform(2.4,5.1),rng.random()<0.14)
for x,y,h in ((-21,-17,3.1),(-23,-11,3.8),(-25,-8,3.2),(4,28,3.5),
              (15,-22,3.0),(26,-8,2.1),(29,9,3.5),(-13,21,2.7)):
    if plate_clearance(x,y)>1.1 and lake_dist(x,y)>1.19:
        tree_shape(x,y,h,False)

stone=bpy.data.materials['Weathered Theopneia limestone'].copy()
stone.name='Moss shaded limestone outcrops'
tree,shader,color=output(stone)
noise=tree.nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=1.7
moss=ramp(tree,noise.outputs['Fac'],[(0.29,(0.45,0.59,0.30,1)),(0.67,(1,1,1,1))])
tree.links.new(multiply(tree,color,moss,0.60),shader.inputs['Base Color'])
for cx,cy,size in ((-39,16,1.5),(-24,26,2.3),(1,29,2.7),(28,26,2.2),
                   (33,-12,1.3),(27,-21,0.85),(12,-14,0.80),(-7,-23,0.72),
                   (-26,-13,1.05),(17,20,1.5)):
    for i in range(7):
        x,y=cx+rng.gauss(0,size),cy+rng.gauss(0,size)
        if plate_clearance(x,y)<0.85 or trail_distance(x,y)<1.15 or lake_dist(x,y)<0.93:continue
        scale=rng.uniform(0.20,1.0)*size
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x,y,relief(x,y)-scale*0.18))
        obj=bpy.context.object
        obj.name='Grounded mossy limestone'
        for v in obj.data.vertices: v.co*=rng.uniform(0.77,1.18)
        obj.scale=(scale,scale*rng.uniform(0.49,0.88),scale*rng.uniform(0.25,0.54))
        obj.rotation_euler.z=rng.uniform(0,tau)
        obj.data.materials.append(stone)
        put(obj,rocks)

oak=bpy.data.materials['Lodge warm worn oak']
crop=material('Garden leaves',(0.15,0.25,0.065),0.94)
soil=material('Worked garden soil',(0.126,0.077,0.041),0.96)
reed=material('Rush and reed green',(0.19,0.229,0.074),0.91)
for xx,yy in ((-37.0,5.0),(-28.7,3.3)):
    if trail_distance(xx,yy)<1.8: continue
    z=relief(xx,yy)
    for offset in (-0.66,-0.22,0.22,0.66):
        put(block('Raised vegetable row',xx+offset,yy,z+0.035,0.33,2.5,0.16,soil,0.05),props)
        for i in range(7):
            put(block('Garden seedlings',xx+offset,yy-1.05+i*.34,z+0.14,0.20,0.15,0.17,crop,0.047),props)
    for x in (xx-1,xx+1):
        for y in (yy-1.5,yy+1.5):
            put(block('Garden split-rail post',x,y,z+0.29,0.12,0.13,0.72,oak),props)
        put(block('Garden split rail',x,yy,z+0.40,0.07,3.0,0.075,oak),props)
for x,y in ((-22.1,-14.0),(-24.1,-15.3),(-22.6,-18.1)):
    if plate_clearance(x,y)<0.4: continue
    z=relief(x,y)
    bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=0.35,radius2=0.24,depth=0.43,location=(x,y,z+0.16))
    stump=bpy.context.object
    stump.data.materials.append(bark)
    stump.data.materials.append(bpy.data.materials['Freshly sawn end grain'])
    for p in stump.data.polygons:
        if p.normal.z>0.9:p.material_index=1
    put(stump,props)
for sign in (-1,1):
    for i in range(9):
        x=sign*(4.9+i*.38);y=-7.17+0.08*sin(i)
        z=relief(x,y)
        if trail_distance(x,y)<1.14:continue
        put(block('Sanctum low yard wall',x,y,z+0.16,0.38,0.46,0.43,stone,0.055),props)
        put(block('Sanctum wall coping',x,y,z+0.39,0.39,0.49,0.10,stone,0.036),props)
# A wet runnel toward the broad shallow gully, and reed clusters where water meets land.
for i in range(180):
    a=rng.uniform(0,tau)
    r=rng.uniform(0.75,1.19)
    x=21.2+9.05*r*cos(a);y=-17+5.95*r*sin(a)
    z=relief(x,y)
    if abs(z+1.89)>0.25 or rng.random()<0.42: continue
    points=[(x,y,z),(x+0.048,y+0.012,z+rng.uniform(0.22,0.61))]
    put(tube('Pond reed',points,0.042,reed,False),props)
for i in range(28):
    x=rng.uniform(15,26); y=rng.uniform(-20,-14)
    if relief(x,y)>-1.97 or not 0.45<lake_dist(x,y)<0.86:continue
    bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=rng.uniform(0.08,0.24),depth=0.014,location=(x,y,-1.868))
    pad=bpy.context.object
    pad.name='Quiet lily pad'
    pad.scale.y=0.72
    pad.data.materials.append(reed)
    put(pad,props)

camera=scene.camera
scene.render.resolution_x=1600
scene.render.resolution_y=1130
scene.cycles.samples=18
scene.render.filepath=str(base/'living-waters-landscape-refined.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(base/'living-waters-landscape-refined.blend'))
bpy.ops.render.render(write_still=True)
# A wide and a phone-width value proof, using the same city-camera framing.
import numpy as np
dusk=(base/'finish-dusk.py').read_text()
exec('def grayscale'+dusk.split('def grayscale',1)[1].split('def render',1)[0])
grayscale(base/'living-waters-landscape-refined.png')
scene.render.resolution_percentage=25
scene.cycles.samples=14
scene.render.filepath=str(base/'living-waters-landscape-phone-width.png')
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-landscape-phone-width.png')

