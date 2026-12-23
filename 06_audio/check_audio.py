"""Non-destructive verification: python check_audio.py new_test_directory
Requires Python 3.12, NumPy and FFmpeg. This repeats synthesis under the test directory.
"""
import wave, numpy as np, subprocess as sp, hashlib,json,re,sys
from pathlib import Path
root=Path(__file__).resolve().parent
test=Path(sys.argv[1]).resolve()
assert not test.exists(), 'Select a new test folder'
sp.run([sys.executable,'-B',root/'synth.py',test],check=True)
def sha(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def db(x):
    return round(20*np.log10(max(np.abs(x)/8388608,1e-12)),4)
files={}
def raw(name):
    p=root/(name+'.wav')
    assert sha(p)==sha(test/p.name)
    with wave.open(str(p),'rb') as w:
        params=(w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())
        assert params==(2,3,48000,480000),params
        data=np.frombuffer(w.readframes(480000),'u1').reshape(-1,2,3).astype('i4')
        data=((data[:,:,0]<<8)+(data[:,:,1]<<16)+(data[:,:,2]<<24))>>8
    assert np.max(np.abs(data))<8388607 and np.max(np.abs(data[[0,-1]]))<10
    files[name]={'sha256':sha(p),'declared_duration_s':10,'stereo_samples':len(data),
       'peak_dBFS':float(db(np.abs(data).max())),'rms_dBFS':float(db(np.sqrt(np.mean(data.astype('f8')**2)))),
       'stereo_correlation':round(float(np.corrcoef(data.T)[0,1]),5)}
    return data
music,air,mech,mix=map(raw,['Score','Air','Mechanism','Mix'])
mx=int(np.max(np.abs(mix-music-air-mech)))
assert mx==0
assert files['Mix']['stereo_correlation']>.1
def metrics(source):
    text=sp.run(['ffmpeg','-v','info','-nostats','-hide_banner','-i',source,'-af','ebur128=peak=true:framelog=verbose','-f','null','-'],check=True,capture_output=True).stderr.decode('utf8',errors='replace')
    return [float(re.search(r'(?m)\s+'+tag+r':\s+(-?\d+\.\d+)\s+',text)[1]) for tag in ('I','Peak','LRA')]
lufs,peak,lra=metrics(root/'Mix.wav')
assert -18<=lufs<=-15 and peak<=-1.5
def event(f,layer):
    i=(f-1)*2000
    y=np.max(np.abs(layer[i:i+2000]),axis=1)
    return {'frame':f,'start_sample':i,'cue_sec':round(i/48000,8),'first_frame_peak_offset_ms':round(float(np.argmax(y))/48,3),'first_frame_peak_dBFS':float(db(y.max()))}
mount=[event(f,mech) for f in (16,82,88,114,151,223)]
wing=[event(f,air) for f in (114,124,136,147)]
assert mount[-1]['start_sample']==444000
assert mount[-1]['first_frame_peak_offset_ms']<12
assert np.abs(mech[0:30000]).max()==0
fx=test/'test.m4a'
sp.run(['ffmpeg','-nostdin','-v','error','-i',root/'Mix.wav','-c:a','aac','-b:a','320k','-t','10',fx],check=True)
aaclufs,aacpeak,_=metrics(fx)
assert abs(aaclufs-lufs)<.5 and aacpeak<=-1.0
report={'mix_subtract_stems_max_abs':mx,'shared_format':'Original stereo PCM24 at 48000 Hz. No external audio sources.',
        'byte_identical_to_second_run':True,'files':files,'mechanical_anchors':mount,'wing_anchors':wing,
        'ebur128_integrated_LUFS':lufs,'ebur128_true_peak_dBTP':peak,'ebur128_loudness_range_LU':lra,
        'test_aac_320k_LUFS':aaclufs,'test_aac_320k_true_peak_dBTP':aacpeak}
(test/'Audio_QA.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,indent=2))
