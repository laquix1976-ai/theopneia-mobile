from pathlib import Path
import bpy
import math
import runpy

root = Path(__file__).resolve().parent
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_paths import render_helper
helper = render_helper
base = runpy.run_path(str(helper), run_name='theopneia_render_helpers')
for src in sorted((root / 'source').glob('*.png')):
    target = root / 'png' / src.name
    if target.exists():
        continue
    scene = base['reset']()
    scene = base['setup_render'](scene)
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    world = base['make_world'](strength=.65)
    base['make_sun']((.55,-.35,-.72),energy=3.4,angle=3)
    iw, ih = base['image_size'](str(src))
    height = ih / iw
    base['make_card'](str(src),src.stem,1,cast_shadow=False)
    angle = math.radians(28)
    camera = base['make_camera']((0,-5,height*.5+5*math.tan(angle)),(0,0,height*.5),lens=40)
    camera = scene.camera
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = max(1,height*math.cos(angle))*1.1
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)
    print('READY',src.stem,flush=True)
