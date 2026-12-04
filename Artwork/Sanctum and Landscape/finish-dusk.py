from pathlib import Path
import bpy
import math
import numpy as np
from mathutils import Vector
from random import Random

base = Path(__file__).resolve().parent
scene = bpy.context.scene

def multiply(tree, source, color, strength):
    node = tree.nodes.new('ShaderNodeMixRGB')
    node.blend_type = 'MULTIPLY'
    node.inputs[0].default_value = strength
    tree.links.new(source, node.inputs[1])
    if isinstance(color, tuple):
        node.inputs[2].default_value = color
    else:
        tree.links.new(color, node.inputs[2])
    return node.outputs[0]

def ramp(tree, source, values):
    node = tree.nodes.new('ShaderNodeValToRGB')
    strip = node.color_ramp
    for i, (position, color) in enumerate(values):
        point = strip.elements[i] if i < 2 else strip.elements.new(position)
        point.position = position
        point.color = color
    tree.links.new(source, node.inputs[0])
    return node.outputs['Color']

def finish_stone(material, block_variation):
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    color = shader.inputs['Base Color'].links[0].from_socket
    info = tree.nodes.new('ShaderNodeObjectInfo')
    tones = ramp(tree, info.outputs['Random'], [
        (0.0, (0.52,0.61,0.70,1)),
        (0.33, (0.79,0.83,0.85,1)),
        (0.68, (1.00,0.96,0.87,1)),
        (1.0, (1.35,1.17,0.87,1))])
    color = multiply(tree, color, tones, block_variation)
    cavity = tree.nodes.new('ShaderNodeAmbientOcclusion')
    cavity.inputs['Distance'].default_value = 0.65
    dirt = ramp(tree, cavity.outputs['AO'], [
        (0.10,(0.49,0.40,0.30,1)), (0.90,(1,1,1,1))])
    color = multiply(tree, color, dirt, 0.68)

    pos = tree.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    xyz = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(pos, xyz.inputs[0])
    damp_height = tree.nodes.new('ShaderNodeMapRange')
    damp_height.clamp = True
    damp_height.inputs['From Min'].default_value = 0.0
    damp_height.inputs['From Max'].default_value = 2.1
    tree.links.new(xyz.outputs['Z'], damp_height.inputs[0])
    damp = ramp(tree, damp_height.outputs[0], [
        (0,(0.54,0.51,0.44,1)), (1,(1,1,1,1))])
    tree.links.new(multiply(tree, color, damp, 0.68), shader.inputs['Base Color'])

stone = bpy.data.materials['Weathered Theopneia limestone']
trim = bpy.data.materials['Carved limestone']
coping = trim.copy()
coping.name = 'Weathered buttress coping'
finish_stone(stone, 0.63)
finish_stone(trim, 0.31)
finish_stone(coping, 0.22)
tree = coping.node_tree
shader = tree.nodes.get('Principled BSDF')
color = shader.inputs['Base Color'].links[0].from_socket
tree.links.new(multiply(tree,color,(0.55,0.52,0.43,1),0.62),shader.inputs['Base Color'])
for obj in bpy.data.objects:
    if obj.name.startswith('Flying buttress coping'):
        obj.data.materials[0] = coping

slate = bpy.data.materials['Weathered blue-green slate']
slate.name = 'Charcoal slate with faint runoff patina'
tree = slate.node_tree
noise = next(n for n in tree.nodes if n.type=='TEX_NOISE')
color = ramp(tree, noise.outputs['Fac'], [
    (0.19,(0.017,0.021,0.023,1)),
    (0.60,(0.041,0.048,0.052,1)),
    (0.78,(0.062,0.078,0.069,1))])
shader = tree.nodes.get('Principled BSDF')
tree.links.new(color,shader.inputs['Base Color'])
shader.inputs['Roughness'].default_value = 0.83
bpy.data.materials['Lead roof ridges'].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (0.036,0.044,0.047,1)

glass = bpy.data.materials['Blue slate stained glass']
rose = glass.copy()
rose.name = 'Rich rose window blue glass'
amber = bpy.data.materials['Amber stained glass']
for mat, color, intensity in ((rose,(0.013,0.082,0.22),0.38),(amber,(0.37,0.11,0.022),0.32)):
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color,1)
    shader.inputs['Emission Color'].default_value = (*color,1)
    shader.inputs['Emission Strength'].default_value = intensity
bpy.data.objects['Stained glass behind tracery'].data.materials[0] = rose

