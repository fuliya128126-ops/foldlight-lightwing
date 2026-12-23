"""Lightwing / FoldLight. An original ten-second cue for a single shot.
Rebuild with Python 3.12 + NumPy 2.2.6: python synth.py new_folder
No external input files or samples. All times use the first picture frame as zero.
Stems are stereo PCM24 at 48 kHz. Sum Score + Air + Mechanism at unity.
"""
from pathlib import Path
import math, wave, sys
import numpy as np

S=48000
N=10*S
TAU=math.tau
rng=np.random.default_rng(4657201)
timeline=np.arange(N)/S
def frame(n): return (n-1)/24
lift,open_,back,hold,fold,latch = map(frame,(16,82,88,114,151,223))
wings=list(map(frame,(114,124,136,147)))
def axis(d):return np.arange(round(d*S))/S
def hz(m):return 440*2**((m-69)/12)
def sm(v):
    x=np.clip(v,0.,1.)
    return x*x*(3-2*x)
def gate(t,a,d,r):
    return sm(t/a)*sm((d-t)/r)
def sine(f,t,p=0):return np.sin(TAU*f*t+p)
def band(n,low,high):
    x=np.fft.rfft(rng.standard_normal(n))
    bins=np.fft.rfftfreq(n,1/S)
    shape=sm((bins-low*.55)/(low*.8))*sm((high*1.42-bins)/(high*.82))
    x=np.fft.irfft(x*shape,n=n)
    return x/np.std(x)
def place(bus,onset,y,level,pan=0):
    start=round(S*onset)
    n=min(len(y),N-start)
    if n<=0:return
    if np.ndim(pan):pan=pan[:n]
    bus[start:start+n,0]+=level*y[:n]*np.sqrt(.5-.5*pan)
    bus[start:start+n,1]+=level*y[:n]*np.sqrt(.5+.5*pan)
def buf():return np.zeros((N,2),dtype='f8')

# Separate early reflections and diffusing tails, synthesized in three bands.
def room(bus,amount,rt60,predelay):
    refl=np.array([.0051,.0168,.0326,.0419,.0634,.0878])
    t=axis(rt60)
    delay=round(predelay*S)
    n=1<<(len(t)+N+delay).bit_length()
    wet=buf()
    for ch in range(2):
        ir=0.
        for a,b,tr,g in [(155,690,.94,.85),(650,2600,.74,.73),(2250,8750,.44,.27)]:
            z=band(len(t),a,b)*np.exp(-6.908*t/(rt60*tr))
            ir+=z*g*np.sqrt((b-a)/2400)
        ir*=gate(t,.026,rt60,.23)
        ir/=np.linalg.norm(ir)
        for s,w in zip(refl,[.31,-.25,.26,.19,-.12,.08]):
            ir[round((s+rng.uniform(-.002,.002))*S)]+=w
        dry=bus[:,ch]*.65+bus[:,1-ch]*.35
        conv=np.fft.irfft(np.fft.rfft(ir,n)*np.fft.rfft(dry,n),n)
        wet[delay:,ch]=conv[:N-delay]
    bus+=wet*amount

keys,velvet,low,silk,metal=[buf() for _ in range(5)]
# Felt hammer, three slightly detuned strings per key and sympathetic resonances.
def felt(at,m,g,p,d=2.65,touch=.65):
    f=hz(m)
    t=axis(d)
    attack=.0045-.002*touch
    env=gate(t,attack,d,min(.45,d*.55))
    for i,det in enumerate([.99906,1.,1.00073]):
        z=0
        tension=TAU*f*det*(t+.000029*(1-np.exp(-t/.038)))
        for k,level in enumerate([1,.46,.22,.115,.055,.039,.022,.015,.008],1):
            stiff=k*np.sqrt(1+.00021*(k*k-1))
            if f*stiff>7500:break
            damp=(.94/(k**.7))*(440/f)**.34
            a=level*(.58+.7*touch if k!=1 else 1)
            pp=rng.uniform(-.23,.23)+k*.24
            z+=a*np.sin(tension*stiff+pp)*(.64*np.exp(-t/(damp*.76))+.36*np.exp(-t/(damp*1.8)))
        place(keys,at+i*.00076,env*z,g*[.29,.46,.32][i],p+(i-1)*.29)
    hammer=(band(len(t),390,2450)*.16+band(len(t),2600,6600)*.047)*np.exp(-t/.009)
    hammer+=(sine(170,t)*.27+sine(258,t)*.17)*np.exp(-t/.04)
    place(keys,at,hammer*env,g*touch,p)
    for partial,wt,phase in [(1.996,.097,1.3),(2.9992,.059,.4),(4.004,.02,.8)]:
        place(keys,at+.011,env*sine(f*partial,t,phase)*np.exp(-t/.82),g*wt,-p*.72)
