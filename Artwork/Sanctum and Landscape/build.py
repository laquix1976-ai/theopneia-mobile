import bpy
from math import sin, cos, pi
from mathutils import Vector
from pathlib import Path

base = Path(__file__).resolve().parent
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def material(name, color, roughness):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    shader = m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = roughness
    return m

def limestone(name, dark, light):
    m = material(name, light, 0.86)
    n, l = m.node_tree.nodes, m.node_tree.links
    shader = n.get('Principled BSDF')
    coord = n.new('ShaderNodeTexCoord')
    noise = n.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 2.1
    noise.inputs['Detail'].default_value = 4
    l.new(coord.outputs['Object'], noise.inputs['Vector'])
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].color = (*light, 1)
    l.new(noise.outputs['Fac'], ramp.inputs[0])
    grain = n.new('ShaderNodeTexImage')
    grain.image = bpy.data.images.load(str(base.parent / 'courtyard-material-study' / 'limestone.png'), check_existing=True)
    grain.projection = 'BOX'
    grain.projection_blend = 0.2
    scale = n.new('ShaderNodeVectorMath')
    scale.operation = 'SCALE'
    scale.inputs['Scale'].default_value = 0.37
    l.new(coord.outputs['Object'], scale.inputs[0])
    l.new(scale.outputs[0], grain.inputs['Vector'])
    mix = n.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.44
    l.new(ramp.outputs[0], mix.inputs[1])
    l.new(grain.outputs['Color'], mix.inputs[2])
    geometry = n.new('ShaderNodeNewGeometry')
    streak_scale = n.new('ShaderNodeVectorMath')
    streak_scale.operation = 'MULTIPLY'
    streak_scale.inputs[1].default_value = (2.8, 2.0, 0.52)
    l.new(geometry.outputs['Position'], streak_scale.inputs[0])
    streaks = n.new('ShaderNodeTexNoise')
    streaks.inputs['Scale'].default_value = 0.75
    streaks.inputs['Detail'].default_value = 4
    l.new(streak_scale.outputs[0], streaks.inputs['Vector'])
    weather = n.new('ShaderNodeValToRGB')
    weather.color_ramp.elements[0].position = 0.24
    weather.color_ramp.elements[0].color = (0.43, 0.39, 0.32, 1)
    weather.color_ramp.elements[1].position = 0.64
    weather.color_ramp.elements[1].color = (1, 1, 1, 1)
    l.new(streaks.outputs['Fac'], weather.inputs[0])
    stained = n.new('ShaderNodeMixRGB')
    stained.blend_type = 'MULTIPLY'
    stained.inputs[0].default_value = 0.72
    l.new(mix.outputs[0], stained.inputs[1])
    l.new(weather.outputs[0], stained.inputs[2])
    l.new(stained.outputs[0], shader.inputs['Base Color'])
    bump = n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.29
    bump.inputs['Distance'].default_value = 0.043
    l.new(noise.outputs['Fac'], bump.inputs['Height'])
    l.new(bump.outputs[0], shader.inputs['Normal'])
    return m

stone = limestone('Weathered Theopneia limestone', (0.17,0.14,0.10), (0.54,0.47,0.36))
trim = limestone('Carved limestone', (0.24,0.19,0.13), (0.62,0.54,0.42))
wood = material('Dark oak', (0.055,0.026,0.013), 0.8)
iron = material('Wrought iron', (0.043,0.035,0.026), 0.4)
glass = material('Blue slate stained glass', (0.035,0.09,0.12), 0.33)
amber = material('Amber stained glass', (0.2,0.088,0.027), 0.35)
mortar = material('Deep joints', (0.14,0.12,0.09), 0.93)

def finish(obj, mat, bevel):
    if mat:
        obj.data.materials.append(mat)
    if bevel:
        b = obj.modifiers.new('Worn edges', 'BEVEL')
        b.width = bevel
        b.segments = 3
        obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
    return obj

def prism(name, loop, front, back, mat=None, bevel=0):
    count = len(loop)
    verts = [(x, y, z) for y in (front, back) for x, z in loop]
    faces = [tuple(range(count)), tuple(reversed(range(count, 2*count)))]
    faces += [(i, count+i, count+(i+1)%count, (i+1)%count) for i in range(count)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return finish(obj, mat, bevel)

def block(name, x, y, z, w, d, h, mat, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x,y,z))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = (w,d,h)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, mat, bevel)

def cut(obj, cutter):
    mod = obj.modifiers.new('Through-opening', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)

def arch(radius, spring, steps=16):
    # Intersecting circular arcs meet above the centerline.
    right = [(-radius + 2*radius*cos(pi*i/(3*steps)),
              spring + 2*radius*sin(pi*i/(3*steps))) for i in range(steps+1)]
    return right + [(-x,z) for x,z in reversed(right[:-1])]

def arch_hole(radius, spring, low):
    return [(-radius, low), (radius, low)] + arch(radius, spring)

def circle(radius, z, segments=100):
    return [(radius*cos(2*pi*i/segments), z+radius*sin(2*pi*i/segments)) for i in range(segments)]

def course(name, inner, outer, front, back, mat, every, gap=0.08):
    for start in range(0, len(inner)-1, every):
        end = min(start+every, len(inner)-1)
        def trim(points):
            left = points[start]
            right = points[end]
            before = points[start+1]
            after = points[end-1]
            return [tuple(a+(b-a)*gap for a,b in zip(left,before)),
                    *points[start+1:end],
                    tuple(a+(b-a)*gap for a,b in zip(right,after))]
        prism(name, trim(outer) + list(reversed(trim(inner))), front, back, mat, 0.008)

