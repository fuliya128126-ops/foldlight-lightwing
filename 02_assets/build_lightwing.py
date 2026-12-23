"""FOLDLIGHT | Lightwing | procedural scene builder • Blender 4.5 LTS"""
import bpy as b, math, os, sys, json, csv
from math import cos,sin,pi,radians as rad,sqrt,atan2
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
D=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if D.exists():raise FileExistsError('Pass a new, unused output directory.')
(D/'01_project').mkdir(parents=True)
(D/'04_render/SH010').mkdir(parents=True)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.name='SH010 | FoldLight';s.unit_settings.system='METRIC';s.unit_settings.scale_length=.01;s.unit_settings.length_unit='MILLIMETERS'
s.frame_start=1;s.frame_end=240
r=s.render;r.fps=24;r.resolution_x=1920;r.resolution_y=1080;r.resolution_percentage=100;r.engine='CYCLES';r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='16';r.image_settings.compression=32;r.filepath='//../04_render/SH010/';r.use_file_extension=True
r.use_motion_blur=False;r.use_stamp_filename=False;r.use_stamp_date=False;r.use_stamp_time=False;r.use_stamp_render_time=False;r.use_stamp_memory=False;r.use_stamp_scene=False
r.film_transparent=False
s.cycles.samples=24;s.cycles.max_bounces=4;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=3;s.cycles.transmission_bounces=3;s.cycles.device='GPU'
s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_use_gpu=True
s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.04;s.cycles.adaptive_min_samples=5
s.cycles.sample_clamp_indirect=3
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0.05
b.context.preferences.filepaths.save_version=0
def grp(name):
    global col
    col=b.data.collections.new(name);s.collection.children.link(col)
def obj(name,data=None,parent=None):
    o=b.data.objects.new(name,data);col.objects.link(o)
    if parent:o.parent=parent
    if data is None:o.empty_display_type='PLAIN_AXES';o.empty_display_size=.65
    return o
def node(nt,kind,pos):
    n=nt.nodes.new(kind);n.location=pos;return n
def link(nt,a,p,c,q):nt.links.new(a.outputs[p],c.inputs[q])
def mat(name,c,m=0,rough=.23,coat=.0):
    mtl=b.data.materials.new(name);mtl.use_nodes=True
    bs=mtl.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*c,1)
    bs.inputs['Metallic'].default_value=m;bs.inputs['Roughness'].default_value=rough
    bs.inputs['Coat Weight'].default_value=coat;bs.inputs['Coat Roughness'].default_value=.095
    mtl.diffuse_color=(*c,1)
    return mtl
def lampmat(name,c,strength):
    m=mat(name,c,.22,.16)
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Emission Color'].default_value=(*c,1);bs.inputs['Emission Strength'].default_value=strength
    return m
def mesh(name,v,f,mt,parent=None,bevel=0):
    d=b.data.meshes.new(name+' | geo');d.from_pydata(v,[],f);d.update()
    o=obj(name,d,parent)
    if mt:d.materials.append(mt)
    if bevel:
        for p in d.polygons:p.use_smooth=True
        bvl=o.modifiers.new('Edge milling','BEVEL');bvl.width=bevel;bvl.segments=4;bvl.limit_method='ANGLE';bvl.angle_limit=.52;bvl.harden_normals=True
        wn=o.modifiers.new('Face weighted polish','WEIGHTED_NORMAL');wn.keep_sharp=True
    return o
def outline(w,h,rr,steps=14):
    path=[]
    for i,(a,b1) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=rr if isinstance(rr,(int,float)) else rr[i]
        for k in range(steps+1):
            ang=(i+k/steps)*pi*.5
            path.append((a*(w*.5-t)+t*cos(ang),b1*(h*.5-t)+t*sin(ang)))
    return path
def plate(name,parent,loc,w,h,d,rr,mt,bv=.01,rot=None):
    p=outline(w,h,rr);n=len(p)
    v=[(x,y,z) for z in (-d*.5,d*.5) for x,y in p]
    f=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    o=mesh(name,v,f,mt,parent,bv);o.location=loc
    if rot:o.rotation_euler=rot
    return o
def cyl(name,parent,loc,radius,h,mt,bv=.006,rot=None,n=80):
    v=[(cos(2*pi*i/n)*radius,sin(2*pi*i/n)*radius,z) for z in (-h*.5,h*.5) for i in range(n)]
    f=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    o=mesh(name,v,f,mt,parent,bv);o.location=loc
    if rot:o.rotation_euler=rot
    return o
def tor(name,parent,loc,R,r,mt):
    n=96;m=10
    v=[((R+r*cos(j*2*pi/m))*cos(i*2*pi/n),(R+r*cos(j*2*pi/m))*sin(i*2*pi/n),r*sin(j*2*pi/m)) for i in range(n) for j in range(m)]
    f=[(i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m) for i in range(n) for j in range(m)]
    o=mesh(name,v,f,mt,parent);o.location=loc
    for p in o.data.polygons:p.use_smooth=True
    return o
def lenscap(name,parent,loc,R,h,mt):
    b.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=24,radius=1)
    o=b.context.object
    for g in list(o.users_collection):g.objects.unlink(o)
    col.objects.link(o);o.parent=parent;o.name=name;o.location=loc;o.scale=(R,R,h)
    for p in o.data.polygons:p.use_smooth=True
    o.data.materials.append(mt)
    return o
grp('01 • Hinge | motion')
arm=b.data.armatures.new('Single pivot • Y');rig=obj('RIG | opening',arm)
rig.show_in_front=True;arm.display_type='STICK'
b.context.view_layer.objects.active=rig;rig.select_set(True);b.ops.object.mode_set(mode='EDIT')
for name,head,tail in [('Anchor.R',(0,0,0),(0,-3,0)),('Fold.L',(0,0,0),(0,3,0))]:
    bn=arm.edit_bones.new(name);bn.head=head;bn.tail=tail
b.ops.object.mode_set(mode='POSE')
bn=rig.pose.bones['Fold.L'];bn.rotation_mode='XYZ';bn.lock_location=(True,True,True);bn.lock_rotation=(True,False,True);bn.lock_scale=(True,True,True)
kfs=[(1,0),(16,0),(82,180),(88,180),(114,105),(151,105),(223,0),(240,0)]
for f,a in kfs:
    bn.rotation_euler[1]=rad(180-a)
    bn.keyframe_insert('rotation_euler',index=1,frame=f,group='Fold.L')
b.ops.object.mode_set(mode='OBJECT')
rig.animation_data.action.name='AN_Hinge | Fold.L • Y'
for fc in rig.animation_data.action.fcurves:
    for p in fc.keyframe_points:p.interpolation='CONSTANT'
