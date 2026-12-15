"""Original stereo score, 48 kHz, 600 seconds. Run: python score.py [score.wav]
NumPy/SciPy only. No samples, network, external synths or audio plugins.
"""
from __future__ import annotations
import sys
import wave
from math import pi, sin, cos
from collections import defaultdict
import numpy as np
from scipy import signal

FS, BLOCK, SEC = 48000, 10, 600
TAU = 2*pi
MASTER = 1.43

def hz(midi):
    return 440 * 2**((midi-69)/12)

def clock(seconds):
    return np.arange(round(seconds*FS),dtype='f8') / FS

def edge(x):
    """Smoothstep, 0 before the attack and 1 after."""
    x = np.clip(x,0,1)
    return x*x*(3-2*x)

def env(t,a,r):
    return edge(t/a)*edge((t[-1]-t)/r)

def band(x,low,high):
    return signal.sosfilt(signal.butter(2,(low,high),btype='bandpass',fs=FS,output='sos'),x)

def synth(voice,f,d,rng):
    """Monophonic voices. d includes release and the decay of the resonators."""
    t=clock(d)
    phase=TAU*f*t
    if voice in ('felt','glass','pluck'):
        # Amplitudes, partial numbers, exponential lifetimes. The high modes
        # decay first. Struck metal and felt use distinct stretch factors.
        if voice=='glass':
            modes=[(1,1,.31),(.23,2.012,.17),(.17,2.711,.16),(.09,4.16,.13),
                   (.07,5.31,.094),(.032,7.21,.056),(.018,9.2,.039)]
            attack=.008
        elif voice=='felt':
            modes=[(1,1,.285),(.35,2.0006,.176),(.21,3.002,.133),(.09,4.005,.095),
                   (.043,5.011,.062),(.018,6.023,.049),(.026,7.032,.03)]
            attack=.007
        else:
            modes=[(1,1,.195),(.38,2,.11),(.24,3,.079),(.17,4,.058),
                   (.12,5,.039),(.09,6,.027),(.052,7,.018),(.026,9,.016)]
            attack=.0025
        x=np.zeros_like(t)
        for amp,m,k in modes:
            x+=amp*np.sin(m*phase)*np.exp(-t/(k*d))
        if voice!='pluck':
            x+=.26*np.sin(phase+TAU*t*.58)*np.exp(-t/(.34*d))
        n=min(len(t),FS//5)
        x[:n]+=.19*band(rng.normal(size=n),420,4000)*np.exp(-t[:n]*57)
        return x*env(t,attack,min(.26,d*.28))
    if voice=='bow':
        # Small independent FM in two strings; vibrato blossoms in the sustain.
        p=rng.uniform(0,TAU,3)
        drift=.006*f*np.sin(TAU*.21*t+p[0])
        vibr=.00045*f*np.sin(TAU*4.7*t+p[1])*edge(t/4)
        x=np.zeros_like(t)
        for i in (-1,1):
            phi=phase+i*(drift+.0024*phase)+vibr+p[1+i]
            z=.65+.22*np.sin(TAU*.135*t+p[i])
            x+=.5*(np.sin(phi)+z*(.37*np.sin(2*phi)+.23*np.sin(3*phi)+
                                   .095*np.sin(4*phi)+.055*np.sin(5*phi)+.04*np.sin(7*phi)))
        return x*env(t,min(d*.4,3.7),min(d*.47,5))*(.85+.15*np.cos(TAU*.275*t+p[2]))
    if voice=='low':
        return (.94*np.sin(phase)+.26*np.sin(2*phase)+.094*np.sin(3*phase))*env(t,.66,d*.39)
    if voice=='pulse':
        return (.87*np.sin(phase+1.6*(1-np.exp(-t*39)))+.23*np.sin(2*phase))*\
            np.exp(-4*t/d)*env(t,.014,.2)
    if voice=='air':
        # Filtered breathing surf, with a weak resonant component.
        noise=rng.standard_normal(t.size)
        hi=band(noise,2700,9200)
        mid=band(noise,400,1600)
        x=band(noise,f*.98,f*1.02)*6
        return (x+mid+.24*hi*edge(t/d))*env(t,d*.68,d*.32)
    if voice=='tone':
        return np.sin(phase)*env(t,d*.15,d*.62)
    raise ValueError(voice)

# Root + four voices. Voicings leave the middle clear for the solo.
CHORDS={
    'd':(38,50,57,64,65), 'D':(38,50,57,62,64), 'g':(31,50,57,59,65),
    'G':(31,50,55,59,64), 'C':(36,48,55,62,64), 'a':(33,52,55,60,64),
    'F':(29,48,53,57,64), 'b':(34,53,57,60,62), 'E':(40,52,55,59,62),
    'A':(33,52,57,62,64), 'f':(29,48,55,57,64), 'B':(35,50,57,62,66),
    'h':(31,50,55,58,65), 's':(33,52,55,61,64), 'H':(38,50,57,62,66),
}
# Start, sequence of 10 s harmonies, strings, sub, struck notes.
PLAN=[
    (0,   'DDgd',    .48, .48, .68),
    (40,  'dFCgA',   .76, .70, .76),
    (90,  'DADCGs',  .57, .65, .52),
    (150, 'dFCgA',   .93, .82, .86),
    (200, 'dhbAs',   .77, .77, .65),
    (250, 'dbaGD',   .49, .48, .79),
    (300, 'GEBGAH',  .80, .72, .79),
    (360, 'ADaDgA',  .54, .59, .45),
    (420, 'bFCdgEAs',1.00,.89,.94),
    (500, 'DDgEA',   .45, .46, .57),
    (550, 'dFCgD',   .87, .80, .88),
]

def arrange():
    events=defaultdict(list)
    def add(s,v,m,d,a,p=0,w=.42):
        if 0<=s<SEC and a>0:
            events[int(s//BLOCK)].append((round(s*FS),v,hz(m),d,a,p,w))
    # The motif opens with a falling fourth, then rises a fifth.
    motif=[(0,74),(1.875,69),(3.125,76),(5,77),(6.25,72),(8.125,69)]
    for start,prog,strings,bass,level in PLAN:
        for j,name in enumerate(prog):
            s=start+10*j
            root,*notes=CHORDS[name]
            swell=.82+.26*(j+1)/len(prog)
            if s==0: swell=.43
            if s==590: swell=.66
            for k,p in enumerate((-.34,.43,-.64,.68)):
                d=16.2-.4*k if s<590 else 8
                add(s+.32*k,'bow',notes[k],d,.075*swell*strings*(1-.055*k),p,.57)
            add(s,'low',root,13 if s<590 else 8,.107*swell*bass,0,.14)
            if s not in (0,360,370,380,390,400,410,500,510,590):
                add(s+.04,'felt',notes[0],6,.081*level,-.12,.43)
                add(s+5,'felt',notes[1],5,.054*level,.21,.44)
            if start in (40,150,300,420,550) and s<590:
                # Slow kick below the cloud of strings, displacing the
                # downbeat in the last half of the bar.
                for off,g in [(0,1),(3.75,.49),(5,.72),(8.125,.41)]:
                    add(s+off,'pulse',root,1.9,.071*g*bass,0,.15)
            if start==40:
                for k in range(8):
                    n=notes[(k*3+j)%4]+(12 if k in (3,4,7) else 0)
                    add(s+k*1.25,'pluck',n,3,.047*(1-.07*(k%4)),.67*sin(k*1.5),.66)
            elif start==90:
                # Both oscillators share f0. Their multipliers match the
                # two chiral modes shown on the screen.
                m,n=[(1,2),(2,3),(3,5)][j//2]
                base=[50,45,50,48,43,45][j]
                for off in (0,5):
                    for sign,mult in ((-1,m),(1,n)):
                        add(s+off,'tone',base+12*np.log2(mult),5.2,.069,sign*.72,.3)
                        for k in range(mult):
                            add(s+off+k*5/mult,'pluck',base+12*np.log2(mult),2.4,
                                .069*(1-.07*k),sign*.72,.46)
            elif start in (150,550) and s<590:
                for k in range(12):
                    if k%6==5: continue
                    n=notes[[0,1,2,3,1,0,1,3,2,1,0,1][k]]
                    add(s+5*k/6,'felt',n+(12 if k%6 in (2,3,4) else 0),
                        3.4,.042*(1-.085*(k%6)),.52*cos(k*pi/6),.55)
            elif start==200:
                # A single figure branches into a canon, one line per ear.
                for k in range(8):
                    spread=min(1,(10*j+1.25*k)/24)
                    n=notes[(0,1,3,2,0,1,2,1)[k]]
                    add(s+k*1.25,'felt',n+12,4,.054,-spread*.68,.46)
                    if j>0 or k>3:
                        add(s+k*1.25+.625,'glass',notes[-(k%4)-1]+12,5,.047*spread,spread*.68,.61)
            elif start==250:
                for k in range(4):
                    p=(-1)**k*.76
                    add(s+2.5*k,'pluck',notes[(j+k)%4]+12,3,.085,p,.53)
                    add(s+2.5*k+.417,'pluck',notes[(j+k)%4]+12,2,.034,-p,.62)
                    add(s+2.5*k+.834,'pluck',notes[(j+k)%4]+12,2,.014,p,.65)
            elif start==300:
                for k in range(16):
                    pos=(k/16)*(j+1)*TAU
                    n=notes[(k+j)%4]+(12 if k%8>3 else 0)
                    add(s+k*.625,'pluck',n,2.1,.044+.015*cos(pos),.71*sin(pos),.62)
            elif start==420:
                # A pentagonal canon orbits in the stereo field.
                arc=sin(pi*(j+.5)/len(prog))
                for k in range(20):
                    ang=(k%5)*TAU/5 + TAU*j/8
                    n=[notes[0],notes[1],notes[2],notes[3],notes[1]+12][(2*k+j)%5]
                    add(s+.5*k,'felt',n+12*(k%10>=5),3.8,(.042+.012*cos(ang))*arc,.70*sin(ang),.62)
                    if k%5==1 or (j in (3,4,5) and k%5==4):
                        add(s+.5*k+.25,'glass',n+24,4.1,.026*arc,-.68*sin(ang),.78)
                if j in (2,3,4,5):
                    add(s+.1,'bow',notes[2]+12,13.8,.044,.36,.72)
                    add(s+4.5,'bow',notes[1]+12,10.1,.042,-.36,.72)
            elif start==500:
                if j<2:
                    for k in range(4):
                        # Positive R and NS indices only. No DC "sound".
                        for i,m in enumerate([k+1,k+.5]):
                            add(s+2.5*k+i*.42,'tone',57+12*np.log2(m),2.2,.086,(-1+2*i)*.69,.26)
                            add(s+2.5*k+i*.42,'glass',57+12*np.log2(m),2.3,.057,(-1+2*i)*.69,.44)
                else:
                    for k in range(8):
                        if (k+j)%3==0: continue
                        add(s+1.25*k,'pluck',notes[k%4]+12,3.1,.061,(-1)**k*.54,.57)
    # Deliberately sparse foreground, independent of accompaniment.
    for s,voice,shift,amp in [(1.25,'glass',0,.104),(22.5,'felt',-12,.092),
                               (41.25,'felt',0,.087),(151.25,'glass',0,.076),
                               (262.5,'felt',0,.084),(451.25,'glass',0,.101),
                               (551.25,'felt',0,.103),(580,'glass',0,.081)]:
        for k,(off,n) in enumerate(motif):
            add(s+off,voice,n+shift,7,amp*(1-.05*k),.3*sin(k*2),.52)
    solos=[
        (12.5,81),(16.25,76),(30,69),(33.75,64),(36.25,62),
        (52.5,72),(54.375,76),(57.5,69),(60,67),(63.75,72),(66.25,76),
        (70,71),(73.75,69),(76.25,65),(80,64),(83.125,69),(85,74),
        (98.75,69),(103.75,76),(116.25,74),(128.75,72),(137.5,71),(145,69),
        (162.5,81),(166.25,79),(170,76),(173.75,72),(177.5,67),(180,71),
        (183.125,74),(186.25,77),(190,76),(193.75,69),(197.5,64),
        (206.25,65),(212.5,70),(217.5,74),(223.75,69),(231.25,64),(241.25,61),
        (252.5,62),(256.25,69),(275,72),(278.75,76),(282.5,71),(293.75,69),
        (301.25,74),(305,71),(310,76),(313.75,79),(320,78),(323.75,74),
        (331.25,71),(335,74),(338.75,76),(342.5,81),(346.25,76),(351.25,78),(355,74),
        (361.25,69),(375,64),(390,62),(405,69),(418.75,64),
        (420,70),(423.75,72),(427.5,74),(430,69),(433.75,76),(435,77),
        (440,79),(442.5,76),(446.25,72),(460,71),(463.75,74),(466.25,79),
        (470,83),(473.75,78),(476.25,76),(480,81),(485,76),(487.5,74),(490,73),(495,69),
        (526.25,71),(532.5,67),(540,64),(547.5,69),(562.5,72),(565,76),(570,79),
        (573.75,76),(577.5,72),(590,62),(590.625,69),(591.25,74)]
    for k,(s,n) in enumerate(solos):
        add(s,'glass' if s<150 or 260<s<350 or s>570 else 'felt',
            n,7.2,.077 if not 360<s<420 else .047,.36*sin(1.7*k),.64)
    # Long, asymmetric crescendi leading into the cuts.
    for s in (12,40,70,90,110,130,150,180,200,225,250,275,300,330,360,390,420,450,475,500,520,550,580,590):
        for k in (-1,1):
            add(s-6.3+.27*k,'air',81,9.5,.017 if s not in (150,420,550) else .028,.76*k,.57)
    return events

def hall_ir(rng):
    """Decorrelated room tails and deterministic stereo early reflections."""
    t=clock(6)
    h=np.zeros((t.size,2))
    for i in range(2):
        u=np.maximum(t-(.032+i*.004),0)
        z=rng.normal(size=t.size)
        tail=edge(u/.072)*(band(z,110,2200)*np.exp(-u*1.29)
                          +band(z,2200,7900)*np.exp(-u*2.64))
        h[:,i]=tail/np.linalg.norm(tail)*.98
        for k,(delay,gain) in enumerate([(.042,.29),(.082,.24),(.141,.17),(.219,.13),(.375,.10)]):
            h[round(FS*(delay+.009*((i+k)%2))),i]+=gain
    return h

def duality(start,phase):
    """Phase integration stays continuous through all six blocks."""
    t=clock(BLOCK)+start-360
    r=2**(2*np.cos(TAU*t/60))
    stereo=np.zeros((t.size,2))
    for i,f in enumerate((220/r,110*r)):
        q=phase[i]+(TAU/FS)*np.cumsum(f)
        phase[i]=q[-1]%TAU
        amp=.055*edge(t/3)*edge((60-t)/4)/(1+(f/410)**1.8)
        x=amp*(np.sin(q)+.18*np.sin(2*q)+.07*np.sin(3*q))
        stereo[:,i]+=.94*x
        stereo[:,1-i]+=.34*x
    return stereo

def render(file):
    rng=np.random.default_rng(72634)
    events=arrange()
    ir=hall_ir(rng)
    phase=np.zeros(2)
    length=FS*BLOCK
    # Future events and FIR tails are carried into the next block.
    dry=np.zeros((3*length,2))
    send=np.zeros_like(dry)
    tail=np.zeros_like(ir)
    filt=signal.butter(2,25,fs=FS,btype='highpass',output='sos')
    state=np.zeros((len(filt),2,2))
    peak=0
    for b in range(SEC//BLOCK):
        for ix,v,f,d,amp,p,wet in events[b]:
            i=ix-b*length
            x=synth(v,f,d,rng)*amp
            a=(p+1)*pi/4
            for k,g in enumerate([cos(a),sin(a)]):
                dry[i:i+len(x),k]+=g*x
                send[i:i+len(x),k]+=(.74*g+.26*(sin(a) if k==0 else cos(a)))*wet*x
        if 360<=b*BLOCK<420:
            y=duality(b*BLOCK,phase)
            dry[:length]+=y
            send[:length]+=.29*y
        y=signal.fftconvolve(send[:length],ir,axes=0)
        y[:len(tail)]+=tail
        tail=y[length:].copy()
        block,state=signal.sosfilt(filt,dry[:length]+y[:length],axis=0,zi=state)
        block*=MASTER
        # Smooth saturation leaves small signals nearly unaltered.
        block=.886*np.tanh(block/.886)
        if b==0: block*=edge(clock(BLOCK)/1.7)[:,None]
        if b==SEC//BLOCK-1: block*=edge((BLOCK-clock(BLOCK))/6)[:,None]
        peak=max(peak,np.max(abs(block)))
        print(f'{b*BLOCK:03} RMS {20*np.log10(np.mean(block*block)**.5):.1f}  peak {20*np.log10(np.max(abs(block))):.1f}',flush=True)
        block+=(rng.random(block.shape)-rng.random(block.shape))/32768
        if b==0: block[0]=0
        if b==SEC//BLOCK-1: block[-1]=0
        file.writeframes(np.rint(block*32767).astype('<i2').tobytes())
        for buf in (dry,send):
            buf[:-length]=buf[length:]
            buf[-length:]=0
    print(f'peak {20*np.log10(peak):.2f} dBFS')

if __name__=='__main__':
    with wave.open(sys.argv[1] if len(sys.argv)>1 else 'score.wav','wb') as stream:
        stream.setparams((2,2,FS,0,'NONE','NONE'))
        render(stream)
