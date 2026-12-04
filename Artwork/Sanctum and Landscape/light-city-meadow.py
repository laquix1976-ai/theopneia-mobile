from pathlib import Path
from math import sin,cos,pi,tau,sqrt
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from random import Random
import ast
import bpy
import numpy as np

base=Path(__file__).resolve().parent
source=(base/'build-vault.py').read_text()
exec(source[source.index('def reuse'):source.index("reuse('build.py'")])
reuse('build.py',{'finish','prism','material','tube','aim'})
reuse('build-full.py',{'block'})
weather=(base/'finish-weathering.py').read_text()
exec(weather[weather.index('def math_node'):weather.index("stone=bpy.data.materials")])
dusk=(base/'finish-dusk.py').read_text()
exec(dusk[dusk.index('def multiply'):dusk.index('def finish_stone')])
exec('def grayscale'+dusk.split('def grayscale',1)[1].split('def render',1)[0])
scene=bpy.context.scene
rng=Random(74)
terrain=bpy.data.objects['Stepped Living Waters meadow']
props=bpy.data.collections['Separate scenery | yards and props']
rocks=bpy.data.collections['Separate scenery | rocks']
bvh=BVHTree.FromPolygons([v.co for v in terrain.data.vertices],[tuple(p.vertices) for p in terrain.data.polygons])

def z_at(x,y):
    p,*_=bvh.ray_cast(Vector((x,y,30)),Vector((0,0,-1)))
    return p.z if p else -.65

def put(obj,collection=props):
    for c in tuple(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    return obj

# A directional key reaches the map edges at the same intensity as the center.
key=bpy.data.objects['Warm directional key']
key.data.type='SUN'
key.data.energy=1.65
key.data.angle=0.13
key.data.color=(1.0,0.90,0.75)
aim(key,(0,7,8))
fill=bpy.data.objects['Cool upper sky']
fill.data.energy=4400
fill.data.size=50
fill.data.color=(.64,.78,1)
background=scene.world.node_tree.nodes.get('Background')
background.inputs[0].default_value=(.53,.64,.81,1)
background.inputs[1].default_value=.56

# Keep grass contrast independent of the path mask. The previous multiply darkened
# distant grass without changing the path shoulder, producing an apparent halo.
tree=terrain.data.materials[0].node_tree
n,l=tree.nodes,tree.links
shader=n.get('Principled BSDF')
old=shader.inputs['Base Color'].links[0].from_node
root=old.inputs[1].links[0].from_socket
detail=old.inputs[2].links[0].from_socket
values=n.new('ShaderNodeRGBToBW')
l.new(detail,values.inputs['Color'])
neutral=ramp(tree,values.outputs[0],[(0.20,(.74,.77,.76,1)),
                                  (.49,(.98,1.0,.98,1)),(.76,(1.20,1.19,1.15,1))])
l.new(neutral,old.inputs[2])
l.new(old.outputs[0],shader.inputs['Base Color'])
palette=next(node for node in n if node.type=='VALTORGB' and len(node.color_ramp.elements)==5)
for point,color in zip(palette.color_ramp.elements,((.075,.156,.124,1),(.145,.237,.113,1),
          (.283,.323,.139,1),(.37,.288,.137,1),(.30,.198,.107,1))):
    point.color=color
original_hue=next(node for node in n if node.type=='HUE_SAT')
for link in list(original_hue.outputs[0].links):
    dest=link.to_node
    if dest.type=='MIX_RGB':
        dest.inputs[0].default_value=.18
earth_ramp=next(node for node in n if node.type=='VALTORGB' and len(node.color_ramp.elements)==2 and
               abs(node.color_ramp.elements[0].position-.21)<.003)
earth_ramp.color_ramp.elements[0].color=(.20,.14,.093,1)
earth_ramp.color_ramp.elements[1].color=(.30,.219,.143,1)

def smooth(t):
    t=max(0,min(t,1))
    return t*t*(3-2*t)

pads=((0,9,8.5,16),(-31.5,11.8,7.075,5.4),(-17,-10.1,5.65,5.6),(19.5,-.3,3.875,4.2))
attr=terrain.data.color_attributes['Ground blend']
colors=[]
for v,c in zip(terrain.data.vertices,attr.data):
    x,y,z=v.co
    earth,wet,leaf,_=c.color
    edge=min(abs(max(abs(x-a)-w,abs(y-b)-h)) for a,b,w,h in pads)
    drift=.29*sin(x*1.28+y*2.9)+.16*sin(x*4.1-y*.9)
    apron=(1-smooth((edge+drift-.1)/1.20))*(.45+.22*sin(x*.8-y*.59)**2)
    contact=(1-smooth((edge+drift*.38)/.42))*.76
    near_water=((x-21.2)/10.7)**2+((y+17)/7.7)**2<1.22
    muddy=0
    if near_water:
        contact=max(contact,(1-smooth(abs(z+1.89)/.37))*(.77+.14*sin(x*3+y*3)))
        muddy=(1-smooth(abs(z+1.77)/.57))*.76
    landing=max(0,1-((x-16)**2/4.5+(y+12.7)**2/4.5))*0.83
    colors.extend((max(earth,apron,muddy,landing),max(wet,contact,landing*.42),leaf,1))
attr.data.foreach_set('color',colors)
terrain.data.update()

# Bring clipped groves inside the composition and leave open ground behind the Vault.
forest=bpy.data.collections['Separate scenery | trees']
for o in list(forest.objects):
    x,y,z=o.location
    if y>17 and x<0:
        dx,dy=4.5,5.2
        # Do not replace the old roof tangent with a spire tangent.
        px=.777*(x+dx)+.629*(y+dy)
        if px>-3.7:dx-= (px+3.7)/.777
    elif x<-23 and y<0:
        dx,dy=5.1,1.4
    elif x>24:
        dx,dy=-2.9,-1.5
    else:
        continue
    xx,yy=x+dx,y+dy
    o.location=(xx,yy,z_at(xx,yy))
    if o.name.startswith('Woodland root shade'):
        for v in o.data.vertices:
            v.co.z=z_at(xx+v.co.x,yy+v.co.y)+.024-o.location.z

stone=bpy.data.materials['Ledge stone with moss top']
oak=bpy.data.materials['Lodge warm worn oak']
bark=bpy.data.materials['Woodland split bark']
grass=[bpy.data.materials['Meadow tuft subtle '+str(i)] for i in range(3)]
# Tufts on the apron are grouped at corners, with the walking lanes kept open.
pts=[]; faces=[]; ids=[]
for x,y,w,h in pads:
    for side in (-1,1):
        for end in (-1,1):
            for i in range(38):
                xx=x+side*(w+rng.uniform(-.11,.46))
                yy=y+end*(h+rng.uniform(-1.15,.50))
                z=z_at(xx,yy)+.021
                angle=rng.uniform(0,tau); w1=rng.uniform(.023,.041); height=rng.uniform(.09,.25)
                k=len(pts)
                pts.extend(((xx-w1*cos(angle),yy-w1*sin(angle),z),
                            (xx+w1*cos(angle),yy+w1*sin(angle),z),
                            (xx+height*.40,yy+height*.22,z+height)))
                faces.append((k,k+1,k+2));ids.append(rng.randrange(3))
mesh=bpy.data.meshes.new('Hand grouped apron tufts')
mesh.from_pydata(pts,[],faces)
for m in grass:mesh.materials.append(m)
for p,i in zip(mesh.polygons,ids):p.material_index=i
props.objects.link(bpy.data.objects.new('Grass across the foundation corners',mesh))

# Low wall along the west side of the Sanctum, leaving both ends open.
for i in range(17):
    x=-9.0+.08*sin(i*.72);y=-2.3+i*.41
    z=z_at(x,y)
    put(block('Sanctum side yard stonework',x,y,z+.22,.63,.40,.51,stone,.065))
    put(block('Sanctum side yard coping',x,y,z+.50,.68,.43,.14,stone,.033))
paving=bpy.data.materials['Varied worn flagstone']
for i in range(7):
    y=-7.5+i*.40
    for j in (-1,0,1):
        x=19.5+j*.35+.05*sin(i)
        put(block('Treasury worn approach',x,y,z_at(x,y)+.019,.32,.35,.060,paving,.023))

iron=bpy.data.materials['Wrought iron']
for x,y in ((-21.9,-15.5),(-22.47,-15.68)):
    z=z_at(x,y)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.25,depth=.56,location=(x,y,z+.27))
    body=put(bpy.context.object);body.name='Lodge yard barrel'
    body.data.materials.append(oak)
    finish(body,None,.035)
    for h in (.12,.43):
        put(tube('Lodge barrel iron hoop',[(x+.248*cos(tau*i/24),y+.248*sin(tau*i/24),z+h)
                                         for i in range(24)],.019,iron))