s.frame_set(1);b.context.view_layer.update()
for fc in rig.animation_data.action.fcurves:
    for p in fc.keyframe_points:p.interpolation='BEZIER';p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'
rig['Operation']='Fold.L Y rotation = 180 minus included angle in degrees. Rest pose flat. Root stays still.'
for f,t in [(1,'Seam'),(16,'Lift'),(82,'Full display'),(88,'Return'),(114,'105 hold'),(132,'Orbit'),(151,'Release'),(223,'Latch'),(240,'Resolve')]:s.timeline_markers.new(t,frame=f)
base=obj('01 | Anchor • lower body')
lid=obj('02 | Wing • camera shell')
lid.parent=rig;lid.parent_type='BONE';lid.parent_bone='Fold.L';lid.location=(0,-3,0)
def drive(target,prop,expression,idx=None):
    fc=target.driver_add(prop) if idx==None else target.driver_add(prop,idx)
    dr=fc.driver;dr.type='SCRIPTED';v=dr.variables.new();v.name='hinge';v.type='SINGLE_PROP'
    v.targets[0].id=rig;v.targets[0].data_path='pose.bones["Fold.L"].rotation_euler[1]'
    dr.expression=expression
steel=mat('01 | champagne titanium',(.52,.465,.343),.89,.22,.15)
edge=mat('02 | diamond cut brass',(.81,.62,.33),.92,.14,.1)
polish=mat('03 | polished alloy',(.65,.70,.69),.94,.135)
dark=mat('04 | onyx keys',(.023,.032,.036),.62,.25,.28)
black=mat('05 | acoustic black',(.0014,.002,.003),.12,.39)
ebony=mat('06 | ceramic bezel',(.002,.006,.010),.4,.18,.33)
pearl=mat('07 | satin tide',(.112,.31,.315),.46,.305,.26)
ring=mat('08 | smoked titanium',(.075,.098,.11),.91,.19,.12)
sapphire=mat('09 | lens sapphire',(.006,.012,.039),.62,.09,.48)
iris=mat('10 | iris coatings',(.007,.046,.057),.75,.13,.27)
opalg=mat('11 | opal',(.93,.78,.57),.32,.22,.33)
antenna=mat('12 | ceramic breaks',(.08,.11,.103),.21,.33)
orange=mat('13 | amber actuator',(.77,.211,.035),.72,.22)
glint=lampmat('14 | micro reflection',(.045,.33,.49),.36)
# Fine grain on satin cover
nt=pearl.node_tree;bs=nt.nodes.get('Principled BSDF')
n=node(nt,'ShaderNodeTexNoise',(-700,-220));n.inputs['Scale'].default_value=680;n.inputs['Detail'].default_value=2
bump=node(nt,'ShaderNodeBump',(-300,-240));bump.inputs['Strength'].default_value=.13;bump.inputs['Distance'].default_value=.006
link(nt,n,'Fac',bump,'Height');link(nt,bump,'Normal',bs,'Normal')
# micro-machined rails, insulating breaks, polished edges
W=7.32;H=15.56;gap=.068
for sign,par,tag in [(1,base,'Base'),(-1,lid,'Wing')]:
    grp('02 • '+tag+' | architecture')
    def radius(outer,inner):return (outer,inner,inner,outer) if sign==1 else (inner,outer,outer,inner)
    def body(label,start,end,height,z,thick,outer,inner,m,bv):
        return plate(tag+' | '+label,par,(sign*(start+end)*.5,0,z),end-start,height,thick,radius(outer,inner),m,bv)
    body('milled rail',.19,W,H,-.336,.412,.98,.11,steel,.048)
    body('gasket',.18,W-.07,H-.14,-.125,.085,.91,.11,dark,.024)
    body('glass bed',.149,W-.104,H-.208,-.091,.038,.873,.10,ebony,.016)
    body('rear cut',.22,W-.076,H-.152,-.535,.051,.9,.13,edge,.019)
    body('cover',.242,W-.11,H-.22,-.557,.059,.876,.123,pearl if sign<0 else ebony,.024)
    for y in (-5.55,5.55):
        plate(tag+' | separator',par,(sign*(W-.052),y,-.327),.116,.072,.382,.017,antenna,.006)
    for y in [-1,1]:
        plate(tag+' | end band',par,(sign*1.39,y*(H/2-.041),-.333),.075,.092,.38,.013,antenna,.005)
    if sign==1:
        for row in (-1,1):
            for i in range(6):
                cyl('Audio | bored grille',par,(sign*(4.51+i*.22),row*(H/2-.004),-.337),.056,.022,black,.006,(pi/2,0,0),32)
        plate('Type C | cutout',par,(3.08,-H/2-.003,-.333),.96,.255,.023,.125,dark,.007,(pi/2,0,0))
        plate('Type C | inner',par,(3.08,-H/2-.016,-.333),.85,.193,.018,.093,black,.006,(pi/2,0,0))
        plate('Type C | tongue',par,(3.08,-H/2-.027,-.333),.64,.055,.014,.026,steel,.005,(pi/2,0,0))
        for yy,len1,m in [(1.49,1.83,steel),(-.63,1.22,orange)]:
            plate('Controls | recess',par,(W+.002,yy,-.33),.222,len1+.1,.036,.107,dark,.013,(0,pi/2,0))
            plate('Controls | key',par,(W+.036,yy,-.33),.183,len1,.072,.089,m,.025,(0,pi/2,0))
    else:
        for y in [-1,1]:
            cyl('MEMS | aperture',par,(-1.96,y*(H/2+.002),-.32),.041,.018,black,.004,(pi/2,0,0),40)
grp('03 • Optics | floating triple')
# rear deck on rotating side
plate('Island | polished plinth',lid,(-5.54,4.40,-.61),2.46,5.53,.114,1.17,edge,.035)
plate('Island | teal glass',lid,(-5.54,4.40,-.674),2.372,5.448,.099,1.14,ring,.042)
for i,yy in enumerate((6.0,4.4,2.8)):
    center=-5.62
    def C(label,z,rad1,h,mt,bv=.008):
        return cyl('Lens %d | '%(i+1)+label,lid,(center,yy,z),rad1,h,mt,bv)
    def T(label,z,rad1,t,mt):
        return tor('Lens %d | '%(i+1)+label,lid,(center,yy,z),rad1,t,mt)
    C('barrel',-.749,.754,.183,steel,.04)
    T('bague',-.833,.698,.029,edge);C('collar',-.844,.672,.033,ebony)
    T('turned rim',-.863,.574,.008,polish)
    C('optical well',-.864,.539,.018,sapphire)
    for j in range(5):T('baffle',-.876,.491-.024*j,.006,ring)
    C('pupil',-.877,.37,.016,black)
    lenscap('Lens | dome',lid,(center,yy,-.878),.318,.055,iris if i!=0 else sapphire)
    T('coating',-.919,.184,.007,glint)
    lenscap('Lens | pupil',lid,(center,yy,-.931),.124,.019,sapphire)
