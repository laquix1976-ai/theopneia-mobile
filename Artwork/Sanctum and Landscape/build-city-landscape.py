import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_paths import prototype as prototype_root
from math import sin,cos,exp,sqrt,pi,tau,atan2
from random import Random
from mathutils import Vector
import bpy
import ast

base=Path(__file__).resolve().parent
assets=(prototype_root / 'assets')
source=(base/'build-vault.py').read_text()
exec(source[source.index('def reuse'):source.index("reuse('build.py'")])
reuse('build.py',{'finish','prism','material','aim'})
reuse('build-full.py',{'block'})
rng=Random(51)
scene=bpy.context.scene
bpy.data.objects.remove(bpy.data.objects['Ground'],do_unlink=True)
bpy.data.objects['Vault of Provisions'].location=(-31.5,8,0)
bpy.data.objects['Woodwarden Lodge'].location=(-17,-12.5,0)
bpy.data.objects['Treasury of Refuge'].location=(19.5,-3.3,0)

def smooth(t):
    t=max(0,min(t,1))
    return t*t*(3-2*t)

def lake_dist(x,y):
    dx=(x-21.2)/9.05
    dy=(y+17.0)/5.95
    angle=atan2(dy,dx)
    shore=1+0.105*sin(angle*3+0.45)+0.072*cos(angle*5+1.5)
    return sqrt(dx*dx+dy*dy)/shore

def grade(x,y):
    small=0.14*sin(x*0.39+y*0.29)+0.11*cos(y*0.55-x*0.26)
    north=smooth((y-21.0+2.2*sin(x/12))*0.21)*2.2
    west=smooth((-x-27.5+2*sin(y/9))/8)*2.2
    east=smooth((x-28+2.2*sin(y/7))/12)*2.0
    z=-0.65+small+north+west+east
    for px,py,h,w in ((-39,25,7,13),(-10,45,8,17),(30,40,9,20),(47,-2,6,14),
                          (-46,-24,4,14),(16,-40,2.7,13)):
        z+=h*exp(-((x-px)**2+(y-py)**2)/(w*w))
    dist=lake_dist(x,y)
    z-=2.65*(1-smooth((dist-0.76)/0.40))
    for px,py,w,h in ((0,9,8.8,16.1),(-31.5,11.8,7.4,5.8),(-17,-10.1,5.9,6.0),(19.5,-0.3,4.25,4.6)):
        edge=max(abs(x-px)-w,abs(y-py)-h)
        z=-0.65+(z+0.65)*smooth((edge+0.20)/2.3)
    return z

paths=(
    ((-1,-7),(-3,-10),(-2,-13),(-4,-17),(-3,-22),(-7,-33)),
    ((-4,-4),(-8,-3),(-16,-1),(-24,2),(-31.5,6.4)),
    ((-4,-16),(-7,-15.5),(-13,-18),(-17,-17.4),(-17,-15.1)),
    ((-3,-10),(1,-8),(5,-7.5),(10,-7.5),(15,-6.4),(19.5,-5.3)),
    ((7,-7.5),(10,-9.8),(13.2,-11),(16,-11.4)),
)
segments=[pair for line in paths for pair in zip(line,line[1:])]
def trail_distance(x,y):
    shortest=1e9
    for (ax,ay),(bx,by) in segments:
        dx,dy=bx-ax,by-ay
        t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)))
        shortest=min(shortest,(x-ax-t*dx)**2+(y-ay-t*dy)**2)
    return sqrt(shortest)

