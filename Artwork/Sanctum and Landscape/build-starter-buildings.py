from pathlib import Path
from math import cos,sin,pi,atan,tau
from mathutils import Vector
from random import Random
import ast
import bpy

base=Path(__file__).resolve().parent
script=(base/'build-vault.py').read_text()
exec(script[script.index('def reuse'):script.index("reuse('build.py'")])
reuse('build.py',{'finish','prism','arch','arch_hole','course','tube','aim','material'})
reuse('build-full.py',{'block'})
reuse('build-vault.py',{'roof_tile'})

scene=bpy.context.scene
stone=bpy.data.materials['West tower warm and cool ashlar']
trim=bpy.data.materials['Carved limestone']
slate=bpy.data.materials['Quieter sunlit nave slate']
oak=bpy.data.materials['Vault warm weathered timber']
wood=bpy.data.materials['Dark oak']
iron=bpy.data.materials['Wrought iron']
paving=bpy.data.materials['Varied worn flagstone']
soil=material('Dark earth beneath turf',(0.105,0.117,0.049),0.94)
cut=material('Freshly sawn end grain',(0.29,0.171,0.074),0.86)
steel=material('Woodwarden weathered steel',(0.24,0.25,0.25),0.55)
steel.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=0.7
rng=Random(41)

def group(before,name,location):
    root=bpy.data.objects.new(name,None)
    scene.collection.objects.link(root)
    for o in set(bpy.data.objects)-before-{root}:
        if not o.parent:
            o.parent=root
    root.location=location

def beam(name,a,b,width,depth,mat):
    a,b=Vector(a),Vector(b)
    middle=(a+b)/2
    o=block(name,*middle,width,depth,(b-a).length,mat,0.025)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()

def mini_roof(name,x,y,z,half_w,length,slope):
    rows=round(half_w/0.30)
    cols=round(length/0.44)
    for side in (-1,1):
        for row in range(rows):
            dx=(row+0.36)*half_w/rows
            for i in range(cols):
                yy=y-length/2+(i+0.25+0.4*(row%2))*length/cols
                roof_tile(name,x+side*dx,yy,z-dx*slope,
                          half_w/rows*1.32,length/cols*0.99,side*atan(slope),slate)
    beam(name+' ridge',(x,y-length/2,z+0.04),(x,y+length/2,z+0.04),0.12,0.12,oak)

# Treasury of Refuge, a low fortified vault with a living turf roof and vents.
before=set(bpy.data.objects)
block('Treasury masonry core',0,3.1,1.23,7.2,7.4,3.15,stone,0.14)
radius=1.23
prism('Treasury ironbound oak',arch_hole(radius,1.45,0.03),-1.18,-1.00,wood,0.025)
for i in range(-5,6):
    x=i*0.2
    height=min(arch(radius,1.45,40),key=lambda p:abs(p[0]-x))[1]
    block('Treasury oak board',x,-1.22,height/2,0.185,0.13,height,wood if i%4 else oak,0.016)
for z in (0.48,1.45,2.10):
    block('Treasury iron strap',0,-1.31,z,2.35,0.08,0.14,iron)
    for i in range(-4,5):
        block('Treasury rivet',i*0.26,-1.37,z,0.048,0.07,0.048,steel,0.01)
for r in (1.29,1.52):
    course('Treasury salvaged arch stone',arch(r,1.45),arch(r+0.20,1.45),-1.52,-0.53,trim,4)
    for side in (-1,1):
        for i in range(3):
            block('Treasury arch jamb',side*(r+0.1),-1.02,0.25+i*0.48,0.21,0.96,0.46,trim,0.028)
for side in (-1,1):
    for row in range(7):
        height=max(0.71,2.75-row*0.30)
        x=side*(1.80+row*0.30)
        block('Treasury retaining wall front',x,-0.80,height/2,0.34,0.8,height,stone,0.038)
        block('Treasury retaining cap',x,-0.86,height,0.39,0.88,0.17,trim,0.03)
    for i in range(9):
        y=-0.24+i*0.81
        block('Treasury side coping',side*3.52,y,2.68,0.40,0.78,0.21,trim,0.055)
for i in range(3):
    block('Treasury threshold step',0,-1.55-i*0.30,-0.03-i*0.12,2.75+i*0.18,0.41,0.14,paving,0.025)

