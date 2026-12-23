"""Blender 4.5.17 / SH010. Lightwing. Check mechanical pose and flag framing after the opening detail.
blender -b 01_project/FoldLight.blend --python-exit-code 1 -P 03_cache/SH010/check_motion.py -- OUTPUT_FOLDER
"""
import bpy as b, numpy as np, math,json,sys,csv
from pathlib import Path
from mathutils import Vector
s=b.context.scene
assert __debug__, 'Do not disable audit assertions'
assert s.name=='SH010 | FoldLight' and b.app.version[:3]==(4,5,17)
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1920,1080,100)
assert s.render.fps_base==1 and s.render.engine=='CYCLES'
assert (s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth)==('PNG','RGB','16')
dest=Path(sys.argv[sys.argv.index('--')+1])
dest.mkdir(parents=True,exist_ok=True)
O=s.objects
rig=O['RIG | opening'];lower=O['01 | Anchor • lower body'];wing=O['02 | Wing • camera shell'];display=O['FLEX | one unbroken screen']
cam=s.camera;rt=b.context.evaluated_depsgraph_get()
imgs=[i for i in b.data.images if i.source=='FILE' and not i.packed_file]
assert cam is not None and cam.type=='CAMERA'
assert len(imgs)<=1 and all(i.filepath.startswith('//') and Path(b.path.abspath(i.filepath)).is_file() for i in imgs)
assert not b.data.libraries
b.ops.file.report_missing_files()
assert s.frame_start==1 and s.frame_end==240 and s.render.fps==24 and len([o for o in O if o.type=='CAMERA'])==1
assert len(rig.animation_data.nla_tracks)==1 and rig.animation_data.nla_tracks[0].mute
sample=rig.animation_data.nla_tracks[0].strips[0].action.fcurves[0]
assert len(sample.keyframe_points)==240
def getverts(d):
    arr=np.empty((len(d.vertices),3),dtype=np.float32)
    d.vertices.foreach_get('co',arr.ravel())
    return arr.astype('f8')
def pos(verts,m):
    a=np.asarray(m)
    return verts @ a[:3,:3].T+a[:3,3]
def pointset(par):
    # Only rigid phone parts. Leave light dust, butterfly, flexible OLED and common spine out.
    tags=('Base | ','Wing | ','Audio | ','Type C | ','Controls | ','MEMS | ','Island | ',
          'Lens 1 | ','Lens 2 | ','Lens 3 | ','Lens | ','Optical | ','Cover | ')
    v=[]
    for child in par.children:
        if child.type!='MESH' or not child.name.startswith(tags):continue
        vv=getverts(child.evaluated_get(rt).data)
        v.append(pos(vv,child.matrix_local))
    return np.vstack(v)
s.frame_set(82);b.context.view_layer.update()
lo,hi=pointset(lower),pointset(wing)
faces=len(display.data.polygons);nn=len(display.data.vertices)
# check UV continuity including crease
uv=display.data.uv_layers.active
pervertex={}
for loop in display.data.loops:
    pair=tuple(uv.data[loop.index].uv)
    assert pair==pervertex.setdefault(loop.vertex_index,pair)
assert len(pervertex)==nn
assert nn==1023 and faces==920 and all(len(poly.vertices)==4 for poly in display.data.polygons)
assert np.isfinite(np.asarray(list(pervertex.values()))).all()
ncol=sum(1 for v in display.data.vertices if abs(v.co.y)<1.e-5)
nrows=nn//ncol
assert nrows*ncol==nn and nrows%2==1
def pose():
    current=display.evaluated_get(rt)
    return getverts(current.data)[:nn].reshape(nrows,ncol,3)
flat=pose()
assert np.ptp(flat[:,:,2])<1.e-4
def arcs(p):
    return np.linalg.norm(np.diff(p,axis=1),axis=-1).sum(axis=-1)
L0=arcs(flat);rows=[]
frame_warnings=[]
def view_points(points,frame):
    # Use Blender's own projection including animated focal length and lens shifts.
    camera=cam.evaluated_get(rt)
    rr=s.render
    projection=camera.calc_matrix_camera(rt,x=rr.resolution_x,y=rr.resolution_y,
                                         scale_x=rr.pixel_aspect_x,scale_y=rr.pixel_aspect_y)
    mp=np.asarray(projection@camera.matrix_world.normalized().inverted(),dtype=np.float64)
    clip=points@mp[:,:3].T+mp[:,3]
    if np.min(clip[:,3])<=0:
        margin=-1.0
        issue='behind camera'
    else:
        ndc=clip[:,:3]/clip[:,3,None]
        margin=round(float((1-np.abs(ndc[:,:2]).max())*.5),6)
        issue=('near/far clip' if np.abs(ndc[:,2]).max()>1.000001 else
               'outside image' if margin<0 else 'close to image edge' if margin<.032 else '')
    if frame>=50 and issue:
        frame_warnings.append(dict(frame=frame,margin_fraction=margin,issue=issue))
    return margin
