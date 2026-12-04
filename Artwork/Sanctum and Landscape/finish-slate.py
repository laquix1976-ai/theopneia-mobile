from pathlib import Path
from mathutils import Vector
import bpy

base=Path(__file__).resolve().parent
exec((base/'finish-dusk.py').read_text().split("stone = bpy.data.materials")[0])

roof=bpy.data.materials['Charcoal slate with faint runoff patina']
tree=roof.node_tree
shader=tree.nodes.get('Principled BSDF')
noise=next(node for node in tree.nodes if node.type=='TEX_NOISE')
base_color=ramp(tree,noise.outputs['Fac'],[(0.20,(0.037,0.044,0.048,1)),
    (0.54,(0.067,0.076,0.080,1)),(0.73,(0.097,0.112,0.105,1)),
    (0.87,(0.139,0.149,0.143,1))])
position=tree.nodes.new('ShaderNodeNewGeometry').outputs['Position']
grid=tree.nodes.new('ShaderNodeVectorMath')
grid.operation='MULTIPLY'
grid.inputs[1].default_value=(2.1,2.1,5.0)
tree.links.new(position,grid.inputs[0])
chips=tree.nodes.new('ShaderNodeTexVoronoi')
tree.links.new(grid.outputs[0],chips.inputs['Vector'])
chips.inputs['Scale'].default_value=1
split=tree.nodes.new('ShaderNodeSeparateColor')
tree.links.new(chips.outputs['Color'],split.inputs[0])
variation=ramp(tree,split.outputs[0],[(0,(0.62,0.67,0.73,1)),(1,(1.21,1.19,1.14,1))])
tree.links.new(multiply(tree,base_color,variation,0.52),shader.inputs['Base Color'])
shader.inputs['Roughness'].default_value=0.62
shader.inputs['Specular IOR Level'].default_value=0.39

for name,strength in [('Weathered Theopneia limestone',0.83),('Carved limestone',0.38),('Weathered buttress coping',0.38)]:
    tree=bpy.data.materials[name].node_tree
    random=next(node for node in tree.nodes if node.type=='OBJECT_INFO')
    tone=next(link.to_node for link in tree.links if link.from_node==random)
    for point,color in zip(tone.color_ramp.elements,[(0.46,0.54,0.63,1),
        (0.77,0.82,0.88,1),(1.04,0.94,0.79,1),(1.41,1.12,0.73,1)]):
        point.color=color
    mix=next(link.to_node for link in tree.links if link.from_node==tone)
    mix.inputs[0].default_value=strength
    ao=next(node for node in tree.nodes if node.type=='AMBIENT_OCCLUSION')
    ao.inputs['Distance'].default_value=0.88
    dirt=next(link.to_node for link in tree.links if link.from_node==ao)
    dirt.color_ramp.elements[0].color=(0.38,0.32,0.24,1)

stone=bpy.data.materials['Weathered Theopneia limestone']
flags=stone.copy()
flags.name='Varied worn flagstone'
tree=flags.node_tree
shader=tree.nodes.get('Principled BSDF')
color=shader.inputs['Base Color'].links[0].from_socket
info=tree.nodes.new('ShaderNodeObjectInfo')
tones=ramp(tree,info.outputs['Random'],[(0,(0.56,0.54,0.53,1)),(1,(1.22,1.17,1.04,1))])
tree.links.new(multiply(tree,color,tones,0.76),shader.inputs['Base Color'])
for obj in bpy.data.objects:
    if obj.name.startswith('Worn flagstone'):
        obj.data.materials[0]=flags

red=bpy.data.materials['Amber stained glass'].copy()
red.name='Garnet rose petals'
shader=red.node_tree.nodes.get('Principled BSDF')
shader.inputs['Base Color'].default_value=(0.30,0.021,0.031,1)
shader.inputs['Emission Color'].default_value=(0.30,0.021,0.031,1)
shader.inputs['Emission Strength'].default_value=0.45
for i,obj in enumerate(sorted((o for o in bpy.data.objects if o.name.startswith('Amber glass petal')),key=lambda o:o.name)):
    if i%2:
        obj.data.materials[0]=red

tree=bpy.data.materials['Pale dusk studio sweep'].node_tree
shader=tree.nodes.get('Principled BSDF')
source=shader.inputs['Base Color'].links[0].from_socket
position=next(n for n in tree.nodes if n.type=='NEW_GEOMETRY').outputs['Position']
distance=tree.nodes.new('ShaderNodeVectorMath')
distance.operation='DISTANCE'
distance.inputs[1].default_value=(0,3,-0.65)
tree.links.new(position,distance.inputs[0])
falloff=tree.nodes.new('ShaderNodeMapRange')
falloff.inputs['From Min'].default_value=17
falloff.inputs['From Max'].default_value=94
tree.links.new(distance.outputs['Value'],falloff.inputs[0])
edge=ramp(tree,falloff.outputs[0],[(0,(0.96,0.96,0.97,1)),(1,(0.48,0.63,0.78,1))])
color=multiply(tree,source,edge,0.70)
tree.links.new(color,shader.inputs['Base Color'])
tree.links.new(color,shader.inputs['Emission Color'])

def aim(obj,point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()

old=(base/'finish-dusk.py').read_text()
exec('def grayscale'+old.split('def grayscale',1)[1].split("render('sanctum-dusk.png')")[0])
scene.render.filepath=str(base/'sanctum-slate.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'sanctum-slate.blend'))
render('sanctum-slate.png')
camera=scene.camera
camera.location=(34,-34,45)
aim(camera,(0,8,10.2))
camera.data.ortho_scale=45
scene.render.resolution_percentage=80
render('sanctum-slate-overhead.png')