for yy,mt in [(5.2,opalg),(3.6,ebony)]:
    cyl('Optical | sensor',lid,(-4.815,yy,-.734),.16,.029,polish,.009)
    cyl('Optical | glass',lid,(-4.815,yy,-.751),.135,.022,mt,.01)
# joint endcaps
grp('04 • Spine | pivot')
for val in (-1,1):
    cyl('Pivot | end cap',None,(0,val*7.697,0),.184,.103,steel,.023,(pi/2,0,0))
    cyl('Pivot | halo',None,(0,val*7.749,0),.123,.021,edge,.008,(pi/2,0,0))
    cyl('Pivot | insert',None,(0,val*7.762,0),.089,.016,ring,.005,(pi/2,0,0))

# Tangent bend on a single sheet. Uniform neutral-line length in the fold.
def deform(o,fn):
    for i in range(61):
        key=o.shape_key_add(name='Open %03d'%(180-3*i),from_mix=False)
        key.interpolation='KEY_LINEAR'
        if i: key.data.foreach_set('co',[c for vv in fn(i*pi/60.) for c in vv])
    k=o.data.shape_keys;k.use_relative=False;k.name=o.name+' | bend profiles'
    drive(k,'eval_time','min(600,max(0,hinge*190.9859317102744))')
def spine(th):
    return [(-ra*sin(-.365+(th+.73)*j/48),y,-ra*cos(-.365+(th+.73)*j/48)) for ra in (.55,.184) for y in (-7.694,7.694) for j in range(49)]
fc=[]
for i in range(48):
    fc.extend([(i,i+1,i+50,i+49),(i+98,i+147,i+148,i+99),(i,i+98,i+99,i+1),(i+49,i+50,i+148,i+147)])
fc+=[(0,49,147,98),(48,146,195,97)]
sp=mesh('Expanding spine | laminated hinge',spine(0),fc,steel);deform(sp,spine)
for j,p in enumerate(sp.data.polygons):p.use_smooth=(j%4 in (0,1) and j<192)
grp('05 • Display | continuous LTPO')
oled=mat('15 | Spectrum OLED',(.003,.01,.028),.18,.177,.02)
nt=oled.node_tree;bs=nt.nodes.get('Principled BSDF')
bs.inputs['Specular IOR Level'].default_value=.12
A=7.043;B=7.507;R=.734;half=gap*pi/2
X=[half*j/18 for j in range(19)]+[half+(A-R-half)*j/10 for j in range(1,11)]+[A-R+R*sin(pi*.5*j/18) for j in range(1,19)]
X=[-x for x in reversed(X[1:])]+X
Y=[-1,-.8,-.65,-.5,-.25,0,.25,.5,.65,.8,1]
def smoothcoords(th):
    cr=2*half/th if th>0 else 1.
    st=(cr-gap)*math.tan(th/2) if 1.e-7<th<pi-1.e-6 else (0.0 if th>=pi-1.e-6 else half)
    for v in Y:
        for x in X:
            y=v*(B-R+sqrt(max(0,R*R-max(0,abs(x)-(A-R))**2)))
            if th==0.:yield (x,y,-gap);continue
            if abs(x)<half:
                alpha=(half-x)*th/(2*half)
                yield (st-cr*sin(alpha),y,-gap+cr*(1-cos(alpha)))
            else:
                q=abs(x)+(st-half)
                if x>0:yield(q,y,-gap)
                else:yield(-q*cos(th)-gap*sin(th),y,q*sin(th)-gap*cos(th))
nx=len(X)
V=list(smoothcoords(0.));F=[(i,i+1,i+1+nx,i+nx) for j in range(len(Y)-1) for i in range(j*nx,j*nx+nx-1)]
glass=mesh('FLEX | one unbroken screen',V,F,oled)
uvd=glass.data.uv_layers.new(name='UV | Unrolled')
for p in glass.data.polygons:
    p.use_smooth=True
    for k in p.loop_indices:
        x,y,z=V[glass.data.loops[k].vertex_index]
        uvd.data[k].uv=((x/A+1)/2,(y/B+1)/2)
deform(glass,smoothcoords)
glass.data.materials.append(ebony)
solid=glass.modifiers.new('Display back film','SOLIDIFY');solid.thickness=.009;solid.offset=-1;solid.material_offset=1;solid.material_offset_rim=1;solid.use_quality_normals=True
sm=glass.modifiers.new('Planar OLED surface','WEIGHTED_NORMAL');sm.weight=40;sm.keep_sharp=True
# compact camera pinhole on otherwise continuous panel
cyl('Cover | punch',base,(6.57,7.01,-.065),.142,.01,ebony,.003)
cyl('Cover | optical',base,(6.57,7.01,-.058),.088,.008,sapphire,.002)
# gradient studio world in view and neutral environment light
grp('06 • Studio | luminaires')
world=b.data.worlds.new('Nightfall | cyclorama');world.use_nodes=True;s.world=world
nt=world.node_tree;nt.nodes.clear()
co=node(nt,'ShaderNodeTexCoord',(-1070,100))
d=node(nt,'ShaderNodeVectorMath',(-840,80));d.operation='DISTANCE';d.inputs[1].default_value=(.27,.84,0);link(nt,co,'Window',d,0)
ramp=node(nt,'ShaderNodeValToRGB',(-634,90));cr=ramp.color_ramp;cr.interpolation='B_SPLINE';cr.elements[0].color=(.17,.36,.39,1);cr.elements[1].color=(.002,.006,.017,1)
for f,c in [(.39,(.03,.113,.141,1)),(.67,(.005,.017,.031,1)),(.93,(.001,.005,.01,1))]:
    e=cr.elements.new(f);e.color=c
link(nt,d,'Value',ramp,'Fac')
for f,v in [(1,(.66,.18,0)),(79,(.26,.76,0)),(143,(.32,.28,0)),(210,(.65,.64,0)),(240,(.79,.84,0))]:
    d.inputs[1].default_value=v;d.inputs[1].keyframe_insert('default_value',frame=f)
lpath=node(nt,'ShaderNodeLightPath',(-520,-200))
mix=node(nt,'ShaderNodeMixRGB',(-160,50));mix.inputs[1].default_value=(.085,.115,.142,1)
link(nt,lpath,'Is Camera Ray',mix,0);link(nt,ramp,0,mix,2)
bg=node(nt,'ShaderNodeBackground',(90,0));link(nt,mix,0,bg,0)
wo=node(nt,'ShaderNodeOutputWorld',(340,0));link(nt,bg,0,wo,0)
def aim(o,target,roll=0):
    o.rotation_euler=((Vector(target)-o.location).to_track_quat('-Z','Y')@Quaternion((0,0,1),rad(roll))).to_euler()
