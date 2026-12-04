import bpy
import json
import math
import re
import sys
from mathutils import Vector, noise as terrain_noise
from pathlib import Path

root = Path(__file__).resolve().parent
config = json.loads((root / "region-art.json").read_text(encoding="utf-8-sig"))
assert bpy.app.version_string.startswith(config["blender"]), bpy.app.version_string
prototype = root.parent / "Prototype"
out = Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else root / "renders"
out.mkdir(parents=True, exist_ok=True)
region = (prototype / "region.js").read_text(encoding="utf-8")
grid = (prototype / "region-grid.js").read_text(encoding="utf-8")

def course(name):
    path = re.search(r"const " + name + r" = '([^']+)'", region)[1]
    tokens = re.findall(r"[MCSQ]|-?\d+(?:\.\d+)?", path)
    points = []
    previous = None
    while tokens:
        cmd = tokens.pop(0)
        count = {"M":2, "C":6, "S":4, "Q":4}[cmd]
        values = [float(tokens.pop(0)) for _ in range(count)]
        pairs = [Vector(values[i:i+2]) for i in range(0,count,2)]
        if cmd == "M":
            current = pairs[0]
            points.append(current)
            continue
        if cmd == "S":
            pairs.insert(0, 2 * current - previous)
        controls = [current, *pairs]
        steps = max(1, math.ceil(sum((b-a).length for a,b in zip(controls,controls[1:]))/2))
        for i in range(1,steps+1):
            t = i/steps
            degree = len(controls)-1
            points.append(sum((p*math.comb(degree,j)*(1-t)**(degree-j)*t**j
                               for j,p in enumerate(controls)),Vector((0,0))))
        current = pairs[-1]
        previous = pairs[-2]
    return points

main=course("riverCourse")
branch=course("tributaryCourse")
branch=[Vector((x,166+(1140-x)*.16)) for x in range(1206,1140,-2)]+branch
rivers=[]
for index,points in enumerate([main,branch]):
    rivers.append([(point,(5.9 if index==0 else 3.6)*(1+.23*terrain_noise.noise(Vector((i*.025,index,7))))
                    + (1.8 if index==0 else .6)*math.exp(-((point.y-407)/28)**2))
                   for i,point in enumerate(points)])
terrain = [(kind,*map(int,coords.split(","))) for kind,coords in
           re.findall(r"\['(water|mountain)',([\d,]+)\]",grid)]
scars=[(600,600,48)]
scars += [(x,y,30) for x,y in [(385,600),(600,385),(815,600),(600,815)]]
for offset in [-210,0,210]:
    scars += [(600+offset,145,30),(1055,600+offset,30),
              (600+offset,1055,30),(145,600+offset,30)]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
palette=config["palette"]
def material(name,rgb,roughness=.94):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*rgb,1)
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=(*rgb,1)
    bsdf.inputs["Roughness"].default_value=roughness
    return mat

land=material("Heightfield | biome color and ground detail",palette["middle"])
nodes=land.node_tree.nodes
links=land.node_tree.links
shader=nodes.get("Principled BSDF")
base=nodes.new("ShaderNodeVertexColor")
base.layer_name="Biome and scars"
noise=nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value=2.4
links.new(nodes.new("ShaderNodeTexCoord").outputs["Object"],noise.inputs["Vector"])
mix=nodes.new("ShaderNodeMixRGB")
mix.blend_type="MULTIPLY"
mix.inputs[0].default_value=.24
links.new(base.outputs["Color"],mix.inputs[1])
links.new(noise.outputs["Fac"],mix.inputs[2])
links.new(mix.outputs[0],shader.inputs["Base Color"])
bump=nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value=.22
bump.inputs["Distance"].default_value=.13
links.new(noise.outputs["Fac"],bump.inputs["Height"])
links.new(bump.outputs["Normal"],shader.inputs["Normal"])
water=material("River and lakes",palette["water"],.34)

def mesh(name,verts,faces,mat):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    obj=bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    data.materials.append(mat)
    return obj

# The bucket widths bound nearest-point lookup to the channels near a tile.
buckets={}
for points in rivers:
    for (x,y),width in points:
        buckets.setdefault((math.floor(x/16),math.floor(y/16)),[]).append((x,y,width))

