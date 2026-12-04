from pathlib import Path
from math import sin, cos, pi, atan
from mathutils import Vector
from random import Random
import bpy
import ast
import json

out=Path(__file__).resolve().parent
source=out.parent/'sanctum-facade-study'
rng=Random(628)
scene=bpy.context.scene
palette={name:bpy.data.materials[name] for name in (
    'West tower warm and cool ashlar','Carved limestone','Quieter sunlit nave slate',
    'Lodge warm worn oak','Dark oak','Wrought iron','Muted gray-brown foundation',
    'Moss shaded limestone outcrops','Blue slate stained glass','Quiet district lantern amber')}
for o in list(bpy.data.objects):
    if o.type not in ('LIGHT','CAMERA') or (o.type=='LIGHT' and o.name not in ('Warm directional key','Cool upper sky')):
        bpy.data.objects.remove(o,do_unlink=True)

def reuse(file,names):
    parsed=ast.parse((source/file).read_text())
    exec(compile(ast.Module(body=[n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]),file,'exec'),globals())
reuse('build.py',{'finish','prism','material','arch','arch_hole','course','tube','aim'})
reuse('build-full.py',{'block'})
stone,trim,slate,oak,wood,iron,paving,rock,glass,amber=palette.values()
cloths={
    'blue':material('Indigo dyed linen',(0.035,0.081,0.143),.83),
    'green':material('Forest dyed linen',(0.050,0.139,0.080),.85),
    'red':material('Oxblood dyed linen',(0.255,0.048,0.031),.86),
    'cream':material('Undyed canvas',(0.50,0.38,0.23),.88)}
water=material('Muted blue-green water',(0.038,0.103,0.114),.29)
plants=material('Low cultivated foliage',(0.12,0.19,0.064),.89)
soil=material('Damp worked earth',(0.123,0.092,0.054),.96)
ore=material('Blued iron ore',(0.11,0.12,0.14),.64)
thatch=material('Weathered reed thatch',(0.24,0.156,0.070),.98)
tile_rust=material('Muted baked clay tiles',(0.22,0.098,0.062),.91)
plaster=material('Warm lime plaster',(.43,.34,.22),.91)
for mat,tones in ((thatch,((.074,.052,.027,1),(.33,.235,.10,1))),
                  (tile_rust,((.085,.048,.036,1),(.28,.132,.080,1)))):
    tree=mat.node_tree
    n,l=tree.nodes,tree.links
    coord=n.new('ShaderNodeTexCoord')
    stretch=n.new('ShaderNodeVectorMath')
    stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(3.1,14,.8)
    l.new(coord.outputs['Object'],stretch.inputs[0])
    grain=n.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value=5.8
    grain.inputs['Detail'].default_value=3
    l.new(stretch.outputs[0],grain.inputs['Vector'])
    tones_node=n.new('ShaderNodeValToRGB')
    for stop,color in zip(tones_node.color_ramp.elements,tones):stop.color=color
    l.new(grain.outputs['Fac'],tones_node.inputs[0])
    bsdf=n.get('Principled BSDF')
    l.new(tones_node.outputs[0],bsdf.inputs['Base Color'])
    bump=n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.25
    bump.inputs['Distance'].default_value=.031
    l.new(grain.outputs['Fac'],bump.inputs['Height'])
    l.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
def put(o):
    for c in list(o.users_collection):c.objects.unlink(o)
    group.objects.link(o)
    return o
def box(*a,**kw):return put(block(*a,**kw))
def face(*a,**kw):return put(prism(*a,**kw))
def line(*a,**kw):return put(tube(*a,**kw))
def cylinder(name,x,y,z,r,h,mat,r2=None,vertices=14):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices,radius1=r,radius2=r if r2 is None else r2,depth=h,location=(x,y,z))
    o=bpy.context.object;o.name=name
    return put(finish(o,mat,.018))
def beam(name,a,b,w,mat=oak):
    a,b=Vector(a),Vector(b)
    o=box(name,*((a+b)/2),w,w,(b-a).length,mat,.022)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
def floor(w,d,mat=paving,x=0,y=0):
    box('Low terrain-ready foundation',x,y,-.14,w,d,.24,mat,.11)
def roof(x,y,z,w,d,rise,mat=slate):
    face('Slate gable',[(x-w/2,z),(x+w/2,z),(x,z+rise)],y-d/2,y+d/2,mat,.032)
    for side in (-1,1):
        for i in range(1,11):
            q=i/11
            xx=x+side*w*.5*q
            zz=z+rise*(1-q)+.026
            line('Subtle slate courses',[(xx,y-d/2,zz),(xx,y+d/2,zz)],.020,iron,False)
        for yy in (y-d/2,y+d/2):
            beam('Gable weather trim',(x,yy,z+rise),(x+side*w/2,yy,z),.095,oak)
    line('Slate ridge cap',[(x,y-d/2,z+rise),(x,y+d/2,z+rise)],.061,trim,False)
