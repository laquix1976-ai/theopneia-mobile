from pathlib import Path
from math import pi, sin, cos
from mathutils import Vector
from random import Random
import ast
import bpy

base=Path(__file__).resolve().parent
def reuse(filename,names):
    parsed=ast.parse((base/filename).read_text())
    selected=[node for node in parsed.body if isinstance(node,ast.FunctionDef) and node.name in names]
    exec(compile(ast.Module(body=selected,type_ignores=[]),filename,'exec'),globals())

reuse('build.py',{'finish','prism','arch','arch_hole','course','tube','aim','material'})
reuse('build-full.py',{'block','transform_new'})
stone=bpy.data.materials['West tower warm and cool ashlar']
trim=bpy.data.materials['Carved limestone']
slate=bpy.data.materials['Quieter sunlit nave slate']
patina=bpy.data.materials['Muted gray-green ridge patina']
wood=bpy.data.materials['Dark oak']
iron=bpy.data.materials['Wrought iron']
bronze=bpy.data.materials['Aged bronze finials']
flag=material('Vault muted deep blue linen',(0.028,0.071,0.089),0.91)
grain=material('Vault wheat embroidery',(0.34,0.215,0.085),0.78)
timber=material('Vault warm weathered timber',(0.112,0.059,0.030),0.86)
cloth=material('Oatmeal sack cloth',(0.30,0.243,0.151),0.94)
paving=bpy.data.materials['Varied worn flagstone']
rng=Random(7)
scene=bpy.context.scene
original=set(bpy.data.objects)

block('Vault foundation',0,3.8,-0.47,14.15,10.8,0.31,stone,0.075)
block('Vault long walls',0,4.7,2.50,8.1,8.6,5.55,stone,0.055)
wall=[(-4.08,0),(4.08,0),(4.08,5.22),(0,8.33),(-4.08,5.22)]
cutter=prism('Vault opening tool',arch_hole(1.91,2.69,-0.2),-1.3,0.9)
front=prism('Vault west stone gable',wall,-0.51,0.40,stone,0.022)
boolean=front.modifiers.new('Door opening','BOOLEAN')
boolean.object=cutter
bpy.context.view_layer.objects.active=front
bpy.ops.object.modifier_move_up(modifier=boolean.name)
bpy.ops.object.modifier_move_up(modifier=boolean.name)
bpy.ops.object.modifier_apply(modifier=boolean.name)
bpy.data.objects.remove(cutter,do_unlink=True)
prism('Vault east gable',wall,8.87,9.22,stone,0.032)
for i,r in enumerate((1.55,1.72,1.9)):
    y=-0.31-i*0.14
    course('Vault arch voussoir',arch(r,2.69),arch(r+0.16,2.69),y,y+0.27,trim,3)
    for side in (-1,1):
        for row in range(5):
            block('Vault jamb',side*(r+0.08),y+0.1,0.24+0.53*row,0.16,0.27,0.51,trim,0.012)
prism('Vault deep oak double door',arch_hole(1.62,2.69,-0.04),-0.04,0.04,wood)
for i in range(-7,8):
    x=i*0.21
    h=arch(1.62,2.69,32)
    height=min(h,key=lambda p:abs(p[0]-x))[1]
    block('Vault door board',x,-0.065,(height-0.03)/2,0.197,0.11,height-0.03,timber if i%3==0 else wood,0.012)
for side in (-1,1):
    for z in (0.48,1.68,2.64):
        block('Vault iron strap',side*0.83,-0.145,z,1.53,0.12,0.16,iron)
        for step in range(4):
            block('Vault strap rivet',side*(0.24+step*0.38),-0.22,z,0.055,0.06,0.055,bronze,0.012)
    tube('Vault pull ring',[(side*0.23+0.105*cos(a*pi/16),-0.26,1.46+0.12*sin(a*pi/16))
         for a in range(32)],0.031,bronze)
    for y in (-0.66,8.88):
        for row in range(9):
            block('Vault stepped corner pier',side*3.98,y,0.28+0.56*row,0.88-0.023*row,0.83,0.54,trim if row in (0,7,8) else stone)
        block('Vault pier cap',side*3.98,y,5.05,0.99,0.95,0.23,trim)

def roof_tile(name,x,y,z,length,width,slope,mat):
    tile=block(name,x,y,z,length,width,0.105,mat,0.014)
    tile.rotation_euler.y=slope
    return tile

for side in (-1,1):
    for row in range(11):
        x=side*(0.21+row*0.386)
        z=8.39-abs(x)*0.74
        for col in range(18):
            y=-0.68+(col+0.5*(row%2))*0.557
            roof_tile('Vault overlapping slate',x,y,z+rng.uniform(-0.018,0.018),0.54,0.551,side*0.637,slate)
    for y in (-0.79,9.20):
        tube('Vault carved gable coping',[(0,y,8.41),(side*4.31,y,5.27)],0.117,trim,False)
