from pathlib import Path
from math import sin,cos,exp,pi
from random import Random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy
import numpy as np
import ast
import json

base=Path(__file__).resolve().parent
helpers=base.parent/'sanctum-facade-study'
catalog=json.loads((base/'district-index.json').read_text(encoding='utf-8'))
positions={
    'quarry':(-52,34,.99),'ironworks':(-60,44,1.04),'hunters':(-45,22,1),'cookhouse':(-28,-5,1),
    'shelter':(8,-25,.96),'secondShelter':(18,-31,1),'infirmary':(35,4,.95),'hospital':(46,10,1.10),
    'infantry':(-25,-26,1),'archers':(-17,-41,1),'lancers':(-29,-43,1),'command':(-9,-27,1.35),
    'embassy':(28,17,1),'academy':(-8,32,1),'heroes':(35,31,1),'arena':(39,-32,1),
    'watch':(52,-24,1),'gate':(-6,-52,1.15),'scout':(-44,45,.98),'steward':(-19,37,1),
    'enlist':(-18,-33,.94),'alaunt':(29,-38,1),'monument':(18,31,.74),'tavern':(30,-6,1),
    'fishing':(32.2,-16,.87),'market':(3,-17,1),'spring':(10,-8,.74),'foundry':(-43,8,1),'waracademy':(49,-42,1),
}
assert set(positions)=={i['id'] for i in catalog}
scene=bpy.context.scene
rng=Random(79)
terrain=bpy.data.objects['Stepped Living Waters meadow']
vertices=terrain.data.vertices
facets=[tuple(p.vertices) for p in terrain.data.polygons]
bvh=BVHTree.FromPolygons([v.co for v in vertices],facets)
def ground(x,y):
    hit,*_=bvh.ray_cast(Vector((x,y,50)),Vector((0,0,-1)))
    return hit.z if hit is not None else -.65
def smooth(t):
    t=max(0,min(t,1))
    return t*t*(3-2*t)