def terrain_material():
    m=material('Living Waters meadow and worn footpaths',(0.18,0.18,0.09),0.94)
    tree=m.node_tree
    n,l=tree.nodes,tree.links
    bsdf=n.get('Principled BSDF')
    pos=n.new('ShaderNodeNewGeometry').outputs['Position']
    vec=n.new('ShaderNodeVectorMath')
    vec.operation='SCALE'
    vec.inputs['Scale'].default_value=0.13
    l.new(pos,vec.inputs[0])
    def map_asset(name):
        image=n.new('ShaderNodeTexImage')
        image.image=bpy.data.images.load(str(assets/name),check_existing=True)
        image.projection='BOX'
        image.projection_blend=0.22
        l.new(vec.outputs[0],image.inputs['Vector'])
        return image.outputs['Color']
    grass=map_asset('regionmeadowdetail.webp')
    dry=map_asset('grassdetail.webp')
    noise=n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=0.34
    noise.inputs['Detail'].default_value=4
    l.new(pos,noise.inputs['Vector'])
    green=n.new('ShaderNodeMixRGB')
    l.new(noise.outputs['Fac'],green.inputs[0])
    l.new(grass,green.inputs[1])
    l.new(dry,green.inputs[2])
    grade=n.new('ShaderNodeHueSaturation')
    grade.inputs['Saturation'].default_value=0.74
    grade.inputs['Value'].default_value=0.83
    l.new(green.outputs[0],grade.inputs['Color'])
    edge=n.new('ShaderNodeVertexColor')
    edge.layer_name='Ground blend'
    mix=n.new('ShaderNodeMixRGB')
    l.new(edge.outputs['Color'],mix.inputs[0])
    l.new(grade.outputs[0],mix.inputs[1])
    gravel=n.new('ShaderNodeMixRGB')
    gravel.inputs[0].default_value=0.66
    gravel.inputs[1].default_value=(0.26,0.205,0.146,1)
    l.new(noise.outputs['Color'],gravel.inputs[2])
    gravel.blend_type='MULTIPLY'
    l.new(gravel.outputs[0],mix.inputs[2])
    l.new(mix.outputs[0],bsdf.inputs['Base Color'])
    micro=n.new('ShaderNodeTexNoise')
    micro.inputs['Scale'].default_value=27
    l.new(pos,micro.inputs['Vector'])
    bump=n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=0.34
    bump.inputs['Distance'].default_value=0.093
    l.new(micro.outputs['Fac'],bump.inputs['Height'])
    l.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
    return m