def ground(x,y):
    bx,by=int(x)//16,int(y)//16
    near=min((math.hypot(x-px,y-py)-width for ox in (-1,0,1) for oy in (-1,0,1)
              for px,py,width in buckets.get((bx+ox,by+oy),())),default=100)
    wx=x+34*terrain_noise.noise(Vector((x*.006,y*.006,9)))
    wy=y+34*terrain_noise.noise(Vector((x*.006,y*.006,21)))
    broad=terrain_noise.noise(Vector((wx*.005,wy*.005,2)))
    mid=terrain_noise.noise(Vector(((wx+wy)*.012,(wy-wx)*.012,4)))
    fine=terrain_noise.noise(Vector((wx*.047,wy*.047,7)))
    edge=max(0,(max(abs(x-600),abs(y-600))-290)/310)
    height=4+5*broad+2.1*mid+.52*fine+edge*max(0,10*broad)
    for kind,cx,cy,rx,ry in terrain:
        distance=((x-cx)/rx)**2+((y-cy)/ry)**2
        if distance<1.4:
            if kind=="mountain":
                height+=(29+8*fine)*max(0,1-distance/1.4)**1.6
            else:
                height=min(height,-.9+1.5*distance)
    if near<27:
        height=min(height,-1.15+max(0,near)*.21)
    d=max(abs(x-600),abs(y-600))
    height+=5*max(0,1-d/111) if near>14 else 0
    color=palette["inner" if d<150 else "middle" if d<300 else "outer"]
    local=max((max(0,min(1,(size+1-max(abs(x-cx),abs(y-cy))+fine*3)/5))
               for cx,cy,size in scars),default=0)
    for cx,cy,size in scars:
        pad=max(abs(x-cx),abs(y-cy))
        weight=max(0,min(1,(12-pad)/6))
        if weight and near>7:
            height=height*(1-weight)+(7 if (cx,cy)==(600,600) else 3)*weight
    shift=max(0,min(.8,(height-11)/16))
    color=tuple(a*(1-shift)+b*shift for a,b in zip(color,(.32,.32,.26)))
    if -1<near<3:
        bank=.35*(1-abs(near-1)/2)
        color=tuple(a*(1-bank)+b*bank for a,b in zip(color,(.39,.29,.16)))
    # The rotated Rivergate ramp exits toward the east.
    along=x-388
    if 0<=along<57:
        road_center=602+4*math.sin(along/32)+along*.14
        distance=abs(y-road_center+fine*.46)
        strength=max(0,min(1,(1.65-distance)/.95))*min(1,(57-along)/7)
        if near>1:
            color=tuple(a+(b-a)*strength for a,b in zip(color,(.43,.32,.19)))
    if abs(x-386)<6 and abs(y-601)<5:
        apron=.24*max(0,1-math.hypot((x-386)/6,(y-601)/5))
        color=tuple(a+(b-a)*apron for a,b in zip(color,(.53,.42,.28)))
    shade=1.04+.16*mid+.11*fine
    return height,tuple((a+(b-a)*local)*shade for a,b in zip(color,palette["scar"]))

def heightfield(name,x0,y0,x1,y1,step):
    nx,ny=round((x1-x0)/step)+1,round((y1-y0)/step)+1
    verts,colors=[],[]
    for row in range(ny):
        y=y0+row*step
        for col in range(nx):
            x=x0+col*step
            z,color=ground(x,y)
            verts.append((x,-y,z))
            colors.append((*color,1))
    faces=[]
    for row in range(ny-1):
        for col in range(nx-1):
            i=row*nx+col
            faces.append((i,i+nx,i+nx+1,i+1))
    obj=mesh(name,verts,faces,land)
    attr=obj.data.color_attributes.new(name="Biome and scars",type="FLOAT_COLOR",domain="POINT")
    attr.data.foreach_set("color",[value for rgba in colors for value in rgba])
    for face in obj.data.polygons: face.use_smooth=True
    return obj

ocean=material("Beyond the state | deep water",(.055,.125,.15),.8)
sea=mesh("Sea beyond state limits",[(-2000,-3000,-4),(3000,-3000,-4),(3000,2000,-4),(-2000,2000,-4)],[(0,1,2,3)],ocean)
macro=heightfield("State macro terrain â€¢ 1200 Ã— 1200",0,0,1200,1200,4)
shallows=material("Shallow water along the banks",(.105,.26,.22),.32)
for index,channel in enumerate(rivers):
    channel=[(p,w) for p,w in channel if 0<=p.x<=1200 and 0<=p.y<=1200]
    vertices=[]
    for i,(point,width) in enumerate(channel):
        x,y=point
        tangent=(channel[min(i+1,len(channel)-1)][0]-channel[max(i-1,0)][0]).normalized()
        for sign in [-1,-.67,.67,1]:
            vertices.append((x-tangent.y*width*sign,-(y+tangent.x*width*sign),.035*index))
    faces=[(i+j,i+j+1,i+j+5,i+j+4) for i in range(0,len(vertices)-4,4) for j in range(3)]
    surface=mesh(f"Channel {index+1}",vertices,faces,water)
    surface.data.materials.append(shallows)
    for face in surface.data.polygons:
        face.material_index=int(face.index%3!=1)