tube('Vault patinated ridge',[(0,-0.76,8.44),(0,9.26,8.44)],0.13,patina,False)
block('Vault roof vent',0,5.83,8.44,1.33,1.02,1.08,timber)
for side in (-1,1):
    for i in range(4):
        block('Vent louvers',side*0.68,5.83,8.32+i*0.13,0.12,0.86,0.055,wood)
    roof_tile('Vault little vent roof',side*0.40,5.83,9.03,0.92,1.31,side*0.58,slate)

# Lean-to loading shelters and visible supplies preserve its storage silhouette.
for side in (-1,1):
    for row in range(6):
        x=side*(4.15+row*0.405)
        for col in range(16):
            y=0.04+(col+0.5*(row%2))*0.56
            roof_tile('Loading shelter slate',x,y,3.72-row*0.177,0.52,0.548,side*0.41,slate)
    for y in (0.24,3.03,5.81,8.41):
        block('Loading pier shoe',side*6.22,y,0.24,0.55,0.57,0.49,trim)
        block('Loading oak post',side*6.22,y,1.50,0.30,0.33,2.42,timber)
        for dy in (-1,1):
            tube('Loading shelter oak brace',[(side*6.22,y,1.82),(side*6.22,y+dy*0.42,2.63)],0.089,timber,False)
    block('Loading oak beam',side*6.22,4.38,2.72,0.35,9.05,0.27,timber)
    for idx,y in enumerate((0.96,1.62,4.35,6.15,7.04)):
        x=side*(4.82+rng.uniform(0,0.78))
        if idx%2:
            block('Provision crate',x,y,0.39,0.79,0.78,0.79,timber)
            for z in (0.18,0.62):
                block('Provision crate rail',x+side*.405,y,z,0.085,0.81,0.137,wood)
        else:
            profile=((0.23,0.01),(0.29,0.10),(0.33,0.39),(0.30,0.64),(0.23,0.75))
            points=[(x+r*cos(a*pi/10),y+r*sin(a*pi/10),z) for r,z in profile for a in range(20)]
            faces=[tuple(reversed(range(20))),tuple(range(80,100))]
            faces.extend((j*20+i,j*20+(i+1)%20,(j+1)*20+(i+1)%20,(j+1)*20+i) for j in range(4) for i in range(20))
            mesh=bpy.data.meshes.new('Barrel staves')
            mesh.from_pydata(points,[],faces)
            item=bpy.data.objects.new('Provision barrel',mesh)
            scene.collection.objects.link(item)
            finish(item,timber,0.012)
            for z,r in ((0.14,0.294),(0.61,0.30)):
                tube('Barrel iron hoop',[(x+r*cos(a*pi/16),y+r*sin(a*pi/16),z) for a in range(32)],0.025,iron)
    for i in range(5):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,location=(side*(5.1+i%2*0.54),5.13+i%3*0.37,0.13+i//3*0.22))
        sack=bpy.context.object
        sack.name='Sacks of grain'
        sack.scale=(0.31,0.27,0.15)
        finish(sack,cloth,0)

banner=[(-0.53,7.73),(0.53,7.73),(0.49,6.38),(0,6.12),(-0.49,6.38)]
prism('Vault wheat standard',banner,-0.73,-0.66,flag,0.016)
tube('Banner rail',[(-0.63,-0.73,7.77),(0.63,-0.73,7.77)],0.057,timber,False)
tube('Wheat stem',[(0,-0.755,6.39),(0,-0.755,7.44)],0.023,grain,False)
for side in (-1,1):
    for z in (6.65,6.85,7.06,7.23):
        tube('Wheat ear',[(0,-0.755,z),(side*0.14,-0.755,z+0.13),(side*0.19,-0.755,z+0.22)],0.027,grain,False)
for row in range(3):
    for i in range(-3,4):
        block('Vault doorstep flagstone',i*0.62,-0.50-row*0.32,-0.29,0.602,0.306,0.095,paving,0.012)

vault=set(bpy.data.objects)-original
root=bpy.data.objects.new('Vault of Provisions',None)
scene.collection.objects.link(root)
for obj in vault:
    if obj.parent is None:
        obj.parent=root
root.location=(-15.3,2.2,0)
camera=scene.camera
direction=Vector((34,-42,34.8))
target=Vector((-5.5,7.0,9.3))
camera.location=target+direction
aim(camera,target)
camera.data.ortho_scale=50
scene.render.resolution_x=1200
scene.render.resolution_y=1000
scene.cycles.samples=18
scene.render.filepath=str(base/'sanctum-and-vault.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'sanctum-and-vault.blend'))
bpy.ops.render.render(write_still=True)
target=Vector((-15.3,6.1,3.4))
camera.location=target+direction
aim(camera,target)
camera.data.ortho_scale=22
scene.render.resolution_x=960
scene.render.resolution_y=960
scene.render.filepath=str(base/'vault-city-angle.png')
bpy.ops.render.render(write_still=True)

