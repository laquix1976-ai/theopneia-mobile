from pathlib import Path
from mathutils import Vector
from math import sin,pi
import ast
import bpy

base=Path(__file__).resolve().parent
exec((base/'finish-weathering.py').read_text().split("stone=bpy.data.materials")[0])
source=(base/'build-vault.py').read_text()
exec(source[source.index('def reuse'):source.index("reuse('build.py'")])
reuse('build.py',{'finish','prism','aim'})
reuse('build-full.py',{'block'})
scene=bpy.context.scene

tower=bpy.data.materials['Sanctum tower ashlar with deeper runoff']
runoff(tower,(0.92,5.77,7.1,10.48,12.61,17.11),0.72)
tree,shader,color=output(tower)
pos,axis=xyz(tree)
low=tree.nodes.new('ShaderNodeMapRange')
low.inputs['From Min'].default_value=0
low.inputs['From Max'].default_value=3.1
tree.links.new(axis['Z'],low.inputs[0])
tones=ramp(tree,low.outputs[0],[(0,(0.59,0.61,0.57,1)),(1,(1,1,1,1))])
tree.links.new(multiply(tree,color,tones,0.42),shader.inputs['Base Color'])

tree,shader,color=output(bpy.data.materials['Lit west gable slate'])
lift=multiply(tree,color,(1.22,1.24,1.19,1),0.70)
tree.links.new(lift,shader.inputs['Base Color'])
tree.links.new(lift,shader.inputs['Emission Color'])
shader.inputs['Emission Strength'].default_value=0.50
fill=bpy.data.objects['Cool upper sky'].data
fill.color=(0.38,0.61,1.0)
fill.energy*=1.09

def breakup(tree,position,frequency):
    node=tree.nodes.new('ShaderNodeTexNoise')
    node.inputs['Scale'].default_value=frequency
    node.inputs['Detail'].default_value=4
    tree.links.new(position,node.inputs['Vector'])
    return node.outputs['Fac']

grass=[bpy.data.materials['Clumped roof turf'],*bpy.data.objects['Clumped Treasury grasses'].data.materials]
for mat in grass:
    tree,shader,color=output(mat)
    pos,axis=xyz(tree)
    clumps=ramp(tree,breakup(tree,pos,1.1),[(0.26,(0.36,0.41,0.29,1)),
                (0.52,(0.86,0.89,0.79,1)),(0.74,(1.34,1.34,1.17,1))])
    tree.links.new(multiply(tree,color,clumps,0.77),shader.inputs['Base Color'])

def root(obj):
    while obj.parent:
        obj=obj.parent
    return obj.name

oak=bpy.data.materials['Vault warm weathered timber']
lodge_oak=oak.copy()
lodge_oak.name='Lodge warm worn oak'
tree,shader,color=output(lodge_oak)
tree.links.new(multiply(tree,color,(1.26,1.15,1.02,1),0.73),shader.inputs['Base Color'])
for obj in bpy.data.objects:
    if obj.type in ('MESH','CURVE') and root(obj)=='Woodwarden Lodge':
        for i,mat in enumerate(obj.data.materials):
            if mat==oak:
                obj.data.materials[i]=lodge_oak

for name in ('Muted gray-brown foundation','Transept coursed limestone',
             'West tower warm and cool ashlar','Lodge warm worn oak'):
    tree,shader,color=output(bpy.data.materials[name])
    pos,axis=xyz(tree)
    ao=tree.nodes.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value=0.56
    muck=ramp(tree,ao.outputs['AO'],[(0.12,(0.38,0.43,0.28,1)),(0.89,(1,1,1,1))])
    tree.links.new(multiply(tree,color,muck,0.47),shader.inputs['Base Color'])

tree,shader,color=output(bpy.data.materials['Muted gray-brown foundation'])
pos,axis=xyz(tree)
stains=ramp(tree,breakup(tree,pos,1.7),[(0.26,(0.50,0.52,0.44,1)),(0.64,(1.08,1.05,0.99,1))])
color=multiply(tree,color,stains,0.50)
cracks=tree.nodes.new('ShaderNodeTexVoronoi')
cracks.feature='DISTANCE_TO_EDGE'
cracks.inputs['Scale'].default_value=2.2
tree.links.new(pos,cracks.inputs['Vector'])
pits=ramp(tree,cracks.outputs['Distance'],[(0.001,(0.20,0.22,0.19,1)),(0.019,(1,1,1,1))])
color=multiply(tree,color,pits,0.19)
tree.links.new(color,shader.inputs['Base Color'])
bump=tree.nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value=0.22
bump.inputs['Distance'].default_value=0.031
tree.links.new(pits,bump.inputs['Height'])
tree.links.new(bump.outputs[0],shader.inputs['Normal'])

iron=bpy.data.materials['Wrought iron']
amber=bpy.data.materials['Quiet district lantern amber']
for name,x,y,z,target,power in (
    ('Treasury of Refuge',-2.0,-1.37,1.82,(-1.58,-0.96,0.8),27),
    ('Woodwarden Lodge',1.39,0.33,3.02,(0.35,0.88,0.76),41)):
    parent=bpy.data.objects[name]
    block('District lantern glow',x,y,z,0.16,0.16,0.25,amber,0.018).parent=parent
    for delta in (-0.15,0.15):
        block('District lantern cap',x,y,z+delta,0.23,0.23,0.052,iron,0.015).parent=parent
    data=bpy.data.lights.new(name+' secondary review light','AREA')
    data.energy=power
    data.color=(1.0,0.54,0.26)
    data.size=0.68
    light=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(light)
    light.parent=parent
    light.location=(x,y-0.12,z)
    aim(light,target)

bpy.ops.wm.save_as_mainfile(filepath=str(base/'starter-buildings-lanterns.blend'))