for f in range(1,241):
    s.frame_set(f);b.context.view_layer.update()
    t=rig.pose.bones['Fold.L'].rotation_euler[1]
    assert abs(sample.evaluate(f)-t)<1.e-5
    # included angle from actual moving and fixed chassis transforms
    right=lower.matrix_world.to_3x3()@Vector((1,0,0));left=wing.matrix_world.to_3x3()@Vector((-1,0,0))
    a=math.degrees(math.atan2(right.cross(left).length,right.dot(left)))
    assert abs(math.degrees(t)+a-180)<.001,(f,a,t)
    assert wing.matrix_world.translation.length<1e-5
    # supporting planes give a lower bound on distance between parts on opposite sides
    E=np.array([math.cos(t/2),0,-math.sin(t/2)])
    Q=pos(hi,wing.matrix_world)
    minsep=(np.min(lo@E)-np.max(Q@E))*10
    assert minsep>0,(f,minsep)
    panel=pose();arc=arcs(panel)
    d=float(np.max(np.abs(arc/L0-1))*100)
    links=np.linalg.norm(np.diff(panel[nrows//2],axis=0),axis=1)
    assert np.min(links)>1.e-5
    margin=view_points(np.vstack([lo,Q]),f)
    cx,cy,cz=cam.matrix_world.translation
    qw,qx,qy,qz=cam.matrix_world.to_quaternion()
    rows.append([f,(f-1)/24,a,t,cx,cy,cz,qw,qx,qy,qz,cam.data.lens,arc[nrows//2]*10,d,minsep,margin])
    if f in (1,44,50,82,114,120,132,151,182,223,240):print('POSE',f,'open',round(a,5),'margin',margin,'bound(mm)',round(minsep,4),'arc change %',round(d,4))
A=np.array(rows)
assert len(np.unique(A[:,4:7],axis=0))==240
assert np.allclose(A[113:151,2],105,atol=.0001,rtol=0)
assert np.min(A[81:88,2])>=179.999 and np.max(A[222:,2])<.0001 and np.max(A[:16,2])<.0001
for a1,a2,direction in [(16,82,1),(88,114,-1),(151,223,-1)]:
    assert np.min(np.diff(A[a1-1:a2,2])*direction)>-.0001
assert np.max(A[:,13])<1
print('FRAMING_WARNINGS_FROM_F50',len(frame_warnings),frame_warnings)
print('MIN_MARGIN_F50_ON',round(float(np.min(A[49:,15])),6),'frame',50+int(np.argmin(A[49:,15])))
result={'version':b.app.version_string,'scene':s.name,'root_motion':'fixed pivot; keyed camera with 240 distinct centers','frames':len(A),'hinge_baked_samples':len(sample.keyframe_points),'columns':ncol,'rows':nrows,'screen_surface_vertices':nn,'screen_quads':faces,'uv_splits':0,'flat_angle_deg':float(A[81,2]),'hold_deg':[float(A[113:151,2].min()),float(A[113:151,2].max())],'hold_frames':38,'closure_deg':float(A[222,2]),'camera_centers':int(len(np.unique(A[:,4:7],axis=0))),'min_rigid_body_separation_bound_mm':round(float(A[:,14].min()),6),'rigid_test':'Evaluated vertices of rigid chassis, ports, controls, cameras and optics projected onto the separating direction. Excludes flexible OLED, spine, butterfly and light effects.','max_cross_section_arc_length_delta_percent':round(float(A[:,13].max()),6),'section_method':'Across OLED on all 11 rows, sum of edge lengths vs fully open, not local strain.','min_projected_body_margin_f82_on':float(A[81:,15].min()),'relative_images':[im.filepath for im in imgs],'external_libraries':len(b.data.libraries),'objects':len(O),'mesh_objects':len([o for o in O if o.type=='MESH']),'lights':len([o for o in O if o.type=='LIGHT']),'engine':s.render.engine,'sample_limit':s.cycles.samples,'color':[s.view_settings.view_transform,s.view_settings.look]}
result.update(edition='Lightwing',framing_warnings=frame_warnings,
              framing_note='Rigid handset only from frame 50. A negative margin indicates cropping. Warnings do not invalidate the motion checks.',
              min_projected_body_margin_f50_on=float(A[49:,15].min()),
              min_margin_frame_f50_on=50+int(np.argmin(A[49:,15])),
              packed_images=[i.name for i in b.data.images if i.source=='FILE' and i.packed_file])
with (dest/'motion.csv').open('w',encoding='utf8',newline='') as g:
    w=csv.writer(g);w.writerow('frame,time_s,open_deg,hinge_y_rad,camera_x_cm,camera_y_cm,camera_z_cm,qw,qx,qy,qz,lens_mm,screen_midline_mm,max_row_change_pct,chassis_sep_lower_bound_mm,body_safe_margin_fraction'.split(','))
    w.writerows([[r[0]]+[round(v,9) for v in r[1:]] for r in rows])
(dest/'mechanics.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
print(json.dumps(result,ensure_ascii=False))
print('MOTION_AUDIT_OK')
