from pathlib import Path
import bpy

base = Path(__file__).resolve().parent
scene = bpy.context.scene
layer = scene.view_layers[0]
layer.use_pass_z = True
layer.use_pass_normal = True
layer.use_pass_emit = True

# Keep the sweep available to bounce light, while excluding it from the asset image.
ground = bpy.data.objects['Ground']
ground.visible_camera = False
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
scene.render.image_settings.color_depth = '32'
scene.render.image_settings.exr_codec = 'ZIP'
scene.render.resolution_x = 2048
scene.render.resolution_y = 2048

camera = scene.camera
from mathutils import Vector
camera.location = (34, -34, 45)
camera.rotation_euler = (Vector((0, 8, 10.2)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.ortho_scale = 45
scene.cycles.samples = 16
scene.render.filepath = str(base / 'sanctum-city-source.exr')
bpy.ops.render.render(write_still=True)

# PNG for review only. Keep native, lossless data in the EXR for later packing.
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.color_depth = '8'
scene.render.filepath = str(base / 'sanctum-city-transparent.png')
bpy.data.images['Render Result'].save_render(scene.render.filepath, scene=scene)