def softbox(name,pos,goal,size,sy,w,c,roll=0):
    data=b.data.lights.new(name,'AREA');data.shape='RECTANGLE';data.size=size;data.size_y=sy;data.energy=w;data.color=c
    o=obj(name,data);o.location=pos;aim(o,goal,roll)
    return o
softbox('Key | silk',(-5,3,17),(1,0,1),17,7,2700,(.92,1,1),-15)
softbox('Edge | blue ice',(-11,-7,5),(1,0,0),2.1,19,2100,(.49,.84,1),75)
softbox('Skim | gold',(7,13,8),(1,0,1),15,2,2600,(1,.71,.43),14)
softbox('Under | steel',(-5,-6,-9),(0,0,0),14,4,1400,(.52,.75,1),40)
softbox('Chase | warm',(10,1,-7),(1,0,0),14,1.4,1450,(1,.76,.49),40)
softbox('Cut | horizontal',(4,-13,4),(1,0,2),10,1.25,1200,(.68,.88,1),10)
softbox('Detail | line',(14,-4,4),(1,0,2),10,1.0,710,(.91,1,1),-35)
wand=softbox('Sweep | travelling edge',(1,1,9),(0,0,0),16,.95,1150,(1,.88,.7))
for f,pos in [(1,(6,-7,6)),(45,(3,7,14)),(82,(-13,10,16)),(130,(-6,-6,14)),(178,(2,8,17)),(223,(-6,6,7)),(240,(-9,2,8))]:
    wand.location=pos;aim(wand,(2,0,0),36);wand.keyframe_insert('location',frame=f);wand.keyframe_insert('rotation_euler',frame=f)
grp('07 • Camera | continuous')
cam=obj('CAM_SH010 | unbroken sweep',b.data.cameras.new('Prime • 64 mm'))
s.camera=cam;cam.data.lens=64;cam.data.sensor_width=36;cam.data.clip_start=.05;cam.data.clip_end=1000
focus=obj('EMPTY_CamTarget_SH010 | look')
cam.data.dof.use_dof=True;cam.data.dof.focus_object=focus;cam.data.dof.aperture_fstop=5.6;cam.data.dof.aperture_blades=9
cam.rotation_mode='QUATERNION'
shots=[
 (1,(21,-10,3.8),(6.2,1.6,0),-13),
 (16,(18.6,-6,2.1),(6.45,.65,0),-9),
 (32,(23.2,2.4,5.6),(4.55,.1,1.79),-3),
 (51,(31,9,19),(2.44,.2,3.02),8),
 (69,(26,7,39),(.4,0,1.25),5),
 (82,(19,2,47),(.04,0,-.055),1),
 (96,(23,-6,43),(.26,0,.74),-4),
 (114,(32,-18,22),(2.0,.0,3.2),-7),
 (132,(25,-29,12),(2.2,.0,3.23),-3),
 (151,(14,-35,12),(2.51,0,3.1),6),
 (176,(24,-28,21),(2.92,0,2.77),10),
 (200,(31,-14,19),(3.68,.1,1.21),7),
 (223,(28,-9.5,18),(3.76,.08,.0),-3),
 (240,(26,-7,19.5),(3.79,.1,.0),-6)]
prev=None
adjust=[1.,1.,1.105,1.59,1.45,1.24,1.50,1.60,1.36,1.35,1.36,1.18,1.18,1.255]
for j,(f,pos,target,roll) in enumerate(shots):
    if f in (114,132,151,176): target=(target[0],target[1],target[2]-.70)
    if f in (51,69,82,96):target=(target[0]+.35,target[1],target[2]-.09)
    if f==240:pos=(24.5,-6,22.)
    pos=Vector(target)+(Vector(pos)-Vector(target))*adjust[j]
    cam.location=pos;focus.location=target
    q=(Vector(target)-cam.location).to_track_quat('-Z','Y')@Quaternion((0,0,1),rad(roll))
    if prev and prev.dot(q)<0:q.negate()
    prev=q.copy();cam.rotation_quaternion=q
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);focus.keyframe_insert('location',frame=f)
c=cam.constraints.new('DAMPED_TRACK');c.target=focus;c.track_axis='TRACK_NEGATIVE_Z';c.name='Optical axis | keep framing through bank'
for o in (cam,focus,wand):
    o.animation_data.action.name='AN_'+o.name
    for fc in o.animation_data.action.fcurves:
        for pt in fc.keyframe_points:
            pt.interpolation='BEZIER';pt.handle_left_type=pt.handle_right_type='AUTO_CLAMPED'
for obj1 in b.context.selected_objects:obj1.select_set(False)
rig.select_set(True);b.context.view_layer.objects.active=rig
for area in b.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active;space.overlay.show_overlays=False;space.region_3d.view_perspective='CAMERA'
        space.shading.color_type='MATERIAL'
s.frame_set(132)
for f in [1,82,114,151,223]:
    s.frame_set(f);b.context.view_layer.update()
    print('CHECK',f,round(math.degrees(bn.rotation_euler[1]),3),list(lid.matrix_world.translation),glass.data.shape_keys.eval_time)
# Editable curves stay active; motion samples are an alternate muted take.
source_fc=rig.animation_data.action.fcurves[0]
baked=b.data.actions.new('AN_Fold | baked 24 fps')
chan=baked.fcurves.new(data_path='pose.bones["Fold.L"].rotation_euler',index=1,action_group='Fold.L')
chan.keyframe_points.add(240)
for i,pt in enumerate(chan.keyframe_points):
    pt.co=(i+1,source_fc.evaluate(i+1));pt.interpolation='LINEAR'
chan.update()
tr=rig.animation_data.nla_tracks.new();tr.name='Baked take | muted';tr.mute=True
st=tr.strips.new('Fold.L | 240 frames',1,baked)
s.frame_set(132)


import random as random_lib
import numpy as np
rng=random_lib.Random(30241)
def keys(o,field,rows):
    for f,v in rows:
        setattr(o,field,v)
        o.keyframe_insert(data_path=field,frame=f)
def setkeys(sock,rows):keys(sock,'default_value',rows)
def pause(o):
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for p in fc.keyframe_points:
                p.interpolation='BEZIER';p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'
def pbr(mt):return mt.node_tree.nodes.get('Principled BSDF')
def tint(mt,c,rough,metal):
    q=pbr(mt);q.inputs['Base Color'].default_value=(*c,1);q.inputs['Roughness'].default_value=rough;q.inputs['Metallic'].default_value=metal
    mt.diffuse_color=(*c,1)
