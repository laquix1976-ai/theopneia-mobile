"""Build and render Theopneia building / region scenes with Blender.

Run headless:
    blender -b -P render_theopneia.py -- --scene core --out core.png --samples 64
"""
import bpy
import math
import os
import sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    if name in ARGS:
        return ARGS[ARGS.index(name) + 1]
    return default


SCENE = arg("--scene", "core")
OUT = arg("--out", os.path.join(HERE, "out", "render.png"))
WIDTH = int(arg("--width", "1280"))
HEIGHT = int(arg("--height", "720"))
SAMPLES = int(arg("--samples", "48"))
ENGINE = arg("--engine", "CYCLES")


# --------------------------------------------------------------------- utils
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def link(obj):
    bpy.context.collection.objects.link(obj)
    return obj


def image_size(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    if w == 0:
        raise SystemExit("cannot read image " + path)
    return w, h


def make_world(sun_elev=32.0, sun_rot=135.0, strength=0.55,
               horizon=(0.86, 0.90, 0.93), zenith=(0.28, 0.45, 0.75)):
    world = bpy.data.worlds.new("Sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.02
    ramp.color_ramp.elements[0].color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)
    mid = ramp.color_ramp.elements.new(0.22)
    mid.color = (0.55, 0.70, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world


def make_ground(tex_path, size=4000.0, tile=9.0, tint=(0.95, 1.0, 0.92),
                haze=(0.86, 0.90, 0.93), haze_near=160.0, haze_far=1400.0,
                tint_fac=0.18):
    mesh = bpy.data.meshes.new("Ground")
    s = size / 2.0
    mesh.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    mesh.update()
    obj = link(bpy.data.objects.new("Ground", mesh))

    mat = bpy.data.materials.new("GroundMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(tex_path)
    tex.extension = "REPEAT"
    mapping = nt.nodes.new("ShaderNodeMapping")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    mapping.inputs["Scale"].default_value = (1.0 / tile, 1.0 / tile, 1.0)
    nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])

    # large-scale patchiness so the plane does not read as flat paint
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.02
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.55
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.4
    ramp.color_ramp.elements[0].color = (0.84, 0.9, 0.78, 1.0)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 0.98, 1.0)
    patch = nt.nodes.new("ShaderNodeMixRGB")
    patch.blend_type = "MULTIPLY"
    patch.inputs["Fac"].default_value = 0.65
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(tex.outputs["Color"], patch.inputs["Color1"])
    nt.links.new(ramp.outputs["Color"], patch.inputs["Color2"])

    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = tint_fac
    mix.inputs["Color2"].default_value = (*tint, 1.0)
    nt.links.new(patch.outputs["Color"], mix.inputs["Color1"])

    # very large scale tonal variation, visible even at grazing angles
    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.inputs["Scale"].default_value = 0.0025
    noise2.inputs["Detail"].default_value = 2.0
    ramp2 = nt.nodes.new("ShaderNodeValToRGB")
    ramp2.color_ramp.elements[0].position = 0.35
    ramp2.color_ramp.elements[0].color = (0.74, 0.82, 0.66, 1.0)
    ramp2.color_ramp.elements[1].position = 0.7
    ramp2.color_ramp.elements[1].color = (1.0, 1.0, 0.9, 1.0)
    patch2 = nt.nodes.new("ShaderNodeMixRGB")
    patch2.blend_type = "MULTIPLY"
    patch2.inputs["Fac"].default_value = 0.6
    nt.links.new(coord.outputs["Object"], noise2.inputs["Vector"])
    nt.links.new(noise2.outputs["Fac"], ramp2.inputs["Fac"])
    nt.links.new(mix.outputs["Color"], patch2.inputs["Color1"])
    nt.links.new(ramp2.outputs["Color"], patch2.inputs["Color2"])

    # aerial perspective: fade the far ground into the sky haze
    camd = nt.nodes.new("ShaderNodeCameraData")
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.clamp = True
    rng.inputs["From Min"].default_value = haze_near
    rng.inputs["From Max"].default_value = haze_far
    rng.inputs["To Min"].default_value = 0.0
    rng.inputs["To Max"].default_value = 1.0
    nt.links.new(camd.outputs["View Z Depth"], rng.inputs["Value"])
    fog = nt.nodes.new("ShaderNodeMixRGB")
    fog.inputs["Color2"].default_value = (*haze, 1.0)
    nt.links.new(patch2.outputs["Color"], fog.inputs["Color1"])
    nt.links.new(rng.outputs["Result"], fog.inputs["Fac"])
    nt.links.new(fog.outputs["Color"], bsdf.inputs["Base Color"])

    # aerial perspective as emission, so the far ground matches the sky exactly
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*haze, 1.0)
    emit.inputs["Strength"].default_value = 1.0
    mixs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rng.outputs["Result"], mixs.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mixs.inputs[1])
    nt.links.new(emit.outputs["Emission"], mixs.inputs[2])
    nt.links.new(mixs.outputs["Shader"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj


def card_material(name, path, alpha=True, roughness=0.85,
                  haze=(0.86, 0.90, 0.93), haze_near=140.0, haze_far=1600.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    tex.interpolation = "Cubic"
    tex.extension = "CLIP"
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Specular IOR Level"].default_value = 0.2

    camd = nt.nodes.new("ShaderNodeCameraData")
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.clamp = True
    rng.inputs["From Min"].default_value = haze_near
    rng.inputs["From Max"].default_value = haze_far
    rng.inputs["To Min"].default_value = 0.0
    rng.inputs["To Max"].default_value = 0.7
    nt.links.new(camd.outputs["View Z Depth"], rng.inputs["Value"])
    fog = nt.nodes.new("ShaderNodeMixRGB")
    fog.inputs["Color2"].default_value = (*haze, 1.0)
    nt.links.new(tex.outputs["Color"], fog.inputs["Color1"])
    nt.links.new(rng.outputs["Result"], fog.inputs["Fac"])
    nt.links.new(fog.outputs["Color"], bsdf.inputs["Base Color"])

    # surface = (1 - haze) * lit art + haze * sky colour, then alpha cut-out
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*haze, 1.0)
    emit.inputs["Strength"].default_value = 1.0
    inner = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rng.outputs["Result"], inner.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], inner.inputs[1])
    nt.links.new(emit.outputs["Emission"], inner.inputs[2])

    outer = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(tex.outputs["Alpha"], outer.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], outer.inputs[1])
    nt.links.new(inner.outputs["Shader"], outer.inputs[2])
    nt.links.new(outer.outputs["Shader"], out.inputs["Surface"])
    return mat