# Small color variations are shader-driven, keeping the stone mullions as geometry.
tree = glass.node_tree
shader = tree.nodes.get('Principled BSDF')
coord = tree.nodes.new('ShaderNodeTexCoord')
scales = tree.nodes.new('ShaderNodeVectorMath')
scales.operation = 'MULTIPLY'
scales.inputs[1].default_value = (6,6,4)
tree.links.new(coord.outputs['Generated'],scales.inputs[0])
cells = tree.nodes.new('ShaderNodeTexVoronoi')
cells.inputs['Scale'].default_value = 1.0
tree.links.new(scales.outputs[0],cells.inputs['Vector'])
sep=tree.nodes.new('ShaderNodeSeparateColor')
tree.links.new(cells.outputs['Color'],sep.inputs[0])
stained = ramp(tree, sep.outputs[0], [
    (0.00,(0.009,0.025,0.073,1)),(0.43,(0.016,0.061,0.132,1)),
    (0.81,(0.027,0.088,0.146,1)),(0.91,(0.042,0.052,0.095,1)),
    (0.95,(0.16,0.034,0.024,1)),(1.0,(0.29,0.11,0.023,1))])
tree.links.new(stained,shader.inputs['Base Color'])
tree.links.new(stained,shader.inputs['Emission Color'])
shader.inputs['Emission Strength'].default_value = 0.12

def aim(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()

for x,y,energy in ((0,0.31,21),(-5.15,-1.91,9),(5.15,-1.91,9)):
    data = bpy.data.lights.new('Subtle amber portal spill','AREA')
    data.color = (1.0,0.48,0.20)
    data.energy = energy
    data.size = 0.95
    light = bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(light)
    light.location = (x,y,2.32)
    aim(light,(x,y+0.55,0.24))

key = bpy.data.objects['Warm directional key']
key.data.color = (1.0,0.77,0.54)
key.data.energy = 17500
key.data.size = 4.0
fill = bpy.data.objects['Cool upper sky']
fill.data.color = (0.64,0.78,1.0)
fill.data.energy = 6200
background = scene.world.node_tree.nodes.get('Background')
background.inputs[0].default_value = (0.39,0.49,0.65,1)
background.inputs[1].default_value = 0.32

# A pale dusk studio sweep, with a broad gradient underneath the cast shadow.
ground = bpy.data.objects['Ground']
ground.scale.x *= 4
ground.scale.y *= 4
mat = ground.data.materials[0]
mat.name = 'Pale dusk studio sweep'
tree = mat.node_tree
shader = tree.nodes.get('Principled BSDF')
pos = tree.nodes.new('ShaderNodeNewGeometry').outputs['Position']
split = tree.nodes.new('ShaderNodeSeparateXYZ')
tree.links.new(pos,split.inputs[0])
fade = tree.nodes.new('ShaderNodeMapRange')
fade.clamp = True
fade.inputs['From Min'].default_value = -34
fade.inputs['From Max'].default_value = 72
tree.links.new(split.outputs['Y'],fade.inputs[0])
sweep = ramp(tree,fade.outputs[0],[
    (0.0,(0.49,0.35,0.27,1)),
    (1.0,(0.67,0.53,0.48,1))])
tree.links.new(sweep,shader.inputs['Base Color'])
tree.links.new(sweep,shader.inputs['Emission Color'])
shader.inputs['Emission Strength'].default_value = 0.13

scene.cycles.samples = 22
scene.render.filepath = str(base/'sanctum-dusk.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'sanctum-dusk.blend'))

def grayscale(path):
    # Convert the displayed sRGB render to linear luminance before encoding again.
    image = bpy.data.images.load(str(path),check_existing=False)
    width,height = image.size
    rgba = np.empty(width*height*4, dtype=np.float32)
    image.pixels.foreach_get(rgba)
    pix = rgba.reshape(-1,4)
    srgb = pix[:,:3]
    linear = np.where(srgb<=0.04045,srgb/12.92,((srgb+0.055)/1.055)**2.4)
    lum = linear @ np.array([0.2126,0.7152,0.0722],dtype=np.float32)
    gray = np.where(lum<=0.0031308,lum*12.92,1.055*np.maximum(lum,0)**(1/2.4)-0.055)
    pix[:,:3] = gray[:,None]
    image.pixels.foreach_set(rgba)
    image.filepath_raw = str(path.with_stem(path.stem+'-grayscale'))
    image.file_format = 'PNG'
    image.save()
    bpy.data.images.remove(image)

def render(name):
    path=base/name
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    grayscale(path)

render('sanctum-dusk.png')
camera=scene.camera
camera.location=(34,-34,45)
aim(camera,(0,8.0,10.2))
camera.data.ortho_scale=45
scene.render.resolution_percentage=80
render('sanctum-dusk-overhead.png')