for kind,x,y,rx,ry in terrain:
    if kind=="water":
        vertices=[(x+rx*math.cos(i*math.tau/48),-(y+ry*math.sin(i*math.tau/48)),.52) for i in range(48)]
        mesh("Lake",vertices,[tuple(reversed(range(48)))],water)

x,y=config["reviewCenter"]
detail=heightfield("Rivergate terrain chunk",x-100,y-100,x+100,y+100,1)

def direction(yaw,pitch):
    a,e=map(math.radians,(yaw,pitch))
    return Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))

camera=bpy.data.objects.new("Shared orthographic Region camera",bpy.data.cameras.new("Region"))
scene.collection.objects.link(camera)
scene.camera=camera
camera.data.type="ORTHO"
camera.data.clip_end=10000
camera_offset=direction(config["yaw"],config["pitch"])
def aim(x,y,width):
    target=Vector((x,-y,0))
    camera.location=target+camera_offset*2000
    camera.rotation_euler=(-camera_offset).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale=width

sun=bpy.data.objects.new("Shared sun",bpy.data.lights.new("Region sun","SUN"))
scene.collection.objects.link(sun)
sun.rotation_euler=(-direction(config["sunAzimuth"],config["sunElevation"])).to_track_quat("-Z","Y").to_euler()
sun.data.energy=2.8
sun.data.angle=math.radians(8)
scene.world=bpy.data.worlds.new("Cool ambient")
scene.world.use_nodes=True
scene.world.node_tree.nodes.get("Background").inputs["Color"].default_value=(.49,.59,.72,1)
scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.55
scene.render.engine="CYCLES"
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=scene.render.resolution_y=config["outputPixels"]
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
bpy.context.preferences.filepaths.save_version=0
macro.hide_render=True
aim(x,y,config["reviewWidth"])
scene.render.filepath=str(out/"rivergate-terrain-pilot.png")
bpy.ops.wm.save_as_mainfile(filepath=str(out/"region-terrain-pilot.blend"))
bpy.ops.render.render(write_still=True)
macro.hide_render=False
detail.hide_render=True
aim(600,600,1750)
scene.render.filepath=str(out/"state-terrain-macro.png")
bpy.ops.render.render(write_still=True)
from mathutils import Matrix
model=(root/config["rivergateScene"]).resolve()
with bpy.data.libraries.load(str(model)) as (source, staged):
    staged.objects=list(source.objects)
visible=[obj for obj in staged.objects if obj and obj.type=="MESH" and not obj.hide_render and not obj.is_shadow_catcher]
asset=bpy.data.collections.new("Rivergate | shared-camera fit")
scene.collection.children.link(asset)
for obj in visible:
    asset.objects.link(obj)
bpy.context.view_layer.update()
transforms={obj:obj.matrix_world.copy() for obj in visible}
coords=[matrix@v.co for obj,matrix in transforms.items() for v in obj.data.vertices]
lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)))
hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)))
assert 5 < max((hi-lo)[:2]) < 12, (tuple(lo),tuple(hi))
factor=8/max((hi-lo)[:2])
center=(lo+hi)/2
center.z=-3.42
transform=Matrix.Translation(Vector((x,-y,ground(x,y)[0]))) @ Matrix.Scale(factor,4) @ Matrix.Rotation(math.radians(90),4,"Z") @ Matrix.Translation(-center)
for obj,matrix in transforms.items():
    obj.parent=None
    obj.matrix_world=transform@matrix
from bpy_extras.object_utils import world_to_camera_view
macro.hide_render=True
detail.hide_render=False
aim(x,y,24)
bpy.context.view_layer.update()
origin=Vector((x,-y,0))
def projected(point):
    q=world_to_camera_view(scene,camera,point)
    return [round(q.x*config["outputPixels"],4),round((1-q.y)*config["outputPixels"],4)]
p0=projected(origin)
x1=projected(origin+Vector((1,0,0)))
y1=projected(origin+Vector((0,-1,0)))
basis=[[round(a-b,4) for a,b in zip(p,p0)] for p in [x1,y1]]
assert abs(abs(basis[0][0])-abs(basis[1][0]))<.01
assert abs(abs(basis[0][1])-abs(basis[1][1]))<.01
(out/"tile-projection.json").write_text(json.dumps({"pixelsPerTileBasis":basis,"origin":p0,"referenceOrthoWidth":24,
    "pitch":config["pitch"],"yaw":config["yaw"],"rivergateFootprint":[8,8]},indent=2))
scene.render.filepath=str(out/"rivergate-shared-camera.png")
bpy.ops.wm.save_as_mainfile(filepath=str(out/"region-terrain-pilot.blend"))
bpy.ops.render.render(write_still=True)
