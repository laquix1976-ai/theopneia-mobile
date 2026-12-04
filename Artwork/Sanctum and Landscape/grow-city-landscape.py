import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_paths import prototype as prototype_root
from math import sin,cos,tau,sqrt
from random import Random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import ast
import bpy
import numpy as np

base=Path(__file__).resolve().parent
source=(base/'build-vault.py').read_text()
exec(source[source.index('def reuse'):source.index("reuse('build.py'")])
reuse('build.py',{'finish','prism','material','tube'})
reuse('build-full.py',{'block'})
weather=(base/'finish-weathering.py').read_text()
exec(weather[weather.index('def math_node'):weather.index("stone=bpy.data.materials")])
dusk=(base/'finish-dusk.py').read_text()
exec(dusk[dusk.index('def multiply'):dusk.index('def finish_stone')])
exec('def grayscale'+dusk.split('def grayscale',1)[1].split('def render',1)[0])
rng=Random(17488)
scene=bpy.context.scene
trees=bpy.data.collections['Separate scenery | trees']
props=bpy.data.collections['Separate scenery | yards and props']
rocks=bpy.data.collections['Separate scenery | rocks']
terrain=bpy.data.objects['Stepped Living Waters meadow']
bvh=BVHTree.FromPolygons([v.co for v in terrain.data.vertices],[tuple(p.vertices) for p in terrain.data.polygons])

def ground(x,y):
    point,_,_,_=bvh.ray_cast(Vector((x,y,35)),Vector((0,0,-1)))
    return point.z if point else -0.65

