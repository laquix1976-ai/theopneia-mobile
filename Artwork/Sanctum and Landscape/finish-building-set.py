from pathlib import Path
from mathutils import Vector
import bpy
import ast

base=Path(__file__).resolve().parent
weather=(base/'finish-weathering.py').read_text()
exec(weather.split("stone=bpy.data.materials")[0])

# Use the other buildings' actual slate material as the value reference.
slate=bpy.data.materials['Quieter sunlit nave slate']
cap=bpy.data.materials['Belfry cap slate']
tree,shader,color=output(cap)
tree.links.new(multiply(tree,color,(0.72,0.75,0.68,1),0.70),shader.inputs['Base Color'])
shader.inputs['Roughness'].default_value=0.86
shader.inputs['Specular IOR Level'].default_value=0.08
tree,shader,color=output(slate)
shader.inputs['Specular IOR Level'].default_value=0.10

gable=bpy.data.materials['Lit west gable slate']
tree,shader,color=output(gable)
shader.inputs['Emission Strength'].default_value=0.30
tree.links.new(multiply(tree,color,(1.20,1.20,1.14,1),0.55),shader.inputs['Base Color'])

tower=bpy.data.materials['West tower warm and cool ashlar'].copy()
tower.name='Sanctum tower ashlar with deeper runoff'
runoff(tower,(0.9,5.8,7.1,10.42,12.59,13.3,17.14),0.88)
tree,shader,color=output(tower)
tree.links.new(multiply(tree,color,(0.82,0.80,0.75,1),0.62),shader.inputs['Base Color'])
for obj in bpy.data.objects:
    if obj.type in ('MESH','CURVE') and obj.name.startswith(('Tower core','Tower corner pier')):
        obj.data.materials[0]=tower

# All four sit on the same neutral, shallow edge. The original steps stay in place.
def base_material():
    mat=bpy.data.materials['Varied worn flagstone'].copy()
    mat.name='Muted gray-brown foundation'
    tree,shader,color=output(mat)
    neutral=tree.nodes.new('ShaderNodeHueSaturation')
    neutral.inputs['Saturation'].default_value=0.18
    neutral.inputs['Value'].default_value=0.84
    tree.links.new(color,neutral.inputs['Color'])
    tree.links.new(neutral.outputs[0],shader.inputs['Base Color'])
    return mat
common=base_material()
for name in ('Foundation','Vault foundation','Mill hardstand'):
    obj=bpy.data.objects[name]
    obj.data.materials[0]=common
    obj.dimensions.z=0.25
    obj.location.z=-0.52
vault=(base/'build-vault.py').read_text()
exec(vault[vault.index('def reuse'):vault.index("reuse('build.py'")])
reuse('build.py',{'finish','prism'})
reuse('build-full.py',{'block'})
pad=block('Treasury foundation',0,3.0,-0.52,7.75,8.4,0.25,common,0.075)
pad.parent=bpy.data.objects['Treasury of Refuge']
for obj in bpy.data.objects:
    if obj.name.startswith('Treasury retaining wall front'):
        obj.dimensions.z += 0.39
        obj.location.z -= 0.195

turf=bpy.data.materials['Clumped roof turf']
tree,shader,color=output(turf)
tone=next(n for n in tree.nodes if n.type=='VALTORGB')
tone.color_ramp.elements[0].position=0.28
tone.color_ramp.elements[0].color=(0.034,0.043,0.023,1)
tone.color_ramp.elements[1].position=0.70
tone.color_ramp.elements[1].color=(0.138,0.157,0.089,1)
blades=bpy.data.objects['Clumped Treasury grasses']
for mat in blades.data.materials:
    tree=mat.node_tree
    shader=tree.nodes.get('Principled BSDF')
    color=shader.inputs['Base Color'].default_value[:3]
    avg=sum(color)/3
    lighter=tuple(v*0.63+avg*0.37 for v in color)
    pos=tree.nodes.new('ShaderNodeNewGeometry')
    noise=tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=1.30
    tree.links.new(pos.outputs['Position'],noise.inputs['Vector'])
    clumps=ramp(tree,noise.outputs['Fac'],[(0.24,tuple(v*0.35 for v in lighter)+(1,)),(0.66,lighter+(1,))])
    tree.links.new(clumps,shader.inputs['Base Color'])

# Common desaturated oak palette with a distinct dark grade for secured doors.
for name,colors in (
    ('Vault warm weathered timber',((0.046,0.027,0.016,1),(0.133,0.084,0.051,1))),
    ('Dark oak',((0.026,0.016,0.010,1),(0.073,0.048,0.029,1))),
    ('Freshly sawn end grain',((0.16,0.105,0.061,1),(0.24,0.173,0.10,1)))):
    mat=bpy.data.materials[name]
    tree=mat.node_tree
    coord=tree.nodes.new('ShaderNodeTexCoord')
    noise=tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=5.5
    noise.inputs['Detail'].default_value=3
    scale=tree.nodes.new('ShaderNodeVectorMath')
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(3.1,3.1,0.6)
    tree.links.new(coord.outputs['Object'],scale.inputs[0])
    tree.links.new(scale.outputs[0],noise.inputs['Vector'])
    timber=ramp(tree,noise.outputs['Fac'],[(0.27,colors[0]),(0.74,colors[1])])
    tree.links.new(timber,tree.nodes.get('Principled BSDF').inputs['Base Color'])

reuse('build.py',{'material','aim'})
amber=material('Quiet district lantern amber',(0.55,0.22,0.07),0.46)
shader=amber.node_tree.nodes.get('Principled BSDF')
shader.inputs['Emission Color'].default_value=(0.8,0.29,0.082,1)
shader.inputs['Emission Strength'].default_value=0.7
iron=bpy.data.materials['Wrought iron']
scene=bpy.context.scene
for root,location,target,power in (
    ('Vault of Provisions',(2.48,-0.76,2.69),(2.12,-0.47,1.90),23),
    ('Woodwarden Lodge',(2.45,0.4,2.46),(0.68,0.9,0.97),27)):
    parent=bpy.data.objects[root]
    lamp=block('Lantern amber pane',*location,0.14,0.15,0.25,amber,0.012)
    lamp.parent=parent
    for delta in (-0.145,0.145):
        frame=block('Lantern iron cap',location[0],location[1],location[2]+delta,0.22,0.21,0.06,iron,0.02)
        frame.parent=parent
    data=bpy.data.lights.new(root+' warm working light','AREA')
    data.energy=power
    data.color=(1,0.52,0.23)
    data.size=0.66
    light=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(light)
    light.parent=parent
    light.location=location
    aim(light,target)

bpy.ops.wm.save_as_mainfile(filepath=str(base/'starter-buildings-cohesive.blend'))