tint(pearl,(.020,.035,.079),.324,.63)
tint(steel,(.415,.296,.173),.211,.91)
tint(edge,(.79,.435,.149),.145,.91)
tint(orange,(.82,.328,.068),.18,.85)
tint(iris,(.026,.051,.086),.14,.78)
tint(ring,(.025,.031,.047),.205,.87)
pbr(pearl).inputs['Coat Weight'].default_value=.16
pbr(oled).inputs['Base Color'].default_value=(.0012,.0027,.0088,1)
pbr(oled).inputs['Specular IOR Level'].default_value=.276
pbr(oled).inputs['Roughness'].default_value=.085
nt=oled.node_tree
for n in list(nt.nodes):
    if n.type not in ['OUTPUT_MATERIAL','BSDF_PRINCIPLED']:nt.nodes.remove(n)
nt.animation_data_clear()
bs=pbr(oled)
bs.location=(950,0);nt.nodes.get('Material Output').location=(1270,0)
uv=node(nt,'ShaderNodeTexCoord',(-1360,0))
sep=node(nt,'ShaderNodeSeparateXYZ',(-1140,124));link(nt,uv,'UV',sep,0)
def calc(op,a,b1=None,x=0,y=0):
    n=node(nt,'ShaderNodeMath',(x,y));n.operation=op
    for i,k in enumerate([a,b1]):
        if k is None:continue
        if isinstance(k,(int,float)):n.inputs[i].default_value=k
        else:nt.links.new(k,n.inputs[i])
    return n.outputs[0]
def rampnode(plug,palette,x=0,y=0):
    n=node(nt,'ShaderNodeValToRGB',(x,y));nt.links.new(plug,n.inputs[0]);cr=n.color_ramp
    cr.interpolation='EASE'
    cr.elements[0].color=(*palette[0][1],1);cr.elements[0].position=palette[0][0]
    cr.elements[1].color=(*palette[-1][1],1);cr.elements[1].position=palette[-1][0]
    for a1,c1 in palette[1:-1]:cr.elements.new(a1).color=(*c1,1)
    return n.outputs[0]
ax=calc('ABSOLUTE',calc('SUBTRACT',sep.outputs[0],.5,-980,270),None,-820,250)
ay=calc('SUBTRACT',sep.outputs[1],.49,-980,-20)
pos=node(nt,'ShaderNodeCombineXYZ',(-766,-100));nt.links.new(ax,pos.inputs[0]);nt.links.new(ay,pos.inputs[1])
n=node(nt,'ShaderNodeTexNoise',(-570,-245));n.noise_dimensions='4D';n.inputs['Scale'].default_value=2.1;n.inputs['Detail'].default_value=4.0;n.inputs['Roughness'].default_value=.52
setkeys(n.inputs['W'],[(1,-.3),(83,.08),(144,.42),(223,.91)])
link(nt,pos,0,n,'Vector')
vv=calc('SUBTRACT',n.outputs[0],.5,-365,-240)
dd=node(nt,'ShaderNodeVectorMath',(-530,60));dd.operation='LENGTH';link(nt,pos,0,dd,0)
rr=calc('ADD',dd.outputs['Value'],calc('MULTIPLY',vv,.305,-198,-300),-140,-60)
grad=rampnode(rr,[(0,(.24,.089,.01)),(.08,(.063,.023,.012)),(.24,(.004,.020,.061)),(.33,(.009,.033,.108)),(.405,(.016,.071,.149)),(.431,(.003,.018,.068)),(.52,(.002,.008,.028)),(.62,(.0005,.0015,.01))],75,-100)
wx=calc('MULTIPLY',ax,1.,-566,252)
setkeys(wx.node.inputs[1],[(1,35),(48,8),(82,4.8),(116,4.4),(144,3.3),(195,7),(223,50)])
glow=rampnode(wx,[(0,(5.0,2.2,.54)),(.012,(2.45,.85,.16)),(.052,(.27,.069,.009)),(.3,(.016,.004,.001)),(1,(0,0,0))],-270,242)
mix=node(nt,'ShaderNodeMixRGB',(500,194));mix.blend_type='ADD';nt.links.new(grad,mix.inputs[1]);nt.links.new(glow,mix.inputs[2])
setkeys(mix.inputs[0],[(1,.5),(16,.8),(43,.68),(82,.095),(126,.2),(167,.24),(186,.55),(194,1.65),(207,.97),(222,.4)])
link(nt,mix,0,bs,'Emission Color')
setkeys(bs.inputs['Emission Strength'],[(1,0),(12,.02),(23,1),(45,.74),(82,.45),(116,.6),(147,.64),(183,.61),(194,1.08),(216,1.8),(223,.05)])
# A deep blue corner of sky, contrasting gold edge of the product.
nt=world.node_tree
cr=ramp.color_ramp
sky=[(.031,.064,.147),(.007,.018,.049),(.001,.003,.012),(.0004,.001,.004),(.0002,.00065,.002)]
for item,c1 in zip(cr.elements,sky):item.color=(*c1,1)
next(x for x in nt.nodes if x.type=='MIX_RGB').inputs[1].default_value=(.025,.039,.072,1)
d.inputs[1].default_value=(.4,.6,0)
nt.animation_data_clear()
setkeys(d.inputs[1],[(1,(.58,.35,0)),(72,(.47,.51,0)),(130,(.43,.63,0)),(180,(.54,.48,0)),(240,(.61,.68,0))])
for l in b.data.lights:
    power,clr={'Key':(.34,(.68,.74,1.0)),'Edge':(.51,(.37,.58,1.)),'Skim':(.55,(1.,.56,.237)),'Under':(.38,(.58,.73,1.)),'Chase':(.89,(1.,.68,.324)),'Cut':(.64,(.52,.68,1.0)),'Detail':(.58,(1.,.84,.57)),'Sweep':(.59,(1.,.79,.52))}[l.name.split(' |')[0]]
    l.energy*=power;l.color=clr