# The last note mirrors the first. Unhurried space between each gesture.
for cue in [
 (.079,73,.123,-.12,2.32,.52),(.639,68,.109,.16,2.33,.41),
 (1.626,72,.106,.03,2.0,.54),(1.991,75,.089,.26,1.92,.51),
 (2.342,73,.128,-.18,2.36,.58),(2.992,68,.091,-.27,2.,.47),
 (open_,77,.17,.14,3.04,.85),(open_+.024,61,.108,-.31,2.54,.71),
 (4.074,75,.089,-.16,2.37,.53),(hold+.015,70,.115,.12,2.59,.52),
 (5.549,65,.095,-.21,1.95,.54),(6.252,68,.113,.07,2.41,.64),
 (6.925,77,.125,.19,1.98,.67),(7.292,75,.09,-.04,1.75,.5),
 (7.668,73,.12,-.12,1.64,.48),(8.373,72,.09,.11,1.13,.42),
 (latch+.029,73,.095,-.04,.72,.43),(latch+.054,65,.064,-.27,.68,.37)
]:felt(*cue)
room(keys,.216,3.26,.024)

# A soft ensemble, breathing at independent speeds on the two sides.
def arco(at,end,m,level,pan,attack,release):
    d=end-at
    t=axis(d)
    e=gate(t,attack,d,release)
    f=hz(m)
    for i in (-1,1):
        v=sine(rng.uniform(4.38,5.54),t,rng.uniform(-3,3))
        flutter=band(len(t),2.,16.)
        motion=sine(.47,t,rng.uniform(-3,3))
        stretch=1+rng.uniform(.0011,.0027)*i
        phase=TAU*f*stretch*t+f*(.00048*motion+.00004*flutter+.000213*v)+rng.uniform(-3,3)
        sheen=.59+.18*v+.43*e**1.8
        y=np.sin(phase)+.43*np.sin(phase*2+.4)+.19*np.sin(phase*3+.62)
        y+=sheen*(.102*np.sin(phase*4+.72)+.084*np.sin(phase*5+.6)+.046*np.sin(phase*6)+.032*np.sin(phase*8))
        breath=band(len(t),470,2830)*.015+band(len(t),1780,4600)*.005
        place(velvet,at,(y+breath)*e*(.84+.14*motion),level,pan+i*.31)
def choir(a,b,notes,vol,up,down):
    for j,m in enumerate(notes):
        arco(a+rng.uniform(0,.078),b,m,vol*[1,.82,.66,.55,.42][j],[-.16,.22,-.31,.19,.08][j],up,down)
for cue in [(0,2.84,[46,53,61,65,72],.044,1.12,.98),
            (1.41,4.04,[42,53,58,61,68],.056,1.44,.98),
            (2.82,5.43,[49,56,60,65,75],.062,.64,1.33),
            (4.09,6.87,[51,58,61,66,77],.039,.93,1.38),
            (5.39,8.27,[49,53,58,66,68],.048,1.57,1.11),
            (7.02,9.23,[44,51,56,60,70],.043,.91,.76),
            (9.22,10,[49,56,63,65,73],.024,.128,.48)]:choir(*cue)
room(velvet,.095,2.4,.017)
def bass(at,end,m,g,a,z):
    t=axis(end-at)
    p=TAU*hz(m)*(t+.0017*(1-np.exp(-t/.033)))
    body=np.sin(p)+.46*np.sin(2*p+.09)+.18*np.sin(3*p-.14)+.09*np.sin(4*p)
    y=np.tanh(body*.97)*gate(t,a,end-at,z)*(.65+.56*np.exp(-t/.88))
    place(low,at,y,g)
for note in [(.018,1.998,34,.162,.12,.65),(1.714,3.423,30,.211,.206,.33),
             (open_,4.888,37,.246,.049,.62),(hold,6.34,39,.142,.16,.51),
             (6.19,7.848,30,.193,.21,.57),(7.611,9.126,32,.171,.174,.53),
             (latch,10,37,.143,.032,.52)]:bass(*note)

