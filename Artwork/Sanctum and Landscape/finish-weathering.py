from pathlib import Path
from mathutils import Vector
import bpy

base=Path(__file__).resolve().parent
old=(base/'finish-dusk.py').read_text()
exec(old.split("stone = bpy.data.materials")[0])
exec('def grayscale'+old.split('def grayscale',1)[1].split("render('sanctum-dusk.png')")[0])

def math_node(tree, operation, a, b):
    n=tree.nodes.new('ShaderNodeMath')
    n.operation=operation
    for socket, value in zip(n.inputs,(a,b)):
        if isinstance(value,(int,float)):
            socket.default_value=value
        else:
            tree.links.new(value,socket)
    return n.outputs[0]

def xyz(tree):
    pos=tree.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    node=tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(pos,node.inputs[0])
    return pos,node.outputs

def output(mat):
    tree=mat.node_tree
    shader=tree.nodes.get('Principled BSDF')
    return tree,shader,shader.inputs['Base Color'].links[0].from_socket

def runoff(material, heights, strength):
    tree,shader,color=output(material)
    position,axes=xyz(tree)
    band=0
    for top in heights:
        down=math_node(tree,'SUBTRACT',top,axes['Z'])
        below=math_node(tree,'GREATER_THAN',down,0)
        near=math_node(tree,'MAXIMUM',math_node(tree,'SUBTRACT',1,math_node(tree,'MULTIPLY',down,1.28)),0)
        band=math_node(tree,'MAXIMUM',band,math_node(tree,'MULTIPLY',below,near))
    scale=tree.nodes.new('ShaderNodeVectorMath')
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(3.7,3.7,0.35)
    tree.links.new(position,scale.inputs[0])
    streak=tree.nodes.new('ShaderNodeTexNoise')
    streak.inputs['Scale'].default_value=1.5
    streak.inputs['Detail'].default_value=3
    tree.links.new(scale.outputs[0],streak.inputs['Vector'])
    interrupted=math_node(tree,'MULTIPLY',band,streak.outputs['Fac'])
    shades=ramp(tree,interrupted,[(0,(1,1,1,1)),(0.58,(0.50,0.45,0.39,1))])
    tree.links.new(multiply(tree,color,shades,strength),shader.inputs['Base Color'])

stone=bpy.data.materials['Weathered Theopneia limestone']
trim=bpy.data.materials['Carved limestone']
runoff(stone,(0.83,5.81,6.52,8.4,10.46,12.0,17.43),0.49)
runoff(trim,(0.82,6.52,10.46,17.43),0.38)
for m in (stone,trim):
    tree=m.node_tree
    ao=next(n for n in tree.nodes if n.type=='AMBIENT_OCCLUSION')
    relevant=next(l.to_node for l in tree.links if l.from_node==ao)
    relevant.color_ramp.elements[0].color=(0.29,0.28,0.27,1)

transept=stone.copy()
transept.name='Transept coursed limestone'
tree,shader,color=output(transept)
position,axes=xyz(tree)
coord=tree.nodes.new('ShaderNodeCombineXYZ')
tree.links.new(axes['Y'],coord.inputs['X'])
tree.links.new(axes['Z'],coord.inputs['Y'])
brick=tree.nodes.new('ShaderNodeTexBrick')
tree.links.new(coord.outputs[0],brick.inputs['Vector'])
brick.inputs['Scale'].default_value=1
brick.inputs['Brick Width'].default_value=1.47
brick.inputs['Row Height'].default_value=0.55
brick.inputs['Mortar Size'].default_value=0.012
brick.inputs['Mortar Smooth'].default_value=0.009
brick.inputs['Color1'].default_value=(1.13,1.05,0.89,1)
brick.inputs['Color2'].default_value=(0.67,0.75,0.86,1)
brick.inputs['Mortar'].default_value=(0.40,0.37,0.33,1)
tree.links.new(multiply(tree,color,brick.outputs['Color'],0.61),shader.inputs['Base Color'])
bpy.data.objects['Transept'].data.materials[0]=transept

flags=bpy.data.materials['Varied worn flagstone']
tree,shader,color=output(flags)
hue=tree.nodes.new('ShaderNodeHueSaturation')
tree.links.new(color,hue.inputs['Color'])
hue.inputs['Saturation'].default_value=0.48
hue.inputs['Value'].default_value=0.83
tree.links.new(hue.outputs[0],shader.inputs['Base Color'])

roof=bpy.data.materials['Charcoal slate with faint runoff patina']
tree,shader,color=output(roof)
position,axes=xyz(tree)
noise=tree.nodes.new('ShaderNodeTexNoise')
scale=tree.nodes.new('ShaderNodeVectorMath')
scale.operation='MULTIPLY'
scale.inputs[1].default_value=(1.6,0.53,0.65)
tree.links.new(position,scale.inputs[0])
tree.links.new(scale.outputs[0],noise.inputs['Vector'])
patina=ramp(tree,noise.outputs['Fac'],[(0.38,(0.96,0.98,0.99,1)),
    (0.74,(1.07,1.20,1.13,1)),(0.85,(1.27,1.33,1.27,1))])
tree.links.new(multiply(tree,color,patina,0.36),shader.inputs['Base Color'])

# The raised ridges and buttress coping have a quieter blue-gray finish.
for name in ('Lead roof ridges','Weathered buttress coping'):
    mat=bpy.data.materials[name]
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    if not bsdf.inputs['Base Color'].is_linked:
        bsdf.inputs['Base Color'].default_value=(0.042,0.051,0.049,1)

fill=bpy.data.objects['Cool upper sky'].data
fill.color=(0.55,0.73,1.0)
fill.energy*=1.12
tree,shader,color=output(bpy.data.materials['Pale dusk studio sweep'])
position,axes=xyz(tree)
foreground=tree.nodes.new('ShaderNodeMapRange')
foreground.inputs['From Min'].default_value=-40
foreground.inputs['From Max'].default_value=8
tree.links.new(axes['Y'],foreground.inputs['Value'])
cool=ramp(tree,foreground.outputs[0],[(0,(0.72,0.83,0.99,1)),(1,(1,1,1,1))])
bg=multiply(tree,color,cool,0.72)
tree.links.new(bg,shader.inputs['Base Color'])
tree.links.new(bg,shader.inputs['Emission Color'])

scene=bpy.context.scene
camera=scene.camera
camera.location=(34,-34,45)
camera.rotation_euler=(Vector((0,8,10.2))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.ortho_scale=45
scene.render.resolution_x=scene.render.resolution_y=1080
scene.render.resolution_percentage=100
scene.cycles.samples=20
scene.render.filepath=str(base/'sanctum-weathering.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'sanctum-weathering.blend'))
render('sanctum-weathering.png')

# Transparent proof at the very same camera angle for placement and fringe review.
ground=bpy.data.objects['Ground']
ground.visible_camera=False
scene.render.film_transparent=True
scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_x=scene.render.resolution_y=1536
scene.render.filepath=str(base/'sanctum-weathering-alpha.png')
bpy.ops.render.render(write_still=True)