# One continuous orbit. The horizon is defined by the long axis of the spine.
cam.animation_data_clear();focus.animation_data_clear()
for c in list(cam.constraints):cam.constraints.remove(c)
cam.data.dof.aperture_fstop=4.8
cam.data.lens=64.
Q=None
for f,p,t,roll in [
(1,(21,-7,2.35),(6.22,.8,0),76),(16,(19,-3.5,.8),(6.2,.1,0),80),
(33,(27,-.2,8.7),(4.1,0,1.98),61),(49,(40,-4.4,32),(2.45,.1,2.87),31),
(66,(21,-4,56),(.5,0,1.14),12),(82,(4,-4.4,56.6),(.0,0,.0),1.5),
(94,(-.8,-7.6,58.7),(.05,0,.55),-5),(113,(24,-18,47),(1.6,.1,2.32),6),
(132,(25,-36,32),(2.27,0,2.9),24),(152,(17,-48,22),(2.32,0,2.94),49),
(174,(30,-34,27),(2.86,.0,2.86),64),(193,(35,-21,23),(3.51,.0,1.7),71),
(211,(34,-13,19),(3.72,-.1,.62),75),(223,(32,-10,19),(3.75,.0,.15),74),
(240,(31,-5,22.5),(3.77,0,.1),71)]:
    adjust={1:1.,16:1.,33:1.36,49:1.45,66:1.118,82:1.063,94:1.06,113:1.194,132:1.192,152:1.089,174:1.165,193:1.065,211:1.,223:1.,240:1.084}
    v=(Vector(p)-Vector(t))*adjust[f];p=v+Vector(t);z=v.normalized();x=Vector((0,1,0)).cross(z).normalized();y=z.cross(x)
    q=Matrix((x,y,z)).transposed().to_quaternion()@Quaternion((0,0,1),rad(roll))
    if Q and Q.dot(q)<0:q.negate()
    Q=q.copy();cam.location=p;cam.rotation_quaternion=q;focus.location=t
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);focus.keyframe_insert('location',frame=f)
pause(cam);pause(focus)
constraint=cam.constraints.new('DAMPED_TRACK');constraint.target=focus;constraint.track_axis='TRACK_NEGATIVE_Z'
cam.animation_data.action.name='AN_Orbit | to the butterfly'
focus.animation_data.action.name='AN_Orbit | subject'
s.frame_set(82);b.context.view_layer.update()
grp('08 • Psyche | gold and ultramarine')
follow=obj('FOLD | optical bisector')
drive(follow,'rotation_euler','hinge/2',1)
heart=obj('FLIGHT | lift',None,follow)
heights=[(1,(0,0,0)),(31,(0,0,.028)),(55,(0,0,.056)),(85,(0,0,.076)),(96,(0,0,.165)),(106,(.0,.08,1.05)),(114,(.04,.43,3.3)),(123,(.07,.52,4.02)),(136,(-.15,.57,4.87)),(146,(-.34,.42,4.45)),(154,(-.25,.26,3.91)),(165,(-.04,.15,1.45)),(179,(0,.01,.1)),(190,(0,0,.046)),(223,(0,0,0))]
keys(heart,'location',heights)
keys(heart,'rotation_euler',[(f,(rad(x),rad(y),rad(z))) for f,x,y,z in [(1,0,0,0),(94,0,0,0),(114,4,-3,4),(127,8,4,16),(139,14,-6,22),(153,8,3,10),(175,0,0,0),(240,0,0,0)]])
keys(heart,'scale',[(f,(x,x,x)) for f,x in [(1,.0001),(20,.005),(31,.39),(50,.86),(74,.985),(86,1.0),(99,.95),(115,.683),(135,.595),(151,.66),(171,.85),(179,.795),(187,.52),(193,.21),(199,.0001),(218,.0001)]])
for f,k,ky in [(171,.85,.85),(179,.76,.795),(187,.264,.62),(193,.031,.39),(199,.0001,.0001)]:
    heart.scale=(k,ky,k);heart.keyframe_insert('scale',frame=f)
pause(heart)
# Exact mirror flight about the hinge, with two independent lifted wing poses.
wings=[]
for sign,name in [(1,'R'),(-1,'L')]:
    att=obj('AXIS | '+name,None,heart)
    drive(att,'rotation_euler',('-' if sign>0 else '')+'hinge/2',1)
    motor=obj('FLUTTER | '+name,None,att)
    keys(motor,'rotation_euler',[(f,(0,-rad(ang)*sign,0)) for f,ang in [
      (1,0),(58,.1),(84,.35),(96,.2),(104,9),(110,-3),(114,21),(119,-26),(124,17),(130,-28),(136,18),(141,-30),(147,17),(153,-13),(158,9),(165,-3),(174,.8),(186,.12),(222,0)]])
    keys(motor,'scale',[(f,(sign,1,q)) for f,q in [(1,.078),(82,.09),(99,.14),(115,.87),(138,1.),(157,.8),(176,.045),(222,.02)]])
    pause(motor);wings.append(motor)


def emissive(name,c,power):
    mt=b.data.materials.new(name);mt.use_nodes=True;nt=mt.node_tree;nt.nodes.clear()
    em=node(nt,'ShaderNodeEmission',(0,0));em.inputs[0].default_value=(*c,1);em.inputs[1].default_value=power
    mo=node(nt,'ShaderNodeOutputMaterial',(220,0));link(nt,em,'Emission',mo,0)
    mt.cycles.emission_sampling='NONE'
    return mt
def thread(name,paths,thick,mt,prnt):
    cu=b.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=1;cu.bevel_depth=thick;cu.bevel_resolution=0
    for path in paths:
        sp=cu.splines.new('POLY');sp.points.add(len(path)-1)
        for pt,value in zip(sp.points,path):
            pt.co=(*value[:3],1);pt.radius=value[3] if len(value)>3 else 1.
    o=obj(name,cu,prnt);cu.materials.append(mt);o.visible_shadow=False
    return o
def twin(o):
    a=o.copy();col.objects.link(a);a.parent=wings[1];a.name=o.name+' • L'
    return o
