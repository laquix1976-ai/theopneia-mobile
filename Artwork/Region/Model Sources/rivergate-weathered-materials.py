from pathlib import Path
from mathutils import Vector
import bpy

out=Path(__file__).resolve().parent
scene=bpy.context.scene

def coursed(name, palette, width, height, mortar, relief, roughness):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = roughness
    uv = nodes.new('ShaderNodeTexCoord').outputs['UV']
    grain = nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value=36
    grain.inputs['Detail'].default_value=3
    links.new(uv,grain.inputs['Vector'])
    distortion=nodes.new('ShaderNodeVectorMath')
    distortion.operation='SCALE'
    distortion.inputs['Scale'].default_value=.012
    links.new(grain.outputs['Color'],distortion.inputs[0])
    position=nodes.new('ShaderNodeVectorMath')
    position.operation='ADD'
    links.new(uv,position.inputs[0])
    links.new(distortion.outputs[0],position.inputs[1])
    brick=nodes.new('ShaderNodeTexBrick')
    brick.offset=.5
    brick.offset_frequency=2
    for key,value in {'Scale':1,'Brick Width':width,'Row Height':height,'Mortar Size':mortar,'Mortar Smooth':mortar*.7,
                      'Color1':(*palette[0],1),'Color2':(*palette[1],1),'Mortar':(*palette[2],1)}.items():
        brick.inputs[key].default_value=value
    links.new(position.outputs[0],brick.inputs['Vector'])
    stain=nodes.new('ShaderNodeTexNoise')
    stain.inputs['Scale'].default_value=2.6
    stain.inputs['Detail'].default_value=4
    links.new(uv,stain.inputs['Vector'])
    patina=nodes.new('ShaderNodeValToRGB')
    patina.color_ramp.elements[0].position=.2
    patina.color_ramp.elements[0].color=(.48,.52,.46,1)
    patina.color_ramp.elements[1].position=.76
    patina.color_ramp.elements[1].color=(1,1,1,1)
    links.new(stain.outputs['Fac'],patina.inputs[0])
    color=nodes.new('ShaderNodeMixRGB')
    color.blend_type='MULTIPLY'
    color.inputs[0].default_value=1
    links.new(brick.outputs['Color'],color.inputs[1])
    links.new(patina.outputs['Color'],color.inputs[2])
    links.new(color.outputs[0],shader.inputs['Base Color'])
    micro=nodes.new('ShaderNodeBump')
    micro.inputs['Strength'].default_value=.3
    micro.inputs['Distance'].default_value=.014
    links.new(grain.outputs['Fac'],micro.inputs['Height'])
    joints=nodes.new('ShaderNodeBump')
    joints.invert=True
    joints.inputs['Strength'].default_value=.66
    joints.inputs['Distance'].default_value=relief
    links.new(brick.outputs['Fac'],joints.inputs['Height'])
    links.new(micro.outputs[0],joints.inputs['Normal'])
    links.new(joints.outputs[0],shader.inputs['Normal'])
    return material

limestone=coursed('Rivergate | weathered fitted limestone',((.275,.286,.285),(.151,.168,.17),(.098,.106,.106)),.235,.105,.004,.018,.89)
slate=coursed('Rivergate | staggered weathered slate',((.095,.115,.137),(.052,.069,.085),(.024,.033,.046)),.192,.115,.0045,.018,.69)

tower_slate=coursed('Rivergate | blue-green tower slate',((.128,.192,.189),(.074,.121,.121),(.031,.060,.061)),.145,.098,.003,.013,.75)

def surface_uv(obj, material, cylindrical=False):
    mesh=obj.data
    uv=mesh.uv_layers.active or mesh.uv_layers.new(name='Masonry and slate')
    mesh.materials.clear()
    mesh.materials.append(material)
    for face in mesh.polygons:
        face.material_index=0
        normal=(obj.matrix_world.to_3x3() @ face.normal).normalized()
        if cylindrical and abs(normal.z)<.7:
            from math import atan2, tau
            center=obj.matrix_world.translation
            middle=atan2(normal.y,normal.x)
            for loop_index in face.loop_indices:
                point=obj.matrix_world @ mesh.vertices[mesh.loops[loop_index].vertex_index].co
                angle=atan2(point.y-center.y,point.x-center.x)
                angle=middle+(angle-middle+tau/2)%tau-tau/2
                uv.data[loop_index].uv=((angle%tau if middle<-.1 and angle<0 else angle)*.53,point.z)
            continue
        across=Vector((0,0,1)).cross(normal)
        if abs(normal.z)>.68:
            across=Vector((1,0,0)) if abs(normal.x)<abs(normal.y) else Vector((0,1,0))
            across-=normal*across.dot(normal)
        if across.length<.01:
            across=Vector((1,0,0))
        across.normalize()
        up=normal.cross(across).normalized()
        for loop_index in face.loop_indices:
            point=obj.matrix_world @ mesh.vertices[mesh.loops[loop_index].vertex_index].co
            uv.data[loop_index].uv=(point.dot(across),point.dot(up))

for obj in list(bpy.data.objects):
    if obj.name.startswith(('West drum | staggered limestone','West curtain | staggered facing')):
        bpy.data.objects.remove(obj,do_unlink=True)
        continue
    if obj.type!='MESH':
        continue
    if obj.name.startswith(('Great hall | lower volume','Great hall | upper volume','Low east connecting wing','Gate-side buttress envelope','Left curtain | bay','Left curtain | parapet','Left wing | crenellation mass','Low open drum |','West drum | projecting gallery belt','Open drum | crenellated')):
        surface_uv(obj,limestone,obj.name.startswith(('Low open drum |','West drum | projecting gallery belt')))
    if obj.name.startswith(('Great hall | hipped rear roof','Low east wing hipped roof','East roof | dressed ridge','Main hall | slate ridge cap')):
        surface_uv(obj,slate)
    if 'Seamed copper roof panel' in obj.name:
        surface_uv(obj,tower_slate)
    if obj.name.startswith(('West drum | stepped gallery corbel','West curtain | coping')):
        variants=[bpy.data.materials.get(f'Hewn limestone {i:02d}') for i in range(5)]
        material=variants[1+sum(ord(c) for c in obj.name)%3]
        if material:
            obj.data.materials[0]=material

scene.render.filepath=str(out/'rivergate-weathered-materials.png')
scene.cycles.samples=16
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'rivergate-weathered-materials.blend'))
bpy.ops.render.render(write_still=True)
camera=scene.camera
target=Vector((-.1,.35,-.25))
camera.location=target+Vector((4,-10,14))
camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.ortho_scale=12.3
scene.render.filepath=str(out/'rivergate-weathered-materials-high.png')
bpy.ops.render.render(write_still=True)
