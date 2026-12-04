from pathlib import Path
import json
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

base=Path(__file__).resolve().parent
dest=base/'woodland-source'
dest.mkdir(exist_ok=True)
scene=bpy.context.scene
camera=scene.camera
trees=bpy.data.collections['Separate scenery | trees'].objects
scene.view_layers[0].use_pass_normal=True
scene.view_layers[0].use_pass_z=True
scene.render.film_transparent=True
scene.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
scene.render.image_settings.color_depth='32'
scene.render.image_settings.exr_codec='ZIP'
scene.render.resolution_x=scene.render.resolution_y=512
scene.render.resolution_percentage=100
scene.cycles.samples=16
direction=Vector((34,-42,35))
geometry=[obj for obj in bpy.data.objects if obj.type in ('MESH','CURVE')]
for light in bpy.data.lights:
    if light.name not in ('Warm directional key','Cool upper sky'):
        light.energy=0
manifest=[]
for species in ('Oak','Ash','Spruce','Autumn oak','Understory'):
    variants=sorted((o for o in trees if o.get('scenery_species')==species),key=lambda o:o.dimensions.z)
    for variant,obj in enumerate(variants[len(variants)//2:len(variants)//2+2],1):
        for other in geometry:
            other.hide_render=other!=obj
        obj.visible_camera=True
        root=obj.location.copy()
        # Move samples to a common light position so variants match one another.
        obj.location=(0,4,0)
        target=obj.location+Vector((0,0,obj.dimensions.z*0.47))
        camera.location=target+direction
        camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale=max(obj.dimensions)*1.45
        bpy.context.view_layer.update()
        anchor=world_to_camera_view(scene,camera,obj.location)
        slug=species.lower().replace(' ','-')+'-'+str(variant)
        scene.render.filepath=str(dest/(slug+'.exr'))
        bpy.ops.render.render(write_still=True)
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_mode='RGBA'
        scene.render.image_settings.color_depth='8'
        bpy.data.images['Render Result'].save_render(str(dest/(slug+'.png')),scene=scene)
        scene.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
        scene.render.image_settings.color_depth='32'
        scene.render.image_settings.exr_codec='ZIP'
        manifest.append({'file':slug+'.exr','species':species,'size':[512,512],
                         'image':slug+'.png',
                         'anchorUVTopLeft':[anchor.x,1-anchor.y],'rootDepth':anchor.z,
                         'orthoScale':camera.data.ortho_scale,'channels':['Combined','Normal','Depth']})
        obj.location=root
(dest/'index.json').write_text(json.dumps(manifest,indent=2)+'\n')