# Diamond dust. A quiet bowed fundamental and inharmonic higher modes.
def motes(at,m,g,p,d,rev=False):
    f=hz(m)
    t=axis(d)
    y=0
    for k,wt,le in [(1.,1,.39),(2.005,.31,.25),(2.782,.077,.14),(4.23,.075,.071)]:
        if f*k>7800:continue
        y+=wt*sine(k*f,t,rng.uniform(-.27,.27))*np.exp(-t/(le*d))
    y*=gate(t,.012,d,d*.45)
    place(silk,at,y[::-1] if rev else y,g,p)
for event in [(.04,85,.021,.32,1.81),(.206,92,.015,-.42,1.28),(.47,80,.012,.5,.89),
              (1.78,84,.015,-.60,.72,True),(2.03,87,.016,.58,.88,True),
              (2.21,85,.031,-.28,1.163,True),(2.75,80,.03,.43,.625,True),
              (open_+.001,89,.045,-.23,1.58),(open_+.069,92,.026,.45,1.13),
              (open_+.173,99,.007,-.41,.85),(3.87,85,.018,.60,.76),
              (4.911,82,.012,-.35,.91),(5.67,89,.009,.18,.89),(6.191,78,.016,-.52,.97),
              (7.042,80,.017,-.32,1.32),(8.247,87,.015,.45,.76,True),
              (8.561,80,.019,-.43,.63,True),(latch+.025,85,.044,.18,.703),
              (latch+.078,92,.013,-.27,.6)]:motes(*event)

def sweep(a,peak,b,pan,g):
    t=axis(b-a)
    z=t/(b-a)
    e=(sm(t/(peak-a))*sm((b-a-t)/(b-peak)))**1.5
    for side in (-1,1):
        lo=band(len(t),115,336)*.46
        body=band(len(t),385,1200)*.37
        top=band(len(t),1030,4860)*.29*e**1.3+band(len(t),3940,9270)*.11*e**2
        place(silk,a,(lo+body+top)*e,g,side*.34+pan*(2*sm(z)-1))
    place(silk,a,band(len(t),45,130)*e**1.65,g*.97)
for cue in [(0,.549,1.119,-.39,.009),(1.629,3.235,3.741,.51,.024),
            (3.65,4.395,4.96,-.42,.012),(5.91,6.731,7.612,.54,.013),
            (7.791,9.095,9.268,-.54,.024)]:sweep(*cue)
# Paired wing strokes. Each slip of silk is made of independent sweeping resonances
# and a few far quieter, unevenly spaced high strands, then a soft return stroke.
def stroke(at,g,pan,ratio):
    d=.338*ratio
    t=axis(d)
    z=t/d
    env=gate(t,.072*ratio,d,d*.39)*np.exp(-5.4*z)
    env2=gate(np.maximum(0,t-.116*ratio),.069*ratio,d-.116*ratio,.139*ratio)*.17
    for sign in (-1,1):
        a=band(len(t),260,780)*.38+band(len(t),920,3130)*.24
        b=band(len(t),3200,6400)*.16+band(len(t),6000,11280)*.19
        micro=.87+.22*band(len(t),30,145)
        sigh=(env+.43*env2)*micro*(a+b)
        place(silk,at+.004*sign,sigh,g,pan+sign*.27)
    place(silk,at,(env+env2)*band(len(t),102,320),g*.93,pan*.49)
    for j in range(14):
        offset=.004+.101*(j/14)**1.76+rng.uniform(0,.003)
        dur=rng.uniform(.011,.043)
        u=axis(dur)
        whisp=(band(len(u),1700,5000)*.43+band(len(u),4200,11500)*.46)
        place(silk,at+offset,whisp*gate(u,.0021,dur,dur*.93),g*.042*(1-j/19),rng.uniform(-.7,.7))
for args in [(wings[0],.032,-.29,1.24),(wings[1],.022,.32,.702),(wings[2],.026,-.19,1.18),
             (wings[3],.018,.19,.855)]:stroke(*args)
