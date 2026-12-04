from pathlib import Path
import bpy
from mathutils import Vector

base=Path(__file__).resolve().parent
source=(base/'finish-weathering.py').read_text()
exec(source.split("stone=bpy.data.materials")[0])

for name in ('Belfry cap slate','Quieter sunlit nave slate'):
    mat=bpy.data.materials[name]
    tree,shader,color=output(mat)
    tree.links.new(multiply(tree,color,(0.64,0.63,0.57,1),0.8),shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value=0.81
    shader.inputs['Specular IOR Level'].default_value=0.13
    # Also use the quieter slate on the opposite nave slope. The warm key sets its highlights.
roof=bpy.data.objects['Nave and choir roof']
for poly in roof.data.polygons:
    if poly.normal.z > 0.34 and abs(poly.normal.x)>0.3:
        poly.material_index=1
crossing=bpy.data.objects['Cross gables']
crossing.data.materials.append(bpy.data.materials['Quieter sunlit nave slate'])
for poly in crossing.data.polygons:
    if poly.normal.z > 0.34:
        poly.material_index=1
tree,shader,color=output(bpy.data.materials['Lit west gable slate'])
tree.links.new(color,shader.inputs['Emission Color'])
shader.inputs['Emission Strength'].default_value=0.18

tower=bpy.data.materials['West tower warm and cool ashlar']
brick=next(n for n in tower.node_tree.nodes if n.type=='TEX_BRICK')
brick.inputs['Brick Width'].default_value=1.11
brick.inputs['Row Height'].default_value=0.58
brick.inputs['Color1'].default_value=(1.42,1.19,0.91,1)
brick.inputs['Color2'].default_value=(0.57,0.70,0.83,1)
runoff(tower,(5.82,7.08,10.37,12.6),0.89)

belfry=bpy.data.materials['Carved limestone'].copy()
belfry.name='Rain-streaked belfry limestone'
runoff(belfry,(13.12,15.35,16.54,17.19,17.49),1.0)
for obj in bpy.data.objects:
    if obj.type in ('MESH','CURVE') and obj.data.materials:
        if obj.name.startswith(('Belfry open arch','Belfry jamb','Tower projecting cornice')):
            obj.data.materials[0]=belfry
        elif obj.name.startswith('Tower corner pier'):
            obj.data.materials[0]=tower

for name in ('Rain-worn flying buttress','Rain-streaked belfry limestone','Carved limestone'):
    tree= bpy.data.materials[name].node_tree
    ao=next(n for n in tree.nodes if n.type=='AMBIENT_OCCLUSION')
    ao.inputs['Distance'].default_value=0.95
    dirt=next(link.to_node for link in tree.links if link.from_node==ao)
    dirt.color_ramp.elements[0].color=(0.21,0.24,0.25,1)
buttress=bpy.data.materials['Rain-worn flying buttress']
runoff(buttress,(7.8,8.5,9.28,10.08,10.87,11.48),0.63)

# Apply a narrow gray-green tint to the ridge and the meeting of the crossing roofs.
ridge=bpy.data.materials['Muted gray-green ridge patina']
tree,shader,color=output(ridge)
tree.links.new(multiply(tree,color,(0.91,1.13,1.04,1),0.61),shader.inputs['Base Color'])
for name in ('Crossing slate and spire-foot oxidation','Quieter sunlit nave slate','Charcoal slate with faint runoff patina'):
    tree,shader,color=output(bpy.data.materials[name])
    position,axes=xyz(tree)
    coordinate=tree.nodes.new('ShaderNodeVectorMath')
    coordinate.operation='DISTANCE'
    coordinate.inputs[1].default_value=(0,13,16.65)
    tree.links.new(position,coordinate.inputs[0])
    fade=tree.nodes.new('ShaderNodeMapRange')
    fade.inputs['From Min'].default_value=0.8
    fade.inputs['From Max'].default_value=5.5
    tree.links.new(coordinate.outputs['Value'],fade.inputs[0])
    tone=ramp(tree,fade.outputs[0],[(0,(1.13,1.22,1.17,1)),(1,(1,1,1,1))])
    tree.links.new(multiply(tree,color,tone,0.61),shader.inputs['Base Color'])

key=bpy.data.objects['Warm directional key'].data
key.color=(1.0,0.81,0.66)
fill=bpy.data.objects['Cool upper sky'].data
fill.color=(0.42,0.63,1.0)
fill.energy*=1.16
tree,shader,color=output(bpy.data.materials['Pale dusk studio sweep'])
position,axes=xyz(tree)
fade=tree.nodes.new('ShaderNodeMapRange')
fade.inputs['From Min'].default_value=-22
fade.inputs['From Max'].default_value=10
tree.links.new(axes['X'],fade.inputs[0])
cool=ramp(tree,fade.outputs[0],[(0,(0.74,0.88,1.06,1)),(1,(1,1,1,1))])
tone=multiply(tree,color,cool,0.85)
tree.links.new(tone,shader.inputs['Base Color'])
tree.links.new(tone,shader.inputs['Emission Color'])

scene=bpy.context.scene
scene.render.filepath=str(base/'sanctum-city-candidate.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'sanctum-city-candidate.blend'))
render('sanctum-city-candidate.png')
bpy.data.objects['Ground'].visible_camera=False
scene.render.film_transparent=True
scene.render.image_settings.color_mode='RGBA'
scene.render.resolution_x=scene.render.resolution_y=1536
scene.render.filepath=str(base/'sanctum-city-candidate-alpha.png')
bpy.ops.render.render(write_still=True)

