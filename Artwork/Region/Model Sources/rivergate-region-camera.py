import bpy,json,math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
scene=bpy.context.scene
camera=scene.camera
target=Vector((.25,.65,.22))
pitch=math.radians(49)
yaw=math.radians(25)
camera.location=target+Vector((14*math.sin(yaw),-14*math.cos(yaw),14*math.tan(pitch)))
camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
scene.cycles.samples=16
scene.render.filepath=str(out/'rivergate-region-camera.png')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'rivergate-region-camera.blend'))
ground=Vector(((4.653792381286621-4.0351643562316895)/2,(5.557750225067139-4.0485944747924805)/2,-3.42))
q=world_to_camera_view(scene,camera,ground)
(out/'rivergate-region-camera-anchor.json').write_text(json.dumps({'x':q.x*1080,'y':(1-q.y)*840}))
bpy.ops.render.render(write_still=True)