def turf_height(x,y):
    return 4.08-0.084*x*x-0.052*(y-3.0)**2+0.085*sin(x*2.1+y*1.75)

terrain_colors=[material('Roof turf '+str(i),color,0.98) for i,color in enumerate(
    [(0.081,0.108,0.037),(0.119,0.143,0.058),(0.161,0.174,0.085),(0.063,0.093,0.047)])]
mesh=bpy.data.meshes.new('Shallow sod mound')
verts=[(-3.7+x*0.37,-0.68+y*0.376,turf_height(-3.7+x*0.37,-0.68+y*0.376)) for y in range(21) for x in range(21)]
faces=[(j*21+i,j*21+i+1,(j+1)*21+i+1,(j+1)*21+i) for j in range(20) for i in range(20)]
mesh.from_pydata(verts,[],faces)
turf=bpy.data.objects.new('Treasury planted roof',mesh)
scene.collection.objects.link(turf)
surface=bpy.data.materials['Pale dusk studio sweep'] # materials for the render ground stay untouched
turf_mat=soil.copy()
turf_mat.name='Clumped roof turf'
tree=turf_mat.node_tree
nodes=tree.nodes
noise=nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=2.6
noise.inputs['Detail'].default_value=4
pos=nodes.new('ShaderNodeNewGeometry')
tree.links.new(pos.outputs['Position'],noise.inputs['Vector'])
tones=nodes.new('ShaderNodeValToRGB')
tones.color_ramp.elements[0].color=(0.04,0.053,0.017,1)
tones.color_ramp.elements[1].color=(0.171,0.195,0.079,1)
tree.links.new(noise.outputs['Fac'],tones.inputs[0])
tree.links.new(tones.outputs[0],nodes.get('Principled BSDF').inputs['Base Color'])
mesh.materials.append(turf_mat)
for polygon in mesh.polygons:
    polygon.use_smooth=True
verts=[]
faces=[]
choices=[]
for _ in range(4100):
    x,y=rng.uniform(-3.66,3.66),rng.uniform(-0.64,6.78)
    if rng.random() > 0.46+0.42*sin(x*2.6+y*1.6)**2:
        continue
    z=turf_height(x,y)-0.013
    angle=rng.uniform(0,tau)
    w=rng.uniform(0.024,0.052)
    h=rng.uniform(0.085,0.24)
    i=len(verts)
    dx,dy=w*cos(angle),w*sin(angle)
    verts.extend(((x-dx,y-dy,z),(x+dx,y+dy,z),(x+0.44*h*sin(angle),y+0.44*h*cos(angle),z+h)))
    faces.append((i,i+1,i+2))
    choices.append(rng.randrange(4))
mesh=bpy.data.meshes.new('Roof grass blades')
mesh.from_pydata(verts,[],faces)
for mat in terrain_colors:
    mesh.materials.append(mat)
for face,index in zip(mesh.polygons,choices):
    face.material_index=index
blades=bpy.data.objects.new('Clumped Treasury grasses',mesh)
scene.collection.objects.link(blades)
for x,y in ((-1.45,4.80),(1.54,2.91)):
    z=turf_height(x,y)
    block('Treasury ventilation tower',x,y,z+0.20,1.02,0.87,0.65,stone,0.035)
    for dx in (-0.39,0.39):
        block('Vent side pier',x+dx,y,z+0.63,0.18,0.80,0.57,trim)
    for step in range(4):
        block('Vent bars',x,y-0.28,z+0.43+step*0.14,0.69,0.12,0.068,wood)
    mini_roof('Vent weathered slate',x,y,z+1.18,0.68,1.27,0.58)
for i in range(4):
    x=2.50+(i%2)*0.54
    y=-1.13+i//2*0.58
    block('Treasury supply chest',x,y,0.11,0.47,0.62,0.49,oak)
    block('Chest lid',x,y,0.39,0.49,0.65,0.08,wood)
group(before,'Treasury of Refuge',(12.9,4.2,0))

