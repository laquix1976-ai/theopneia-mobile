from pathlib import Path
from math import cos, sin, pi
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def material(name, rgb):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    return mat

oak = material('Dark oak', (.22,.105,.045))
planks = [material('Oak board '+str(i), (v, v*.55, v*.28)) for i,v in enumerate((.3,.35,.27,.32))]
iron = material('Hammered iron', (.13,.125,.11))
bark = material('Timber bark', (.24,.14,.075))
grain = material('Cut end grain', (.59,.38,.19))

def finish(obj, name, mat):
    obj.name = name
    obj.data.materials.append(mat)
    return obj

def box(name, size, pos, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bevel = obj.modifiers.new('Worn edges','BEVEL')
    bevel.width = .018
    bevel.segments = 2
    return finish(obj,name,mat)

def rod(name, a, b, radius, mat, vertices=12):
    a,b = Vector(a),Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=(b-a).length,location=(a+b)/2)
    obj = bpy.context.object
    obj.rotation_mode='QUATERNION'
    obj.rotation_quaternion=(b-a).to_track_quat('Z','Y')
    return finish(obj,name,mat)

for i in range(5):
    box('Floor board',(1.95,.207,.11),(0,(i-2)*.21,.65),planks[i%4])
for side in (-1,1):
    for tier in range(2):
        box('Side rail',(1.96,.085,.16),(0,side*.57,.78+tier*.19),planks[(tier+side)%4])
    for x in (-.82,.03,.82):
        box('Side post',(.095,.105,.54),(x,side*.62,.79),oak)
    tongue=box('Draft shaft',(1.36,.105,.10),(1.38,side*.38,.56),oak)
    tongue.rotation_euler.z=-side*.105
for x in (-.96,.96):
    box('End board',(.085,1.18,.22),(x,0,.85),planks[0])
rod('Axle',(-.24,-.79,.47),(-.24,.79,.47),.095,iron)
for side in (-1,1):
    y=side*.72
    x,z=-.24,.47
    for i in range(10):
        a,b=2*pi*i/10,2*pi*(i+1)/10
        rod('Wheel rim',(x+.42*cos(a),y,z+.42*sin(a)),(x+.42*cos(b),y,z+.42*sin(b)),.042,iron)
    for i in range(8):
        a=2*pi*i/8
        rod('Oak spoke',(x,y,z),(x+.40*cos(a),y,z+.40*sin(a)),.027,oak)
    rod('Wheel hub',(x,y-.10,z),(x,y+.10,z),.105,oak)
for i,(y,z) in enumerate(((-.31,.80),(-.10,.80),(.11,.80),(.32,.80),(-.21,.99),(0,.99),(.21,.99),(-.10,1.17),(.11,1.17))):
    start,end=-.87+.035*(i%3),.77-.03*(i%4)
    rod('Gathered timber',(start,y,z),(end,y,z),.102,bark)
    rod('Exposed cut end',(start-.007,y,z),(start+.005,y,z),.086,grain)
    rod('Exposed cut end',(end-.005,y,z),(end+.007,y,z),.086,grain)
for x in (-.57,.51):
    for side in (-1,1):
        rod('Cargo rope',(x,side*.49,.94),(x,side*.20,1.25),.013,iron)
    rod('Cargo rope',(x,-.20,1.25),(x,.20,1.25),.013,iron)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(root/'gathering-cart.glb'),export_format='GLB',use_selection=True)
bpy.ops.object.select_all(action='DESELECT')

scene.render.engine='CYCLES'
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=320
scene.render.resolution_y=320
scene.render.resolution_percentage=100
scene.render.film_transparent=True
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
world=bpy.data.worlds.new('Ambient daylight')
world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.67,.76,.85,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.55
scene.world=world

def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

bpy.ops.object.light_add(type='AREA', location=(-3,-4,7))
light=bpy.context.object
light.data.energy=670
light.data.shape='DISK'
light.data.size=4
light.data.color=(1,.88,.68)
aim(light,(0,0,0))
bpy.ops.object.camera_add()
camera=bpy.context.object
camera.data.type='ORTHO'
camera.data.ortho_scale=3.8
scene.camera=camera
center=Vector((.29,0,.62))
directions=('south','southwest','west','northwest','north','northeast','east','southeast')
for index,name in enumerate(directions):
    angle=-pi/2-index*pi/4
    camera.location=center+Vector((5*cos(angle),5*sin(angle),3.4))
    aim(camera,center)
    if index==0:
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'gathering-cart.blend'))
    scene.render.filepath=str(root/'frames'/(name+'.png'))
    bpy.ops.render.render(write_still=True)
