from pathlib import Path
from random import Random
from math import atan2, hypot

base = Path(__file__).resolve().parent
source = (base / 'build.py').read_text()
exec(source.split("light('Warm raking light'")[0])

def block(name, x, y, z, w, d, h, mat, bevel=0.02):
    loop = [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
    obj = prism(name,loop,-d/2,d/2,mat,bevel)
    obj.location = (x,y,z)
    return obj

slate = limestone('Weathered blue-green slate', (0.025,0.055,0.061), (0.115,0.205,0.217))
lead = material('Lead roof ridges', (0.11,0.16,0.17), 0.62)
bronze = material('Aged bronze finials', (0.24,0.16,0.061), 0.48)
soil = material('Muted courtyard ground', (0.14,0.15,0.12), 0.92)

# Reuse the facade's molds in the cross walls and nave elevations.
def arch_insert(name, x, y, z, r, spring, yaw=0, depth=0.25, door=False):
    existing = set(bpy.data.objects)
    for i, radius in enumerate((r, r+0.14)):
        face = -i*0.15
        course(name+' arch stones', arch(radius,spring), arch(radius+0.13,spring),
               face, depth, trim, 4)
        for side in (-1,1):
            block(name+' mullion pier',side*(radius+0.0675),face+0.07,spring/2,
                  0.13,0.23,spring,trim,0.013)
    prism(name+' recessed panel', arch_hole(r,spring,0),0.17,0.21,wood if door else glass,0.008)
    if not door:
        block(name+' center mullion',0,0.09,(spring+r*0.85)/2,0.075,0.08,spring+r*0.85,trim,0.006)
        for side in (-1,1):
            tube(name+' upper tracery',[(side*(0.32*r + 0.22*r*cos(a*pi/18)),0.08,
                 spring+0.40*r+0.24*r*sin(a*pi/18)) for a in range(36)],0.032,trim)
    block(name+' sill',0,-0.05,-0.07,2*r+0.7,0.54,0.16,trim)
    transform_new(existing, x,y,z,yaw)

def transform_new(existing, x,y,z,yaw):
    root=bpy.data.objects.new('Placed architectural detail',None)
    bpy.context.collection.objects.link(root)
    for obj in set(bpy.data.objects)-existing-{root}:
        obj.parent=root
    root.location=(x,y,z)
    root.rotation_euler.z=yaw

def roof(name,x,y,z,w,length,rise,yaw=0):
    existing=set(bpy.data.objects)
    prism(name,[(-w/2,0),(w/2,0),(0,rise)],-length/2,length/2,slate,0.04)
    for side in (-1,1):
        for i in range(1,14):
            fraction=i/14
            xx=side*w/2*(1-fraction)
            zz=rise*fraction
            tube('Raised slate course',[(xx,-length/2,zz+0.017),(xx,length/2,zz+0.017)],0.024,lead,False)
        block('Roof cornice',side*w/2,0,-0.035,0.20,length+0.18,0.16,trim)
    tube('Lead ridge',[(0,-length/2,rise),(0,length/2,rise)],0.084,lead,False)
    transform_new(existing,x,y,z,yaw)

def pinnacle(name,x,y,z,w,h):
    block(name+' base',x,y,z+0.13,w,w,0.26,trim)
    block(name+' shaft',x,y,z+h*0.38,w*0.64,w*0.64,h*0.62,stone)
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=w*0.57,radius2=0.035,depth=h*0.59,
                                    location=(x,y,z+h*0.76),rotation=(0,0,pi/4))
    bpy.context.object.name=name
    finish(bpy.context.object,trim,0.012)

def cross(x,y,z,h):
    block('Bronze cross upright',x,y,z+h*0.5,0.075,0.075,h,bronze,0.01)
    block('Bronze cross arms',x,y,z+h*0.63,h*0.52,0.067,0.075,bronze,0.008)

# Remove the close-up slab and lay a foundation under the full footprint.
bpy.data.objects.remove(bpy.data.objects['Courtyard base'],do_unlink=True)
block('Foundation',0,9,-0.52,17.0,32.0,0.25,stone,0.06)
block('Ground',0,9,-0.72,200,200,0.14,soil,0)
block('Central nave',0,11.5,6.4,8.65,20.2,12.85,stone,0.14)
block('Choir east wall',0,20.8,6.2,8.9,3.4,12.4,stone)
roof('Nave and choir roof',0,10.9,13.0,9.15,24.3,3.8)
for side in (-1,1):
    block('Side aisle',side*5.72,10.0,2.66,3.47,22.8,5.35,stone,0.10)
    roof('Aisle slate roof',side*5.68,10,5.38,3.52,22.9,1.58)
    for bay in range(6):
        y=2.65+3.42*bay
        if bay==3:
            continue
        arch_insert('Aisle lancet',side*7.70,y,0.89,0.56,2.02,side*pi/2)
        arch_insert('Clerestory lancet',side*4.57,y,8.4,0.69,2.02,side*pi/2)
        block('Buttress pier',side*7.62,y+1.29,3.45,0.87,0.89,6.9,stone,0.045)
        pinnacle('Aisle pinnacle',side*7.62,y+1.29,6.9,0.76,1.7)
        path=[(side*(7.63-3.22*t/28),y+1.29,7.37+3.75*(t/28)**1.52) for t in range(29)]
        flying = [(x,z+0.30) for x,_,z in path] + [(x,z-0.32) for x,_,z in reversed(path)]
        if side==-1:
            flying.reverse()
        prism('Flying buttress stone arch',flying,y+1.02,y+1.56,stone,0.045)
        tube('Flying buttress coping',[(x,yy,z+0.32) for x,yy,z in path],0.095,trim,False)

