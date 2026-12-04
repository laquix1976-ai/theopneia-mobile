from pathlib import Path
from math import sin,cos,pi,tau,sqrt
from random import Random
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import ast
import bpy
import numpy as np

base=Path(__file__).resolve().parent
source=(base/'build-vault.py').read_text()
exec(source[source.index('def reuse'):source.index("reuse('build.py'")])
reuse('build.py',{'material'})
dusk=(base/'finish-dusk.py').read_text()
exec(dusk[dusk.index('def multiply'):dusk.index('def finish_stone')])
exec('def grayscale'+dusk.split('def grayscale',1)[1].split('def render',1)[0])
scene=bpy.context.scene
trees=bpy.data.collections['Separate scenery | trees']
for obj in list(trees.objects):
    bpy.data.objects.remove(obj,do_unlink=True)
terrain=bpy.data.objects['Stepped Living Waters meadow']
bvh=BVHTree.FromPolygons([v.co for v in terrain.data.vertices],[tuple(p.vertices) for p in terrain.data.polygons])
rng=Random(5791)

def leaf_material(name,shadow,light,scale):
    mat=material(name,light,0.86)
    tree=mat.node_tree
    n,l=tree.nodes,tree.links
    shader=n.get('Principled BSDF')
    coord=n.new('ShaderNodeTexCoord')
    patch=n.new('ShaderNodeTexNoise')
    patch.inputs['Scale'].default_value=scale
    patch.inputs['Detail'].default_value=3.4
    patch.inputs['Roughness'].default_value=0.73
    l.new(coord.outputs['Object'],patch.inputs['Vector'])
    color=ramp(tree,patch.outputs['Fac'],[(0.25,(*shadow,1)),(0.74,(*light,1))])
    geo=n.new('ShaderNodeNewGeometry')
    ax=n.new('ShaderNodeSeparateXYZ')
    l.new(geo.outputs['Normal'],ax.inputs[0])
    sep=n.new('ShaderNodeMapRange')
    sep.inputs['From Min'].default_value=-0.54
    sep.inputs['From Max'].default_value=0.55
    l.new(ax.outputs['Z'],sep.inputs[0])
    tones=ramp(tree,sep.outputs[0],[(0,(0.30,0.36,0.42,1)),(1,(1.17,1.14,0.97,1))])
    color=multiply(tree,color,tones,0.67)
    ao=n.new('ShaderNodeAmbientOcclusion')
    ao.inputs['Distance'].default_value=0.68
    cavity=ramp(tree,ao.outputs['AO'],[(0,(0.43,0.49,0.47,1)),(0.9,(1,1,1,1))])
    l.new(multiply(tree,color,cavity,0.68),shader.inputs['Base Color'])
    fine=n.new('ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value=scale*4
    fine.inputs['Detail'].default_value=2.3
    l.new(coord.outputs['Object'],fine.inputs['Vector'])
    bump=n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=0.38
    bump.inputs['Distance'].default_value=0.045
    l.new(fine.outputs['Fac'],bump.inputs['Height'])
    l.new(bump.outputs['Normal'],shader.inputs['Normal'])
    return mat

mats=[
    leaf_material('Woodland oak leaf clumps',(0.025,0.064,0.014),(0.095,0.170,0.030),6.8),
    leaf_material('Woodland ash leaf clumps',(0.020,0.057,0.019),(0.085,0.130,0.041),7.9),
    leaf_material('Woodland muted autumn',(0.076,0.069,0.010),(0.230,0.159,0.028),7.1),
    leaf_material('Woodland deep spruce',(0.012,0.045,0.033),(0.048,0.111,0.064),11.7),
    leaf_material('Woodland split bark',(0.041,0.027,0.017),(0.111,0.068,0.032),7.2),
]
contact=material('Soft cool root contact',(0.019,0.027,0.018),0.95)
tree=contact.node_tree
n,l=tree.nodes,tree.links
coordinate=n.new('ShaderNodeTexCoord')
distance=n.new('ShaderNodeVectorMath')
distance.operation='DISTANCE'
distance.inputs[1].default_value=(0.5,0.5,0)
l.new(coordinate.outputs['UV'],distance.inputs[0])
alpha=ramp(tree,distance.outputs['Value'],[(0.12,(0.68,0.68,0.68,1)),(0.51,(0,0,0,1))])
l.new(alpha,n.get('Principled BSDF').inputs['Alpha'])

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1)
temp=bpy.context.object
unit=[v.co.copy() for v in temp.data.vertices]
sphere_faces=[tuple(p.vertices) for p in temp.data.polygons]
bpy.data.objects.remove(temp,do_unlink=True)

