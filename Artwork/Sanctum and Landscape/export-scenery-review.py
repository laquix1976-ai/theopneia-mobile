from pathlib import Path
import bpy
from mathutils import Vector

base=Path(__file__).resolve().parent
scene=bpy.context.scene
camera=scene.camera
ground=set(bpy.data.collections['Ground bake | meadow paths and water'].objects)
trees=bpy.data.collections['Separate scenery | trees']
rocks=bpy.data.collections['Separate scenery | rocks']
scenery=[o for o in bpy.data.objects if o.type in ('MESH','CURVE')]
for light in bpy.data.lights:
    if light.name not in ('Warm directional key','Cool upper sky'):
        light.energy=0

for obj in scenery:
    obj.hide_render=obj not in ground
scene.cycles.samples=12
scene.render.resolution_percentage=66
scene.render.filepath=str(base/'living-waters-ground-only.png')
bpy.ops.render.render(write_still=True)

layer=scene.view_layers[0]
layer.use_pass_z=True
layer.use_pass_normal=True
scene.render.film_transparent=True
scene.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
scene.render.image_settings.color_depth='32'
scene.render.image_settings.exr_codec='ZIP'
scene.render.resolution_x=scene.render.resolution_y=512
scene.render.resolution_percentage=100
direction=Vector((34,-42,35))
acorn=max((o for o in trees.objects if o.parent is None),key=lambda o:o.dimensions.z)
outcrop=max(rocks.objects,key=lambda o:o.dimensions.x)
for name,obj in (('tree',acorn),('rock',outcrop)):
    shown={obj,*obj.children_recursive}
    for other in scenery:
        other.hide_render=other not in shown
    box=[obj.matrix_world@Vector(corner) for corner in obj.bound_box]
    target=sum(box,Vector())/len(box)
    if name=='tree':
        target.z=(max(v.z for v in box)+obj.location.z)*0.5
    camera.location=target+direction
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=max(obj.dimensions)*1.50
    scene.render.filepath=str(base/('scenery-'+name+'-source.exr'))
    bpy.ops.render.render(write_still=True)