def arch_detail(x,y,z,r,spring,door=False):
    face('Recessed oak panel' if door else 'Indigo glass',[(a+x,b+z) for a,b in arch_hole(r,spring,0)],y+.02,y+.055,wood if door else glass,.011)
    for rr in (r,r+.10):
        ring=lambda h:[(a+x,b+z) for a,b in h]
        before=set(bpy.data.objects)
        course('Cut arch stones',ring(arch(rr,spring)),ring(arch(rr+.11,spring)),y-.13,y+.07,trim,4)
        for obj in set(bpy.data.objects)-before:put(obj)
        for side in (-1,1):
            box('Arch jamb',x+side*(rr+.055),y-.044,z+spring/2,.108,.19,spring,trim,.012)
    if door:
        for n in (-1,1):
            box('Door strap',x,y-.028,z+spring*.56+n*.22,r*1.64,.08,.074,iron,.012)
    else:
        box('Stone mullion',x,y-.02,z+spring*.63,.065,.065,spring*1.26,trim,.007)
def lantern(x,y,z):
    box('Small amber lantern',x,y,z,.13,.13,.23,amber,.012)
    for dz in (-.13,.13):box('Wrought housing',x,y,z+dz,.21,.20,.051,iron,.012)
def banner(x,y,z,color,w=.54):
    face('Dyed linen standard',[(x-w/2,z),(x+w/2,z),(x+w/2,z-.64),(x,z-.81),(x-w/2,z-.64)],y-.04,y,cloths[color],.008)
    beam('Standard rail',(x-w*.69,y-.05,z),(x+w*.69,y-.05,z),.06,oak)
    if color=='cream':
        box('Crimson cloth mark',x,y-.052,z-.35,.08,.026,.31,cloths['red'])
        box('Crimson cloth mark',x,y-.052,z-.29,.23,.026,.07,cloths['red'])
def hall(x=0,y=0,w=4.4,d=4.8,h=2.45,timber=False,banner_color=None,windows=2,door=.60,cover=slate):
    mat=plaster if timber else stone
    box('Hall masonry and framing',x,y,h/2,w,d,h,mat,.064)
    front=y-d/2-.09
    face('Gable wall',[(x-w/2,h),(x+w/2,h),(x,h+w*.25)],front,y+d/2,mat,.03)
    roof(x,y,h,w+.32,d+.45,w*.27,cover)
    arch_detail(x,front-.075,.04,door,1.02,True)
    for i in range(windows):
        xx=x+(-1 if i%2==0 else 1)*(w*.31)
        arch_detail(xx,front-.07,h*.46,.23,.41)
    for side in (-1,1):
        for yy in (y-d/2,y+d/2):
            box('Corner footing',x+side*w*.48,yy,.18,.44,.42,.39,trim,.033)
            box('Corner pier',x+side*w*.48,yy,h*.57,.36,.37,h*.87,trim if timber else stone,.032)
    for zz in (.28,h-.16):
        box('Facade stone course',x,front+.03,zz,w*.97,.12,.12,trim,.016)
    if timber:
        for side in (-1,1):
            beam('Exposed front oak brace',(x+side*w*.49,front-.06,.39),
                 (x+side*w*.35,front-.06,h-.04),.10,oak)
            beam('Exposed oak tie',(x+side*w*.49,front-.06,h*.47),
                 (x+side*w*.29,front-.06,h*.47),.09,oak)
    if banner_color:banner(x,front-.155,h+.50,banner_color)
    lantern(x+door+.31,front-.18,.98)
def tower(x,y,w,h,roofed=True):
    box('Worn ashlar tower',x,y,h*.48,w,w,h*.96,stone,.07)
    for z in (.27,h*.69,h*.93):
        box('Tower drip ledge',x,y,z,w*1.13,w*1.13,.15,trim,.022)
    for side in (-1,1):
        box('Tower corner buttress',x+side*w*.46,y-w*.46,h*.45,w*.19,w*.21,h*.88,trim,.036)
    arch_detail(x,y-w/2-.07,.10,w*.24,.86,True)
    arch_detail(x,y-w/2-.07,h*.72,w*.17,.59)
    if roofed:
        cylinder('Charcoal pyramidal cap',x,y,h+w*.30,w*.83,w*.67,slate,.012,4).rotation_euler.z=pi/4
    else:
        for i in range(4):
            for side in (-1,1):
                box('Crenellated parapet',x+(i-1.5)*w*.25,y+side*w*.43,h+.12,w*.18,.22,.36,stone,.026)
