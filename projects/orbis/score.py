#!/usr/bin/env python3
"""Orbis Aeterna — original score and sound design.
Run with Python 3, NumPy and SciPy. All waveforms, instruments, rooms
and effects are synthesized locally, without a sample pack or MIDI player.
The hero’s musical signature recursively reappears in his own cosmos.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import math, random, re, wave
import numpy as np
from scipy.signal import butter,sosfilt,oaconvolve
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from functools import lru_cache
from pathlib import Path
S=48000
T=600
N=T*S
F=np.float32
pi=np.pi
tau=2*pi
sin,exp=np.sin,np.exp
lin=np.linspace
rng=np.random.default_rng(12171)
tim=random.Random(2147)
def uni(v):return tim.uniform(-v,v)
def times(d):return np.arange(round(d*S),dtype=F)/S
def noise(t):return rng.standard_normal(len(t),dtype=F)
def norm(x):return x/(np.std(x)+1.e-9)
def bp(x,l,h):
    return sosfilt(butter(2,[l,h],fs=S,output='sos',btype='band'),x).astype(F)
def band(t,l,h):return norm(bp(noise(t),l,h))
def atk(t,d=.006):return np.minimum(1,t/d)
def bump(t,a,b):return atk(t,a)*atk(t[-1]-t,b)
def gate(t,d,r):return np.exp(-np.maximum(0,t-d)*5/r)
def freq(m):return 440*2**((m-69)/12)
def midi(x):
    if not isinstance(x,str):return x
    return 12*(1+int(x[-1]))+[0,2,4,5,7,9,11]['CDEFGAB'.index(x[0])]+x.count('#')-x.count('b')
def chord(s):
    if isinstance(s,str):return [midi(a) for a in s.split()]
    return list(s)
def st(t,f):return sin(tau*f*t)
def creq(oct,f):return f*2**(oct/12)
out=np.zeros((2,N),F)
wet=np.zeros(N,F)
def put(sec,x,v,p=0,r=.24):
    i=round(sec*S); j=max(0,-i); k=min(len(x),N-i)
    if j>=k:return
    lo,hi=i+j,i+k
    s=x[j:k]*v
    out[0,lo:hi]+=s*math.sqrt(1-p)
    out[1,lo:hi]+=s*math.sqrt(1+p)
    if r:wet[lo:hi]+=s*r

# Additive, struck, blown, phase modulation and resonant noise instruments.
# Sustains are uncached to conserve memory on machines without a GPU.
@lru_cache(maxsize=180)
def sample(voice,m,d):return synth(voice,m,d)
def synth(v,m,d):
    f=freq(m)
    rel={'pno':1.05,'glass':1.45,'e':.82,'toy':1.05,'hat':.22,'bass':.14,'kick':.43,'tom':.97,'pluck':.21,'sub':.48,'air':.45,'ob':.22,'pad':1.8,'string':1.25,'oh':1.7,'bow':.62,'ch':.10}.get(v,.37)
    t=times(d+rel)
    ph=tau*f*t
    g=gate(t,d,rel)*atk(t[-1]-t,.006)
    if v=='pno':
        # slightly stretched, individually damped strings plus hammer
        x=np.zeros_like(t)
        b=.000055+.000047*(f/400)**1.6
        for k,a in enumerate((.92,.68,.38,.21,.10,.11,.032,.051,.032,.009,.006,.004),1):
            if k*f>9400:break
            p=k*ph*math.sqrt(1+b*k*k)
            z=sin(p)+.48*sin(1.00076*p+.58*k)+.39*sin(.99924*p)
            x+=a*z*exp(-t*((.51+f*.0013)*k**.64+.033*k*k))*atk(t,.0025+.001*k)
        x=x*.53+(.023*band(t,300,3200)+.16*st(t,92))*exp(-t*45)
        return x*g*atk(t,.002)*.81
    if v=='e':
        x=sin(ph+(.22+1.6*exp(-t*6))*sin(2*ph))*exp(-t*1.2)
        x+=.17*sin(ph*1.002)*exp(-t*1.75)+.12*sin(6.99*ph)*exp(-t*12)
        return x*g*atk(t,.005)*.97
    if v in ('glass','toy'):
        x=np.zeros_like(t)
        for k,a,b in [(1,.79,1.13),(1.002,.29,1.66),(2,.32,1.95),(2.756,.13,4.1),(4.07,.11,4.8),(5.41,.061,4.8),(6.78,.045,7.3)]:
            if k*f<11900:x+=sin(ph*k)*a*exp(-t*b)
        if v=='toy':x=x*exp(-t*1.75)+.21*sin(ph*3.022)*exp(-t*9.3)
        return x*atk(t,.003)*g*.80
    if v=='mal':
        return (.94*sin(ph)*exp(-t*4)+.38*sin(ph*4.01)*exp(-t*19)+.17*sin(ph*9.95)*exp(-t*64)+.043*band(t,400,3700)*exp(-t*100))*atk(t,.0015)*g*1.35
    if v=='pluck':
        x=np.zeros_like(t)
        for k in range(1,14):
            if k*f>7250:break
            x+=sin(ph*k+(.016*k)*exp(-t*72))*math.sin(k*.98)*k**(-.62)*exp(-t*(3.34+1.17*k))
        return (x+.026*band(t,460,3050)*exp(-t*65))*atk(t,.0026)*g*1.27
    if v in ('ob','air'):
        fl=v=='air';a=.082 if fl else .042
        p=ph+.0006*tau*f*st(t,5.4)*atk(t,.26)-tau*f*.00042*atk(t,.046)
        p+=.006*band(t,40,270)
        if fl:
            x=sin(p)+.27*sin(2*p)+.073*sin(3*p)+.037*sin(4*p)+.033*band(t,650,3800)
        else:
            x=.84*sin(p)+.23*sin(2*p)+.42*sin(3*p)+.17*sin(5*p)+.107*sin(7*p)+.053*sin(9*p)+.013*band(t,500,1600)
        return x*.77*atk(t,a)*g*(.75+.25*exp(-t*3)+.027*st(t,5.46))
    if v=='ch':
        return .69*(sin(ph)+.29*sin(ph*3)+.17*sin(ph*5)+.073*sin(ph*7))*atk(t,.004)*g*(.5+.49*exp(-t*5.7))
    if v in ('pad','string','oh','bow'):
        a={'pad':.54,'string':.31,'oh':.63,'bow':.023}[v]
        x=np.zeros_like(t)
        # ensemble of beating voices with independent pitch drift
        for k in [-1,0,1]:
            a0=tim.random()*tau
            p=ph*(1+.003*k)+a0+(.11 if v=='pad' else .22)*sin(tau*t*(4.4+uni(.55))+a0)+.39*sin(tau*t*(.47+uni(.18))+k)
            z=sin(p)+.35*sin(2*p)+.164*sin(3*p)
            if v in ('string','bow'):
                for j in range(4,16):
                    if j*f>5300:break
                    z+=sin(j*p)*(.91/j)*math.exp(-j*f/6300)
            if v=='oh':
                z=.61*sin(p)
                for j in range(2,12):
                    z+=sin(j*p)*(.51*math.exp(-((f*j-628)/168)**2)+.23*math.exp(-((f*j-1040)/216)**2)+.05*math.exp(-((f*j-2500)/310)**2))
            x+=z*(1+.14*sin(tau*t*(.27+uni(.08))+a0))
        return x*.31*atk(t,a)*g*(.8+.2*sin(tau*t*.27))
    if v in ('bass','sub'):
        p=ph+.7*(1-exp(-t*75))
        x=sin(p)+.31*sin(p*2)+.09*sin(p*3)
        if v=='bass':x+=.13*sin(p*4)*exp(-t*6)+.12*sin(p*5)*exp(-t*8)
        return x*(.98*exp(-t*1.75) if v=='bass' else .75)*atk(t,.002 if v=='bass' else .083)*g
    if v=='kick':return (sin(tau*(53*t+2.49*(1-exp(-t*55))))*exp(-t*10)+.038*band(t,880,6600)*exp(-t*141))*atk(t,.001)*g*1.29
    if v=='tom':
        return .96*(sin(ph+3*(1-exp(-t*33)))+.49*sin(ph*1.47+4*(1-exp(-t*21)))+.11*band(t,280,2500)*exp(-t*7))*exp(-t*4.85)*atk(t,.005)*g
    if v=='hat':return (.22*band(t,5200,13200)+.063*band(t,3200,5200))*atk(t,.002)*exp(-t/(.013+d*.29))*g
    if v=='rim':return (sin(ph)*exp(-t*59)+.53*sin(1.75*ph)*exp(-t*90)+.31*sin(2.88*ph)*exp(-t*103)+.12*band(t,650,4800)*exp(-t*55))*atk(t,.0007)*g
    if v=='sn':
        return (.58*st(t,187)*exp(-t*29)+.42*st(t,326)*exp(-t*31)+.25*band(t,610,4400)*exp(-t*17)+.105*band(t,5100,8200)*exp(-t*20))*atk(t,.002)*g
    raise ValueError(v)
def play(sec,v,n,d,vol,p=0,r=.27,rev=False):
    if n is None or n=='-':return
    d=round(max(d,.018),3)
    x=(synth if v in ('string','pad','oh','bow') or d>3.0 else sample)(v,midi(n),d)
    if rev:put(sec-len(x)/S,x[::-1],vol,p,r)
    else:put(sec,x,vol,p,r)
def roll(s,v,ns,d,vol,p=0,r=.3,spread=.03):
    ns=chord(ns)
    for i,n in enumerate(ns):
        play(s+spread*i,v,n,d,vol*(1+uni(.086)),np.clip(p+.15*(i-len(ns)/2),-.86,.86),r)
def wind(s,d,vol,f1=180,f2=1800,p=0,r=.42,a=.66):
    t=times(d)
    e=np.interp(t,[0,d*(a*.37),d*a,d],[0,.17,1,0]).astype(F)
    put(s,band(t,f1,f2)*e**1.68,vol,p,r)
def room(s,d,vol,f1,f2,p=0):
    t=times(d)
    put(s,band(t,f1,f2)*bump(t,min(.81,d/4),min(1.5,d/4))*(1+.19*st(t,.25)),vol,p,.23)
def hit(s,n='D2',v=.62):
    t=times(3.8)
    f=freq(midi(n))/2
    x=sin(tau*t*f+1.9*(1-exp(-t*37)))+.34*st(t,f*2)+.17*st(t,1.5*f)
    put(s,x*.84*exp(-t*1.77)*bump(t,.012,1.1),v,0,.27)
    wind(s,2.72,v*.26,38,177,r=.91,a=.045)
    play(s,'tom',n,.94,v*.64,-.15,.68)
def ping(s,notes='A5 D6',v=.32,p=.17):
    for i,n in enumerate(chord(notes)):
        play(s+i*.136,'toy',n,.35,v,p,.42)
def warp(s,d=2.4,up=True,v=.33):
    # overlapping glissandi without a visible top or bottom
    t=times(d)
    for j in range(-2,4):
        f=164.81*2**j
        k=(1 if up else -1)*2*np.log(2)/d
        p=(np.expm1(t*k)/k)*(tau*f)
        e=exp(-((t*k/np.log(2)+j-.5)/1.57)**2)
        put(s,sin(p)*e*bump(t,d*.72,d*.37),v,(.47 if j%2 else -.47),.8)
    wind(s,d*1.11,.29*v,90,2520)
def flash(s,v=.23):
    for i in range(14):
        t=times(.035+tim.random()*.071)
        put(s+i*.029+uni(.012),band(t,180,8500)*exp(-t*70)*atk(t,.001),v*(.4+uni(.37)),uni(.65),.16)
        play(s+i*.029,'ch',tim.randint(53,93),.018,v*.35,uni(.74),.16)
def arpeggio(s,ns,b,vol=.25,v='glass',p=0,r=.62):
    for i,n in enumerate(chord(ns)):
        play(s+b*i,v,n,b*3.6,vol*(1+uni(.22)),p+.17*math.sin(i),r)
def harmony(s,ns,d,vol=.2,timbre='pad',sl=.73):
    ns=chord(ns)
    for i,n in enumerate(ns):
        play(s+uni(.035),timbre,n,d,vol*(1+uni(.11)),(-1)**i*(sl*(.68+uni(.24))),.47)
def melody(s,beat,voice,pattern,vol,p=.1,r=.39,tr=0,hold=.83):
    # Pitch@beat/duration, with + accents and ~ ghost notes
    for event in pattern.split():
        n,when=event.split('@')
        when,d=when.split('/') if '/' in when else (when,'1')
        amp=(1.19 if '+' in n else .66 if '~' in n else 1)
        pos=s+float(when)*beat+uni(.009)
        play(pos,voice,midi(n.strip('~+'))+tr,float(d)*beat*hold,vol*amp*(1+uni(.065)),p,r)
def beat(s,b,amount=.4,variant=0,sw=.06):
    for k in range(8):
        t=s+(k*.5+(sw if k%2 else 0))*b+uni(.009)
        play(t,'hat',60,.12 if k==7 else .038,amount*([.37,.74,.3,.55,.43,.68,.27,.77][k]+uni(.08)),.36,.16)
    for k in [[0,2.53],[0,1.57,2.5],[0,2,3.57],[0,2.1]][variant%4]:
        play(s+k*b,'kick',36,.2,amount*.9,0,.060)
    for k in [1,3]:
        play(s+k*b+.009,'rim',76,.15,amount*.51,-.25,.33)
        play(s+k*b+.015,'sn',36,.19,amount*.57,-.16,.21)
# The theme's opening rising sixth and falling second, recast in different modes.
main='A4@0/.53 F#5+@.55/1.2 E5@2/.58 D5@2.58/.9 B4@3.55/1.4 A4~@5/.5 D5@5.55/1.65'
echo='G4@0/.5 B4@.56/1 D5@1.58/1.22 E5+@3/1.6 D5@4.6/.42 C#5@5/1.45 A4~@7/.53'
question='A4@0/.5 F5+@.5/1.5 E5@2/.5 D5@2.5/1 Bb4@3.5/1.5 A4~@5/.5 D5@5.5/1.9'
answer='G4@0/.5 Bb4@.5/1 D5@1.5/1 E5+@3/1.45 D5@4.5/.5 C#5@5/1.32 A4~@6.75/.8'

def segment(name):print(name,flush=True)

# I. Sunday, the forum, and a few extra replies
segment('1. Sunday, 14:47')
room(0,24,.018,110,600)
room(0,23,.009,1600,7900,-.41)
# a cartridge-sized alarm, street air, a bedsheet
for s in [.8,3.0,5.2]:
    ping(s,'F#5 A5 D6',.22,-.42)
    play(s+.52,'toy','A5',.43,.13,-.42,.58)
wind(7.22,1.32,.104,196,2466,-.23,a=.41)
play(8,'rim',54,.27,.41,.08)
play(8.12,'pluck','D3',.36,.44,-.1)
b=.625
pop=['D2 F#3 A3 C#4 E4','F#2 E3 A3 C#4 F#4','G2 F#3 A3 B3 D4','A2 G3 B3 C#4 E4',
     'D2 F#3 A3 C#4 E4','B1 A3 D4 F#4 B4','E2 G3 B3 D4 F#4','A2 G3 B3 C#4 F#4']
for i in range(17):
    s=10+i*4*b
    n=chord(pop[i%8])
    roll(s,'e',n[1:],b*(1.44 if i%2 else 2.38),.237,-.21)
    if i>1:roll(s+b*(2.56 if i%3 else 2.01),'e',n[1:4],b*.63,.19,-.16)
    for k,off,d in [(0,0,1.12),(1.58,7,.61),(2.48,12,.84),(3.55,7,.4)][:2 if i%4==3 else 4]:
        play(s+k*b,'bass',n[0]+off,d*b,.49 if k==0 else .33,0,.09)
    if i in range(4,10) or i in range(12,16):beat(s,b,.43,i)
    if i in (0,1,4,5,8,9,14,15):
        for j in range(4):
            play(s+b*j,'pluck',n[j+1],.27,.16,.36,.39)
melody(10,b,'mal',main,.42,.12)
melody(15,b,'e',echo,.41,.14)
melody(20,b,'ob','F#4@0/1.5 A4@1.55/.45 B4@2/1.31 A4@3.55/.4 D5@4/1.55 B4@5.54/.49 A4@6/.47',.34)
ping(24,'D5 F#5 A5',.42,.36)
melody(26.25,b,'mal','E5@0/1 D5@1/.8 B4@1.58/.4 A4@2/1 G4~@3/.5 E4@4/1',.35,.19)
melody(30,b,'ob',main,.35,.12)
melody(35,b,'ob',echo,.33,.13)
for start in [33,39.5,43]:
    for i in range(8):play(start+i*.107+uni(.033),'rim',tim.randint(51,64),.09,.127+uni(.047),uni(.45),.09)
melody(40,b,'e','B4@0/1.4 D5@1.5/1 E5@2.58/.33 A4@3.5/1.35 F#4@5/.5 A4@5.59/1.13',.42)
melody(45,b,'toy','G4@0/1 D5@1.55/.7 B4@3/.42 C#5@4.5/.74 G5@6/1',.35)
flash(51.77,.52)
warp(51.95,1.6,False,.24)
hit(52.01,'F#2',.34)
harmony(52.16,'F#3 G3 C#4 A4',4,.13)
play(55.27,'glass','F#5',1.3,.28,-.35,.71)
play(56.6,'glass','G5',1,.22,.38,.77)
wind(57.96,2.13,.12,220,3200)
# II. Arcade, logo, outer memory
segment('2. Electric town')
room(59.8,13,.05,82,492)
b=.375
for i in range(8):
    s=60+b*4*i;n=chord(pop[i]);beat(s,b,.41,i,0)
    for j in range(8):
        play(s+b*j/2,'ch',n[1+[0,2,1,3,0,1,2,3][j]]+12,.123,.15+uni(.03),.39*(-1)**j,.28)
    for j in range(4):play(s+j*b,'bass',n[0]+(12 if j%2 else 0),.21,.41)
    roll(s,'e',n[1:],.49,.22)
melody(60,b,'ch',main,.37)
melody(63,b,'ch',echo,.37)
melody(66,b,'mal','D5@0/.5 E5@.5/.5 F#5@1/1 A5@2/1 D6@3/1.5 B5@4.5/.5 A5@5/1 F#5@6/1',.37)
warp(70.58,1.48,True,.24)
hit(72,'D2',.75)
for i,c in enumerate(['D2 A3 C#4 E4 F#4','C#2 G#3 B3 E4 F#4','B1 A3 C#4 D4 F#4','G1 D3 A3 B3 F#4','A1 E3 C4 E4 G4','C2 G3 B3 D4 E4','B1 F#3 A3 D#4 F#4']):
    s=72+i*3.63;n=chord(c)
    play(s,'sub',n[0],3.6,.46)
    harmony(s,n[1:],3.76,.29,'string')
    harmony(s+.06,[n[1],n[3],n[4]+12],3.51,.196,'oh')
    if i in [0,2,3,5]:arpeggio(s,[n[k]+12*(j//4) for j,k in enumerate([1,2,3,4,2,3,4,3,3])],.19,.197)
melody(73,.91,'air',main,.32,.11,.72)
melody(80.28,.91,'air','F#5@0/2.6 D5@3/1 B4@4/1.3 A4@5.5/.5 F#4@6/2',.345,.05,.72)
wind(87,4.2,.074,192,4400)
play(91.01,'glass','E5',2,.38,.17,.75,True)
play(93.61,'glass','D#5',2,.28,-.1,.75)
room(97,23,.022,79,236)
wind(96.2,2.2,.048,1300,7300)
ping(98,'E5 B5 F#6',.28)
arpeggio(98.7,'G5 F#5 B4 E4',.385,.154)
for i,c in enumerate(['E2 B3 D4 F#4 G4','A1 E3 G3 C4 E4','F2 C3 A3 C4 E4','E2 B3 D4 F4 A4','A1 E3 G3 Bb3 C#4']):
    s=98+4.35*i;n=chord(c)
    play(s,'sub',n[0],3.95,.37)
    harmony(s,n[1:],4.37,.23)
    roll(s,'pno',n[1:],3,.16,.03,.61,.183)
    for j in [0,1,3,4,7]:
        p=n[1+j%4]+12
        play(s+.54*j,'e',p,.94,.25 if j==0 else .15,.4*(-1)**j,.62)
if True:
    melody(103,.88,'glass','G5@0/1.3 E5@2.5/2 D5@4/1 A4@5/2 C5@7/1 E5@9/2',.24,-.2,.8)
    flash(115.9,.184)
    wind(116.7,3.5,.071,92,1506)
# III. Diagnostics and exfiltration
segment('3. A souvenir')
b=.625
invest=['D2 A3 C4 E4 F4','C2 G3 Bb3 D4 E4','Bb1 F3 A3 C4 D4','A1 G3 Bb3 C#4 E4',
        'D2 A3 D4 E4 F4','F2 C4 E4 G4 A4','G2 D3 G3 Bb3 D4','A2 E3 G3 B3 C#4']
for i in range(12):
    s=120+i*b*4;n=chord(invest[i%8])
    harmony(s,n[1:],2.41,.183)
    roll(s,'e',n[1:],1.49,.17,-.26)
    for j in [0,1.5,2.5]:
        play(s+j*b,'bass',n[0]+(12 if j==1.5 else 0),.38,.39,0,.13)
    if i<4 or i>=8:
        for j in range(8):
            play(s+j*.5*b,'pluck',n[[1,3,1,2,3,1,4,2][j]],.197,.23 if j%2==0 else .16,-.27 if j%2 else .29,.29)
    if i>3:beat(s,b,.249,i,0)
melody(120,b,'mal',question,.34,.04)
melody(125,b,'e',answer,.34,-.14)
melody(130,b,'air','F4@0/1 A4@1/1.5 E5@3/1 F5@4/1.5 C5@6/1.6 Bb4@8/2.6 G4@11/1 E4@12/1.7',.281,.16)
melody(140,b,'toy',question,.27,.27,.64)
ping(146.32,'C5 G5',.25)
warp(148.92,1.18,True,.26)
flash(150.11,.28)
arpeggio(150.21,'D4 F4 A4 C5 E5 A5 C6 E6',.094,.21)
warp(151.07,1.56,False,.136)
ping(153.35,'A5 C6',.28,-.5)
play(154.93,'rim',68,.19,.44,.45,.45)
play(155.09,'rim',65,.15,.26,.45,.42)
b=19/44
for i in range(11):
    s=156.0+i*4*b;n=chord(invest[i%8])
    play(s,'sub',n[0],1.73,.41)
    harmony(s,n[1:],1.78,.19+i*.005,'pad' if i<7 else 'string')
    for j in range(8):
        if i<4 and j%2:continue
        play(s+j*.5*b,'bow',n[[1,1,2,1,3,4,3,2][j]]-(12 if j%2==0 else 0),.095,.24,.21*(-1)**j,.38)
        if i>=6:play(s+j*.5*b,'hat',60,.083,.14,.14,.31)
    if i>=4:play(s,'tom',n[0]+12,.7,.36,-.08,.52)
    if i>=9:
        play(s+1.25,'tom','D3',.47,.36,.28,.5)
        play(s+1.57,'tom','A2',.47,.29,-.3,.55)
    if i in (4,8,12):arpeggio(s,n[1:]+[z+12 for z in n[1:]],.149,.17,'e')
melody(157.0,b,'ob',question,.23,.26)
melody(164.0,b,'glass',answer,.27,-.27)
flash(165.03,.27)
ping(169.6,'A4 A4 Bb4',.37)
wind(170.62,4.91,.174,120,2300)
warp(172.37,2.68,True,.31)
flash(174.94,.5)
hit(175.0,'C2',.8)
warp(175.06,3.86,False,.39)
wind(178.6,1.47,.22,91,570)
# IV. The room outside
segment('4. The other sky')
hit(180.0,'D2',1.03)
for i in range(10):
    play(180.07+.151*i+uni(.069),'rim',tim.randint(47,75),.141,.74/(1+i*.38),uni(.52),.58)
wind(179.93,1.23,.28,290,4800,.26,a=.143)
room(182.0,19,.021,300.0,1250)
b=.925
sky=['D2 F#3 A3 D4 E4','E2 G3 B3 D4 F#4','B1 F#3 A3 C#4 D4','G1 D3 A3 B3 D4',
    'F#2 E3 A3 C#4 E4','E2 G3 B3 D4 F#4','G2 F#3 A3 B3 D4','A1 E3 G3 B3 D4',
    'D2 F#3 A3 C#4 E4','C2 E3 G3 B3 D4','G1 F#3 A3 B3 D4','A1 E3 G3 B3 C#4','Bb1 F3 A3 C4 D4','C2 G3 B3 D4 E4']
for i,c in enumerate(sky[:10]):
    s=184.0+b*4*i;n=chord(c)
    play(s,'sub',n[0],3.58,.38)
    roll(s+.05,'pno',n[1:],3.19,.17,.066,.54,.111)
    harmony(s,n[1:],3.62,.248,'string' if i not in (5,6,7) else 'pad')
    if i<5 or i>=8:harmony(s+.23,[n[-1]+12,n[2]],3.4,.21,'oh')
    if i%3==0:arpeggio(s+.28,[n[k]+12*(j//4) for j,k in enumerate([1,2,3,4,1,2,3,4])],.176,.173)
melody(185.0,b,'air',main,.31,.04,.64)
melody(192.4,b,'air',echo,.312,.09,.61)
wind(201.0,3,.066,250.0,6200,-.15)

for i,s in enumerate([200,203.2,207.45,210.53]):
    play(s,'glass',['G5','F#5','A5','B5'][i],1.89,.29,-.43*(-1)**i,.87,True)
melody(200,.59,'toy',main,.26,.14,.65)
melody(205,.59,'e',echo,.226,-.18,.62)
melody(210,b,'pno',main,.352,-.02,.51)
warp(215.82,3.26,True,.19)
wind(218.16,3.48,.075,64,2900)
roll(223.0,'ob','A2 F#3 C4 D#4 A4',.47,.42,.05,.34,.005)
play(223.0,'tom','A2',.71,.68,.1,.47)
play(223.46,'tom','E2',.63,.5,-.2,.54)

# V. Mother and the broken dish
segment('5. Unexpected visitor')

room(224.7,9,.024,95,360)
for i in range(4):
    s=224.89+i*.59
    play(s,'pluck',43+i,.4,.19+.042*i,(-.62+.18*i),.43)
    play(s,'tom',40+i,.13,.18,(-.62+.18*i),.18)
play(227.2,'rim',62,.21,.31,.1)
melody(227.61,.51,'ob','G3@0/.8 A3@1/.5 Bb3@1.5/.39 B3@2/2.62',.34)
roll(229.17,'pno','D3 G3 Ab3 C4 F#4',2.33,.26,-.05,.6,.018)
play(230.92,'toy','A5',.42,.22,.23,.48)
warp(230.88,2.95,True,.245)
# Cascading bursts of porcelain, shards, a startled descending slide
wind(233.29,.75,.124,269.0,3400,-.34,a=.89)
hit(234.0,'A2',.54)
for j in range(57):
    s=234.0+1.69*(j/57)**2
    f=tim.uniform(850,3650);t=times(.46)
    z=(st(t,f)+.47*st(t,f*1.58)+.23*st(t,f*2.08))*exp(-t*tim.uniform(14,55))
    z+=band(t,1440,11500)*exp(-t*74)*1.35
    put(s,z*atk(t,.0007),.162*exp(-j/28)*(1+uni(.35)),uni(.84),.46)
t=times(.78)
put(234.53,sin(tau*(410*t-198*t*t))*bump(t,.03,.29)*exp(-t*1.49),.29,-.1,.42)

for i in range(6):
    play(235.4+i*.244,'ob',58-i,.167,.266,-.53+i*.18,.38)
play(237.22,'rim',69,.29,.37,.31,.4)
b=.5
mischief=['G2 B3 D4 E4 G4','E2 G#3 D4 E4 G#4','A2 C4 E4 G4 B4','D2 F#3 C4 D4 F#4',
          'G2 D4 E4 G4 B4','Eb2 G3 Bb3 D4 F4','A2 G3 C4 E4 A4','D2 F#3 A3 C4 E4']
for i in range(20):
    s=238.0+i*4*b;n=chord(mischief[i%8])
    for j in range(4):
        if j%2==0:
            play(s+b*j,'pluck',n[0]+(7 if j==2 else 0),.31,.56,.03,.26)
            play(s+b*j,'bass',n[0]+(7 if j==2 else 0),.27,.32,0,.04)
        else:
            roll(s+b*j,'pluck',n[1:4],.22,.29,-.1,.27,.012)
            if i%4<3:play(s+b*j,'rim',73,.151,.18,.36,.26)
        if i>=4:
            play(s+b*j+.06,'hat',57,.062,.22+uni(.037),-.32,.14)
            play(s+b*(j+.62),'hat',57,.047,.168,.3,.17)
    if i<12 and i%2:
        play(s+b*3.58,'mal',n[4],.29,.34,.48,.36)
    if i>=12 and i%2==0:roll(s+.06,'e',n[1:],.85,.14,-.08,.32)
trick='D4@0/.55 G4+@.59/.88 B4@1.58/1.08 A4@3/.36 G4@3.55/.47 G#4+@4/1.42 E4@5.53/.4 B3@6/.42 D4@6.56/.71'
trick2='C4@0/.68 E4@.65/.48 A4+@1/1.48 B4@2.57/.38 C5@3/.48 B4@3.59/.46 A4@4/1.3 F#4@5.57/.41 D4@6/.34 F#4@6.54/.5'
melody(238.0,b,'ob',trick,.351,-.2)
melody(242.0,b,'ob',trick2,.34,-.17)
melody(246.0,b,'mal','G4@0/.7 B4@.5/.8 D5@1.5/1.46 B4@3/.7 G4@4/.5 Bb4@4.61/.8 D5@5.61/1.72',.39,.23)
melody(250.0,b,'ob','E4@0/1.5 C4@2/1 A3@3/.6 D4@4/.5 C4@4.6/.4 A3@5/.41 F#3@5.6/.41 D3+@6/1.2',.34,-.17)
melody(254.0,b,'mal',trick,.39,.33,.41,12)
melody(258.0,b,'ob',trick2,.35,-.13)
melody(262.0,b,'e','B4@0/1.5 A4@1.6/.4 D5@2/.6 E5@2.63/.4 D5@3/.33 G4@4/.9 Bb4@5/1.2 D5@6.5/.44',.35)
melody(266.0,b,'air','E5@0/1 A4@1/.41 B4@1.61/.41 C5@2/.76 E5@3/.41 D5@3.58/.33 C5@4/1.4 A4@5.56/.46 F#4@6/1',.32,.13)
melody(270.0,b,'ob',trick,.34,-.14)
melody(274.0,b,'mal',trick2,.33,.22,.39,12)

# A conspiracy in pizzicato, played by the two selves
for i in range(8):
    s=278+i*2;n=chord(invest[i])
    play(s,'bass',n[0],.45,.55)
    roll(s,'e',n[1:4],.62,.214,-.25)
    for k in [1,1.58,2.5,3.58]:
        play(s+k*b,'pluck',n[0]+(12 if k<2 else 7),.19,.344)
    beat(s,b,.315,i)
    roll(s+1.29,'e',n[1:],.32,.22,.16,.37,.026)
    if i in (2,3,6):ping(s+1.32,'E5 A5',.186,.6)
melody(278,b,'mal',question,.41,-.28)
melody(282,b,'ob',answer,.324,.28)
melody(286,b,'ob',question,.335,-.27)
melody(290,b,'mal',answer,.38,.26)
wind(293.74,1.19,.07,310,2300)
play(295,'sn',50,.21,.76,.0,.42)
roll(295,'pno','D2 A2 F#3 A3 D4 F#4',1.37,.36,.04,.39,.018)
ping(295.21,'D5 F#5 A5 D6',.37)
play(295.09,'kick',50,.32,.59,0,.32)
warp(297.55,2.54,True,.222)
wind(297.33,3.25,.159,102,5370,a=.79)
# VI. The corporate palace and the complaint desk
segment('6. Head office')
def horns(s,nn,d,v,p=.08):
    for j,n in enumerate(chord(nn)):
        t=times(d+.56); f=freq(n)
        env=atk(t,.19)*gate(t,d,.53)
        x=np.zeros(len(t),F)
        for mult in [.9978,1.0022]:
            ph=tau*(t*f*mult-.138*atk(t,.084))+.084*st(t,4.3+j*.17)
            z=sin(ph)+.69*sin(2*ph+.32)+.31*sin(3*ph+.73)+.23*sin(4*ph+.71)
            for k in range(5,15):
                if k*f>5700:break
                z+=sin(k*ph+1.71)*.193*math.exp(-.23*(k-5))*env
            x+=z
        put(s+.017*j,x*.43*env*(.75+.25*st(t,.46)),v,p*(1-2*(j%2)),.51)
def flyby(s,v=.27):
    t=times(3.63)
    x=(st(t,95)+.48*st(t,193)+.18*st(t,289)+.17*st(t,386))
    x=.56*x+.46*band(t,70,490)+.071*band(t,440,9000)
    for j in (-1,1):
        dx=np.sqrt((t-1.83-j*.056)**2+.052)
        q=t-.14*dx
        z=np.interp(q,t,x,left=0,right=0).astype(F)
        put(s,bump(t,.61,.63)*z*.22/dx,v*(.91-j*.104),j*.87,.28)
hit(300,'D2',.948)
flyby(301,.41)
flyby(312.6,.36)
flyby(329.2,.326)
b=.625
flight=['D2 A3 C#4 E4 F#4','E2 G#3 B3 C#4 E4','F#2 A3 C#4 E4 A4','G2 A3 B3 D4 F#4',
        'D2 A3 C#4 D4 F#4','E2 G#3 B3 D4 E4','G2 F#3 A3 B3 D4','A1 G3 B3 C#4 E4',
        'B1 F#3 A3 C#4 D4','D2 F#3 A3 C#4 E4','E2 G3 B3 D4 F#4','G2 F#3 A3 B3 D4',
        'C2 G3 B3 D4 E4','G1 G3 B3 D4 F#4','A1 E3 G3 B3 D4','A1 G3 A3 C#4 E4']
for i,c in enumerate(flight):
    s=300+4*b*i;n=chord(c)
    play(s,'sub',n[0],2.39,.49)
    harmony(s,n[1:],2.46,.306,'string')
    if i in [0,1,3,4,6,7,11,12,14]:
        horns(s,[n[0]+12,n[2],n[3]],1.92,.231,.27)
        harmony(s+.48,[n[3],n[-1]+12],1.58,.206,'oh')
    if i in (0,3,7,9,12,14):arpeggio(s+.21,n[1:]+[q+12 for q in n[1:]],b*.25,.168)
    for k in range(8):
        pitch=n[[1,2,3,2,1,4,3,2][k]]-12*(k%2==0)
        play(s+b*.5*k,'bow',pitch,.23,(.29 if k%3==0 else .219),(-.33 if k%2 else .34),.47)
    if i<12:
        for k in (0,1.5,3.5):
            play(s+k*b,'tom',n[0]+(12 if k==0 else 19),.58,(.58 if not k else .33),.18*(-1)**int(k),.58)
        if i>3:
            play(s+2*b,'sn',62,.23,.376,-.18,.47)
            for k in (0,1.75,2,2.5,3.5):
                play(s+k*b,'hat',60,.223,.217,.38,.42)
    elif i%2==0:hit(s,'C2' if i==12 else 'A2',.56)
melody(300,b,'air','A4@0/1.23 D5@1.37/1.28 E5@3/.9 G#5@4/1.48 E5@6/1.32 C#5@8/1.18 A4@9/2.47 D5@12/1.41 B4@14/1.6',.388,-.13,.57)
melody(310,b,'air','F#5@0/1.78 A5@2/1.69 G#5@4/1.93 E5@6/1.04 D5@7/1.29 B4@9/2.25 C#5@12/1.69 A4@14/1.76',.368,-.07,.59)
melody(320,b,'pno','F#4@0/1 B4@1/1 D5@2/1 F#5@3/2.23 A5@6/1.4 G5@8/1.42 E5@10/1.79 D5@12/2.5 B4@15/.85',.362,-.16,.56)
melody(330,b,'air','E5@0/1.25 D5@2/1 G5@3/1.33 F#5@4.5/2.39 D5@7/2.31 E5@10/1.48 C#5@12/2.7',.346,.16,.58)
wind(335.97,3.89,.072,190,3200)
# politely bland service chime and bossa backdrop
ping(340.01,'F#5 A5 D6',.364,.17)
b=.625
for i in range(5):
    n=chord(pop[i]);s=341+i*2.5
    roll(s,'e',n[1:],1.21,.264,-.15,.37,.024)
    roll(s+1.51,'e',n[1:],.34,.193,-.12,.33,.026)
    for k in (0,1.5,2.63):play(s+b*k,'bass',n[0]+(7 if k else 0),.29,.317,.08,.12)
    for k in (0,1,2.65):play(s+k*b,'rim',76,.23,.114,.38,.3)
    for k in range(8):play(s+k*.5*b,'hat',60,.095,.148+uni(.058),-.24,.21)
melody(341,b,'mal',main,.324,.21)
melody(346,b,'air',echo,.231,.19)
roll(351,'mal','D4 F#4 A4 D5',1.38,.263,.02,.36,.076)
flash(353.78,.324)
# an alarm and an answering alarm
for j in range(4):
    s=355+j*.903
    t=times(.625)
    ph=tau*(395*t+172*t*t)
    z=.79*sin(ph)+.19*sin(ph*2)+.097*sin(ph*3)
    put(s,z*bump(t,.073,.211),.427,.34*(-1)**j,.48)
    play(s,'tom','E2',.71,.73,-.17,.61)
    play(s+.39,'ch','Bb4',.186,.252,-.24,.47)
wind(356.89,3.38,.157,127,1880)
# VII. The lord of all games
segment('7. A simple request')
hit(360,'C2',.93)
def throne(s,c,d,h=.22):
    n=chord(c)
    play(s,'sub',n[0],d,.51)
    harmony(s,n[1:],d,.322,'string')
    harmony(s+.11,[n[1],n[2],n[-1]+12],d-.22,.253,'oh')
    horns(s,[n[0]+12,n[1],n[3]],d*.72,h,.34)
    roll(s,'pno',[n[0],n[2],n[3]],d*.64,.22,.09,.58,.091)
for i,c in enumerate(['C2 G3 B3 D4 E4','Db2 Ab3 C4 Eb4 F4','F2 A3 C4 E4 G4','Ab1 G3 C4 Eb4 G4']):
    s=360+i*3.75
    throne(s,c,3.66)
    play(s+3.35,'glass',chord(c)[3]+12,1.72,.29,.51*(-1)**i,.75,True)
    play(s,'tom',chord(c)[0]+12,.79,.535,.13,.53)
melody(361,.91,'air','G4@0/1.26 E5@1.52/1.4 D5@3/.41 Eb5@4/1.35 C5@6/1.47 G4@7/1.74 A4@9/1.73 C5@11/2.98',.341,-.1,.63)
b=.554
for i in range(6):
    s=375+i*4*b;n=chord(mischief[i])
    for j in (0,1.5,2.5,3.5):
        play(s+j*b,'pluck',n[0]+(12 if j%2 else 0),.32,.487,.03,.31)
    for j in (1,3):
        roll(s+j*b,'e',n[1:4],.35,.187,-.2,.25,.016)
        play(s+j*b,'rim',69,.15,.175,.31,.42)
    if i in (1,4):ping(s+1.83,'B5 D6',.201)
melody(375,b,'ob',trick,.326,-.18)
melody(379.432,b,'mal',trick2,.365,.23,.42,12)
melody(383.864,b,'ob','G3@0/1.55 B3@1.5/.78 D4@2.5/1.23 G4@4/.75 Bb3@5/1.24 G3@6.5/.81',.334,-.13)
wind(387.08,3.63,.117,144,4400)
# A galaxyscale reveal
hit(390,'Eb2',.809)
for i,c in enumerate(['Eb2 Bb3 D4 F4 G4','F2 A3 C4 E4 G4','G2 Bb3 D4 F4 A4','C2 G3 Bb3 D4 Eb4','Ab1 Eb3 G3 Bb3 C4','Eb2 G3 Bb3 D4 F4','G2 Bb3 D4 Eb4 A4','A1 E3 G3 Bb3 C#4']):
    s=390+3.75*i;n=chord(c)
    throne(s,c,3.63,.157)
    for k in range(2):
        arpeggio(s+k*1.875,[n[j]+12*(k==1) for j in [1,2,3,4,3,2]],.311,.151,'e',.36*(-1)**k,.59)
    if i in (0,3,6):
        play(s,'tom',n[0]+12,.88,.417,.11,.63)
        wind(s,3.8,.064,480,5400,-.36,a=.34)
melody(390,.9375,'air','Bb4@0/1 G5@1/2.15 F5@3/.91 E5@4/1.41 C5@6/1.51 D5@8/2 F5@10/1.45 Eb5@12/2.74',.337,.15,.71)
melody(405,.9375,'air','C5@0/1 Eb5@1/1.14 Bb4@2.5/1.54 G4@4/1.75 F4@6/1.5 D5@8/2.27 Bb4@10/1.37 A4@12/2.9',.327,-.14,.75)
warp(417.7,2.33,False,.258)
# VIII. A theme inside itself
segment('8. Zoom nested in zoom')
for i,(b,v) in enumerate([(.9375,'pno'),(.625,'e'),(.3125,'toy')]):
    s=[420,435,445][i]
    for j,c in enumerate(invest[:4]):
        n=chord(c);a=s+j*4*b
        play(a,'sub',n[0],3.76*b,.36)
        harmony(a,n[1:],3.86*b,.204,'pad')
        roll(a,'e',n[1:],2.6*b,.163,.21,.65,.089)
        play(a+.3*b,'glass',n[2]+12,1.47*b,.167,-.42,.68)
        if i<2:play(a,'tom',n[0]+12,.71,.312,.19,.65)
        for k in range(8):
            play(a+b*k*.5,'pluck',n[[1,2,1,3,2,3,4,3][k]],.30*b,.125+.071*i,.44*(-1)**k,.69)
    melody(s,b,v,question,.334,.24*(-1)**i,.65)
    melody(s+8*b,b,v,answer,.315,-.18*(-1)**i,.66)
    if i<2:
        melody(s+4*b,b/2,'glass',question,.15,-.46,.71,12)
        melody(s+12*b,b/2,'glass',answer,.13,.47,.77,12)
    warp(s+12*b,b*3.94,i%2==1,.162+.037*i)
hit(450,'D2',1.0)
wind(449.99,.69,.25,190,4800,.24,a=.061)
for i in range(5):play(450.27+i*.15,'rim',60+i,.15,.45/(1+i*.39),-.39+i*.18,.49)
melody(451.72,.557,'ob','D3@0/.92 E3@1/.65 F3@1.76/.47 G3@3/1.68 A3@5/.34 Bb3@5.56/.42 B3@6/.49 C4@6.5/1.31',.31,-.15,.44)
for i in range(6):play(453.37+i*.76,'pluck',43+i,.19,.345,-.45+i*.11,.36)
roll(457.1,'pno','A2 G3 Bb3 C#4',1.3,.265,-.13,.54,.074)
warp(457.51,2.53,True,.252)
# Each new one joins a fast contrapuntal chase.
b=5/12
for i in range(12):
    s=460+i*4*b;n=chord(mischief[i%8])
    for j in range(4):
        play(s+j*b,'bass',n[0]+(7 if j%2 else 0),.25,.406)
        if j%2:roll(s+b*j,'pluck',n[1:],.146,.297,.16,.33,.012)
        else:play(s+j*b,'kick',36,.21,.353,0,.128)
        if i>=3:
            play(s+j*b+.053,'hat',59,.077,.237,.36,.28)
            play(s+j*b+.23,'hat',61,.049,.178,-.37,.21)
    if i>5:play(s,'tom',n[0]+12,.44,.382,-.14,.33)
    if i>7:arpeggio(s,n[1:]+n[1:],b/2,.181,'mal')
for k in range(3):
    s=460+16*b*k
    for j,pattern in enumerate([trick,trick2]):
        a=s+8*b*j
        melody(a,b,'ob',pattern,.316,-.24)
        melody(a+b*.58,b/2,'mal',pattern,.266,.41,.32,12)
        if k>=1:melody(a+4*b,b/2,'ch',pattern,.241,-.53,.37,12)
        if k>=2:melody(a+2*b,b/4,'toy',pattern,.219,.36,.41,12)
for j in range(10):
    a=461+18*(1-(1-j/10)**1.52)
    t=times(.39)
    put(a,sin(tau*(264*t-217*t*t))*bump(t,.013,.16)*exp(-t*2.9),.279,.57*(-1)**j,.31)
    play(a+.29,'rim',63+j,.13,.275,.43*(-1)**j,.36)
wind(476.79,3.32,.182,49,1390)
# IX. He fills the sky
segment('9. The observer')
hit(480,'D2',1.06)
warp(479.91,3.9,False,.346)
doom=['D2 A3 D4 Eb4 F4','C#2 E3 G3 C4 E4','C2 E3 G3 Bb3 D4','B1 D#3 G#3 A3 D#4',
      'G1 F3 Bb3 C#4 D4','Ab1 Gb3 Bb3 C4 Eb4','A1 G3 Bb3 C#4 E4']
for i in range(15):
    s=480+2*i;n=chord(doom[i%7])
    play(s,'sub',n[0],1.95,.598)
    harmony(s,n[1:],1.98,.31,'string')
    harmony(s,[n[2],n[-1]+12],1.836,.248,'oh')
    horns(s,[n[0]+12,n[1],n[2]],1.71,.31,.34)
    for j in ([0,1.5] if i<4 else [0,1.5,3,3.5]):
        play(s+.5*j,'tom',n[0]+(12 if j==0 else 19),.54,(.681 if not j else .435),.22*(-1)**int(j),.52)
    if i>=4:
        play(s,'kick',36,.31,.57)
        play(s+1,'sn',60,.23,.399,-.1,.61)
        for j in range(8):
            play(s+.25*j,'hat',60,.11,.238+uni(.058),.31*(-1)**j,.48)
    for j in range(8):
        k=[1,2,1,3,1,4,3,2][j]
        if i%4 in (1,3):k=[1,4,2,1,3,3,2,4][j]
        play(s+.25*j,'bow',n[k]-12*(j%2==0),.126,.382 if j%2==0 else .289,.44*(-1)**(i+j),.33)
        if i>=9:
            play(s+.25*j+.12,'ch',n[k]+12,.089,.15*(-.1*math.cos(j)+1),.44*(-1)**(i+j+1),.47)
    if i in (2,3,5,9,13):
        arpeggio(s,[n[k]+12*(j//4) for j,k in enumerate([1,2,3,4,1,2,3,4])],.124,.218,'pno')
for i in range(5):
    s=482+i*5.21
    a=times(5.1)
    f=55.3
    x=sin(tau*(f*a+(-1)**i*2.97*a*a)+.243*st(a,5.31))
    y=np.tanh(x*3.96)+.06*band(a,260,1680)
    put(s,y*bump(a,3.69,1.76),.256,.63*(-1)**i,.47)
melody(486,1,'air','G#4@0/1.5 A4@2/1.8 Bb4@4/.73 Eb5@5/1 C#5@6/1.64 D5@8/1.58',.392,.22,.71)
melody(494,.5,'air',question,.384,-.22,.65)
melody(498,.5,'air',answer,.396,.24,.63)
for s in [499.85,503.28,506.07,508.12]:flash(s,.355)
for j in range(4):warp(497.28+2.6*j,3.51,j%2==0,.19+.027*j)
wind(504.68,5.72,.207,58,4800)
for i in range(4):play(509+i*.24,'tom',41-i,.38,.627,-.13,.61)
# Cut to black, then ordinary street noise and the store oven
play(509.974,'rim',68,.102,.76,.0,.07)
segment('10. Please try again')
room(513,6.71,.054,71,420)
room(513.03,6.4,.024,530,4400,.34)
flyby(512.97,.239)
# pedestrian crossing chirps
for i in range(3):
    a=times(.198)
    x=sin(tau*(1720*a-2480*a*a))+.24*sin(tau*(3440*a-4960*a*a))
    put(513.35+.835*i,x*bump(a,.037,.056),.138,-.39,.23)
a=times(2.54)
put(516.01,(.72*st(a,100)+.17*st(a,200)+.12*st(a,480)+.56*band(a,76,488))*bump(a,.07,.16),.079,.29,.09)
for i in range(3):
    a=times(.137)
    put(518.23+.266*i,(st(a,993)+.156*st(a,1986))*bump(a,.006,.014),.189,.23,.158)
play(519.24,'rim',54,.22,.316,-.14,.18)
flash(519.92,.284)
ping(520.16,'D5 A5 F#5 E5',.35)
for i in range(4):
    s=520+2.5*i;n=chord(pop[i])
    harmony(s,n[1:],2.15,.226,'pad')
    play(s,'sub',n[0],2.16,.353)
    for j in range(8):
        play(s+.3125*j,'ch',n[[1,2,3,4,3,2,4,2][j]]+12,.113,.156,.4*(-1)**j,.459)
    play(s,'kick',36,.22,.404)
melody(525,.625,'e',echo,.336,-.23,.49)
# The conspirators negotiate a patch
b=.47
for i in range(12):
    s=530+i*b*4;n=chord(mischief[i%8])
    play(s,'bass',n[0],.462,.57)
    play(s+2.54*b,'bass',n[0]+7,.219,.394)
    roll(s+b*1.57,'pluck',n[1:],.19,.263,.17,.32,.019)
    roll(s+3*b,'e',n[1:],.24,.178,-.11,.37,.021)
    beat(s,b,.349,i)
    if i>=6:
        for j in range(4):
            play(s+(j+.53)*b,'ch',n[1+j],.126,.143,.27,.41)
melody(530,b,'mal',trick,.374,-.23,.34,12)
melody(533.76,b,'ob',trick2,.333,.15)
melody(537.52,b,'e','G4@0/.6 B4@.58/1.4 D5@2/.54 E5@2.6/.4 D5@3/.52 G4@4/.56 Bb4@5/1.15 D5@6.48/.52',.396,-.11)
melody(541.28,b,'ob','E5@0/1 A4@1/.41 B4@1.61/.41 C5@2/.76 E5@3/.41 D5@3.58/.33 C5@4/1.4 A4@5.56/.46 F#4@6/1',.315,.16)
melody(545.04,b,'ob',trick,.342,-.26)
melody(548.80,b,'mal',trick2,.362,.21,.41,12)
flash(551.2,.308)
wind(550.49,2.74,.163,168,3660)
# Apotheosis
segment('11. Universal application')
hit(553,'G2',.91)
atlas=['G2 D3 A3 B3 F#4','A2 E3 G3 B3 C#4','F#2 A3 C#4 E4 A4','B1 A3 C#4 D4 F#4',
       'E2 G3 B3 D4 F#4','A1 G3 B3 C#4 E4','D2 F#3 A3 C#4 E4','D2 A3 D4 E4 F#4']
b=17/32
for i,c in enumerate(atlas):
    s=553+i*4*b;n=chord(c)
    throne(s,c,2.02,.243)
    arpeggio(s,n[1:]+[a+12 for a in n[1:]],b*.5,.219,'glass',.21,.54)
    if i<7:
        for j in [0,1.5,3.5]:
            play(s+b*j,'tom',n[0]+(12 if not j else 19),.5,.571 if not j else .363,-.19,.47)
        for j in range(8):
            play(s+b*.5*j,'bow',n[[1,2,3,1,4,3,2,3][j]],.156,.224,.24*(-1)**j,.43)
        play(s+b*2,'sn',47,.219,.406,.16,.58)
melody(553,b,'air',echo,.371,-.19,.61)
melody(557.25,b,'air',main,.366,.14,.63)
melody(561.5,b,'air','G4@0/.5 B4@.5/1.31 D5@2/1.47 E5@3.5/1.23 A5@5/2.18 E5@7/.72 F#5@8/2 D5@10/4.93',.37,.09,.68)
warp(561.82,3.76,True,.207)
wind(563.76,2.48,.14,910,5300)
hit(565.75,'D2',.568)
ping(567.04,'F#5 A5 D6',.355)
# The same old Sunday morning
b=.625
room(570,10,.024,125,580)
for i in range(4):
    n=chord(pop[i]);s=570+i*2.5
    roll(s,'e',n[1:],1.48,.239,-.18,.37,.04)
    play(s,'bass',n[0],.67,.379,0,.12)
    play(s+1.58,'pluck',n[0]+12,.35,.327,.12,.26)
    beat(s,b,.289,i)
melody(570,b,'mal',main,.416,.15)
melody(575,b,'e',echo,.389,.1)
play(580.2,'rim',62,.15,.289,.18,.31)
# One face for everyone
flash(580.92,.316)
hit(581,'D2',.698)
warp(581,2.5,False,.246)
for k in range(3):
    s=581+2.65*k
    n=chord(doom[k])
    harmony(s,n[1:],2.58,.259,'string')
    play(s,'sub',n[0],2.43,.37)
    for j in range(k+1):melody(s+j*.27,.315,'toy',question,.315/(1+j*.63),(-1)**j*.36,.55,0 if j==0 else 1)
room(589,5,.021,95,520)
roll(589,'pno','G2 D3 F#3 A3 B3',2.11,.216,.073,.45,.07)
roll(591.5,'pno','A2 G3 B3 C#4 E4',2.15,.224,.08,.44,.07)
melody(589,.625,'air',echo,.275,.16,.59)
ping(594,'A5 D6',.354)
roll(594,'e','D3 A3 C4 F#4',1.73,.218,.027,.45,.08)
melody(594.84,.44,'ob','D4@0/.66 E4@.72/.68 F4@1.49/.37 F#4@2/.93 A3@3/1.39 D3@5/1.68',.349,-.09,.36)
roll(597.07,'pluck','D2 F#3 C4 Eb4',.347,.328,-.09,.45,.018)
play(598.62,'rim',67,.218,.36,.16,.52)
sample.cache_clear()


# Split stereo hall with early wall taps, darkening diffuse tail
segment('Hall and mastering')
def impulse(j):
    t=times(3.31);u=np.maximum(0,t-.036)
    x=bp(noise(t),170,6770)*exp(-u*4.81)+bp(noise(t),113,2180)*exp(-u*2.28)
    x*=atk(u,.054)*bump(t,.03,.24)
    x/=np.linalg.norm(x)*1.46
    for k,z in enumerate([19,33,53,82,113,161,223,368,513]):
        x[int((z+uni(5))*S*.001)]+=(.28*math.exp(-k*.17))*((-1)**(k+j))
    return x
for j in range(2):
    out[j]+=oaconvolve(wet,impulse(j))[:N]
del wet
# Intentional breaks, notably at the shutdown and reboot
def curve(points):
    for (s,a),(e,b) in zip(points,points[1:]):
        i,k=round(s*S),round(e*S)
        out[:,i:k]*=np.linspace(a,b,k-i,dtype=F)
curve([(0,0),(.35,1),(509.93,1),(509.99,.91),(510.013,0),(513,0),(513.08,1),(519.58,1),(519.68,0),(519.80,0),(519.92,1),(598.89,1),(599.89,0),(600,0)])
hp=butter(2,31,'highpass',fs=S,output='sos').astype(F)
# Gentle high shelf for bell transients and legibility on small speakers
bright=butter(1,1550,'highpass',fs=S,output='sos').astype(F)
for j in range(2):
    out[j]=sosfilt(hp,out[j])
    out[j]+=.435*sosfilt(bright,out[j])
# program-level gain, preserving the intentional silences
hop=480
def avg():
    power=np.zeros(N//hop)
    for j in range(2):power+=np.mean(np.square(out[j].reshape(-1,hop)),axis=1)*.5
    return power
def gain(g):
    for i in range(0,N//hop,1000):
        j=min(i+1000,N//hop)
        out[:,i*hop:j*hop]*=np.interp(np.arange(i*hop,j*hop)/hop,np.arange(i,j+1),g[np.minimum(len(g)-1,np.arange(i,j+1))]).astype(F)
rms=np.sqrt(gaussian_filter1d(avg(),235))
gain(.141/np.maximum(.211,rms)**.682/.925)
rms=np.sqrt(gaussian_filter1d(avg(),21))
gain(np.minimum(1,(.185/np.maximum(rms,.001))**.67))
peak=np.maximum(np.max(np.abs(out[0].reshape(-1,hop)),axis=1),np.max(np.abs(out[1].reshape(-1,hop)),axis=1))
gain(gaussian_filter1d(np.minimum(1,.839/np.maximum(maximum_filter1d(peak,13),.001)),1.58))
print('10s RMS:', np.round(10*np.log10(avg().reshape(-1,1000).mean(axis=1)),1))
print('peak',float(np.max(np.abs(out))))
with wave.open('score.wav','wb') as file:
    file.setparams((2,2,S,N,'NONE','not compressed'))
    for i in range(0,N,S):
        x=out[:,i:i+S].T*32766
        x+=rng.random(x.shape,dtype=F)-rng.random(x.shape,dtype=F)
        if 511<=i<513:x[:]=0
        file.writeframesraw(np.int16(np.rint(x.clip(-32767,32767))).tobytes())
print('score.wav: 600s at 48000 Hz',flush=True)