def tube(name, points, radius, mat, cyclic=True):
    data = bpy.data.curves.new(name,'CURVE')
    data.dimensions = '3D'
    data.bevel_depth = radius
    data.bevel_resolution = 3
    spline = data.splines.new('POLY')
    spline.points.add(len(points)-1)
    for p, co in zip(spline.points, points):
        p.co = (*co,1)
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

rose_z = 8.25
openings = [
    prism('Portal cutter', arch_hole(2.0, 2.6, -0.4), -2, 2),
    prism('Rose cutter', circle(1.79, rose_z), -2, 2)
]
for row in range(21):
    for column in range(-4,5):
        x = (column + 0.5*(row%2))*1.52
        z = 0.57*row + 0.26
        obj = block('Setback ashlar',x,0.38,z,1.503,1.48,0.552,stone,0)
        if abs(x) < 2.82 and (z < 6.40 or abs(z-rose_z) < 2.12):
            for opening in openings:
                cut(obj, opening)
        finish(obj, None, 0.012)
for item in openings:
    bpy.data.objects.remove(item, do_unlink=True)

for i, radius in enumerate((1.05,1.26,1.48,1.69,1.89)):
    y = 0.70-i*0.335
    width = 0.195
    course('Pointed arch voussoir',arch(radius,2.6),arch(radius+width,2.6),y,y+0.38,trim,2)
    for side in (-1,1):
        for step in range(6):
            block('Jamb course',side*(radius+width/2),y+0.16,0.215+step*0.433,width,0.365,0.423,trim,0.014)
        block('Springer',side*(radius+width/2),y+0.16,2.54,width+0.065,0.40,0.17,stone)
    tube('Inset arch bead',[(x,y-0.02,z) for x,z in arch(radius+0.055,2.6,32)],0.034,trim,False)
prism('Recessed oak doors',arch_hole(1.01,2.6,0.05),0.97,1.1,wood,0.018)
for i in range(-4,5):
    block('Oak plank seam',i*0.22,0.963,1.29,0.014,0.01,2.45,iron,0)
for z in (0.66,1.94):
    for side in (-1,1):
        block('Iron hinge strap',side*0.52,0.93,z,0.73,0.05,0.105,iron)
for i in range(4):
    block('Worn entry step',0,-1.26+i*0.29,-0.36+i*0.1,5.28-i*0.18,0.89,0.12,trim)

for i, radius in enumerate((1.26,1.47,1.68)):
    inner = circle(radius,rose_z)
    outer = circle(radius+0.19,rose_z)
    course('Rose window stone reveal',inner+inner[:1],outer+outer[:1],0.44-i*0.25,0.75,trim,5)
    tube('Rose window molding',[(x,0.39-i*0.25,z) for x,z in outer],0.035,trim)
for radius in (0.24,0.64,1.20):
    tube('Recessed tracery ring',[(x,0.52,z) for x,z in circle(radius,rose_z)],0.045,trim)
prism('Stained glass behind tracery',circle(1.24,rose_z),0.77,0.80,glass)
for i in range(12):
    angle = 2*pi*i/12
    petal = []
    panel = []
    for j in range(60):
        a = 2*pi*j/60
        radial = 0.75 + 0.408*cos(a)
        tangent = 0.183*sin(a)*(0.70+0.30*abs(cos(a)))
        x = radial*cos(angle)-tangent*sin(angle)
        z = rose_z+radial*sin(angle)+tangent*cos(angle)
        petal.append((x,0.51,z))
        panel.append((x,z))
    tube('Carved petal',petal,0.043,trim)
    if i%3 == 0:
        prism('Amber glass petal',panel,0.74,0.755,amber)
for side in (-1,1):
    for row in range(14):
        block('Facade pier course',side*4.58,-0.39,0.81*row+0.40,0.95,0.97,0.791,stone)
    block('Pier base',side*4.58,-0.43,0.15,1.36,1.44,0.35,trim)
for z in (6.53,10.48):
    block('Stone drip course',0,-0.40,z,10.24,0.44,0.115,trim)
    block('Under-course',0,-0.30,z-0.1,10.24,0.29,0.068,stone)
block('Courtyard base',0,-2,-0.49,23,17,0.14,mortar)
for side in (-1,1):
    block('Facade foundation',side*4.46,0.28,-0.215,6.82,1.78,0.42,stone)
for row in range(5):
    for column in range(-5,6):
        block('Worn flagstone',(column+0.5*(row%2))*1.08,-1.64-row*0.79,-0.391,1.054,0.766,0.072,stone,0.007)

def aim(obj,target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def light(name, location, target, color, power, size):
    data = bpy.data.lights.new(name,'AREA')
    data.color, data.energy, data.size = color,power,size
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    aim(obj,target)

light('Warm raking light',(-7,-4.2,10.5),(0,0,5),(1.0,0.85,0.66),2250,3.0)
light('Cool skylight',(6,-4,12),(0,0,6),(0.68,0.81,1.0),450,7)
scene = bpy.context.scene
scene.world.use_nodes = True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value = (0.30,0.35,0.44,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value = 0.25
bpy.ops.object.camera_add(location=(7.0,-19.2,8.0))
camera = bpy.context.object
aim(camera,(0,-0.1,5.28))
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 12.5
scene.camera = camera
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 20
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.render.resolution_x = 860
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.filepath = str(base / 'sanctum-facade-weathered.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(base / 'sanctum-facade-weathered.blend'))
bpy.ops.render.render(write_still=True)
camera.location = (10.5,-17.0,10.3)
aim(camera,(0,0,5.1))
scene.render.filepath = str(base / 'sanctum-facade-weathered-angle.png')
bpy.ops.render.render(write_still=True)