def rail(a,b,z=.56):
    ax,ay=a;bx,by=b
    for i in range(3):
        t=i/2
        box('Split rail post',ax+(bx-ax)*t,ay+(by-ay)*t,z*.64,.15,.15,z*1.30,oak,.02)
    for t in (.44,.93): beam('Split rail',(ax,ay,z*t),(bx,by,z*t),.09)
def stall(x,y,color):
    for sx in (-1,1):
        for sy in (-1,1):
            box('Stall post',x+sx*.68,y+sy*.53,.75,.13,.13,1.55,oak)
    box('Trade counter',x,y-.40,.78,1.5,.53,.16,oak)
    for i in range(6):
        box('Striped stall awning',x+(i-2.5)*.258,y,1.53,.253,1.28,.075,cloths[color if i%2 else 'cream'],.021).rotation_euler.x=.11
def barrel(x,y,z=0):
    cylinder('Oak cask',x,y,z+.27,.24,.52,oak,.22)
    for h in (.12,.41):cylinder('Dark barrel hoop',x,y,z+h,.244,.055,iron)
def crate(x,y,z=0):
    box('Boarded crate',x,y,z+.24,.51,.47,.47,oak,.036)
    for dx in (-.2,.2):box('Crate frame',x+dx,y-.244,z+.25,.07,.057,.44,wood,.012)
def boulder(x,y,z,s,mat=rock):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x,y,z))
    o=put(bpy.context.object);o.name='Split weathered boulder'
    for v in o.data.vertices:v.co*=rng.uniform(.78,1.15)
    o.scale=(s,s*.76,s*.54)
    o.rotation_euler.z=rng.uniform(0,6.28)
    o.data.materials.append(mat)
def bench(x,y):
    for sx in (-1,1):box('Carved bench feet',x+sx*.39,y,.21,.19,.27,.40,trim)
    box('Oak seat',x,y,.45,1.02,.32,.11,oak)
def yard_targets(kind,x,y):
    rail((x-1.0,y+1),(x+1.0,y+1))
    for i in range(3):
        xx=x+(i-1)*.63
        if kind=='archery':
            beam('Target easel',(xx,y,.02),(xx,y,.9),.095)
            for r,m,z in ((.25,cloths['cream'],.95),(.16,cloths['red'],.95),(.069,oak,.95)):
                ob=cylinder('Archery target',xx,y-.07-r*.11,z,r,.04,m,vertices=20)
                ob.rotation_euler.x=pi/2
        else:
            beam('Practice timber',(xx,y,.02),(xx,y,1.15),.12)
            beam('Cross-arms',(xx-.24,y,.91),(xx+.24,y,.91),.085)
def sign_shape(x,y,z,kind):
    if kind=='scout':
        beam('Trail crossbar',(x-.64,y,z),(x+.64,y,z),.12)
        box('Trail marker',x,y,z-.45,.13,.14,1.0,oak)
    elif kind=='forge':
        box('Anvil work surface',x,y,z,.75,.26,.20,iron,.06)
        box('Anvil stand',x,y,z-.29,.37,.40,.53,oak)
def field(x,y,rows=4):
    for row in range(rows):
        xx=x+(row-(rows-1)/2)*.34
        box('Worked soil furrow',xx,y,.035,.28,1.68,.095,soil,.022)
        for i in range(6):
            cylinder('Clustered garden leaves',xx,y-.69+i*.265,.15,.105,.15,plants,.02,7)
def cupola(x,y,z,large=False):
    w=1.39 if large else .88
    h=1.7 if large else .86
    box('Care cupola ashlar',x,y,z+h/2,w,w,h,trim,.047)
    roof(x,y,z+h,w*1.26,w*1.32,w*.63,tile_rust)
    beam('Care roof cross',(x,y,z+h+w*.63),(x,y,z+h+w*.63+.51),.083,iron)
    beam('Care cross arms',(x-.20,y,z+h+w*.63+.32),(x+.20,y,z+h+w*.63+.32),.075,iron)
def standard(x,y,height,color):
    beam('Tall district banner mast',(x,y,.06),(x,y,height),.13,oak)
    banner(x,y-.09,height-.10,color,.91)
