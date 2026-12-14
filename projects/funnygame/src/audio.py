"""Sound design. Run from source folder. --reuse uses a cached music track."""
import sys,numpy as np
from scipy import signal
from scipy.io.wavfile import write
from scipy.ndimage import maximum_filter1d,uniform_filter1d
from story import clock,sfx
from score import SR,musictrack,synth
rng=np.random.default_rng(893)
pi=np.pi
def times(length):return np.arange(round(SR*length))/SR
def noise(t,lo,hi):
    x=signal.sosfilt(signal.butter(2,[lo,hi],fs=SR,btype='bandpass',output='sos'),rng.normal(size=len(t)))
    return x/(np.std(x)+1e-7)
def sine(freq,t):return np.sin(2*pi*t*freq) if np.isscalar(freq) else np.sin(2*pi*np.cumsum(freq)/SR)
def ramp(t,*pairs):
    return np.interp(t,*zip(*pairs))
def output(x,amp):
    n=min(90,len(x)//6);x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n)
    return (x*amp/max(.0001,np.max(abs(x)))).astype('float32')
def chime(freqs,step,decay):
    t=times(len(freqs)*step+decay*4);w=t*0
    for i,f in enumerate(freqs):
        a=t[i*round(step*SR):]
        w[len(t)-len(a):]+=(sine(f,a)+.19*sine(2.01*f,a)+.08*sine(3*f,a))*np.exp(-a/decay)*np.minimum(1,a*900)
    return w
def cheer():
    t=times(5.5);w=synth([126],[(0,1,0,62,112),(int(SR*4.8),0,0,62,0)],len(t)).mean(axis=1)
    w=w/(max(abs(w))+.001)*1.2
    for a in rng.uniform(0,5.4,680):
        i=int(a*SR);d=t[i:i+3400]-a
        w[i:i+3400]+=noise(d,rng.uniform(500,1200),3500)*np.exp(-d*100)*rng.uniform(.08,.42)
    return w*np.minimum(1,t*3)*np.minimum(1,(5.5-t)*2.4)
def yell():
    # Breath, exciter with vocal fry, formant resonances and bent sampled choir vowels
    t=times(1.56);air=noise(t,650,6200)
    f=ramp(t,(0,142),(.08,186),(.19,358),(.28,414),(.44,391),(.73,379),(.99,337),(1.21,210),(1.39,115))
    f*=1+.026*np.sin(54*t)+.016*np.sin(121*t)+.018*noise(t,2,60)
    phase=np.cumsum(f)/SR
    raw=signal.sawtooth(2*pi*phase,.86)*(1+.28*np.sin(phase*pi)+.15*air)+.046*air
    w=t*0
    for fr,bw,gain in [(810,190,1),(1250,215,.73),(2470,340,.33),(3170,320,.13),(4200,380,.12)]:
        w+=signal.lfilter(*signal.iirpeak(fr,fr/bw,SR),raw)*gain
    vowel=synth([52],[(0,1,0,65,108)],len(t)*2).mean(axis=1)
    w+=np.interp(np.cumsum(f/349),np.arange(len(vowel)),vowel)*3
    w=np.tanh(1.9*w)*ramp(t,(0,0),(.1,.4),(.17,.95),(.62,1),(1.22,.72),(1.4,0))
    return w+np.roll(w,3400)*.2+np.roll(w,5730)*.12
def flush():
    t=times(6.55);w=0*t
    # Cistern click, near-field spray, low siphon growl, air filling the trap.
    w+=noise(t,400,4100)*(np.exp(-t*46)+.7*np.exp(-abs(t-.13)*53))
    w+=noise(t,800,8800)*ramp(t,(0,0),(.2,.05),(.64,.42),(1.6,.31),(2.7,.4),(3.1,.18),(4.2,.1),(5.8,.08),(6.52,0))*(1+.2*noise(t,2,18))
    w+=(noise(t,120,650)+.7*noise(t,51,164))*ramp(t,(0,0),(.2,.05),(.89,.53),(2.6,.77),(3.02,.28),(3.27,1.05),(3.63,.1),(3.75,.6),(3.93,.06),(4.3,0))
    for i in range(860):
        a=rng.uniform(.22,4.18) if i<840 else rng.uniform(4.2,6.37);n=int(a*SR);d=t[n:n+7500]-a
        g=rng.lognormal(0,.7);f=rng.uniform(180,760)*g
        if 2.85<a<4.2:f=rng.uniform(68,255)
        w[n:n+7500]+=sine(f*(1+d*rng.uniform(2,14)),d)*np.exp(-d*max(20,f/8))*min(1,250/f)*(.86 if a<4.2 else .12)
    return np.tanh(.56*w)
def effect(name):
    tones={'open':([493,742],.026,.042,.082),'text':([1070],.01,.011,.041),'move':([640,960],.036,.044,.105),
        'yes':([740,1108,1479],.068,.14,.169),'alert':([944,1328,944,1328],.061,.083,.16),
        'shine':([1046,1318,1568,2093,2349,2637],.087,.3,.138),'bell':([784,622,466,523,587,784],.153,.29,.16),
        'down':([622,493,415,330,294,196],.093,.112,.22),'up':([523,659,784,1046,1318],.072,.235,.138),
        'fail':([330,311,220,233,165,110],.245,.45,.21),'pop':([831,1175],.052,.076,.19),
        'phone':([440,554,659,554]*3,.118,.092,.17),'heat':([587,880],.13,.34,.13),
        'vitamin':([987,1174,1480,1975,1480,1174]*2,.065,.146,.152)}
    if name in tones:
        *args,amp=tones[name];return output(chime(*args),amp)
    if name=='clap':return output(cheer(),.44)
    if name=='scream':return output(yell(),.49)
    if name=='flush':return output(flush(),.51)
    if name in ('backup','busy'):
        t=times(2.48 if name=='backup' else 1.61);b=name=='busy';gate=t%(.55 if b else .83)
        w=(sine(413 if b else 1015,t)+.17*sine(2030,t))*np.clip((.245-gate)*260,0,1)*np.clip(gate*260,0,1)
        if not b:w+=.25*noise(t,55,176)*(.7+.3*sine(18,t))
        return output(w,.122 if b else .238)
    if name in ('boom','thunder','rumble'):
        t=times(2.5);base=noise(t,36,198)+.31*noise(t,280,1288)+.14*noise(t,890,8200)*np.exp(-t*6)
        w=(base+1.35*sine(37+94*np.exp(-9*t),t))*np.exp(-t*2.65)
        if name=='thunder':w+=noise(t,223,6600)*np.exp(-t*8)+np.roll(w,17760)*.55
        if name=='rumble':return output(base*np.sin(pi*t/2.5),.275)
        return output(np.tanh(.9*w),.56)
    if name in ('warp','encounter','rise','fly','slash','dry','paper'):
        d={'warp':1.86,'encounter':1.4,'rise':2.08,'fly':.51,'slash':.54,'dry':1.23,'paper':.39}[name]
        t=times(d);u=t/d
        w=noise(t,160,3300)*.72
        if name=='paper':w=noise(t,2320,7600)*np.sin(16*u)
        elif name=='dry':w=noise(t,2500,7800)*(1+.6*np.sin(u*35))+.19*sine(1400-u*1150,t)
        elif name in ('fly','slash'):w+=1.36*sine(130+1150*(1-u)**3,t)
        else:
            for k in [1,1.5,2,3,4]:
                w+=sine(k*(80+u**2*(330 if name=='rise' else 720))*(1+.089*np.sin(39*t)),t)
        return output(w*np.sin(pi*u),.34 if name!='paper' else .226)
    t=times(.48)
    info={'step':(113,.062,35),'stamp':(88,.41,17),'hit':(74,.48,12),'switch':(280,.34,30),'drop':(185,.336,25),'door':(131,.31,14)}
    f,amp,rate=info[name];w=(.4*noise(t,154,2200)+sine(f+3*f*np.exp(-55*t),t))*np.exp(-t*rate)
    if name in ('switch','door'):w+=np.roll(w,6400)*.68
    return output(w,amp)
if __name__=='__main__':
    data=np.load('../score.npy') if '--reuse' in sys.argv else musictrack()
    cache={}
    for frame,name in sfx:
        if name not in cache:cache[name]=effect(name)
        i=frame*1600;x=cache[name][:len(data)-i]
        data[i:i+len(x)]+=x[:,None]
    peak=maximum_filter1d(np.max(np.abs(data),axis=1),8200)
    gain=uniform_filter1d(.795/np.maximum(.68,peak),1900)
    data*=gain[:,None]
    print('peak',np.max(np.abs(data)),'rms',np.std(data),'sound cues',len(sfx))
    write('../audio.wav',SR,(data*32767).astype('int16'))

