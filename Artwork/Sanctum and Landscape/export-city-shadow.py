from pathlib import Path
import json
import bpy
from mathutils import Matrix

base = Path(__file__).resolve().parent
spec = json.loads((base/'sanctum-city-source.json').read_text())
scene = bpy.context.scene
scene.camera.matrix_world = Matrix(spec['cameraWorldMatrix'])
scene.camera.data.ortho_scale = spec['orthographicScale']
scene.render.resolution_x, scene.render.resolution_y = spec['textureSize']
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.view_layers[0].cycles.use_pass_shadow_catcher = True
ground = bpy.data.objects['Ground']
ground.visible_camera = True
ground.is_shadow_catcher = True
scene.cycles.samples = 12
scene.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
scene.render.image_settings.color_depth = '32'
scene.render.image_settings.exr_codec = 'ZIP'
scene.render.filepath = str(base/'sanctum-ground-shadow-source.exr')
bpy.ops.render.render(write_still=True)

