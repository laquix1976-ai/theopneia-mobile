from pathlib import Path
import os
import sys
import bpy
from mathutils import Vector

base=Path(__file__).resolve().parent
prefix=os.environ.get('THEOPNEIA_BUILDING_REVIEW','cohesive')
scene=bpy.context.scene
camera=scene.camera
direction=Vector((34,-42,34.8))
entries=(('sanctum','Sanctum Core',None,(0,8,10.2),46),
         ('vault','Vault of Provisions','Vault of Provisions',(-15.3,6.3,3.5),20),
         ('treasury','Treasury of Refuge','Treasury of Refuge',(12.9,7.2,1.9),14),
         ('lodge','Woodwarden’s Lodge','Woodwarden Lodge',(-11.6,-8,2.55),19))
asset_roots={row[2] for row in entries if row[2]}
original={}
for o in bpy.data.objects:
    if o.type not in ('MESH','CURVE'):
        continue
    root=o
    while root.parent:
        root=root.parent
    original[o]=root.name if root.name in asset_roots else None
scene.render.resolution_x=800
scene.render.resolution_y=675
scene.cycles.samples=12
scene.render.resolution_percentage=100
scene.render.film_transparent=False
working_lights={light:light.energy for light in bpy.data.lights
                if light.name.endswith(('secondary review light','warm working light'))}
for slug,label,asset,target,scale in entries:
    if '--' in sys.argv and slug not in sys.argv[sys.argv.index('--')+1:]:
        continue
    for o,owner in original.items():
        o.hide_render=o.name!='Ground' and owner!=asset
    for light,energy in working_lights.items():
        light.energy=energy if asset and light.name.startswith(asset) else 0
    target=Vector(target)
    camera.location=target+direction
    camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=scale
    scene.render.filepath=str(base/(prefix+'-panel-'+slug+'.png'))
    bpy.ops.render.render(write_still=True)
    bpy.data.objects['Ground'].visible_camera=False
    scene.render.film_transparent=True
    scene.render.resolution_percentage=50
    scene.render.image_settings.color_mode='RGBA'
    scene.render.filepath=str(base/(prefix+'-alpha-'+slug+'.png'))
    bpy.ops.render.render(write_still=True)
    bpy.data.objects['Ground'].visible_camera=True
    scene.render.film_transparent=False
    scene.render.resolution_percentage=100

