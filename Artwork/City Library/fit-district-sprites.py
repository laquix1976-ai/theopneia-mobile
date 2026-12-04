from pathlib import Path
import json
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
path=out/'district-index.json'
entries=json.loads(path.read_text(encoding='utf-8'))
scene=bpy.context.scene
camera=scene.camera
scene.render.resolution_x=scene.render.resolution_y=384
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.cycles.samples=10
for entry in entries:
    bpy.data.collections[entry['name']].hide_render=True
for index,entry in enumerate(entries):
    group=bpy.data.collections[entry['name']]
    group.hide_render=False
    origin=Vector(((index%6-2.5)*10.5,(2-index//6)*10.5,0))
    target=origin+Vector((0,0,1.5))
    camera.location=target+Vector((34,-42,34.8))
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=10.65
    bpy.context.view_layer.update()
    extents=[world_to_camera_view(scene,camera,obj.matrix_world@Vector(corner))
             for obj in group.objects if obj.type in ('MESH','CURVE') for corner in obj.bound_box]
    left,right=min(v.x for v in extents),max(v.x for v in extents)
    bottom,top=min(v.y for v in extents),max(v.y for v in extents)
    if min(left,bottom)<0.045 or max(right,top)>0.955:
        rotation=camera.matrix_world.to_quaternion()
        camera.location+=rotation@Vector(((left+right-1)*10.65/2,(bottom+top-1)*10.65/2,0))
        camera.data.ortho_scale=10.65*max(1,(right-left)/.87,(top-bottom)/.87)
        bpy.context.view_layer.update()
        uv=world_to_camera_view(scene,camera,origin)
        entry['anchorUVTopLeft']=[uv.x,1-uv.y]
        scene.render.filepath=str(out/entry['image'])
        bpy.ops.render.render(write_still=True)
    group.hide_render=True
path.write_text(json.dumps(entries,indent=2,ensure_ascii=False),encoding='utf-8')