def distance(x,y,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay
    factor=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
    return ((x-ax-dx*factor)**2+(y-ay-dy*factor)**2)**.5

roads=[
    ((0,-7),(0,-13),(-8,-17),(-8,-37),(-6,-55)),
    ((0,-13),(14,-10),(29,-10),(45,-21),(52,-27)),
    ((14,-10),(23,3),(27,16),(25,26),(19,33)),
    ((-8,-17),(-23,-19),(-36,-17),(-42,-4),(-42,14),(-42,34),(-44,46)),
    ((-42,14),(-28,13),(-21,12),(-12,10)),
    ((29,-10),(35,0),(42,4)),
    ((-8,-37),(9,-40),(26,-43),(46,-46),(50,-45)),
]
junctions=[p for route in roads for p in route]
pads=[]
for ident,(x,y,scale) in positions.items():
    far=4.0*scale
    z=ground(x,y)
    pads.append((x,y,far,3.3*scale,z))
    fx,fy=x,y-2.7*scale
    nx,ny=min(junctions,key=lambda p:(p[0]-fx)**2+(p[1]-fy)**2)
    if (nx-fx)**2+(ny-fy)**2>.01:
        roads.append(((fx,fy),(nx,ny)))
segments=[(*a,*b) for route in roads for a,b in zip(route,route[1:])]
# Keep the actual lake and the starter district intact.
def outside_lake(x,y):
    return ((x-21.2)/9.6)**2+((y+17)/6.4)**2>1.13
def trail(x,y):
    return min(distance(x,y,*seg) for seg in segments)
attr=terrain.data.color_attributes['Ground blend']
colors=[]
for v,a in zip(vertices,attr.data):
    x,y,z=v.co
    contact=1e6
    for px,py,w,h,flat in pads:
        if abs(x-px)>w+2 or abs(y-py)>h+2:continue
        edge=max(abs(x-px)-w,abs(y-py)-h)
        if outside_lake(x,y):
            z=flat+(z-flat)*smooth((edge+.25)/1.8)
        contact=min(contact,abs(edge))
    ridge=smooth((y-44+4.5*sin(x*.095))/15)
    ridge+=smooth((x-51+5.4*sin(y*.113))/14)*.80
    ridge+=smooth((-x-51+4.6*sin(y*.102))/15)*.73
    ridge+=smooth((-y-52+5.2*sin(x*.09))/15)*.63
    z+=3.38*ridge*smooth((contact-.75)/3.2)
    v.co.z=z
    earth,wet,grass,_=a.color
    if outside_lake(x,y):
        d=trail(x,y)
        rag=.11*sin(x*3.7-y*4.2)
        earth=max(earth,.96*(1-smooth((d-1.08+rag)/.56)),
                  .65*(1-smooth(contact/1.18)))
        rut=(1-smooth(abs(d-.51+rag*.29)/.17))*0.31 if d<1.14 else 0
        wet=max(wet,rut,.40*(1-smooth(contact/.37)))
        grass*=smooth((d-.5)/1.89)
    colors.extend((earth,wet,grass,1))
    for axis,center in ((0,0),(1,5.5)):
        edge=v.co[axis]-center
        if abs(edge)>64:
            v.co[axis]+=(1 if edge>0 else -1)*((abs(edge)-64)/8)**2*105
attr.data.foreach_set('color',colors)
terrain.data.update()
bvh=BVHTree.FromPolygons([v.co for v in vertices],facets)

# Leave district lots and intersections clear of existing woody scenery.
for groupname in ('Separate scenery | trees','Separate scenery | rocks'):
    for obj in list(bpy.data.collections[groupname].objects):
        x,y=obj.location.xy
        near=any(abs(x-px)<w+1.05 and abs(y-py)<h+1.05 for px,py,w,h,_ in pads)
        if near or trail(x,y)<1.35:
            obj.hide_render=True

library=base/'living-waters-district-library.blend'
with bpy.data.libraries.load(str(library),link=False) as (available,loaded):
    loaded.collections=[item['name'] for item in catalog]
districts=bpy.data.collections.new('District lots | isolated city review')
scene.collection.children.link(districts)
for j,(item,group,pad) in enumerate(zip(catalog,loaded.collections,pads)):
    # Pad-to-item lookup comes from the exact plot ID, independent of roster ordering.
    x,y,scale=positions[item['id']]
    group.instance_offset=((j%6-2.5)*10.5,(2-j//6)*10.5,0)
    placed=bpy.data.objects.new(item['name'],None)
    districts.objects.link(placed)
    placed.instance_type='COLLECTION';placed.instance_collection=group
    placed.location=(x,y,ground(x,y)+.03)
    placed.scale=(scale,scale,scale)
    placed['plot_id']=item['id']

# The figures are deliberately simple scale references, 1.73m tall without the hat.
script=(helpers/'build-vault.py').read_text()
exec(script[script.index('def reuse'):script.index("reuse('build.py'")].replace('(base/filename)', '(helpers/filename)'))
reuse('build.py',{'material','aim','finish','prism','tube'})
reuse('build-full.py',{'block'})
dusk=(helpers/'finish-dusk.py').read_text()
exec(dusk[dusk.index('def multiply'):dusk.index('def finish_stone')])
weather=(helpers/'finish-weathering.py').read_text()
exec(weather[weather.index('def math_node'):weather.index("stone=bpy.data.materials")])
tree=terrain.data.materials[0].node_tree
n,l=tree.nodes,tree.links
palette=next(node for node in n if node.type=='VALTORGB' and len(node.color_ramp.elements)==5)
for point,color in zip(palette.color_ramp.elements,((.169,.207,.105,1),(.184,.228,.116,1),
        (.226,.257,.134,1),(.258,.259,.139,1),(.251,.235,.125,1))):
    point.color=color
earth=next(node for node in n if node.type=='VALTORGB' and len(node.color_ramp.elements)==2 and
           abs(node.color_ramp.elements[0].position-.21)<.003)
earth.color_ramp.elements[0].color=(.30,.230,.151,1)
earth.color_ramp.elements[1].color=(.41,.326,.229,1)
position,axes=xyz(tree)
origin=n.new('ShaderNodeVectorMath')
origin.operation='DISTANCE'
origin.inputs[1].default_value=(21.2,-17,-1.89)
l.new(position,origin.inputs[0])
near=math_node(tree,'LESS_THAN',origin.outputs['Value'],10.5)
height=math_node(tree,'ABSOLUTE',math_node(tree,'ADD',axes['Z'],1.89),0)
rim=math_node(tree,'MAXIMUM',math_node(tree,'SUBTRACT',1,math_node(tree,'MULTIPLY',height,2.5)),0)
strength=math_node(tree,'MULTIPLY',math_node(tree,'MULTIPLY',near,rim),.61)
bsdf=n.get('Principled BSDF')
old=bsdf.inputs['Base Color'].links[0].from_socket
silt=n.new('ShaderNodeMixRGB')
l.new(strength,silt.inputs[0]);l.new(old,silt.inputs[1])
silt.inputs[2].default_value=(.31,.245,.153,1)
l.new(silt.outputs[0],bsdf.inputs['Base Color'])
water=bpy.data.objects['Lake surface'].data.materials[0]
tree=water.node_tree
water_color=next(node for node in tree.nodes if node.type=='VALTORGB')
for point,color in zip(water_color.color_ramp.elements,((.020,.052,.062,1),
    (.043,.093,.098,1),(.086,.122,.117,1))):point.color=color
for mat in bpy.data.materials:
    if mat.name.startswith('Muted gray-brown foundation') and mat.use_nodes:
        mt=mat.node_tree
        shader=mt.nodes.get('Principled BSDF')
        if shader.inputs['Base Color'].is_linked:
            source_color=shader.inputs['Base Color'].links[0].from_socket
            mt.links.new(multiply(mt,source_color,(1.34,1.28,1.18,1),.67),shader.inputs['Base Color'])

# Widen selected groves into hillside arcs while protecting building lots and travel lanes.
forest=bpy.data.collections['Separate scenery | trees']
for obj in forest.objects:
    x,y,_=obj.location
    if obj.hide_render:continue
    dx=3.35*sin(y*.38) if y>18 or x>25 else 2.10*sin(y*.36)
    dy=3.45*cos(x*.31) if x>25 else 2.0*cos(x*.43)
    xx,yy=x+dx,y+dy
    if trail(xx,yy)<1.55 or any(abs(xx-a)<w+1.4 and abs(yy-b)<h+1.3 for a,b,w,h,_ in pads):
        continue
    obj.location=(xx,yy,ground(xx,yy))
    if obj.name.startswith('Woodland root shade'):
        for v in obj.data.vertices:v.co.z=ground(xx+v.co.x,yy+v.co.y)+.024-obj.location.z
woodland=[o for o in forest.objects if o.get('scenery_species') and o.type=='MESH']
def tree_at(x,y,scale):
    if trail(x,y)<1.65 or any(abs(x-a)<w+1.65 and abs(y-b)<h+1.65 for a,b,w,h,_ in pads):
        return False
    if any((x-o.location.x)**2+(y-o.location.y)**2<2.45 for o in forest.objects if o.get('scenery_species')):
        return False
    donor=rng.choice(woodland)
    obj=bpy.data.objects.new('Woodland border '+donor['scenery_species'],donor.data)
    forest.objects.link(obj)
    obj.location=(x,y,ground(x,y))
    obj.rotation_euler.z=rng.uniform(0,2*pi)
    obj.scale=tuple(s*scale for s in donor.scale)
    obj['scenery_species']=donor['scenery_species']
    return True

# The perimeter follows the outer ridges. Gaps mark clearings, rather than a uniform ring.
for center_x,center_y,rx,ry,count in (
        (-51,52,13,7,30),(-21,52,12,6,25),(11,49,12,7,25),(43,41,11,8,28),
        (57,19,8,13,23),(57,-9,8,11,19),(-55,2,8,14,29),
        (-49,-35,12,10,29),(-28,-53,12,7,24),(24,-54,12,6,23),(51,-44,8,11,24)):
    for i in range(count):
        angle=rng.uniform(0,2*pi)
        radius=rng.uniform(.24,1)
        tree_at(center_x+rx*radius*cos(angle),center_y+ry*radius*sin(angle),rng.uniform(.69,1.13))
for x,y,scale in ((-37,0,.62),(-27,-19,.58),(7,-39,.66),(22,8,.65),(46,-19,.61),(40,19,.76)):
    tree_at(x,y,scale)

props=bpy.data.collections.new('District roadside details')
scene.collection.children.link(props)
def add(obj):
    for c in tuple(obj.users_collection):c.objects.unlink(obj)
    props.objects.link(obj)
    return obj
oak=bpy.data.materials['Lodge warm worn oak']
iron=bpy.data.materials['Wrought iron']
linen=material('Laundry unbleached linen',(.50,.43,.28),.89)
linen_blue=material('Laundry faded blue wool',(.116,.177,.249),.90)
def line(name,points,r,mat,loop=False):
    return add(tube(name,points,r,mat,loop))
def fence(a,b):
    ax,ay=a;bx,by=b
    for i in range(4):
        t=i/3;x=ax+(bx-ax)*t;y=ay+(by-ay)*t
        add(block('Split rail lane post',x,y,ground(x,y)+.24,.13,.12,.64,oak,.025))
    for h in (.28,.48):line('Oak roadside rail',[(ax,ay,ground(ax,ay)+h),(bx,by,ground(bx,by)+h)],.047,oak)
for a,b in (((3,-22.0),(6,-23.4)),((9,-29),(12,-30.6)),((-33,-16),(-34,-19)),
            ((-43,15),(-43,19)),((32,-12),(36,-13.5)),((12,-11),(15,-10))):
    fence(a,b)
cart_x,cart_y=5.78,-19.6
z=ground(cart_x,cart_y)
add(block('Market handcart bed',cart_x,cart_y,z+.43,1.20,.72,.20,oak,.055))
for yy in (-.42,.42):
    line('Handcart iron rim',[(cart_x+.30*cos(i*2*pi/20),cart_y+yy,z+.28+.30*sin(i*2*pi/20)) for i in range(20)],.051,iron,True)
    for dx in (-.18,.18):
        line('Handcart oak spokes',[(cart_x+dx,cart_y+yy,z+.09),(cart_x-dx,cart_y+yy,z+.47)],.032,oak)
for x,y in ((5.98,-19.61),(8.93,-28.55),(17.3,-33.25)):
    z=ground(x,y)
    bpy.ops.mesh.primitive_cone_add(vertices=14,radius1=.20,radius2=.18,depth=.41,location=(x,y,z+.20))
    obj=add(bpy.context.object)
    finish(obj,oak,.026)
for x,y in ((10.1,-28.55),(12.78,-29.23)):
    add(block('Laundry line upright',x,y,ground(x,y)+.62,.11,.11,1.36,oak,.01))
a,b=(10.1,-28.55),(12.78,-29.23)
line('Laundry cord',[(*a,ground(*a)+1.23),(11.45,-28.89,ground(*a)+1.11),(*b,ground(*b)+1.23)],.021,oak)
for i in range(3):
    x=10.50+i*.65;y=-28.64-i*.16;z=ground(*a)+.86
    add(block('Hanging household cloth',x,y,z,.40,.045,.49,linen if i%2==0 else linen_blue,.027))
coat=[material('Scale reference wool '+str(i),c,.86) for i,c in enumerate(
          ((.22,.12,.067),(.089,.13,.23),(.16,.17,.10),(.23,.18,.11)))]
skin=material('Scale reference face',(.32,.20,.133),.88)
leather=material('Scale reference boots',(.05,.031,.02),.94)
people=bpy.data.collections.new('Citizen scale references | 1.73m')
scene.collection.children.link(people)
def obj_to_people(obj):
    for group in tuple(obj.users_collection):group.objects.unlink(obj)
    people.objects.link(obj)
def citizen(x,y,i):
    z=ground(x,y)
    for sign in (-1,1):
        obj_to_people(block('Reference boot',x+sign*.105,y-.03,z+.10,.15,.28,.18,leather,.03))
        obj_to_people(block('Reference trouser leg',x+sign*.105,y,z+.41,.14,.15,.58,coat[(i+1)%4],.026))
    bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=.26,radius2=.20,depth=.69,location=(x,y,z+.99))
    obj_to_people(finish(bpy.context.object,coat[i%4],.025))
    for sign in (-1,1):
        arm=block('Reference coat sleeve',x+sign*.235,y-.01,z+1.04,.13,.15,.47,coat[i%4],.044)
        arm.rotation_euler.y=sign*.19
        obj_to_people(arm)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.13,location=(x,y,z+1.515))
    obj_to_people(finish(bpy.context.object,skin,0))
    bpy.ops.mesh.primitive_cone_add(vertices=12,radius1=.18,radius2=.072,depth=.15,location=(x,y,z+1.65))
    obj_to_people(finish(bpy.context.object,coat[(i+2)%4],.017))
for i,(x,y) in enumerate(((-1.4,-8.7),(.0,-8.4),(1.5,-9.2),(7,-28.2),(8.7,-28.1),(7.7,-29.3),
                          (-17,-17.8),(-7.0,-33),(21,-10),(29,-16.1),(-41,12.8),(-28.0,12.0),(3.2,-20.5))):
    citizen(x,y,i)

# A second moving-world prop at the main junction emphasizes the through route.
x,y=-3.7,-13.6
z=ground(x,y)
add(block('Junction wagon deck',x,y,z+.50,1.38,.83,.19,oak,.047))
for yy in (-.48,.48):
    for dx in (-.43,.43):
        line('Junction wagon wheel',[(x+dx+.27*cos(i*2*pi/18),y+yy,z+.31+.27*sin(i*2*pi/18)) for i in range(18)],.049,iron,True)
        line('Junction wagon axle',[(x+dx,y+yy,z+.31),(x+dx,y,z+.31)],.046,oak)
for j in (-1,1):
    line('Junction wagon shaft',[(x+.64,y+j*.27,z+.46),(x+1.58,y+j*.23,z+.36)],.046,oak)

# Use one sun direction for the four starter models, districts, people and roads.
camera=scene.camera
direction=Vector((34,-42,35))
def frame(target,scale,w,h):
    target=Vector(target)
    camera.location=target+2*direction
    aim(camera,target)
    camera.data.ortho_scale=scale
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.resolution_percentage=100
frame((-3,-1,3.5),130,1600,1100)
scene.cycles.samples=17
scene.render.filepath=str(base/'living-waters-framed-city.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(base/'living-waters-framed-city.blend'))
bpy.ops.render.render(write_still=True)
source=(helpers/'finish-dusk.py').read_text()
exec('def grayscale'+source.split('def grayscale',1)[1].split('def render',1)[0])
grayscale(base/'living-waters-framed-city.png')
frame((-3,-1,3.5),130,400,275)
scene.cycles.samples=14
scene.render.filepath=str(base/'living-waters-framed-city-overview-phone.png')
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-framed-city-overview-phone.png')
# The default phone zoom displays the starter Sanctum at approximately 98 CSS px.
frame((0,-10,4.6),105,390,440)
scene.render.filepath=str(base/'living-waters-framed-city-default-zoom.png')
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-framed-city-default-zoom.png')