def dirt_finish():
    for i in range(23):
        x=rng.uniform(-2.8,2.8); y=rng.uniform(-2.45,2.36)
        boulder(x,y,.015,rng.uniform(.065,.175))
    for i in range(17):
        x=(-1 if i%2 else 1)*rng.uniform(2.45,2.90)
        y=rng.uniform(-2.33,2.22)
        cylinder('Grass at soil edge',x,y,.046,.16,.08,plants,.075,7)
def covered_stand(x,y,w=1.8,d=1.75):
    for sx in (-1,1):
        for sy in (-1,1):
            box('Open shelter timber',x+sx*w*.43,y+sy*d*.42,.75,.15,.15,1.52,oak)
    roof(x,y,1.48,w,d,.61)
def make(id):
    if id=='quarry':
        floor(6.6,5.3,soil)
        for row in range(3):
            for i in range(4-row):
                x=(i-1.5)*1.19+.26*row
                box('Cut limestone ledge',x,.8+row*.62,.35+row*.38,1.12,1.4,.63+row*.42,rock,.10)
        for i in range(8):boulder(rng.uniform(-2.8,2.8),rng.uniform(-2.0,-.36),.13,rng.uniform(.17,.52))
        crate(1.95,-1.28);beam('Quarry crane',(-2.18,.55,0),(-2.18,.55,2.5),.18)
        beam('Quarry crane jib',(-2.18,.55,2.4),(.06,.55,2.73),.15)
        line('Quarry hoist line',[(.06,.55,2.72),(.06,.55,1.42)],.022,iron,False)
        beam('Upper crane mast',(-2.18,.55,2.3),(-2.18,.55,3.65),.19)
        beam('Extended crane jib',(-2.18,.55,3.59),(.58,.55,4.08),.17)
        beam('Crane upper brace',(-2.18,.55,2.71),(-.29,.55,3.88),.11)
        line('Upper crane hoist cable',[(.58,.55,4.08),(.58,.55,1.40)],.025,iron,False)
        box('Quarry stone cart bed',1.5,-1.83,.38,1.34,.68,.17,oak)
        for x in (1.03,1.97):
            wheel=cylinder('Cart iron-bound wheel',x,-2.20,.29,.28,.105,iron)
            wheel.rotation_euler.x=pi/2
            box('Quarried block on cart',x,-1.83,.61,.45,.49,.32,trim,.035)
    elif id=='ironworks':
        floor(6.6,5.7,soil)
        for i in range(11):boulder((i%5-2)*.73,1+(i//5)*.44,.57,rng.uniform(.64,1.3),ore if i%3==0 else rock)
        x=0;y=.15
        face('Mine portal black interior',arch_hole(.84,1.26,0),y-.26,y-.20,wood,.02)
        for sx in (-1,1):beam('Mine entrance oak props',(sx*.94,y,0),(sx*.94,y,1.84),.28)
        beam('Lintel',(-1.1,y,1.83),(1.1,y,1.83),.30)
        lantern(1.16,-.12,1.19)
        for x in (-.3,.3):
            beam('Mine rail',(x,-2.2,.05),(x,.2,.05),.075,iron)
        for i in range(8):box('Rail tie',0,-2.2+i*.29,.042,.85,.13,.078,oak)
        for x in (-1.12,1.12):
            beam('Mine headframe upright',(x,.49,0),(x*.66,.49,3.13),.18)
            beam('Mine headframe ground brace',(x,-.46,.07),(x*.68,.49,2.88),.13)
        beam('Mine headframe crossbar',(-.87,.49,3.02),(.87,.49,3.02),.18)
        lantern(-.82,.23,2.87)
    elif id=='hunters':
        floor(6.7,5.6,soil);hall(-.75,.27,3.4,3.5,1.76,True,'green',0,.45,thatch)
        rail((1.24,-1.9),(2.77,-1.9));rail((2.77,-1.9),(2.77,1.75))
        for i in range(4):boulder(1.78+i*.22,1.15,.15,.26)
        covered_stand(2.0,.32,1.46,1.4);crate(1.72,-.14)
    elif id=='cookhouse':
        floor(6.2,5.5);hall(-.53,.22,3.82,3.96,2.0,False,'cream',2,.52,thatch)
        box('Masonry oven base',1.88,-1.03,.41,1.52,1.48,.79,rock,.12)
        cylinder('Bread oven dome',1.88,-.96,1.06,.86,.83,stone,.40,16)
        arch_detail(1.88,-1.81,.31,.36,.30,True)
        box('Tall stone flue',1.9,-.69,2.35,.58,.60,4.20,stone,.04)
        box('Capped flue',1.9,-.69,4.47,.82,.82,.21,trim,.02)
        barrel(2.18,-1.98);crate(-2.25,-1.9)
        for x,y in ((1.02,-1.92),(1.28,-2.11),(-1.75,-1.9)):
            sack=cylinder('Folded flour sack',x,y,.23,.194,.45,cloths['cream'],.10,12)
            sack.rotation_euler.y=.15
    elif id in ('shelter','secondShelter'):
        floor(5.6,5.3)
        hall(-.95,.40,2.50,3.46,1.70 if id=='shelter' else 3.01,True,'blue' if id=='shelter' else 'red',2,.43,tile_rust)
        hall(1.19,.78 if id=='shelter' else -.05,1.99,2.67,1.32 if id=='shelter' else 2.10,False,None,0,.38,tile_rust)
        if id=='secondShelter':
            arch_detail(-.95,-1.51,2.14,.29,.36)
            hall(-1.32,-1.35,1.38,1.05,3.48,True,None,0,.27,tile_rust)
            box('Second ridge chimney',-1.70,.86,3.07,.34,.39,1.39,stone,.036)
            box('Second ridge chimney coping',-1.70,.86,3.75,.45,.48,.14,trim)
        box('Domestic hearth chimney',-.09,1.18,2.1,.38,.43,1.87,stone,.038)
        box('Domestic chimney cap',-.09,1.18,2.98,.54,.55,.16,trim)
        if id=='shelter':field(1.08,-1.63,3)
        else:bench(1.0,-1.73);barrel(1.97,-1.45)
    elif id in ('infirmary','hospital'):
        big=id=='hospital';floor(7.65 if big else 6,6)
        hall(0,.51,4.1 if big else 3.2,4.3,2.63 if big else 2.06,False,'cream',2,.60,tile_rust)
        cupola(0,.92,3.14 if big else 2.74,big)
        for x in ((-2.67,2.66) if big else (1.99,)):
            hall(x,1.16,1.75,3.40,1.75,False,None,0,.33)
        bench(-1.30,-2.05);field(1.62,-2.05,3)
        if big:
            for x in (-1.13,1.13):
                cylinder('Mercy Ward arcade stone column',x,-2.12,.85,.14,1.71,trim)
            roof(0,-1.97,1.72,3.12,1.16,.62,tile_rust)
        else:
            banner(1.43,-1.85,1.7,'cream',.64)
    elif id in ('infantry','archers','lancers'):
        floor(7.2,6.2);hall(-.7,1.22,4.3,3.54,2.20,False,{'infantry':'red','archers':'green','lancers':'blue'}[id],2,.60,slate)
        yard_targets('archery' if id=='archers' else id,1.18,-1.7)
        if id=='lancers':
            covered_stand(2.23,1.45,1.65,2.35);rail((1.12,-2.51),(2.98,-2.51))
            standard(2.66,.1,4.2,'blue')
            for x in (-.28,.55):
                beam('Stable signal cote upright',(x,1.27,2.82),(x,1.27,4.71),.16)
            roof(.14,1.28,4.67,1.24,1.50,.74)
            cylinder('Stable signal bell',.14,1.23,4.48,.20,.34,iron,.113)
            banner(.14,.66,4.37,'blue',.83)
            roof(1.98,1.34,2.14,2.39,3.05,.67)
            for x in (1.18,2.72):
                beam('Stable-wing tall oak post',(x,.04,.02),(x,.04,2.14),.16)
            for j in range(3):beam('Stored tall lance',(2.3+j*.11,1.01,.05),(2.44+j*.11,1.09,1.48),.051)
        elif id=='infantry':
            for x in (-2.4,-1.7,-1.0):box('Training shield stand',x,-1.7,.57,.43,.11,.45,cloths['red'],.06)
            for x in (-2.35,1.45):
                box('Judicator raised pier',x,.28,1.45,.56,.69,2.90,stone,.044)
                box('Judicator pier crown',x,.28,2.99,.70,.77,.25,trim)
            rail((-2.97,-2.43),(-.68,-2.43),.70)
            for x in (-2.3,-1.7,-1.1,-.5,.1,.7,1.3):
                box('Judicator crenellation',x,-.67,2.78,.30,.22,.41,stone,.027)
            tower(-2.12,1.76,1.62,4.75,False)
        else:
            barrel(-2.12,-1.7);crate(-1.41,-1.62)
            covered_stand(2.35,1.6,1.64,2.5)
            standard(2.95,1.47,4.02,'green')
            for x in (1.54,2.27):
                beam('Target bell cote uprights',(x,.94,.04),(x,.94,3.75),.15)
            roof(1.90,.94,3.73,1.10,.96,.61)
            cylinder('Bell under range roof',1.90,.93,3.39,.19,.28,iron,.10)
            for x in (1.55,2.35,3.15):
                beam('Tall bow rack',(x,1.12,.08),(x,1.12,1.54),.14)
    elif id=='command':
        floor(8.7,7.0);hall(0,.72,4.55,4.6,3.42,False,'red',2,.72)
        for x in (-2.88,2.88):tower(x,.42,2.12,6.63 if x<0 else 5.68,False)
        standard(0,1.9,6.05,'red')
        beam('Citadel tower flag pole',(-2.88,.42,6.61),(-2.88,.42,8.05),.11)
        banner(-2.59,.34,7.89,'red',.54)
        box('Keep raised rear wall',0,2.37,2.4,3.15,1.1,4.8,stone,.07)
    elif id=='embassy':
        floor(7.6,6.5);hall(0,1.16,4.9,3.78,2.62,False,'blue',2)
        for x in (-2.31,2.31):
            cylinder('Communion loggia column',x,-1.50,.96,.18,1.87,trim)
            banner(x,-1.82,2.08,'blue',.72)
        box('Meeting portico lintel',0,-1.50,2.01,5.04,.68,.23,trim)
        bench(0,-2.5)
    elif id=='academy':
        floor(6.8,6.2);hall(-.63,.39,4.1,4.67,2.59,False,'blue',2,.60,slate)
        tower(1.89,1.06,1.85,4.27)
        for j in range(3):box('Broad college approach stair',-.59,-2.15-j*.25,.05+j*.024,2.12,.29,.13,trim)
    elif id=='heroes':
        floor(7.4,6.2);hall(0,.67,5.45,4.13,2.69,False,'red',2,.78)
        for x in (-1.82,1.82):
            cylinder('Memorial pedestal',x,-2.06,.23,.28,.46,trim,vertices=8)
            cylinder('Carved hooded figure',x,-2.06,.78,.23,.66,stone,.15,10)
            cylinder('Carved stone head',x,-2.06,1.21,.13,.24,trim,.10,9)
        roof(0,-1.70,2.48,2.34,1.38,1.33)
        for x in (-1.06,1.06):cylinder('Hall processional column',x,-2.13,1.21,.175,2.43,trim)
        cupola(0,1.23,3.89)
    elif id=='arena':
        floor(7.9,6.8,soil)
        for j,r in enumerate((2.45,2.82,3.14)):
            for i in range(26):
                a=i*2*pi/26
                if 4.33<a<5.09:continue
                o=box('Arena stepped stone seating',r*cos(a),r*.78*sin(a),.19+j*.25,.71,.53,.34+j*.12,stone,.045)
                o.rotation_euler.z=a+pi/2
        for x in (-.85,.85):
            box('Arena access pier',x,-2.53,.52,.30,.50,1.06,trim)
            banner(x,-2.83,1.17,'red',.32)
            standard(x,-2.64,2.73,'red')
        beam('Arena ceremonial entry beam',(-.90,-2.64,1.79),(.90,-2.64,1.79),.17,trim)
        yard_targets('infantry',0,.05)
    elif id=='watch':
        floor(4.7,4.8);tower(0,.21,2.56,5.05)
        for x in (-1.05,1.05):
            box('Open watch-stage pier',x,-.89,4.43,.23,.25,1.18,oak)
        lantern(.52,-1.13,4.38);bench(1.48,-1.5)
    elif id=='gate':
        floor(8.2,5.3)
        for x in (-2.10,2.10):tower(x,.21,2.55,4.17,False)
        for side in (-1,1):box('Gate wall shoulder',side*1.11,.24,1.58,.62,1.0,3.2,stone)
        box('Gate bridgehouse',0,.24,3.38,2.41,1.02,.82,stone)
        arch_detail(0,-.30,.06,.94,1.82,True)
        for i in range(6): box('Iron portcullis stave',(i-2.5)*.27,-.49,1.00,.064,.055,1.92,iron)
        banner(-2.12,-1.13,3.77,'blue');banner(2.12,-1.13,3.77,'blue')
    elif id=='scout':
        floor(6.1,5.5,soil);hall(-.62,.50,3.72,3.65,1.99,True,'green',1)
        tower(1.72,1.12,1.41,3.25)
        sign_shape(1.43,-1.65,1.26,'scout')
        barrel(-2.13,-1.78);crate(-1.52,-1.82)
    elif id=='steward':
        floor(6.7,6.3);hall(0,.73,4.85,4.23,2.61,False,'green',2,.60,slate)
        hall(-1.97,-.19,1.67,2.36,1.74,True,None,0,.34)
        rail((.65,-2.18),(2.62,-2.18));field(1.66,-1.42,3)
        box('Manse stepped chimney',1.15,.62,3.01,.49,.55,2.29,rock,.055)
        box('Manse chimney coping',1.15,.62,4.12,.74,.67,.16,trim)
    elif id=='enlist':
        floor(6.2,5.7);hall(-.28,.42,4.25,3.9,2.12,False,'red',2,.62)
        covered_stand(1.95,-1.05,1.45,1.55);crate(1.94,-1.44)
        for x in (-1.5,-.92):box('Recruitment notice board',x,-2.02,.82,.41,.10,.77,oak)
        standard(-2.51,-1.03,3.95,'red')
    elif id=='alaunt':
        floor(6.6,5.7,soil);hall(-1.02,.91,3.26,3.07,1.91,True,'green',0,.46)
        for x in (1.21,2.24):covered_stand(x,.94,.93,1.6)
        rail((.65,-1.95),(2.83,-1.95));rail((2.83,-1.95),(2.83,1.80));rail((.65,-1.95),(.65,1.64))
        cylinder('Kennel drinking trough',1.57,-1.13,.15,.38,.24,oak)
    elif id=='monument':
        for i in range(3):box('Memorial stair',0,.18,.10+i*.18,2.45-i*.40,2.45-i*.40,.22,trim,.045)
        cylinder('Carved memorial plinth',0,.18,.84,.68,.53,stone,.56,8)
        cylinder('Tapered memorial obelisk',0,.18,2.0,.38,2.27,trim,.18,4).rotation_euler.z=pi/4
        cylinder('Carved obelisk cap',0,.18,3.28,.19,.32,trim,.01,4).rotation_euler.z=pi/4
        for x in (-1.65,1.65):bench(x,-1.3);lantern(x,1.33,.66)
    elif id=='tavern':
        floor(6.8,6.05);hall(-.45,.47,4.53,4.2,2.38,True,'red',2,.60,tile_rust)
        covered_stand(1.67,-1.06,2.13,1.78)
        barrel(1.78,-1.56);barrel(2.28,-1.33);bench(-1.39,-1.95)
        beam('Hanging tavern sign arm',(-2.32,-1.76,1.80),(-2.32,-2.59,1.81),.12)
        banner(-2.31,-2.53,1.70,'cream',.42)
    elif id=='fishing':
        floor(6.75,6.2,soil);box('Lake-facing water swatch',.77,-1.0,-.064,4.7,3.75,.11,water,.25)
        hall(-.86,.99,3.13,2.68,1.78,True,'blue',0,.47,thatch)
        for i in range(12):box('Weathered landing plank',.60,-.46-i*.19,.015,1.47,.175,.12,oak,.023)
        for x in (-.08,1.30):
            for y in (-.43,-2.42):box('Pier round timber',x,y,.14,.16,.16,.91,oak,.044)
        barrel(-1.82,-.54);crate(-.76,-.66)
    elif id=='market':
        floor(7.7,6.4)
        for x,y,color in ((-2.25,1.02,'red'),(0,1.17,'blue'),(2.25,1.02,'green')):stall(x,y,color)
        for x,y in ((-2.43,-.43),(.52,-.51),(2.64,-.39)):barrel(x,y);crate(x+.38,y-.38)
        covered_stand(-.19,-1.79,2.0,1.53)
    elif id=='spring':
        floor(5.1,5.0);cylinder('Octagonal spring surround',0,.27,.21,1.6,.43,trim,vertices=8)
        cylinder('Coping',0,.27,.43,1.64,.13,trim,vertices=8)
        cylinder('Pool surface',0,.27,.505,1.32,.028,water,vertices=24)
        cylinder('Spring centerpiece',0,.27,1.07,.36,1.24,trim,.24,8)
        cylinder('Raised spring basin',0,.27,1.64,.75,.23,trim,.89,vertices=12)
        cylinder('Raised basin water',0,.27,1.761,.65,.025,water,vertices=20)
        cylinder('Water spout pedestal',0,.27,1.92,.18,.41,trim,.09,10)
        line('Quiet falling spring water',[(.06,.19,2.08),(.30,-.08,1.94),(.41,-.22,1.74)],.026,water,False)
        for x in (-2.0,2.0):bench(x,-.79)
    elif id=='foundry':
        floor(7.0,6.1,soil);hall(-.80,.47,3.75,3.99,2.19,False,None,1,.53)
        cylinder('Refiner kiln rough brick stack',1.97,.74,1.6,1.11,3.12,stone,.76,12)
        cylinder('Kiln flue crown',1.97,.74,3.20,.82,.25,trim,.71,12)
        arch_detail(1.97,-.36,.12,.49,.54,True)
        face('Banked kiln glow',[ (1.57,.26),(2.37,.26),(2.32,.64),(1.62,.64)],-.62,-.59,amber,.015)
        sign_shape(.98,-1.71,.72,'forge');crate(2.45,-1.54)
    elif id=='waracademy':
        floor(6.9,6.3);hall(-.73,.65,3.89,4.13,2.16,False,'blue',2,.60,slate)
        for i in range(3):box('Mysteries ceremonial steps',1.59,.29,.13+i*.15,1.70-i*.24,1.75-i*.24,.19,trim)
        cylinder('Octagonal carved pillar',1.59,.29,2.15,.53,3.22,trim,.39,8)
        cylinder('Pillar slate crown',1.59,.29,4.13,.73,1.18,slate,.03,8)
        cylinder('Pillar light stone collar',1.59,.29,3.64,.64,.18,trim,.57,8)
        lantern(1.59,-.39,2.75)
        banner(1.59,-.24,3.21,'cream',.37)
        bench(1.74,-1.63)
    else:raise ValueError(id)
    if id in ('quarry','ironworks','hunters','arena','scout','alaunt','fishing','foundry'):
        dirt_finish()

catalog=[
('quarry','Quarry of Resolve'),('ironworks','Crucible Vein'),('hunters','Harvest Grove'),
('cookhouse','House of Bread'),('shelter','Hearthstead'),('secondShelter','Hearthstead II'),
('infirmary','House of Mercy'),('hospital','Mercy Ward'),('infantry','Judicator Hall'),
('archers','Pathkeeper Hall'),('lancers','Thornsentinel Hall'),('command','Citadel of the Covenant'),
('embassy','Alliance Hall of Communion'),('academy','War College'),('heroes','Hall of the Faithful'),
('arena','Arena of Valor'),('watch','Watchtower of Vigil'),('gate','Bulwark of Light'),
('scout','Windwatcher Lodge'),('steward','Steward’s Manse'),('enlist','Chamber of Arms'),
('alaunt','Kennels of the Good Shepherd'),('monument','Memorial of the Faithful'),
('tavern','Pilgrim’s Rest'),('fishing','Fisher’s Landing'),('market','Hall of Exchange'),
('spring','Spring of Provision'),('foundry','Refiner’s Kiln'),('waracademy','Pillar of Mysteries')]
camera=scene.camera
scene.view_settings.exposure+=.28
bpy.data.objects['Warm directional key'].data.color=(1.0,.82,.65)
bpy.data.objects['Cool upper sky'].data.color=(.49,.69,1.0)
default=Vector((34,-42,34.8))
entries=[]
for ident,title in catalog:
    group=bpy.data.collections.new(title)
    scene.collection.children.link(group)
    make(ident)
    entries.append({'id':ident,'name':title,'image':ident+'.png','footprintAnchor':[0,0,0]})
    index=len(entries)-1
    offset=Vector(((index%6-2.5)*10.5,(2-index//6)*10.5,0))
    for obj in group.objects:obj.location+=offset
gallery_camera=Vector((54,-67,62))
camera.location=gallery_camera
aim(camera,(0,0,0))
camera.data.ortho_scale=87
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'living-waters-district-library.blend'))
for index,entry in enumerate(entries):
    group=bpy.data.collections[entry['name']]
    offset=Vector(((index%6-2.5)*10.5,(2-index//6)*10.5,0))
    for obj in group.objects:obj.location-=offset
    group.hide_render=True
scene.render.resolution_x=scene.render.resolution_y=384
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'
scene.render.film_transparent=True
scene.cycles.samples=10
camera.data.type='ORTHO'
for entry in entries:
    group=bpy.data.collections[entry['name']]
    group.hide_render=False
    group.hide_viewport=False
    target=Vector((0,0,1.50))
    camera.location=target+default
    aim(camera,target)
    camera.data.ortho_scale=13.1
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    uv=world_to_camera_view(scene,camera,Vector((0,0,0)))
    entry['anchorUVTopLeft']=[uv.x,1-uv.y]
    scene.render.filepath=str(out/entry['image'])
    bpy.ops.render.render(write_still=True)
    group.hide_render=True
    group.hide_viewport=True
(out/'district-index.json').write_text(json.dumps(entries,indent=2,ensure_ascii=False),encoding='utf-8')