def put(obj,collection=props):
    for c in tuple(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    return obj

def smooth(t):
    t=max(0,min(t,1))
    return t*t*(3-2*t)

# Keep the exact old placements as seed variants. The new groves use linked meshes.
original=[obj for obj in trees.objects if obj.get('scenery_species')]
library={}
for obj in original:
    library.setdefault(obj['scenery_species'],[]).append(obj.data)
shadow_material=bpy.data.materials['Soft cool root contact']
for obj in list(trees.objects):
    bpy.data.objects.remove(obj,do_unlink=True)

def set_tree(x,y,species,wanted_height=None):
    mesh=rng.choice(library[species])
    height=max(v.co.z for v in mesh.vertices)
    size=rng.uniform(1.30,1.40)
    if wanted_height:
        size=wanted_height/height
    obj=bpy.data.objects.new('Woodland '+species,mesh)
    trees.objects.link(obj)
    obj.location=(x,y,ground(x,y))
    obj.rotation_euler.z=rng.uniform(0,tau)
    obj.scale=(size,size,size)
    obj['scenery_species']=species
    obj['sprite_anchor']='root at local origin'
    radius=height*size*0.45
    verts=[]
    for j in range(5):
        for i in range(5):
            dx,dy=(i/4-0.5)*2*radius,(j/4-0.5)*2*radius
            verts.append((dx,dy,ground(x+dx,y+dy)+0.019-obj.location.z))
    shade=bpy.data.meshes.new('Soft root contact')
    shade.from_pydata(verts,[],[(j*5+i,j*5+i+1,(j+1)*5+i+1,(j+1)*5+i)
                               for j in range(4) for i in range(4)])
    uv=shade.uv_layers.new()
    for loop in shade.loops:
        j,i=divmod(loop.vertex_index,5)
        uv.data[loop.index].uv=(i/4,j/4)
    shade.materials.append(shadow_material)
    shadow=bpy.data.objects.new('Woodland root shade',shade)
    trees.objects.link(shadow)
    shadow.location=obj.location
    shadow.visible_shadow=False

def screen_x(x,y):
    # Orthographic side vector. Protect the spire from foreground tangencies.
    return 0.777*x+0.629*y
groups=((-34,-17.2,8.5,8.4,37),(-32,29.4,10.8,11,43),(36,9.6,10.2,15,44))
placed=[]
for cx,cy,rx,ry,total in groups:
    local=[]
    for attempt in range(1300):
        if len(local)>=total:break
        a=rng.uniform(0,tau); r=sqrt(rng.random())
        x=cx+rx*cos(a)*r
        y=cy+ry*sin(a)*r
        if any((x-px)**2+(y-py)**2<1.58**2 for px,py in local):continue
        if cy>20 and screen_x(x,y)>-5:continue
        if (-40<x<-23 and 3.4<y<18.5) or (-24<x<-10 and -20<y<-5):continue
        local.append((x,y));placed.append((x,y))
        i=len(local)
        species='Spruce' if i%3==1 else ('Autumn oak' if i%13==0 and r<.82 else ('Oak' if i%2 else 'Ash'))
        set_tree(x,y,species,7.55 if species=='Spruce' and i in (7,19) else None)
    for i in range(8):
        a=rng.uniform(0,tau)
        x,y=cx+rx*cos(a)*rng.uniform(0.82,1.04),cy+ry*sin(a)*rng.uniform(0.83,1.01)
        if cy>20 and screen_x(x,y)>-5:continue
        if (-40<x<-23 and 3.4<y<18.5) or (-24<x<-10 and -20<y<-5):continue
        set_tree(x,y,'Understory',rng.uniform(.82,1.45))

# Paint routes, darker joints and a vegetation mask directly into the terrain mesh.
routes=(
    ((-5,-46),(-4,-23),(-3.1,-15.8),(-3.6,-10.8),(0,-6.8),(0,-1.1)),
    ((-3.6,-10.8),(-10,-8.0),(-16,-4),(-22.5,0.7),(-27.5,3.3),(-31.5,7.3)),
    ((-3.1,-15.8),(-9.5,-18),(-14,-18.1),(-17,-16.2),(-17,-13.0)),
    ((-3.6,-10.8),(3.2,-10),(9,-8.4),(14,-6.1),(19.5,-5.0),(19.5,-4.06)),
    ((9,-8.4),(12,-10.5),(15,-12),(17,-12.4)),
    ((-31.5,5.8),(-34,5.4),(-38.3,3.8)),
)
segments=[(a,b) for route in routes for a,b in zip(route,route[1:])]
pads=((0,9,8.5,16.0),(-31.5,11.8,7.075,5.40),(-17,-10.1,5.65,5.60),(19.5,-0.3,3.875,4.20))
def distance(x,y):
    near=1e6
    for (ax,ay),(bx,by) in segments:
        dx,dy=bx-ax,by-ay
        v=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
        near=min(near,(x-ax-v*dx)**2+(y-ay-v*dy)**2)
    return sqrt(near)
attr=terrain.data.color_attributes['Ground blend']
colors=[]
for v,c in zip(terrain.data.vertices,attr.data):
    x,y,z=v.co
    old=c.color
    near=distance(x,y)
    # Rotated masks follow the edges of each foundation instead of marking a hard box.
    loop=min(abs(max(abs(x-a)-w,abs(y-b)-h)) for a,b,w,h in pads)
    drift=0.19*sin(x*1.8+y*2.2)+0.13*cos(x*2.3-y*2.1)
    apron=(1-smooth((loop+drift-0.08)/1.36))*0.82
    trail=1-smooth((near-0.94+drift)/0.57)
    rim=(1-smooth((loop+drift*0.33)/0.38))*0.72
    # Angular shoreline patch only on the approach and shallows.
    shore_ring=((x-21.2)/10.5)**2+((y+17)/7.4)**2
    shore=(1-smooth(abs(z+1.89)/0.51))*0.92 if shore_ring<1.38 else 0
    wet=(1-smooth(abs(z+1.89)/0.24))*0.82 if shore_ring<1.38 else 0
    color=(max(old[0],apron,trail,shore),max(old[1],rim,wet),
           smooth((near-1.45)/2.3)*smooth((loop-0.55)/1.7),1)
    colors.extend(color)
attr.data.foreach_set('color',colors)

mat=terrain.data.materials[0]
tree,n,l=mat.node_tree,mat.node_tree.nodes,mat.node_tree.links
bsdf=n.get('Principled BSDF')
palette=next(node for node in n if node.type=='VALTORGB' and len(node.color_ramp.elements)==5)
for point,color in zip(palette.color_ramp.elements,((0.081,0.171,0.113,1),(0.17,0.269,0.113,1),
 (0.38,0.42,0.16,1),(0.46,0.36,0.16,1),(0.35,0.217,0.117,1))):
    point.color=color
weights=next(node for node in n if node.type=='VERTEX_COLOR')
channels=next(link.to_node for link in weights.outputs['Color'].links if link.to_node.type=='SEPARATE_COLOR')
pos=next(node for node in n if node.type=='NEW_GEOMETRY').outputs['Position']
vec=n.new('ShaderNodeVectorMath')
vec.operation='SCALE';vec.inputs[3].default_value=0.26
l.new(pos,vec.inputs[0])
texture=n.new('ShaderNodeTexImage')
texture.image=bpy.data.images.load(str(prototype_root / 'assets' / 'regionmeadowdetail.webp'),check_existing=True)
texture.projection='BOX';texture.projection_blend=0.17
l.new(vec.outputs[0],texture.inputs['Vector'])
desat=n.new('ShaderNodeHueSaturation')
desat.inputs['Saturation'].default_value=0.18
desat.inputs['Value'].default_value=1.32
l.new(texture.outputs['Color'],desat.inputs['Color'])
mask=math_node(tree,'ADD',0.13,math_node(tree,'MULTIPLY',channels.outputs['Blue'],0.43))
upstream=bsdf.inputs['Base Color'].links[0].from_socket
texture_mix=n.new('ShaderNodeMixRGB');texture_mix.blend_type='MULTIPLY'
l.new(mask,texture_mix.inputs[0]);l.new(upstream,texture_mix.inputs[1]);l.new(desat.outputs[0],texture_mix.inputs[2])
l.new(texture_mix.outputs[0],bsdf.inputs['Base Color'])
bump=n.new('ShaderNodeBump')
bump.inputs['Distance'].default_value=0.13
l.new(mask,bump.inputs['Strength'])
l.new(texture.outputs['Color'],bump.inputs['Height'])
previous=bsdf.inputs['Normal'].links[0].from_socket
l.new(previous,bump.inputs['Normal']);l.new(bump.outputs[0],bsdf.inputs['Normal'])

# Tapered approach stones cross the apron and meet the existing door paving.
paving=bpy.data.materials['Varied worn flagstone']
for x,y,nrows in ((0,-8.6,7),(-31.5,4.7,4),(19.5,-5.73,3)):
    for i in range(nrows):
        yy=y+i*0.38
        for j in (-1,0,1):
            xx=x+j*0.42+0.085*(i%2)
            z=ground(xx,yy)
            tile=block('Door approach irregular stone',xx,yy,z+0.024,
                       rng.uniform(.35,.42),rng.uniform(.29,.37),.076,paving,.018)
            tile.rotation_euler.z=rng.uniform(-0.095,0.095)
            put(tile)
# Show the garden from the city camera on the open side of the Vault.
oak=bpy.data.materials['Lodge warm worn oak']
plant=bpy.data.materials['Garden leaves']
soil=bpy.data.materials['Worked garden soil']
for cx,cy in ((-38.9,2.4),(-36.2,0.7)):
    for k in range(4):
        x=cx+(.42*k)
        for j in range(8):
            y=cy+j*0.3
            z=ground(x,y)
            put(block('Kitchen garden raised soil',x,y,z+0.016,0.36,0.34,0.16,soil,0.05))
            put(block('Kitchen garden leaves',x+rng.uniform(-.04,.04),y,z+0.14,0.25,0.23,0.22,plant,0.075))
    fence=[(cx-.27,cy-.36),(cx+1.58,cy-.36),(cx+1.58,cy+2.46)]
    for px,py in fence:
        put(block('Garden split rail posts',px,py,ground(px,py)+0.26,0.13,0.13,.72,oak,0.02))
    for a,b in zip(fence,fence[1:]):
        for z in (.29,.52):
            put(tube('Garden split rails',[(*a,ground(*a)+z),(*b,ground(*b)+z)],.043,oak,False))
# Logs and stumps outside the Lodge, rather than hidden under its roof.
bark=bpy.data.materials['Woodland split bark']
cut=bpy.data.materials['Freshly sawn end grain']
for x,y in ((-24.1,-14.9),(-23,-17.2),(-21.6,-18.2)):
    z=ground(x,y)
    bpy.ops.mesh.primitive_cone_add(vertices=10,radius1=.44,radius2=.32,depth=.52,location=(x,y,z+.2))
    o=put(bpy.context.object);o.name='Lodge cut stump'
    o.data.materials.append(bark);o.data.materials.append(cut)
    for p in o.data.polygons:
        if p.normal.z>0.85:p.material_index=1
for j in range(3):
    for i in range(4-j):
        x=-22.9+.33*(i+.5*j);y=-13.4
        z=ground(x,y)+.19+j*.29
        bpy.ops.mesh.primitive_cylinder_add(vertices=14,radius=.17,depth=2.05,
              location=(x,y,z),rotation=(1.570796,0,0))
        o=put(bpy.context.object);o.name='Lodge stacked cordwood'
        o.data.materials.append(bark);o.data.materials.append(cut)
        for p in o.data.polygons:
            if len(p.vertices)>4:p.material_index=1

# Bigger outcrops are low and layered, with a moss grade on the upper surface.
stone=bpy.data.materials['Moss shaded limestone outcrops'].copy()
stone.name='Ledge stone with moss top'
tree,shader,color=output(stone)
geo=tree.nodes.new('ShaderNodeNewGeometry')
separate=tree.nodes.new('ShaderNodeSeparateXYZ')
tree.links.new(geo.outputs['Normal'],separate.inputs[0])
moss=ramp(tree,separate.outputs['Z'],[(0.43,(1,1,1,1)),(0.92,(0.39,0.62,0.28,1))])
tree.links.new(multiply(tree,color,moss,0.71),shader.inputs['Base Color'])
for cx,cy,w in ((-41,15,2.8),(24,22,2.56),(30,-24.6,1.9),(12.7,-19.3,.83),(26.2,-15.2,0.95)):
    for i in range(4):
        x,y=cx+rng.uniform(-0.9,0.9)*w,cy+rng.uniform(-0.6,0.6)*w
        z=ground(x,y)
        scale=w*(1 if i==0 else rng.uniform(.28,.68))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x,y,z-scale*.20))
        o=put(bpy.context.object,rocks);o.name='Layered moss-edge boulder'
        for v in o.data.vertices:v.co*=rng.uniform(.78,1.18)
        o.scale=(scale,scale*.71,scale*rng.uniform(.28,.49))
        o.rotation_euler.z=rng.uniform(0,tau)
        o.data.materials.append(stone)

reeds=bpy.data.materials['Rush and reed green']
for i in range(190):
    a=rng.uniform(2.60,4.82)
    x=21.2+9.05*rng.uniform(.87,1.03)*cos(a)
    y=-17+5.95*rng.uniform(.87,1.04)*sin(a)
    z=ground(x,y)
    if not -2.0<z<-1.51:continue
    for j in range(rng.randint(3,6)):
        xx=x+rng.uniform(-.11,.11); yy=y+rng.uniform(-.11,.11)
        h=rng.uniform(.33,.74)
        put(tube('Bank rush clusters',[(xx,yy,z),(xx+.04,yy,z+h*.62),(xx+.15,yy+.035,z+h)],.027,reeds,False))

scene.render.filepath=str(base/'living-waters-grown-city.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(base/'living-waters-grown-city.blend'))
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-grown-city.png')
scene.render.resolution_percentage=25
scene.cycles.samples=15
scene.render.filepath=str(base/'living-waters-grown-city-phone.png')
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-grown-city-phone.png')