def make_card(path, name, width, x=0.0, y=0.0, z=0.0, rot_z=0.0,
              shadow_proxy=False, proxy_depth=0.25, flat=False,
              fog_near=140.0, fog_far=1600.0, cast_shadow=True):
    iw, ih = image_size(path)
    h = width * ih / float(iw)
    mesh = bpy.data.meshes.new(name)
    verts = [(-width / 2, 0, 0), (width / 2, 0, 0),
             (width / 2, 0, h), (-width / 2, 0, h)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.uv_layers.new(name="UVMap")
    uv = mesh.uv_layers["UVMap"].data
    for i, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv[i].uv = co
    mesh.update()
    obj = link(bpy.data.objects.new(name, mesh))
    if flat:
        # lay the sprite on the ground as a map decal, centred on (x, y)
        obj.location = (x, y + h / 2.0, z + 0.15)
        obj.rotation_euler = (math.radians(90), 0, math.radians(rot_z))
    else:
        obj.location = (x, y, z)
        obj.rotation_euler = (0, 0, math.radians(rot_z))
    obj.data.materials.append(card_material("M_" + name, path,
                                            haze_near=fog_near, haze_far=fog_far))
    if not cast_shadow:
        obj.visible_shadow = False

    if shadow_proxy:
        box = link(bpy.data.objects.new(name + "_shadow", bpy.data.meshes.new(name + "_shadow")))
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
        cube = bpy.context.active_object
        cube.name = name + "_shadow"
        cube.scale = (width * 0.52, width * proxy_depth, h * 0.94)
        cube.location = (x, y + width * proxy_depth / 2.0, h / 2.0)
        cube.rotation_euler = (0, 0, math.radians(rot_z))
        cube.visible_camera = False
        cube.visible_diffuse = False
        cube.visible_glossy = False
        cube.visible_transmission = False
        cube.visible_volume_scatter = False
        bpy.data.objects.remove(box, do_unlink=True)
    return obj, h


def make_contact_shadow(width, depth, x=0.0, y=0.0, strength=0.38):
    """Soft dark patch under the building so it reads as resting on the ground."""
    mesh = bpy.data.meshes.new("ContactAO")
    mesh.from_pydata([(-0.5, -0.5, 0), (0.5, -0.5, 0),
                      (0.5, 0.5, 0), (-0.5, 0.5, 0)], [], [(0, 1, 2, 3)])
    mesh.update()
    obj = link(bpy.data.objects.new("ContactAO", mesh))
    obj.location = (x, y, 0.02)
    obj.scale = (width, depth, 1.0)

    mat = bpy.data.materials.new("AO")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "RADIAL"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    mult = nt.nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY"
    mult.inputs[1].default_value = strength
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    dark = nt.nodes.new("ShaderNodeEmission")
    dark.inputs["Color"].default_value = (0, 0, 0, 1)
    dark.inputs["Strength"].default_value = 1.0
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(coord.outputs["Object"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mult.inputs[0])
    nt.links.new(mult.outputs[0], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(dark.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    obj.data.materials.append(mat)
    return obj


def make_camera(location, target, lens=45.0):
    data = bpy.data.cameras.new("Cam")
    data.lens = lens
    data.sensor_width = 36.0
    data.clip_start = 1.0
    data.clip_end = 40000.0
    cam = link(bpy.data.objects.new("Cam", data))
    cam.location = location
    d = Vector(target) - Vector(location)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def make_sun(direction, energy=4.0, angle=1.5, color=(1.0, 0.95, 0.87)):
    light = bpy.data.lights.new("Sun", type="SUN")
    light.energy = energy
    light.angle = math.radians(angle)
    light.color = color
    obj = link(bpy.data.objects.new("Sun", light))
    obj.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
    return obj


def setup_render(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    for look in ("AgX - Punchy", "AgX - Medium High Contrast", "AgX - Base Contrast"):
        try:
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.0

    # soft vignette so the ground plane does not run flat into the corners
    if arg("--vignette", "1") == "0":
        return scene
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    comp = nt.nodes.new("CompositorNodeComposite")
    mask = nt.nodes.new("CompositorNodeEllipseMask")
    mask.width = 1.05
    mask.height = 0.95
    blur = nt.nodes.new("CompositorNodeBlur")
    blur.size_x = 220
    blur.size_y = 220
    vig = nt.nodes.new("CompositorNodeMixRGB")
    vig.blend_type = "MULTIPLY"
    vig.inputs[0].default_value = 0.30
    nt.links.new(mask.outputs[0], blur.inputs[0])
    nt.links.new(rl.outputs["Image"], vig.inputs[1])
    nt.links.new(blur.outputs[0], vig.inputs[2])
    nt.links.new(vig.outputs[0], comp.inputs[0])
    return scene


def hero(building, width_m, lens=40.0, pitch=10.5, margin=1.35,
         sun_dir=(0.55, -0.35, -0.72), sun_energy=4.6,
         props=(("forest.png", 20.0, -60.0, 105.0, 0.0),
                ("forest.png", 15.0, 54.0, 125.0, 0.0),
                ("forest.png", 13.0, -18.0, 145.0, 0.0)),
         tint=(0.96, 1.0, 0.92), bg=False):
    """One building on the meadow, framed with margin."""
    path = os.path.join(ASSETS, building)
    iw, ih = image_size(path)
    h = width_m * ih / float(iw)

    reset()
    scene = setup_render(bpy.context.scene)
    scene.view_settings.exposure = 0.3
    make_world(strength=0.42)
    make_ground(os.path.join(ASSETS, "meadow.jpg"), tile=9.0, tint=tint)
    make_sun(sun_dir, energy=sun_energy, angle=3.0)
    for name, pw, px, py, prot in props:
        make_card(os.path.join(ASSETS, name), name.split(".")[0], pw,
                  x=px, y=py, z=-0.06 * pw, rot_z=prot)
    if bg:
        for name, pw, px, py in (
                ("forest.png", 150.0, -210.0, 300.0),
                ("forest.png", 120.0, 170.0, 340.0),
                ("forest.png", 90.0, -30.0, 250.0),
                ("hills.png", 360.0, -380.0, 820.0),
                ("hills.png", 320.0, 340.0, 900.0),
                ("mountains.png", 620.0, 60.0, 1700.0)):
            make_card(os.path.join(ASSETS, name), name.split(".")[0], pw,
                      x=px, y=py)
    use_proxy = arg("--proxy", "1") != "0"
    make_card(path, building.split(".")[0], width_m,
              z=-0.02 * h,
              shadow_proxy=use_proxy, proxy_depth=0.26,
              cast_shadow=not use_proxy)
    make_contact_shadow(width_m * 0.52, width_m * 0.26,
                        y=width_m * 0.08,
                        strength=float(arg("--ao", "0.36")))

    pitch = float(arg("--pitch", str(pitch)))
    vfov = 2.0 * math.atan((36.0 * HEIGHT / WIDTH) / (2.0 * lens))
    visible = h * margin
    dist = visible / (2.0 * math.tan(vfov / 2.0))
    target_h = h * 0.45
    cam_h = target_h + dist * math.tan(math.radians(pitch))
    make_camera((0.0, -dist, cam_h), (0.0, 0.0, target_h), lens=lens)
    print("pitch %.1f deg" % pitch)

    out = OUT if os.path.isabs(OUT) else os.path.join(HERE, OUT)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out, "building height %.1f m, camera %.1f m away" % (h, dist))


def blob_mesh(name, radius, segments, z, wobble=0.12, seed=1.7, squash=1.0):
    """Irregular disc so the shoreline is not a circle."""
    verts = [(0.0, 0.0, z)]
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        r = radius * (1.0 + wobble * math.sin(3 * a + seed)
                      + 0.45 * wobble * math.sin(5 * a + 2.1 * seed)
                      + 0.2 * wobble * math.sin(9 * a + 0.4))
        verts.append((r * math.cos(a), r * math.sin(a) * squash, z))
    faces = [(0, i + 1, (i + 1) % segments + 1) for i in range(segments)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return link(bpy.data.objects.new(name, mesh))


def ring_mesh(name, inner, outer, segments, z, wobble=0.12, seed=1.7, squash=1.0):
    verts = []
    for ring_r in (inner, outer):
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            r = ring_r * (1.0 + wobble * math.sin(3 * a + seed)
                          + 0.45 * wobble * math.sin(5 * a + 2.1 * seed)
                          + 0.2 * wobble * math.sin(9 * a + 0.4))
            verts.append((r * math.cos(a), r * math.sin(a) * squash, z))
    faces = []
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((i, j, segments + j, segments + i))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return link(bpy.data.objects.new(name, mesh))


def water_material():
    mat = bpy.data.materials.new("Water")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.035
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Specular IOR Level"].default_value = 0.65
    bsdf.inputs["Metallic"].default_value = 0.0

    coord = nt.nodes.new("ShaderNodeTexCoord")
    length = nt.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    depth = nt.nodes.new("ShaderNodeMapRange")
    depth.inputs["From Min"].default_value = 13.0
    depth.inputs["From Max"].default_value = 24.5
    depth.inputs["To Min"].default_value = 1.0
    depth.inputs["To Max"].default_value = 0.0
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.inputs["Color1"].default_value = (0.012, 0.055, 0.075, 1.0)   # deep
    mix.inputs["Color2"].default_value = (0.10, 0.30, 0.27, 1.0)     # shallow
    nt.links.new(coord.outputs["Object"], length.inputs[0])
    nt.links.new(length.outputs["Value"], depth.inputs["Value"])
    nt.links.new(depth.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])

    # two scales of ripple: long swells plus fine surface texture
    wave = nt.nodes.new("ShaderNodeTexNoise")
    wave.inputs["Scale"].default_value = 0.55
    wave.inputs["Detail"].default_value = 4.0
    wave.inputs["Roughness"].default_value = 0.5
    wave.inputs["Distortion"].default_value = 0.8
    ripple = nt.nodes.new("ShaderNodeTexNoise")
    ripple.inputs["Scale"].default_value = 3.4
    ripple.inputs["Detail"].default_value = 8.0
    ripple.inputs["Roughness"].default_value = 0.62
    ripple.inputs["Distortion"].default_value = 1.6
    sum = nt.nodes.new("ShaderNodeMixRGB")
    sum.blend_type = "ADD"
    sum.inputs["Fac"].default_value = 0.45
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.14
    nt.links.new(coord.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(coord.outputs["Object"], ripple.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], sum.inputs["Color1"])
    nt.links.new(ripple.outputs["Fac"], sum.inputs["Color2"])
    nt.links.new(sum.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def lake():
    reset()
    scene = setup_render(bpy.context.scene)
    scene.view_settings.exposure = 0.05
    scene.cycles.transmission_bounces = 6
    make_world(sun_elev=16.0, sun_rot=105.0, strength=0.30,
               horizon=(0.84, 0.88, 0.92), zenith=(0.24, 0.42, 0.74))
    if arg("--noground", "1") != "0":
        make_ground(os.path.join(ASSETS, "meadow.jpg"), size=9000.0, tile=26.0,
                    tint=(0.78, 0.88, 0.62), tint_fac=0.55,
                    haze_near=500.0, haze_far=6000.0)
    make_sun((0.34, -0.58, -0.52), energy=4.0, angle=1.5,
             color=(1.0, 0.92, 0.80))

    def ring(name, inner, outer, z, color1, color2, tex_scale):
        obj = ring_mesh(name, inner, outer, 160, z, squash=0.78)
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.join(ASSETS, "meadow.jpg"))
        tex.extension = "REPEAT"
        coord = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (tex_scale, tex_scale, tex_scale)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*color1, 1.0)
        ramp.color_ramp.elements[1].color = (*color2, 1.0)
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs["Fac"].default_value = 0.9
        nt.links.new(coord.outputs["Object"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], mix.inputs["Color1"])
        nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        obj.data.materials.append(mat)
        return obj

    # damp sand right at the waterline, drier ground just outside it
    if arg("--shore", "1") != "0":
        ring("WetShore", 24.4, 25.6, 0.028, (0.22, 0.20, 0.16), (0.34, 0.30, 0.22), 0.9)
        ring("Shore", 25.4, 27.2, 0.030, (0.45, 0.40, 0.28), (0.66, 0.62, 0.46), 0.5)

    bed = blob_mesh("LakeBed", 24.9, 160, -0.7, squash=0.78)
    bmat = bpy.data.materials.new("LakeBed")
    bmat.use_nodes = True
    bnt = bmat.node_tree
    bnt.nodes.clear()
    bout = bnt.nodes.new("ShaderNodeOutputMaterial")
    bbsdf = bnt.nodes.new("ShaderNodeBsdfPrincipled")
    bbsdf.inputs["Base Color"].default_value = (0.02, 0.05, 0.04, 1.0)
    bbsdf.inputs["Roughness"].default_value = 0.95
    bnt.links.new(bbsdf.outputs["BSDF"], bout.inputs["Surface"])
    bed.data.materials.append(bmat)

    water = blob_mesh("Water", 25.0, 160, 0.02, squash=0.78)
    water.data.materials.append(water_material())

    for name, pw, px, py, prot in (
            ("forest.png", 20.0, -50.0, 58.0, 3.0),
            ("forest.png", 18.0, -20.0, 66.0, -2.0),
            ("forest.png", 22.0, 18.0, 60.0, 4.0),
            ("forest.png", 16.0, 52.0, 72.0, 0.0),
            ("forest.png", 15.0, -78.0, 80.0, -3.0),
            ("hills.png", 90.0, -130.0, 260.0, 2.0),
            ("mountains.png", 240.0, 30.0, 560.0, 0.0)):
        make_card(os.path.join(ASSETS, name), name.split(".")[0], pw,
                  x=px, y=py, z=-0.06 * pw, rot_z=prot,
                  fog_near=300.0, fog_far=5200.0)

    make_camera((0.0, -30.0, 3.1), (0.0, 50.0, 1.2), lens=32.0)

    out = OUT if os.path.isabs(OUT) else os.path.join(HERE, OUT)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)

def region():
    reset()
    scene = setup_render(bpy.context.scene)
    scene.view_settings.exposure = 0.05
    make_world(sun_elev=26.0, sun_rot=118.0, strength=0.28)
    make_ground(os.path.join(ASSETS, "meadow.jpg"), size=16000.0, tile=7.0,
                tint=(0.90, 0.97, 0.86), haze_near=400.0, haze_far=7000.0)
    make_sun((0.42, -0.5, -0.62), energy=6.2, angle=1.8, color=(1.0, 0.94, 0.84))

    def stand(name, width, x, y, rot=0.0, proxy=False):
        sink = -0.06 * width if name.startswith("forest") else 0.0
        return make_card(os.path.join(ASSETS, name), name.split(".")[0], width,
                         x=x, y=y, z=sink, rot_z=rot, shadow_proxy=proxy,
                         proxy_depth=0.4, fog_near=350.0, fog_far=7000.0)

    stand("mountains.png", 620.0, -470.0, 1650.0, rot=3)
    stand("mountains.png", 700.0, 430.0, 1850.0, rot=-4)
    stand("mountains.png", 460.0, 20.0, 1420.0, rot=0)
    stand("hills.png", 240.0, -400.0, 900.0, rot=2)
    stand("hills.png", 260.0, 360.0, 960.0, rot=-3)
    stand("hills.png", 200.0, -10.0, 800.0, rot=0)
    stand("forest.png", 48.0, -300.0, 380.0, rot=5)
    stand("forest.png", 40.0, -215.0, 330.0, rot=3)
    stand("forest.png", 52.0, -120.0, 360.0, rot=6)
    stand("forest.png", 44.0, -30.0, 320.0, rot=2)
    stand("forest.png", 46.0, 95.0, 345.0, rot=-4)
    stand("forest.png", 50.0, 200.0, 375.0, rot=-2)
    stand("forest.png", 42.0, 300.0, 340.0, rot=-5)
    stand("forest.png", 30.0, -360.0, 470.0, rot=4)
    stand("forest.png", 26.0, -160.0, 500.0, rot=-3)
    stand("forest.png", 28.0, 40.0, 520.0, rot=5)
    stand("forest.png", 24.0, 230.0, 490.0, rot=-2)
    stand("forest.png", 34.0, 360.0, 520.0, rot=3)
    stand("forest.png", 22.0, -60.0, 560.0, rot=0)
    make_card(os.path.join(ASSETS, "spring.png"), "spring", 52.0,
              x=150.0, y=430.0, flat=True, fog_near=350.0, fog_far=7000.0)
    stand("core.png", 78.0, -40.0, 560.0, proxy=True)

    make_camera((0.0, -120.0, 30.0), (0.0, 560.0, 18.0), lens=26.0)

    out = OUT if os.path.isabs(OUT) else os.path.join(HERE, OUT)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)


if __name__ == "__main__":
    if SCENE == "core":
        hero("core.png", 26.0)
    elif SCENE == "vault":
        hero("vault.png", 12.0)
    elif SCENE == "saw":
        hero("saw.png", 14.0)
    elif SCENE == "treasury":
        hero("treasury.png", 10.0)
    elif SCENE == "region":
        region()
    elif SCENE == "lake":
        lake()
    else:
        raise SystemExit("unknown scene " + SCENE)