metal=lampmat('Silk | aureate',(1,.46,.083),.8)
light=emissive('Silk | sun',(1,.55,.135),3.2)
lemon=emissive('Silk | glint',(1,.691,.307),6.35)
amber=emissive('Silk | gilt',(1,.351,.065),.79)
aqua=emissive('Silk | glacier',(.048,.42,1.),.64)
blush=emissive('Silk | pale dawn',(.37,.79,1),1.15)
night=emissive('Silk | blue-black',(.0007,.007,.028),1.)
blue=emissive('Silk | deep ocean',(.025,.135,.62),.88)
sj=emissive('LEPIDOPTERA | silk melange',(1,1,1),1.05)
nt=sj.node_tree
vc=node(nt,'ShaderNodeVertexColor',(-255,0));vc.layer_name='Iridescence'
link(nt,vc,'Color',nt.nodes.get('Emission'),0)
# Stroke over two closed silhouettes, paired forewing and swallow-tailed hindwing.
upper=[(.13,.62),(.68,1.78),(2.18,3.32),(4.54,4.62),(5.73,5.17),(6.50,5.76),(6.64,5.51),(6.43,4.44),(6.35,3.40),(6.49,3.1),(6.15,2.61),(6.19,2.30),(5.8,1.85),(5.79,1.54),(5.18,.96),(4.32,.55),(3.38,.30),(2.36,.035),(1.34,-.17),(.39,-.075),(.13,.08)]
lower=[(.18,.27),(1.14,.85),(3.24,1.38),(4.85,1.06),(5.3,.63),(5.16,-.2),(5.26,-.58),(4.91,-1.18),(4.98,-1.62),(4.41,-2.22),(4.37,-2.7),(3.9,-3.39),(3.84,-4.33),(4.07,-5.47),(4.25,-6.28),(3.85,-5.94),(3.29,-4.42),(2.82,-3.8),(2.39,-4.07),(2.02,-3.5),(1.54,-3.56),(1.21,-3.12),(.78,-2.84),(.58,-2.1),(.31,-.85),(.14,-.23)]
def catmull(points,t):
    w=min(.99999999,max(0.,t))*(len(points)-1);i=int(w);w-=i;w2=w*w;w3=w2*w
    return tuple(.5*(v0*(-w+2*w2-w3)+v1*(2-5*w2+3*w3)+v2*(w+4*w2-3*w3)+v3*(-w2+w3)) for v0,v1,v2,v3 in zip(points[max(0,i-1)],points[i],points[i+1],points[min(i+2,len(points)-1)]))
def wingpt(lob,t,u,h=0):
    tx,ty=catmull(lower if lob else upper,t)
    a=sin(pi*u)
    x=.083+(tx-.083)*u+(.26 if lob else -.12)*a*sin(t*pi)
    y0=(.56 if not lob else .125)-.62*t
    y=y0+(ty-y0)*u+a*((-.29+.41*sin(t*4.9)) if lob else (.43+.37*cos(t*4.2)))
    z=.15+(.005 if lob else .19)+.15*a+.128*u*u*sin(17*t+6*u)+.225*u*u+(.34 if lob else .25)*a*sin(3.12*t)+h
    return (x,y,z)
def flecks(name,shots,mt,anc):
    v=[];f=[]
    for x,y,z,h in shots:
        j=len(v);v.extend([(x+h,y,z),(x-h,y,z),(x,y+h,z),(x,y-h,z),(x,y,z+h),(x,y,z-h)])
        f.extend([(j+i,j+k,j+m) for i,k in ((0,2),(2,1),(1,3),(3,0)) for m in (4,5)])
    o=mesh(name,v,f,mt,anc);o.visible_shadow=False
    return o
def G(x):return math.exp(-x*x)
for lob,label in [(1,'Hind'),(0,'Fore')]:
    verts=[];faces=[];colors=[];M=211;N=94
    for i in range(M):
        t=i/(M-1)
        for j in range(N):
            u=.0008+.9992*j/(N-1)
            verts.append(wingpt(lob,t,u))
            if i<M-1 and j<N-1:
                a=i*N+j;faces.append((a,a+1,a+N+1,a+N))
            w=.48+.34*sin(11*t+5*u)+.13*cos(36*t+u*7)
            v=.55+.45*cos(110*t-1.4*sin(7*u)+4*u)
            k=.25+.52*w+.54*v**4
            band=.735+.063*sin(t*15.3+lob*1.9)+.02*sin(47*t)
            e=G((u-band)/.127)*(.19+.7*w)+.62*G((u-.42-.15*sin(8*t))/.20)
            pale=G((u-band-.03)/.04)*(.17+.7*v**3)
            gold=.84*G((u-.94)/.035)*(.37+.72*v)+.52*G((u-.26)/.16)*w+.54*G((u-band-.072)/.02)*v
            gold+=.52*G((t-(.52 if lob else .29))/.18)*G((u-.85)/.19)
            c=(.003+e*k*.022+pale*.23+gold*1.19,.004+e*k*.255+pale*.37+gold*.415,.022+e*k*.82+pale*.87+gold*.032)
            satin=.085+.91*(.5+.5*cos(33*t-2.6*u+1.8*sin(t*31+3*u)))**1.15
            satin*=.22+.78*(.5+.5*sin(3.6*u+4*t))**.7
            azure=.26*G((u-.64-.094*sin(t*10))/.115)*(.16+.84*w)
            colors.append((c[0]*satin+.012*azure,c[1]*satin+azure*.78,c[2]*satin+azure*1.2,1))
    wing=twin(mesh('Iridescent membrane | '+label,verts,faces,sj,wings[0]))
    shade=wing.data.color_attributes.new(name='Iridescence',type='FLOAT_COLOR',domain='POINT')
    shade.data.foreach_set('color',np.array(colors,dtype='f').ravel())
    for face in wing.data.polygons:face.use_smooth=True
    # Each filament is a tapered 3D curve. Radial bands and veins follow the folds in the silk.
    def makepaths(note,paths,thick,mt):return twin(thread(label+' | '+note,paths,thick,mt,wings[0]))
    makepaths('traced perimeter',[[wingpt(lob,k/269,1,.017) for k in range(270)]],.019,light)
    makepaths('slip edge',[[wingpt(lob,k/245,u,.021) for k in range(246)] for u in (.915,.955,.972)],.0083,amber)
    branches=[.072,.16,.259,.319,.398,.462,.553,.648,.745,.841,.922] if not lob else [.11,.207,.282,.366,.442,.548,.623,.706,.811,.902]
    for note,thick,mt,offset in [('ribs',.0205,night,-.004),('sunny ribs',.0112,light,.0)]:
        makepaths(note,[[(*wingpt(lob,t+.034*sin(pi*a/46)*sin(t*9)+offset,a/46,.025),.52+.66*sin(pi*a/46)) for a in range(47)] for t in branches],thick,mt)
    for ntot,note,mt,thick in [(92,'meridian',blue,.005),(71,'gauze',aqua,.0048),(54,'goldwork',amber,.0038),(24,'lit threads',light,.0048),(30,'cold threads',blush,.0048)]:
        arcs=[]
        for j in range(ntot):
            t=rng.uniform(.021,.982)
            aa=rng.uniform(.017,.52);bb=rng.uniform(.68,1.006)
            if mt==light:aa=rng.choice((.04,.71,.5));bb=rng.uniform(.855,1.01)
            pb=.037*rng.uniform(-.5,1.)
            arcs.append([(*wingpt(lob,t+pb*sin(pi*l/28),aa+(bb-aa)*l/28,.032),.028+sin(pi*l/28)**.53) for l in range(29)])
        makepaths(note,arcs,thick,mt)
    for j,matc in enumerate([lemon,aqua,light]):
        fleck=[]
        for k in range([315,550,553][j]):
            t=rng.random();u=rng.choice([rng.uniform(.27,1.01),.947+rng.gauss(0,.055),.761+.089*sin(t*17)+rng.gauss(0,.058)])
            rad1=.0035+.016*rng.random()**4
            fleck.append((*wingpt(lob,t,u,rng.uniform(.041,.1)),rad1))
        twin(flecks(label+' | scales '+str(j),fleck,matc,wings[0]))
    # Silk flies just beyond the trailing edge, especially at the tips.
    sweep=[]
    for j in range(22):
        t=rng.uniform(.32,.71) if lob else rng.uniform(.16,.39)
        st=rng.uniform(.42,.71);end=rng.uniform(1.01,1.216)
        sweep.append([(*wingpt(lob,t+.045*sin(pi*l/45),st+(end-st)*l/45,.057),.03+.98*sin(pi*l/45)) for l in range(46)])
    makepaths('wisps',sweep,.0054,light)
