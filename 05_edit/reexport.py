"""FoldLight • editable SH010. Run with Blender 4.5.17, FFmpeg and FFprobe on PATH.
blender -b --factory-startup --python-exit-code 1 -P reexport.py -- PACKAGE --check
Use --check or --reexport PATH.mp4 to open an existing edit without resaving it.
"""
from pathlib import Path
import argparse, json, shutil, struct, subprocess as sp, sys, tempfile
import bpy

args = argparse.ArgumentParser()
args.add_argument('package',type=Path)
mode = args.add_mutually_exclusive_group()
mode.add_argument('--check',action='store_true')
mode.add_argument('--reexport',type=Path)
opt = args.parse_args(sys.argv[sys.argv.index('--')+1:])
root = opt.package.resolve()
assert bpy.app.version==(4,5,17)
W,H=1920,1080
if opt.reexport and opt.reexport.resolve().exists(): raise SystemExit('Select an unused export path.')
image_dir = root/'04_render/SH010'
snd_dir = root/'06_audio'
blend = root/'05_edit/FoldLight_Edit.blend'
movie = opt.reexport.resolve() if opt.reexport else root/'07_output/FoldLight.mp4'
files = [f'{n:04d}.png' for n in range(1,241)]
mix = snd_dir/'Mix.wav'
waves = sorted(p for p in snd_dir.glob('*.wav') if p!=mix)+[mix]
FF=['ffmpeg','-v','error','-nostdin','-xerror']

def inspect():
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=True,use_scripts=False)
    s=bpy.context.scene
    ed=s.sequence_editor
    r=s.render
    assert (s.frame_start,s.frame_end,r.fps,r.fps_base)==(1,240,24,1)
    assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(W,H,100)
    assert r.use_sequencer and not r.use_compositing and not bpy.data.libraries
    assert len(ed.strips)==1+len(waves)
    assert sum(not a.mute for a in ed.strips if a.type=='SOUND')==1
    for a in ed.strips:
        assert (a.frame_final_start,a.frame_final_end)==(1,241),a.name
        if a.type=='IMAGE':
            assert not a.mute and [x.filename for x in a.elements]==files
            assert a.directory.startswith('//') and Path(bpy.path.abspath(a.directory)).resolve()==image_dir
            assert a.colorspace_settings.name==s.sequencer_colorspace_settings.name=='sRGB'
            assert s.view_settings.view_transform=='Standard'
        else:
            path=Path(bpy.path.abspath(a.sound.filepath)).resolve()
            assert a.sound.filepath.startswith('//') and path in waves and path.is_file()
            assert a.volume==1 and a.mute==(path!=mix)
    bpy.ops.file.report_missing_files()
    print('VSE_CHECK_OK',W,H,240,'Standard sRGB',len(waves),'WAV, mix only active, all relative',flush=True)
    return s

def export(s,work):
    wave=work/'replay.wav'
    ok=bpy.ops.sound.mixdown(filepath=str(wave),check_existing=False,relative_path=False,
           container='WAV',codec='PCM',channels='STEREO',format='S24',mixrate=48000)
    assert 'FINISHED' in ok and wave.is_file()
    def pcm(p):return sp.check_output(FF+['-i',str(p),'-t','10','-f','s24le','-'])
    original,edited=pcm(mix),pcm(wave)
    assert len(edited)==len(original)==2880000
    if original!=edited:
        import numpy as np
        def vals(z):
            b=np.frombuffer(z,dtype='u1').reshape(-1,3).astype('i4')
            return ((b[:,0]<<8)+(b[:,1]<<16)+(b[:,2]<<24))>>8
        diff=np.abs(vals(original)-vals(edited))
        delta=int(diff.max())
        print('Mix deviation peak and mean, 24-bit units',delta,float(diff.mean()),'peak sample',int(diff.argmax()//2))
        assert delta<=128 and float(diff.mean())<=1
    print('VSE_SOUND_OK 480000 samples x 2',flush=True)
    r=s.render
    r.filepath=str(work/'####')
    r.use_overwrite,r.use_placeholder=True,False
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode,r.image_settings.color_depth='RGB','16'
    r.image_settings.compression=0
    temp=work/'Master.mp4'
    cmd=FF+['-framerate','24','-f','image2pipe','-c:v','png','-i','pipe:0','-i',str(wave),
       '-map','0:v:0','-map','1:a:0','-af','atrim=end_sample=480000,asetpts=PTS-STARTPTS',
       '-vf','format=gbrp16le,zscale=matrixin=gbr:matrix=709:rin=full:r=limited:filter=lanczos:dither=error_diffusion,format=yuv420p,setsar=1',
       '-c:v','libx264','-crf','13','-preset','medium','-profile:v','high','-level:v','4.1',
       '-maxrate','38M','-bufsize','50M','-g','24','-x264-params','aq-mode=3:aq-strength=0.95',
       '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
       '-c:a','aac','-ar','48000','-ac','2','-b:a','320k','-map_metadata','-1',
       '-movflags','+faststart+write_colr','-video_track_timescale','24000','-t','10',str(temp)]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for idx in range(1,241):
            s.frame_set(idx)
            shot=work/'current.png'
            r.filepath=str(shot)
            ok=bpy.ops.render.render(write_still=True)
            assert 'FINISHED' in ok
            data=shot.read_bytes()
            assert struct.unpack_from('>IIBB',data,16)==(W,H,16,2)
            proc.stdin.write(data)
            if idx%24==0:print('VSE_EXPORT',idx,flush=True)
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('FFmpeg encode failed')
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(temp)]))
    vid,aud=info['streams']
    assert (vid['codec_name'],vid['width'],vid['height'],vid['nb_frames'],vid['avg_frame_rate'])==('h264',W,H,'240','24/1')
    assert aud['codec_name']=='aac' and aud['sample_rate']=='48000' and aud['channels']==2
    assert float(vid['duration'])==float(aud['duration'])==10
    with temp.open('rb') as src, movie.open('xb') as dest:
        shutil.copyfileobj(src,dest,1024*1024)
    print('VSE_EXPORT_OK H.264 240 frames 24 fps / AAC stereo 48000 / 10.000 seconds',flush=True)

for name in files:
    with (image_dir/name).open('rb') as f:
        assert struct.unpack_from('>IIBB',f.read(26),16)==(W,H,16,2),name
if not opt.check and not opt.reexport:raise SystemExit('Choose --check or --reexport OUT.mp4.')
scene=inspect()
if not opt.check:
    movie.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=movie.parent,prefix='vse_') as scratch:
        export(scene,Path(scratch))