class Shape:
    def __init__(self):
        self.verts=[]; self.faces=[]; self.materials=[]
    def add(self,verts,faces,mat):
        i=len(self.verts)
        self.verts.extend([tuple(v) for v in verts])
        self.faces.extend([tuple(i+j for j in f) for f in faces])
        self.materials.extend([mat]*len(faces))
    def rings(self,rings,mat):
        # Consistent wending and capped ends. Branches and spruce tiers share this builder.
        count=len(rings[0])
        faces=[tuple(reversed(range(count))),tuple(range((len(rings)-1)*count,len(rings)*count))]
        faces.extend((j*count+i,j*count+(i+1)%count,(j+1)*count+(i+1)%count,(j+1)*count+i)
                     for j in range(len(rings)-1) for i in range(count))
        self.add([v for ring in rings for v in ring],faces,mat)
    def branch(self,points,radii):
        vec=Vector(points[-1])-Vector(points[0])
        a=vec.normalized().cross(Vector((0,1,0))).normalized()
        b=vec.normalized().cross(a).normalized()
        rings=[[Vector(p)+a*(r*cos(i*tau/9))+b*(r*sin(i*tau/9))
                for i in range(9)] for p,r in zip(points,radii)]
        self.rings(rings,4)
    def lobe(self,offset,size,seed,height,mat):
        verts=[]
        for v in unit:
            irregular=(1+0.115*sin(v.x*23+seed)*sin(v.y*19+v.z*29)
                        +0.11*sin(v.z*12+v.y*6+seed))
            verts.append(Vector(offset)+Vector((v.x*size,v.y*size*0.83,v.z*height))*irregular)
        self.add(verts,sphere_faces,mat)

def spot(x,y,r,parent):
    mesh=bpy.data.meshes.new('Terrain-fitted root shading')
    verts=[]
    size=7
    for j in range(size):
        for i in range(size):
            dx=(i/(size-1)-0.5)*2*r
            dy=(j/(size-1)-0.5)*2*r
            point,_,_,_=bvh.ray_cast(Vector((x+dx,y+dy,30)),Vector((0,0,-1)))
            z=(point.z if point else parent.location.z)+0.027
            verts.append((x+dx-parent.location.x,y+dy-parent.location.y,z-parent.location.z))
    faces=[(j*size+i,j*size+i+1,(j+1)*size+i+1,(j+1)*size+i)
           for j in range(size-1) for i in range(size-1)]
    mesh.from_pydata(verts,[],faces)
    uv=mesh.uv_layers.new()
    for loop in mesh.loops:
        j,i=divmod(loop.vertex_index,size)
        uv.data[loop.index].uv=(i/(size-1),j/(size-1))
    mesh.materials.append(contact)
    obj=bpy.data.objects.new('Root contact shadow',mesh)
    trees.objects.link(obj)
    obj.parent=parent
    obj.visible_shadow=False