# Thorax, abdomen, gold joints, antennae.
for k in range(9):
    yy=-.15-k*.197;rw=.15-k*.012
    lenscap('Abdomen | segment',heart,(0,yy,.15),rw,.145,edge if k%3 else metal).scale=(rw,.166,rw*.74)
for yy,r1,hh,mt in [(.31,.185,.49,edge),(.8,.168,.199,metal),(.37,.082,.47,light)]:
    lenscap('Body | jewel',heart,(0,yy,.204 if mt!=light else .33),r1,.13,mt).scale=(r1,hh,r1*.75)
for i in (-1,1):
    line=[(i*(.062+.31*q+.61*q*q),.77+2.28*q-.18*q*q*q,.49+.42*q,1.16-.44*q) for q in [j/28 for j in range(29)]]
    thread('Antenna | fine arcs',[line],.023,lemon,heart)
    lenscap('Antenna | bead',heart,line[-1][:3],.048,.043,lemon)
# A gilt imprint left on the ceramic back, built from the actual outline.
foil=lampmat('Impression | foil',(1.,.509,.095),.59)
setkeys(pbr(foil).inputs['Emission Strength'],[(1,.14),(180,.11),(213,.13),(223,.26),(232,2.3),(240,.82)])
stamp=obj('Crest | embossed wing',None,lid);stamp.location=(-3.75,-.65,-.596);stamp.scale=(.133,.133,.095)
for sign in (-1,1):
    for lob in [0,1]:
        def stamp_pt(t,u):
            X1,Y1,Z1=wingpt(lob,t,u)
            return (sign*X1,Y1,0)
        paths=[[stamp_pt(k/159,1) for k in range(160)]]+[[stamp_pt(t,u/32) for u in range(33)] for t in [.22,.36,.55,.76]]
        thread('Crest | engraved silk',paths,.048,foil,stamp)
thread('Crest | spine',[[(0,-1.95,0),(0,1.,0)]],.085,foil,stamp)


# Gold light caught between the rails.
grp('09 • Dust | backlight')
goldbeam=emissive('Gleam | last line',(1.,.419,.073),.01)
em=goldbeam.node_tree.nodes.get('Emission')
setkeys(em.inputs[1],[(1,.0),(8,1.4),(14,6),(21,1.2),(33,0),(199,0),(214,.08),(223,6.8),(231,2.9),(239,.075),(240,.002)])
seam=thread('Closure | one filament',[[(7.352,y*.1,0,.005+cos(pi*y/134)**.75) for y in range(-67,68)]],.021,goldbeam,base)
keys(seam,'scale',[(f,(1,k,k)) for f,k in [(1,.003),(14,.92),(22,.49),(31,.0001),(202,.0001),(211,.31),(222,.88),(230,.58),(240,.0001)]])
flare=obj('Reveal | glow',b.data.lights.new('Clasp | amber light','POINT'),base);flare.data.color=(1.,.31,.058);flare.data.shadow_soft_size=.65
keys(flare.data,'energy',[(1,.05),(13,5),(23,.43),(38,0),(200,0),(215,.56),(223,5.5),(240,.01)])
keys(flare,'location',[(1,(7.76,-3,0)),(20,(7.64,2,0)),(206,(7.64,2,0)),(236,(7.64,-1.2,0))])
# Floating particles and a scattering of curved threads in the background.
for i,mt in enumerate([light,amber,aqua,lemon]):
    motes=[]
    for j in range([255,175,160,70][i]):
        a=rng.random()*2*pi;r1=9.+22*rng.random()**1.25
        x=r1*cos(a);y=.69*r1*sin(a);z=rng.uniform(-16,-2)
        motes.append((x,y,z,.005+rng.random()**6*.037))
    dust=flecks('Scattered stars '+str(i),motes,mt,follow)
    keys(dust,'rotation_euler',[(1,(0,0,i)),(240,(0,0,i+(-.48 if i%2 else .62)))])
for i in range(2):
    a1=[]
    for j in range(277):
        x=rng.choice([-1,1])*rng.uniform(1.95,6.85)
        y=rng.gauss(.14,.52)*abs(x)*1.24
        z=rng.uniform(.27,3.12)
        a1.append((x,y,z,.005+rng.random()**3*.019))
    layer=flecks('Rising light '+str(i),a1,lemon if i else amber,follow)
    keys(layer,'scale',[(f,(k,k,k)) for f,k in [(1,.0001),(22,.001),(55,.77),(89,1.1),(143,1.67),(175,1.13),(187,.73),(197,.025),(202,.0001)]])
    keys(layer,'rotation_euler',[(10,(0,.0,-.5+i)),(147,(0,.0,.14+i)),(212,(0,.0,-.42+i))])
# Soft optical halation. No retiming, no layers from outside the scene.
s.use_nodes=True
nt=s.node_tree;nt.nodes.clear()
rl=node(nt,'CompositorNodeRLayers',(-450,0))
gl=node(nt,'CompositorNodeGlare',(-210,0));gl.glare_type='FOG_GLOW';gl.quality='MEDIUM'
if 'Threshold' in gl.inputs:gl.inputs['Threshold'].default_value=1.16
if 'Size' in gl.inputs:gl.inputs['Size'].default_value=.63
if 'Strength' in gl.inputs:gl.inputs['Strength'].default_value=.69
outn=node(nt,'CompositorNodeComposite',(120,0))
link(nt,rl,0,gl,0);link(nt,gl,0,outn,0)
r.use_compositing=True
s.view_settings.exposure=-.025
s.frame_set(82);b.context.view_layer.update()
s['Artwork']='Lightwing | 10s | All materials and wing geometry procedural. No image dependencies.'
b.ops.wm.save_as_mainfile(filepath=str(D/'01_project'/'FoldLight.blend'),compress=False,relative_remap=False)
print('ART_OK',len(s.objects),len(b.data.materials))