step=0.48
count=301
coords=[]
faces=[]
factors=[]
for j in range(count):
    y=(j-count//2)*step+5.5
    for i in range(count):
        x=(i-count//2)*step
        coords.append((x,y,grade(x,y)))
        path=(1-smooth((trail_distance(x,y)-0.53-0.13*sin(x*5+y*4))/0.62))*0.91
        shore=(1-smooth(abs(lake_dist(x,y)-0.995)*7))*0.75
        factors.append(max(path,shore))
for j in range(count-1):
    for i in range(count-1):
        k=j*count+i
        faces.append((k,k+1,k+count+1,k+count))
mesh=bpy.data.meshes.new('Sculpted meadow with city benches')
mesh.from_pydata(coords,[],faces)
terrain=bpy.data.objects.new('Stepped Living Waters meadow',mesh)
scene.collection.objects.link(terrain)
mesh.materials.append(terrain_material())
attr=mesh.color_attributes.new(name='Ground blend',type='FLOAT_COLOR',domain='POINT')
attr.data.foreach_set('color',[v for f in factors for v in (f,f,f,1.0)])
for p in mesh.polygons:
    p.use_smooth=True

water=material('Blue green lagoon with small ripples',(0.052,0.141,0.143),0.30)
tree=water.node_tree
shader=tree.nodes.get('Principled BSDF')
shader.inputs['Metallic'].default_value=0.20
shader.inputs['Coat Weight'].default_value=0.29
n=tree.nodes.new('ShaderNodeTexNoise')
n.inputs['Scale'].default_value=8.4
n.inputs['Detail'].default_value=3
p=tree.nodes.new('ShaderNodeNewGeometry')
tree.links.new(p.outputs['Position'],n.inputs['Vector'])
bump=tree.nodes.new('ShaderNodeBump')
bump.inputs['Distance'].default_value=0.045
bump.inputs['Strength'].default_value=0.35
tree.links.new(n.outputs['Fac'],bump.inputs['Height'])
tree.links.new(bump.outputs[0],shader.inputs['Normal'])
block('Lake surface',21.2,-17.0,-1.89,26,19,0.019,water,0)
# Reuse the existing tree artwork on camera-facing cards. Keep them clear of plot entrances.
tree_mat=material('Existing Theopneia meadow grove',(0.2,0.25,0.10),0.94)
tree=tree_mat.node_tree
n,l=tree.nodes,tree.links
img=n.new('ShaderNodeTexImage')
img.image=bpy.data.images.load(str(assets/'meadowtrees.webp'),check_existing=True)
principled=n.get('Principled BSDF')
l.new(img.outputs['Color'],principled.inputs['Base Color'])
l.new(img.outputs['Alpha'],principled.inputs['Alpha'])
l.new(img.outputs['Color'],principled.inputs['Emission Color'])
principled.inputs['Emission Strength'].default_value=0.10

view_dir=Vector((34,-42,35))
side=Vector((-view_dir.y,view_dir.x,0)).normalized()
up=view_dir.normalized().cross(side).normalized()
points=[(-26,20,7.5),(-16,30,8.3),(-5,33,7),(10,32,8.5),(23,29,9),
        (31,21,8),(39,10,9),(-40,16,9),(-39,-1,6.5),(-29,-9,5.0),
        (-25,-19,5),(-19,-23,5.4),(-8,-28,6.1),(3,-26,4.8),
        (13,-23,3.9),(28,-24,5.2),(31,-17,4.6),(33,-9,5.6),
        (23,9,4.5),(18,17,4.8),(-12,15,4.2),(-8,18,3.9),
        (10,14,3.7),(-18,-5,3.1),(7,-14,3.6),(-29,25,6.6),(35,33,8)]
for i,(x,y,w) in enumerate(points):
    z=grade(x,y)
    origin=Vector((x,y,z-w*0.11))
    width=w/2
    verts=(origin-side*width,origin+side*width,origin+side*width+up*w,origin-side*width+up*w)
    mesh=bpy.data.meshes.new('Grove card')
    mesh.from_pydata(verts,[],[(0,1,2,3)])
    uv=mesh.uv_layers.new()
    for j,value in enumerate(((i%2,0),(1-i%2,0),(1-i%2,1),(i%2,1))):
        uv.data[j].uv=value
    obj=bpy.data.objects.new('Grove from existing artwork',mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(tree_mat)

# Irregular limestone shelves on the outer slopes, with contact shadows.
rock_material=bpy.data.materials['Weathered Theopneia limestone']
for i in range(92):
    a=(i/92)*tau+rng.uniform(-0.12,0.12)
    r=rng.uniform(32,43)
    x,y=r*cos(a)*1.06,r*sin(a)+4
    if lake_dist(x,y)<1.16 or (abs(x)<14 and y<0):
        continue
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x,y,grade(x,y)-0.16))
    rock=bpy.context.object
    rock.name='Weathered limestone outcrop'
    for v in rock.data.vertices:
        v.co*=rng.uniform(0.81,1.16)
    rock.scale=(rng.uniform(0.60,2.05),rng.uniform(0.48,1.7),rng.uniform(0.32,1.11))
    rock.rotation_euler.z=rng.uniform(0,tau)
    rock.data.materials.append(rock_material)

# A few pale gravel clusters along the bank and terrace margins.
stone=bpy.data.materials['Carved limestone']
for i in range(48):
    x=rng.uniform(11.8,30.8)
    y=rng.uniform(-23,-10.4)
    if not 1.07 < lake_dist(x,y)<1.27:
        continue
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=(x,y,grade(x,y)))
    rock=bpy.context.object
    rock.name='Bank stones'
    rock.scale=(rng.uniform(0.14,0.45),rng.uniform(0.16,0.49),rng.uniform(0.12,0.29))
    rock.data.materials.append(stone)
camera=scene.camera
target=Vector((0,4,5.0))
camera.location=target+view_dir
aim(camera,target)
camera.data.ortho_scale=83
scene.render.resolution_x=1600
scene.render.resolution_y=1130
scene.cycles.samples=18
scene.render.filepath=str(base/'living-waters-city-landscape.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(base/'living-waters-city-landscape.blend'))
bpy.ops.render.render(write_still=True)
target=Vector((0,2,7.1))
camera.location=target+view_dir
aim(camera,target)
camera.data.ortho_scale=62
scene.render.resolution_x=1050
scene.render.resolution_y=920
scene.cycles.samples=14
scene.render.filepath=str(base/'living-waters-city-landscape-close.png')
bpy.ops.render.render(write_still=True)