# North and south transepts terminate in buttressed gables.
block('Transept',0,13.0,6.47,18.4,5.1,12.95,stone,0.10)
roof('Cross gables',0,13,13.00,5.6,18.72,3.29,pi/2)
for side in (-1,1):
    arch_insert('Transept tall window',side*9.43,13.0,5.0,1.37,3.4,side*pi/2)
    arch_insert('Transept door',side*9.43,13.0,0.12,0.85,2.0,side*pi/2,door=True)
    for y in (10.67,15.33):
        block('Transept edge pier',side*9.10,y,6.25,0.87,0.79,12.5,stone,0.055)
        pinnacle('Transept pinnacle',side*9.10,y,12.53,0.75,2.0)

# Pair of open west belfries with low blue-green roofs.
for side in (-1,1):
    x=side*5.15
    block('Tower core',x,1.44,6.3,4.20,4.42,12.6,stone,0.08)
    for y in (-0.72,3.54):
        for dx in (-1.76,1.76):
            block('Tower corner pier',x+dx,y,8.2,0.74,0.74,16.4,trim,0.05)
    for z in (5.83,10.38,12.0,17.14,17.48):
        block('Tower projecting cornice',x,1.45,z,4.63,4.8,0.19,trim,0.033)
    for dx in (-1.15,1.15):
        # These open arch rings have actual space behind them and share corner piers.
        for yaw,px,py in ((0,x+dx,-0.75),(pi,x-dx,3.62),
                           (pi/2,x+2.07,1.44+dx),(-pi/2,x-2.07,1.44-dx)):
            existing=set(bpy.data.objects)
            spring=2.69
            course('Belfry open arch',arch(0.85,spring),arch(1.08,spring),-0.16,0.44,trim,4)
            for sx in (-1,1):
                block('Belfry jamb',sx*0.985,0.12,spring/2,0.24,0.52,spring,trim)
            transform_new(existing,px,py,12.64,yaw)
    for dx in (-1,1):
        arch_insert('West tower lancet',x+dx*0.83,-1.01,7.0,0.53,2.08)
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=3.22,radius2=0.02,depth=2.1,
                                     location=(x,1.45,18.56),rotation=(0,0,pi/4))
    finish(bpy.context.object,slate,0.023)
    for dy in (-1.94,1.94):
        for dx in (-1.92,1.92):
            pinnacle('Tower corner finial',x+dx,1.44+dy,17.5,0.46,1.30)
    cross(x,1.45,19.62,0.86)
    arch_insert('West side portal',x,-1.66,0.17,1.09,2.15,door=True)

# High crossing spire.
for i,(radius,depth,z) in enumerate(((1.30,1.70,16.8),(0.99,2.80,18.95),(0.76,1.1,20.82))):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=radius,depth=depth,location=(0,13,z))
    finish(bpy.context.object,stone if i!=2 else trim,0.042)
for i in range(8):
    a=i*pi/4
    pinnacle('Crossing shaft rib',cos(a)*0.88,13+sin(a)*0.88,18.06,0.33,3.47)
bpy.ops.mesh.primitive_cone_add(vertices=8,radius1=0.84,radius2=0.025,depth=6.2,location=(0,13,24.25))
finish(bpy.context.object,slate,0.012)
cross(0,13,27.35,1.28)
arch_insert('East choir window',0,22.75,5.1,1.24,3.95,pi)
for side in (-1,1):
    for y in (18.8,22.15):
        pinnacle('Choir roof finial',side*4.33,y,12.95,0.61,1.58)

# Reframe the full asset in two orthographic views.
light('Warm directional key',(-23,-14,31),(0,7,8),(1.0,0.83,0.65),16000,9.0)
light('Cool upper sky',(12,-4,37),(0,9,8),(0.73,0.83,1.0),7600,22)
scene=bpy.context.scene
scene.world.use_nodes=True
background=scene.world.node_tree.nodes.get('Background')
background.inputs[0].default_value=(0.34,0.42,0.49,1)
background.inputs[1].default_value=0.38
bpy.ops.object.camera_add(location=(35,-39,29))
camera=bpy.context.object
aim(camera,(0,8.0,11.25))
camera.data.type='ORTHO'
camera.data.ortho_scale=43
scene.camera=camera
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=18
scene.cycles.use_denoising=True
scene.view_settings.view_transform='AgX'
scene.render.resolution_x=1080
scene.render.resolution_y=1080
scene.render.resolution_percentage=100
scene.render.filepath=str(base/'sanctum-full.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(base/'sanctum-full.blend'))
bpy.ops.render.render(write_still=True)
camera.location=(34,-34,45)
aim(camera,(0,8.0,10.2))
camera.data.ortho_scale=45
scene.render.resolution_percentage=67
scene.render.filepath=str(base/'sanctum-full-overhead.png')
bpy.ops.render.render(write_still=True)

