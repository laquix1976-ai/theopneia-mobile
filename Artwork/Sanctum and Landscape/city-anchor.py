from pathlib import Path
import json
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

base=Path(__file__).resolve().parent
scene=bpy.context.scene
camera=scene.camera
camera.location=(34,-34,45)
camera.rotation_euler=(Vector((0,8,10.2))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.ortho_scale=45
scene.render.resolution_x=scene.render.resolution_y=2048
bpy.context.view_layer.update()

# Center of the full foundation, at the scene's ground surface.
anchor=Vector((0,9,-0.65))
uv=world_to_camera_view(scene,camera,anchor)
manifest={
    'textureSize': [2048,2048],
    'footprintCenterWorldXYZ': list(anchor),
    'anchorUVTopLeft': [uv.x, 1-uv.y],
    'cameraDepthAtAnchor': uv.z,
    'cameraWorldMatrix': [list(row) for row in camera.matrix_world],
    'orthographicScale': camera.data.ortho_scale,
    'source': 'sanctum-city-source.exr',
    'shadowSource': 'sanctum-ground-shadow-source.exr',
    'preview': 'sanctum-city-edge-bleed.png',
    'emissionNote': 'The Emit pass contains material emission. Portal area light spill is in the beauty pass.',
    'runtimeStatus': 'Offline source assets only. Runtime depth packing, shadow conversion, texture loading and shaders are pending.'
}
(base/'sanctum-city-source.json').write_text(json.dumps(manifest,indent=2)+'\n')