def grow(x,y,height,species):
    p,_,_,_=bvh.ray_cast(Vector((x,y,30)),Vector((0,0,-1)))
    if not p:return
    f=Shape()
    phase=rng.uniform(0,tau)
    h=height
    tx,ty=rng.uniform(-0.12,0.12)*h,rng.uniform(-0.12,0.12)*h
    pine=species=='Spruce'
    shrub=species=='Understory'
    radius=h*(0.055 if pine else 0.080)
    f.branch([(0,0,-0.075),(0,0,h*0.12),(tx*0.6,ty*0.6,h*0.41),(tx,ty,h*(0.92 if pine else 0.61))],
             [radius*1.6,radius*1.10,radius*0.68,radius*0.34])
    if not shrub:
        for n in range(3):
            angle=phase+n*tau/3
            f.branch([(cos(angle)*radius*2.5,sin(angle)*radius*2.5,-0.015),(0,0,h*0.12)],
                     [radius*0.29,radius*0.51])
    if pine:
        for tier in range(5):
            width=h*(0.20-tier*0.029)*rng.uniform(0.89,1.16)
            level=h*(0.34+tier*0.125)
            rings=[]
            for k,(ratio,dz) in enumerate(((0.56,-0.058),(1.0,0),(0.79,0.033),(0.38,0.17),(0.06,0.285))):
                ring=[]
                for i in range(20):
                    a=phase+i*tau/20+tier*0.37
                    jag=1+0.21*sin(i*2.5+tier)+0.09*cos(i*4)
                    ring.append((tx*tier/5+cos(a)*width*ratio*jag,
                         ty*tier/5+sin(a)*width*ratio*jag,level+h*(dz+(0.016*sin(i*1.7) if k<3 else 0))))
                rings.append(ring)
            f.rings(rings,3)
    else:
        mat={'Oak':0,'Ash':1,'Autumn oak':2,'Understory':1}[species]
        spread=0.24 if species in ('Oak','Autumn oak') else 0.18
        if shrub:spread=0.36
        for k in range(4):
            a=phase+k*tau/4+rng.uniform(-0.37,0.37)
            x1=tx*0.43+cos(a)*h*spread*rng.uniform(0.65,1.22)
            y1=ty*0.43+sin(a)*h*spread*rng.uniform(0.65,1.20)
            z1=h*(rng.uniform(0.49,0.69) if not shrub else 0.36)
            size=h*rng.uniform(0.22,0.32)
            f.branch([(tx*0.4,ty*0.4,h*0.16),(x1*0.51,y1*0.51,z1*0.71),(x1,y1,z1)],
                     [radius*0.56,radius*0.38,radius*0.17])
            f.lobe((x1,y1,z1),size,a,h*rng.uniform(0.17,0.25),mat)
        f.lobe((tx*0.7,ty*0.7,h*(0.77 if not shrub else 0.57)),h*0.274,phase,h*0.23,mat)
    mesh=bpy.data.meshes.new(species+' shaped foliage and tapered trunk')
    mesh.from_pydata(f.verts,[],f.faces)
    for mat in mats: mesh.materials.append(mat)
    for poly,mi in zip(mesh.polygons,f.materials):
        poly.use_smooth=True
        poly.material_index=mi
    obj=bpy.data.objects.new('Grove '+species,mesh)
    trees.objects.link(obj)
    obj.location=p
    obj['scenery_species']=species
    obj['sprite_anchor']='root at local origin'
    spot(x,y,h*(0.43 if pine else 0.52),obj)

# Dense woodland pockets with no trees immediately around the building silhouettes.
groups=((-36,-14.7,6.4,5.7,19),(-23,29.2,10,4.3,23),
        (35.2,23.5,7.4,8.2,22),(36,-23.8,7.1,4.4,19))
accepted=[]
i=0
for cx,cy,rx,ry,n in groups:
    local=[]
    for attempt in range(145):
        if len(local)>=n:break
        a=rng.uniform(0,tau); r=sqrt(rng.random())
        x=cx+r*cos(a)*rx
        y=cy+r*sin(a)*ry
        min_gap=1.63
        if any((x-px)**2+(y-py)**2<min_gap**2 for px,py in local):continue
        local.append((x,y))
        accepted.append((x,y))
        variant='Spruce' if i%3==0 else ('Autumn oak' if i%11==4 and r<0.8 else ('Oak' if i%2 else 'Ash'))
        h=rng.uniform(2.45,4.15) if variant=='Spruce' else rng.uniform(2.23,3.78)
        if r>0.80: h*=rng.uniform(0.58,0.91)
        grow(x,y,h,variant)
        i+=1
for x,y,h,kind in ((-26,-14,1.19,'Understory'),(-24,-17,1.0,'Understory'),(-28,-20,1.7,'Ash'),
                    (-33,-7.5,1.23,'Understory'),(-13,25,1.3,'Understory'),
                    (28,11,1.26,'Understory'),(14,-24,1.12,'Understory'),(28,-24,1.46,'Ash'),
                    (31,-17,1.2,'Understory'),(35,11,1.95,'Spruce')):
    if all((x-a)**2+(y-b)**2>1.3 for a,b in accepted):grow(x,y,h,kind)

scene.render.filepath=str(base/'living-waters-woodland.png')
bpy.ops.wm.save_as_mainfile(filepath=str(base/'living-waters-woodland.blend'))
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-woodland.png')
scene.render.resolution_percentage=25
scene.cycles.samples=15
scene.render.filepath=str(base/'living-waters-woodland-phone.png')
bpy.ops.render.render(write_still=True)
grayscale(base/'living-waters-woodland-phone.png')