reed=bpy.data.materials['Rush and reed green']
pond_vertices=[];pond_faces=[]
for i in range(780):
    theta=rng.uniform(-.3,2.5)
    x=21.2+9.05*rng.uniform(.78,1.10)*cos(theta)
    y=-17+5.95*rng.uniform(.78,1.10)*sin(theta)
    z=z_at(x,y)
    if not -1.97<z<-1.58:continue
    for j in range(4):
        xx=x+rng.uniform(-.18,.18);yy=y+rng.uniform(-.18,.18)
        h=rng.uniform(.28,.76);w=.040
        k=len(pond_vertices)
        pond_vertices.extend(((xx-w,yy,z),(xx+w,yy,z),(xx+.16,yy+.03,z+h),
                              (xx,yy-w,z),(xx,yy+w,z),(xx+.16,yy+.03,z+h)))
        pond_faces.extend(((k,k+1,k+2),(k+3,k+4,k+5)))
mesh=bpy.data.meshes.new('Far bank reed blades')
mesh.from_pydata(pond_vertices,[],pond_faces)
mesh.materials.append(reed)
props.objects.link(bpy.data.objects.new('Far bank reed stands',mesh))

def rock(x,y,length,mossy):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x,y,z_at(x,y)-length*.23))
    obj=put(bpy.context.object,rocks)
    obj.name='Split ledge boulder' if length>1.2 else 'Weathered path stone'
    obj.rotation_euler.z=rng.uniform(0,tau)
    obj.scale=(length,length*rng.uniform(.52,.77),length*rng.uniform(.33,.55))
    for v in obj.data.vertices:v.co*=rng.uniform(.81,1.13)
    obj.data.materials.append(stone if mossy else bpy.data.materials['Weathered Theopneia limestone'])
for x,y,r in ((28,25,2.65),(30,23.5,1.52),(-39,21,2.0),(12.7,-18.8,.64),(26.9,-14.9,.54)):
    rock(x,y,r,True)
for i in range(26):
    y=rng.uniform(-26,-17)
    x=-3.8+(-1 if i%2 else 1)*rng.uniform(1.42,2.10)
    rock(x,y,rng.uniform(.10,.24),i%3==0)

scene.render.filepath=str(base/'living-waters-daylight.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'living-waters-daylight.blend'))
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-daylight.png')
scene.render.resolution_percentage=25
scene.cycles.samples=14
scene.render.filepath=str(base/'living-waters-daylight-phone.png')
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-daylight-phone.png')

