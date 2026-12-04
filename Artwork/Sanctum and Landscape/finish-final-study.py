from pathlib import Path
from mathutils import Vector
import bpy

base=Path(__file__).resolve().parent
weather=(base/'finish-weathering.py').read_text()
exec(weather.split("stone=bpy.data.materials")[0])

def tint(mat,name,rgb_array,factor):
    copy=mat.copy()
    copy.name=name
    tree,shader,source=output(copy)
    color=multiply(tree,source,(*rgb_array,1),factor)
    tree.links.new(color,shader.inputs['Base Color'])
    return copy

slate=bpy.data.materials['Charcoal slate with faint runoff patina']
cap=tint(slate,'Belfry cap slate',(0.68,0.70,0.70),0.78)
nave=tint(slate,'Quieter sunlit nave slate',(0.69,0.71,0.72),0.71)
gable=tint(slate,'Lit west gable slate',(1.42,1.41,1.34),0.72)
for obj in bpy.data.objects:
    if obj.type=='MESH' and obj.data.materials and obj.data.materials[0]==slate:
        if obj.name.startswith('Cone') and 18 < obj.location.z < 19:
            obj.data.materials[0]=cap

roof=bpy.data.objects['Nave and choir roof']
roof.data.materials.append(nave)
roof.data.materials.append(gable)
# The west triangle is the front-facing end of the nave roof.
for poly in roof.data.polygons:
    if poly.normal.y < -0.90:
        poly.material_index=2
    elif poly.normal.x < -0.30 and poly.normal.z > 0.30:
        poly.material_index=1

stone=bpy.data.materials['Weathered Theopneia limestone']
trim=bpy.data.materials['Carved limestone']
runoff(stone,(0.9,5.83,7.04,8.37,10.43,12.0,12.63,17.13),0.78)
runoff(trim,(5.83,7.04,10.40,12.63,17.13),0.56)

tower=stone.copy()
tower.name='West tower warm and cool ashlar'
tree,shader,color=output(tower)
_,axes=xyz(tree)
horizontal=tree.nodes.new('ShaderNodeCombineXYZ')
tree.links.new(axes['X'],horizontal.inputs['X'])
tree.links.new(axes['Z'],horizontal.inputs['Y'])
brick=tree.nodes.new('ShaderNodeTexBrick')
tree.links.new(horizontal.outputs[0],brick.inputs['Vector'])
for prop,value in {'Scale':1,'Brick Width':0.83,'Row Height':0.47,
                   'Mortar Size':0.012,'Mortar Smooth':0.008,
                   'Color1':(1.24,1.09,0.87,1),'Color2':(0.69,0.78,0.88,1),
                   'Mortar':(0.53,0.48,0.43,1)}.items():
    brick.inputs[prop].default_value=value
tree.links.new(multiply(tree,color,brick.outputs['Color'],0.59),shader.inputs['Base Color'])
for obj in bpy.data.objects:
    if obj.name.startswith('Tower core'):
        obj.data.materials[0]=tower

coping=bpy.data.materials['Weathered buttress coping']
runoff(coping,(7.8,8.5,9.28,10.08,10.87),0.54)
buttress=tint(stone,'Rain-worn flying buttress',(0.59,0.62,0.61),0.51)
for obj in bpy.data.objects:
    if obj.name.startswith('Flying buttress stone arch'):
        obj.data.materials[0]=buttress

ridge=bpy.data.materials['Lead roof ridges'].copy()
ridge.name='Muted gray-green ridge patina'
shader=ridge.node_tree.nodes.get('Principled BSDF')
noise=ridge.node_tree.nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=4
color=ramp(ridge.node_tree,noise.outputs['Fac'],[(0.20,(0.034,0.043,0.044,1)),(0.79,(0.070,0.091,0.083,1))])
ridge.node_tree.links.new(color,shader.inputs['Base Color'])
for obj in bpy.data.objects:
    if obj.name.startswith('Lead ridge'):
        obj.data.materials[0]=ridge
spire=tint(slate,'Crossing slate and spire-foot oxidation',(1.03,1.12,1.02),0.45)
tree,shader,color=output(spire)
_,axes=xyz(tree)
fade=tree.nodes.new('ShaderNodeMapRange')
fade.inputs['From Min'].default_value=21.0
fade.inputs['From Max'].default_value=23.2
tree.links.new(axes['Z'],fade.inputs[0])
patina=ramp(tree,fade.outputs[0],[(0,(0.96,1.28,1.15,1)),(1,(1,1,1,1))])
tree.links.new(multiply(tree,color,patina,0.58),shader.inputs['Base Color'])
for obj in bpy.data.objects:
    if obj.type=='MESH' and obj.name.startswith('Cone') and 24 < obj.location.z < 25:
        obj.data.materials[0]=spire

flags=bpy.data.materials['Varied worn flagstone'].node_tree
for node in flags.nodes:
    if node.type=='MIX_RGB' and node.blend_type=='MULTIPLY' and abs(node.inputs[0].default_value-0.76)<0.001:
        node.inputs[0].default_value=0.32

ground=bpy.data.materials['Pale dusk studio sweep'].node_tree.nodes.get('Principled BSDF')
ground.inputs['Emission Strength'].default_value=0.071
fill=bpy.data.objects['Cool upper sky'].data
fill.color=(0.46,0.67,1.0)
fill.energy*=1.08

scene=bpy.context.scene
scene.render.filepath=str(base/'sanctum-final-study.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'sanctum-final-study.blend'))
render('sanctum-final-study.png')
bpy.data.objects['Ground'].visible_camera=False
scene.render.film_transparent=True
scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_x=scene.render.resolution_y=1536
scene.render.filepath=str(base/'sanctum-final-study-alpha.png')
bpy.ops.render.render(write_still=True)

