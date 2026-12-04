from pathlib import Path
from random import Random
import ast
import bpy

base=Path(__file__).resolve().parent
exec((base/'finish-weathering.py').read_text().split("stone=bpy.data.materials")[0])
source=(base/'build-vault.py').read_text()
exec(source[source.index('def reuse'):source.index("reuse('build.py'")])
reuse('build.py',{'finish','prism','material'})
reuse('build-full.py',{'block'})
rng=Random(193)
scene=bpy.context.scene

# The belfry and lower tower have separate materials and both need deeper runoff.
for name,heights,amount in (
    ('Sanctum tower ashlar with deeper runoff',(0.68,2.79,5.86,7.13,10.44,12.61,17.13),0.94),
    ('Rain-streaked belfry limestone',(13.18,15.6,16.57,17.20,17.49),0.93)):
    mat=bpy.data.materials[name]
    runoff(mat,heights,amount)
    tree,shader,color=output(mat)
    pos,axes=xyz(tree)
    scale=tree.nodes.new('ShaderNodeVectorMath')
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(1.25,1.35,0.17)
    tree.links.new(pos,scale.inputs[0])
    streak=tree.nodes.new('ShaderNodeTexNoise')
    streak.inputs['Scale'].default_value=1.7
    tree.links.new(scale.outputs[0],streak.inputs[0])
    tones=ramp(tree,streak.outputs['Fac'],[(0.30,(0.47,0.48,0.43,1)),
                (0.67,(1,1,1,1))])
    tree.links.new(multiply(tree,color,tones,0.55),shader.inputs['Base Color'])
cap=bpy.data.materials['Belfry cap slate']
tree,shader,color=output(cap)
tree.links.new(multiply(tree,color,(0.75,0.73,0.65,1),0.68),shader.inputs['Base Color'])
shader.inputs['Specular IOR Level'].default_value=0.045
fill=bpy.data.objects['Cool upper sky'].data
fill.color=(0.34,0.58,1.0)
fill.energy*=1.075

# Break up coverage itself, not just the color assigned to individual blades.
turf=bpy.data.objects['Clumped Treasury grasses']
mesh=turf.data
vertices=[tuple(v.co) for v in mesh.vertices]
faces=[]
indices=[]
for p in mesh.polygons:
    x,y,z=vertices[p.vertices[0]]
    patch=(x-2.45)**2+(y-0.85)**2<0.95 or (x+2.63)**2+(y-4.9)**2<0.72
    if patch and rng.random()<0.71:
        continue
    faces.append(tuple(p.vertices))
    indices.append(3 if ((x+0.33)**2+(y-2.8)**2<1.4 or (x-1.63)**2+(y-4.5)**2<0.63) else p.material_index)
new=bpy.data.meshes.new('Grass with irregular dry gaps')
new.from_pydata(vertices,[],faces)
for mat in mesh.materials:
    new.materials.append(mat)
for p,i in zip(new.polygons,indices):
    p.material_index=i
turf.data=new

ground=bpy.data.materials['Clumped roof turf']
tree,shader,color=output(ground)
normal=tree.nodes.new('ShaderNodeTexCoord')
separate=tree.nodes.new('ShaderNodeSeparateXYZ')
tree.links.new(normal.outputs['Generated'],separate.inputs[0])
left=math_node(tree,'MINIMUM',separate.outputs['X'],math_node(tree,'SUBTRACT',1,separate.outputs['X']))
front=math_node(tree,'MINIMUM',separate.outputs['Y'],math_node(tree,'SUBTRACT',1,separate.outputs['Y']))
edge=math_node(tree,'MINIMUM',left,front)
dry=ramp(tree,edge,[(0.01,(1.68,1.42,0.84,1)),(0.20,(1,1,1,1))])
tree.links.new(multiply(tree,color,dry,0.74),shader.inputs['Base Color'])

# Local stains use the footprint of each building, plus noise to break the edge.
def plate_material(name):
    mat=bpy.data.materials['Muted gray-brown foundation'].copy()
    mat.name=name
    return mat
def patch(mat,offset,size,color,strength):
    tree,shader,source=output(mat)
    co=tree.nodes.new('ShaderNodeTexCoord')
    transform=tree.nodes.new('ShaderNodeVectorMath')
    transform.operation='SUBTRACT'
    transform.inputs[1].default_value=offset
    tree.links.new(co.outputs['Object'],transform.inputs[0])
    scale=tree.nodes.new('ShaderNodeVectorMath')
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=size
    tree.links.new(transform.outputs[0],scale.inputs[0])
    length=tree.nodes.new('ShaderNodeVectorMath')
    length.operation='LENGTH'
    tree.links.new(scale.outputs[0],length.inputs[0])
    noise=tree.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=5.7
    tree.links.new(co.outputs['Object'],noise.inputs['Vector'])
    boundary=math_node(tree,'ADD',length.outputs['Value'],math_node(tree,'MULTIPLY',noise.outputs['Fac'],0.38))
    tones=ramp(tree,boundary,[(0.30,(*color,1)),(0.95,(1,1,1,1))])
    tree.links.new(multiply(tree,source,tones,strength),shader.inputs['Base Color'])
treasury=plate_material('Treasury plate with damp contact line')
patch(treasury,(0,0,0),(0.23,0.23,0.1),(0.46,0.49,0.33),0.80)
bpy.data.objects['Treasury foundation'].data.materials[0]=treasury
lodge=plate_material('Mill plate with dark work tracks')
patch(lodge,(0,-2.1,0),(0.47,0.25,0.1),(0.36,0.32,0.26),0.84)
for x in (-2.92,2.92,4.84):
    patch(lodge,(x,-0.25,0),(1.8,0.24,0.1),(0.37,0.40,0.28),0.73)
bpy.data.objects['Mill hardstand'].data.materials[0]=lodge
oak=bpy.data.materials['Lodge warm worn oak']
tree,shader,color=output(oak)
tree.links.new(multiply(tree,color,(1.21,1.08,0.94,1),0.62),shader.inputs['Base Color'])

chips=(material('Warm log shavings',(0.28,0.174,0.084),0.9),
       material('Dust-darkened wood chips',(0.12,0.083,0.041),0.95))
root=bpy.data.objects['Woodwarden Lodge']
for i in range(134):
    x=rng.gauss(0.24,1.04)
    y=rng.uniform(-2.37,2.5)
    if abs(x)>2.53:
        continue
    chip=block('Scattered mill shavings',x,y,-0.38+rng.uniform(0.002,0.017),
               rng.uniform(0.035,0.108),rng.uniform(0.04,0.20),0.016,chips[i%2],0.003)
    chip.rotation_euler.z=rng.uniform(0,6.283)
    chip.parent=root

lamp=bpy.data.lights['Treasury of Refuge secondary review light']
lamp.energy=17
lamp.size=0.95
amber=bpy.data.materials['Quiet district lantern amber'].copy()
amber.name='Low Treasury amber'
shader=amber.node_tree.nodes.get('Principled BSDF')
shader.inputs['Emission Strength'].default_value=0.28
shader.inputs['Emission Color'].default_value=(0.62,0.22,0.056,1)
for obj in bpy.data.objects:
    if obj.name.startswith('District lantern glow') and obj.parent==bpy.data.objects['Treasury of Refuge']:
        obj.data.materials[0]=amber
bpy.ops.wm.save_as_mainfile(filepath=str(base/'starter-buildings-weathered.blend'))