for n,at in enumerate(wings):
    p=[-.41,.34,-.26,.27][n]
    m=[89,85,82,80][n]
    a=[.021,.018,.014,.015][n]
    motes(at+.033,m,a,p,.94)
    motes(at+.127,m+12,.18*a,-p,.58)
    motes(at-.183,m+7,.19*a,-p,.212,True)
    # Whisper of loose gold filaments stretching and relaxing before a stroke.
    for j in (-1,1):
        t=axis(.584)
        f=hz(m)*.5*(1+j*.002)
        e=gate(t,.256,.584,.31)*(.44+.56*sm((t-.07)/.16))
        phase=TAU*f*(t+.0015*np.exp(-t/.059))
        hum=np.sin(phase)+.36*np.sin(2*phase)+.17*np.sin(3*phase)
        place(silk,at-.192+.012*j,hum*e,a*.29,p+j*.39)
for n in range(27):
    m=int(rng.choice([82,85,87,89,94,97]))
    motes(rng.uniform(4.784,6.16),m,rng.uniform(.0017,.0039),rng.uniform(-.8,.8),rng.uniform(.094,.335))
room(silk,.214,2.08,.018)

# Fold hardware. Quiet bearing motion is confined to intervals of changing angle.
def turn(start,end,g,dr):
    t=axis(end-start)
    swing=np.sin(np.pi*t/(end-start))**1.45
    x=np.cumsum(swing)/np.sum(swing)
    for i in (-1,1):
        y=.44*band(len(t),285,785)+.25*band(len(t),787,1948)+.109*band(len(t),1890,6580)
        y*=1+.13*sine(107.8,x)+.065*sine(148,x)+.046*band(len(t),34,110)
        place(metal,start,swing*y,g,i*.36+dr*(x-.5)*.49)
    place(metal,start,band(len(t),67,181)*swing,g*.65)
def pin(at,g,pan,bottom):
    d=.42
    t=axis(d)
    h=(.47*band(len(t),1110,3660)+.28*band(len(t),2880,8170))*np.exp(-t/.0029)
    h+=.49*band(len(t),405,1160)*np.exp(-t/.01)
    for f,a,r in [(348,.61,.031),(555,.27,.029),(884,.17,.017),(1660,.095,.028),(2169,.068,.012)]:
        h+=sine(f,t,.1)*a*np.exp(-t/r)
    place(metal,at,h*gate(t,.00026,d,.08),g,pan)
    thud=(sine(126,t-.011*np.exp(-t/.009))+.27*sine(275,t))
    place(metal,at,thud*np.exp(-t/.053)*gate(t,.0016,d,.12),g*bottom,pan*.33)
for cue in [(lift,open_,.013,-1),(back,hold,.019,1),(fold,latch,.016,1)]:turn(*cue)
for cue in [(lift,.106,.18,.65),(lift+.012,.041,-.17,.3),(open_,.126,-.06,.92),(open_+.011,.044,.2,.4),
            (back,.044,-.22,.21),(hold,.078,.22,.56),(fold,.049,-.21,.29),
            (latch-.029,.039,-.23,.32),(latch,.234,.09,1.18),(latch+.008,.119,-.18,.61),
            (latch+.022,.038,.18,.39)]:pin(*cue)
room(metal,.122,.638,.004)

edges=gate(timeline,.009,10,.333)[:,None]
buses=[(keys+velvet+low)*edges,silk*edges,metal*edges]
trim=1.04
gain=.128*trim/np.sqrt(np.mean(sum(buses)**2))
pcm=[np.rint(v*gain*8388607).astype('i4') for v in buses]
mix=sum(pcm)
print('Gain',gain)
def write(dst):
    dst.mkdir(exist_ok=True,parents=True)
    files=['Score','Air','Mechanism','Mix']
    if any((dst/(name+'.wav')).exists() for name in files):
        raise SystemExit('Choose a new output folder.')
    for name,v in zip(files,pcm+[mix]):
        print(name,'peak',round(20*np.log10(np.max(np.abs(v))/8388608),2),'rms',round(20*np.log10(np.sqrt(np.mean(v.astype('f8')**2))/8388608),2))
        assert v.shape==(480000,2) and np.max(np.abs(v))<8388607
        raw=v.astype('<i4').view('u1').reshape(-1,4)[:,:3].tobytes()
        with wave.open(str(dst/(name+'.wav')),'wb') as wav:
            wav.setparams((2,3,S,N,'NONE','NONE'))
            wav.writeframes(raw)
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('python synth.py new_folder')
    write(Path(sys.argv[1]))