# Woodwarden's Lodge, an open timber-framed mill with a log carriage.
before=set(bpy.data.objects)
block('Mill hardstand',0,2.4,-0.52,11.3,11.2,0.26,soil,0.12)
for side in (-1,1):
    x=side*2.92
    for y in (-0.35,2.75,5.65):
        block('Mill limestone foot',x,y,0.05,0.79,0.74,0.76,trim,0.038)
        beam('Mill main oak post',(x,y,0.38),(x,y,4.12),0.40,0.44,oak)
        for dy in (-0.9,0.9):
            beam('Oak knee brace',(x,y,2.62),(x,y+dy,3.87),0.22,0.25,oak)
        beam('Braced roof tie',(-2.95,y,3.85),(2.95,y,3.85),0.31,0.32,oak)
    beam('Mill eave beam',(x,-0.65,3.93),(x,6.05,3.93),0.30,0.33,oak)
    for y in (-0.55,5.75):
        beam('Mill shaped gable rafter',(x,y,3.86),(0,y,6.64),0.27,0.25,oak)
        beam('Mill gable brace',(side*1.71,y,3.95),(0,y,5.43),0.18,0.21,oak)
mini_roof('Mill split slate shingle',0,2.57,6.72,3.49,7.25,0.82)
for i in range(6):
    x=3.1+i*0.34
    for j in range(14):
        roof_tile('Planing shed slate',x,0.34+j*0.405,3.70-i*0.15,0.452,0.399,0.42,slate)
for y in (0.49,3.09,5.39):
    x=4.84
    block('Planing shed pier',x,y,0.04,0.51,0.56,0.62,stone)
    beam('Planing shed timber',(x,y,0.33),(x,y,2.79),0.28,0.30,oak)
    beam('Planing shed brace',(x,y,1.87),(x,y+0.54,2.68),0.17,0.20,oak)
for x in (-0.59,0.59):
    block('Mill log carriage rail',x,0.34,0.54,0.27,7.19,0.24,oak)
    for y in (-2.86,-1.1,0.91,2.59):
        block('Mill railway sleeper',x,y,0.14,0.42,0.34,0.67,wood)

def log(x,y,z,length,radius):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=radius,depth=length,
                         location=(x,y,z),rotation=(pi/2,0,0))
    obj=bpy.context.object
    obj.name='Rough timber logs'
    finish(obj,oak,0.036)
    obj.data.materials.append(cut)
    for p in obj.data.polygons:
        if len(p.vertices)>4:
            p.material_index=1
    for ratio in (0.35,0.60,0.81):
        tube('Log growth ring',[(x+radius*ratio*cos(tau*i/24),y-length/2-0.009,
                 z+radius*ratio*sin(tau*i/24)) for i in range(24)],0.013,oak)
log(0,-0.84,0.85,4.45,0.29)
for j in range(3):
    for i in range(3-j):
        log(-2.34+(i+(j*0.45))*0.43,1.70,0.02+j*0.34,3.22,0.215)
for row in range(4):
    for i in range(5):
        block('Seasoned plank stack',3.16+i*0.30,2.97,0.14+row*0.166,0.26,3.42,0.13,cut if (i+row)%4==0 else oak,0.012)
saw=[]
for i in range(112):
    angle=tau*i/112
    radius=0.91 if i%4==0 else 0.82
    saw.append((radius*cos(angle),1.21+radius*sin(angle)))
prism('Mill toothed circular saw',saw,1.42,1.49,steel,0.003)
tube('Mill saw central nut',[(0.16*cos(tau*i/24),1.41,1.21+0.16*sin(tau*i/24)) for i in range(24)],0.03,iron)
group(before,'Woodwarden Lodge',(-11.6,-9.7,0))

camera=scene.camera
direction=Vector((34,-42,34.8))
target=Vector((-2.2,4,8.3))
camera.location=target+direction
aim(camera,target)
camera.data.ortho_scale=56
scene.render.resolution_x=1440
scene.render.resolution_y=1100
scene.cycles.samples=16
scene.render.filepath=str(base/'starter-buildings-shared-light.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'starter-buildings-shared-light.blend'))
bpy.ops.render.render(write_still=True)
for o in bpy.data.objects:
    if o.type not in ('LIGHT','CAMERA') and o.name!='Ground':
        p=o
        while p.parent:
            p=p.parent
        o.hide_render=p.name not in ('Treasury of Refuge','Woodwarden Lodge')
target=Vector((0,-2,2.5))
camera.location=target+direction
aim(camera,target)
camera.data.ortho_scale=43
scene.render.resolution_x=1440
scene.render.resolution_y=850
scene.render.filepath=str(base/'treasury-and-woodwarden.png')
bpy.ops.render.render(write_still=True)

