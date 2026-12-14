"""Acoustic projection of the event tape, 48 kHz, no external samples."""
import math, wave, sys, json
import numpy as np
from scipy import signal
from score import *
from sorts import apply,inversions
from functools import lru_cache
R=48000
TAU=2*np.pi
s=np.sin
rng=None
def rms(a):return np.sqrt(np.mean(np.square(a,dtype=np.float64)))
def init():
    global mix,rng
    mix=np.zeros(((DURATION+10)*R,2),dtype=np.float32)
    rng=np.random.default_rng(235701)
def strip(sec):
    return np.arange(round(sec*R),dtype=np.float64)/R
def filt(x,b,typ='low',order=3):
    return signal.sosfilt(signal.butter(order,b,btype=typ,fs=R,output='sos'),x,axis=0)
def add(t,sound,level=1,pan=0):
    p=round(t*R)
    a=max(0,-p);b=min(len(sound),len(mix)-p)
    if a>=b:return
    pan=max(-1.,min(1.,pan))
    l=math.sqrt((1-pan)*.5)*level
    r=math.sqrt((1+pan)*.5)*level
    mix[p+a:p+b,0]+=l*sound[a:b]
    mix[p+a:p+b,1]+=r*sound[a:b]
def env(x,atk,dec):
    return (1-np.exp(-x/atk))*np.exp(-x/dec)*np.minimum(1,(x[-1]-x)/.016)
# A small family of resonant bodies. The outer ratios vary with chapter.
@lru_cache(450)
def object_sound(typ,hz,voice):
    f=hz/100
    if typ=='felt':
        x=strip(2.8)
        z=TAU*f*x
        y=s(z+.48*np.exp(-x*15)*s(2*z))+.31*s(2.005*z)*np.exp(-x*4)
        y+=.16*s((3.01+.013*voice)*z)*np.exp(-x*7)+.08*s(4.11*z)*np.exp(-x*13)
        y*=env(x,.005,.52+.036*voice)
    elif typ=='glass':
        x=strip(3.6)
        z=TAU*x*f
        y=(s(z+.04*s(25*x))+.48*s(z*2.007+.1*s(22*x))*np.exp(-x*1.8)
           +.17*s(z*(2.7+voice*.084))*np.exp(-x*2.7)+.11*s(z*4.16)*np.exp(-x*4.1))
        y*=env(x,.012,.91)
    elif typ=='wood':
        x=strip(.8);z=TAU*x*f
        y=(s(z+.5*s(1.5*z)*np.exp(-x*42))+.34*s(2.71*z)+.08*s(4.02*z))*env(x,.0016,.063+.01*voice)
    elif typ=='bass':
        x=strip(2.6)
        z=TAU*f*(x+.019*(1-np.exp(-x*24)))
        y=(s(z)+.39*s(2.002*z)*np.exp(-x*2.6)+.13*s(3.009*z))*env(x,.015,.49)
    elif typ=='resin':
        x=strip(1.6)
        z=TAU*f*x+.08*s(32*x)
        y=(s(z)+.43*s(2.01*z)+.28*s(2.99*z)+.16*s(4.006*z))*env(x,.095,.29)
    else:raise ValueError(typ)
    return y.astype(np.float32)
def note(t,typ,f,level,pan,c):
    add(t,object_sound(typ,round(f*100),c),level,pan)
# Roots form chains of common tones, with 5-limit or 7-limit colours.
ROOTS=[55,55*1.5,55*4/3,55,55*6/5,55*1.6,55*4/3,55*8/9,55]
STEPS=[[1,9/8,3/2,5/3,2,9/4,3,10/3],
 [1,5/4,3/2,15/8,2,5/2,3,15/4],
 [1,7/6,3/2,7/4,2,7/3,3,7/2],
 [1,6/5,3/2,8/5,2,12/5,3,16/5],
 [1,9/8,3/2,5/3,2,9/4,3,10/3],
 [1,5/4,7/5,7/4,2,5/2,14/5,7/2],
 [1,9/8,3/2,15/8,2,9/4,3,15/4],
 [1,16/15,4/3,7/4,2,32/15,8/3,7/2],
 [1,9/8,3/2,5/3,2,9/4,3,10/3]]
# Raw micro-events live in separate acoustic registers. Their excitation
# streams are convolved with short band-limited impulses in stereo.
def grain(op,d,reg):
    x=strip(d)
    if op==0: # doublet for comparison
        y=(s(TAU*(420+reg*56)*x)+.46*s(TAU*(766+reg*94)*x))*env(x,.0014,.009)
        y+=np.roll(y,580)*.54
    elif op==1: # crossed pitch trajectories
        y=(s(TAU*(187+reg*17)*x+8*np.exp(-x*36))+s(TAU*297*x-7*np.exp(-x*38)))*env(x,.002,.029)
    elif op==2: # read
        y=filt(rng.normal(size=len(x)),[1000,2300+reg*120],'bandpass')*env(x,.002,.014)*3
    elif op==3: # write
        y=(s(TAU*x*(318+22*reg))+.46*s(TAU*x*928))*env(x,.004,.038)
    elif op==4: # search
        y=s(TAU*x*(820+67*reg)-6*s(31*x))*env(x,.004,.028)
    elif op==5: # structural
        y=(s(TAU*x*118)+.6*s(TAU*x*237))*env(x,.007,.092)
    else:
        y=filt(rng.normal(size=len(x)),[160,810],'bandpass')*env(x,.007,.073)*6
    return y.astype('f')
def stats(tr):
    a=list(range(len(tr['keys'])))
    k=tr['keys']
    inv=inversions(k,a)
    out=[]
    for e in tr['events']:
        if apply(a,e):inv=inversions(k,a)
        out.append(inv)
    return np.array(out)
def texture(tr,t0,sec,c,ts,iv,vol):
    ev=tr['events'];n=len(tr['keys'])
    impulses={}
    accent=np.array([.19,.22,.11,.17,.13,.17,.18])
    for tm,e in zip(ts,ev):
        op,i,j,d,cmp,sw,z=e
        if op in ('in','end'):continue
        which={'compare':0,'swap':1,'carry':1,'slide':1,'read':2,'bin':2,'put':3,'write':3,'seek':4,'drop':6,'shuffle':6}.get(op,5)
        if op=='layer':
            plays=[(int(b),x,y,.39)for x,y,b in z]
        else:
            plays=[(which,i,j,1)]
            if which in (0,1,4):plays.append((2,i,j,.39))
        for h,x,y,g in plays:
            lane=impulses.setdefault(h,None)
            if lane is None:
                lane=np.zeros((int(sec*R),2),np.float32);impulses[h]=lane
            i0=round(tm*R)
            pan=(x+.5)/n
            strength=g*(.64+.36*math.cos((x-y)*1.71))*(1+.06*min(d,5))
            lane[i0,0]+=strength*(1-pan*.87)
            lane[i0,1]+=strength*(.13+pan*.87)
    for h,exc in impulses.items():
        ir=grain(h,.36,c)
        y=signal.oaconvolve(exc,ir[:,None],axes=0)
        loc=int(round(t0*R))
        # Gain compensates for event density; busy traces coalesce into a texture.
        level=accent[h]*vol*min(1.2,.114/(rms(y)+.001))
        mix[loc:loc+len(y)]+=level*y
def choir(t0,sec,c,root,ts,iv,tr,vol):
    x=strip(sec+2.2)
    steps=STEPS[c]
    tension=np.interp(x,ts,iv/(max(1,iv.max())))
    dep=np.interp(x,ts,[e[3]for e in tr['events']])
    # At equilibrium the moving sidebands collapse onto a common harmonic.
    phase=np.cumsum(tension)*TAU/R
    voices=[1,2,3,4,steps[1]*4,steps[3]*4,6]
    contour=np.sin(np.pi*.5*np.clip((x+.06)/1.17,0,1))**2*np.minimum(1,(x[-1]-x)/2.1)**2
    for j,m in enumerate(voices):
        f=root*m
        pan=[0,-.35,.35,.04,-.68,.74,-.48][j]
        detune=[.01,-.23,.31,-.15,-.56,.83,-.39][j]
        ph=rng.uniform(0,TAU)
        z=TAU*f*x+ph+phase*detune*(1+c*.09)+(.05+.017*j)*s((23+.53*j)*x+ph)
        bow=(.72+.28*s((1.3+.217*j)*x+ph))*(.83+.17*s(3.04*x-ph))
        if j==4 or j==5:bow=bow*(.2+.74*tension)
        y=(s(z)+(.12+.13*tension)*s(2*z+.19*s(8*x))+.087*s(3*z+ph)+.036*s(4*z))
        y+=.35*s(z+.84*s(1.94*x+ph)+.14*dep)
        y*=contour*bow
        add(t0-.3,y,vol*[.14,.133,.11,.061,.075,.054,.034][j],pan)
def music(tr,t0,sec,c,idx,vol=1,bed=True,finish=True):
    ts=np.asarray(timing(tr,sec))
    ev=tr['events'];iv=stats(tr);n=len(tr['keys'])
    base=ROOTS[c]
    root=base*([1,1,4/3,1,3/4,1,9/8,1][idx%8]if c!=8 else 1)
    steps=STEPS[c]
    if bed:choir(t0,sec,c,root,ts,iv,tr,vol)
    texture(tr,t0,sec,c,ts,iv,vol)
    # Phrases are picked by successive costs, not by a metronome laid over the film.
    beats=[13,11,15,10,14,17,12,9,31][c]+idx%3
    last=-2
    style=['felt','resin','wood','bass','felt','glass','wood','resin','felt'][c]
    for j in range(beats):
        h=min(len(ev)-2,1+int((len(ev)-2)*(j/beats)**(1.13 if idx%2 else .88)))
        op,p,q,d,cm,sw,z=ev[h]
        tm=ts[h]
        if tm-last<.115:continue
        last=tm
        stride=abs(p-q)
        deg=(stride+d+iv[h]//max(1,n//2)+j//3)%8
        pan=.72*(2*p/max(n-1,1)-1)
        f=root*steps[deg]*2
        if style=='bass':f=f*.5
        inst=style if j%4 else ['glass','wood','resin','felt','resin','felt','glass','wood','glass'][c]
        note(t0+tm,inst,f,vol*(.135+.054*(j%3==0)),pan,c)
        if j%[4,3,5,3,4,5,3,6,4][c]==0:
            note(t0+tm,'bass',root*(1 if j%2==0 else 1.5),vol*.185,0,c)
        if d>0:
            note(t0+tm,'resin',root*steps[(d+2)%8]*2,.086*vol,-pan,c)
    last={}
    for t,e,k in zip(ts,ev,iv):
        op,i,j,d,cm,sw,z=e
        if op=='layer':
            # Independent meters (3:4:5), all attacked at this exact layer time.
            for h,(a,b,flip) in enumerate(z):
                voice=h%3
                if h<3:
                    interval=steps[(abs(a-b)+voice*2+int(flip))%8]
                    dt=[.107,.08025,.0642][voice]
                    for rr in range(voice+2):
                        note(t0+t+rr*dt,['glass','wood','felt'][voice],root*interval*2,
                             (.086 if flip else .055)*vol*.63**rr,(voice-1)*.63,c)
        elif op in ('split','pivot','digit','merge','run','forest','power','fall','gap','reverse','shelf','shuffle','block','rotate'):
            if t-last.get(d,-3)<.31 or t-last.get('any',-3)<.128:continue
            last[d]=last['any']=t
            v=steps[(d+abs(i-j)+idx)%8]
            note(t0+t,'resin' if op in ('split','pivot','run','digit') else 'glass',root*v*(2 if d%2 else 1),
                 .122*vol,.55*math.sin(d*2.23+i),c)
        elif op in ('fix','equal','fallback','break','gallop','winner','key'):
            if t-last.get('fix',-3)<.22:continue
            last['fix']=t
            note(t0+t,'felt',root*steps[(i+sw)%8]*2,.105*vol,.42*math.cos(i),c)
    if finish:
        t=t0+ts[-1]
        if tr['fn']=='stalin':
            note(t,'bass',root,.28,0,c)
        else:
            for j,u in enumerate([1,2,3,4,6]):
                note(t,'glass' if j>1 else 'felt',root*u,vol*(.18-.015*j),(.48 if j%2 else -.48),c)
def make():
    init()
    d=read()
    music(d['scenes'][0],0,10,0,0,.68)
    for e,tr in zip(SCENES,d['scenes']):
        music(tr,e['start'],e['dur'],e['ch'],e['id'])
        if e['id']%5==0:print('scored',e['id'],flush=True)
    for i,tr in enumerate(d['end']):
        music(tr,END+1.5,23,8,i,.39 if i else .85,bed=i==0,finish=False)
    target=END+1.5+23*.865
    for j,v in enumerate([1,2,3,4,5,6,8,9,12]):
        note(target,'glass' if j>2 else 'bass',55*v,.25-j*.014,.7*math.sin(j*2.1),8)
        note(target+2+j*.23,'resin',55*v,.135,.74*math.cos(j*3),8)
    # Hold a slowly decaying spectral footprint of the common fixed point.
    x=strip(9)
    for j in range(1,9):
        add(target,(s(TAU*55*j*x+.05*s(18*x))+.32*s(TAU*55*j*1.0009*x))*env(x,1,3.5),
            .21/j**.54,.66*math.cos(j))
    master()
def master():
    x=strip(3.9)
    for side in range(2):
        ir=rng.normal(size=len(x))*np.exp(-x*(1.68+side*.12))*(1-np.exp(-x*36))
        ir=filt(ir,[110,4100],'bandpass')
        ir*=.16/np.linalg.norm(ir)
        for t,g in zip([.071,.121,.183,.273,.41],[.18,.14,-.102,.08,.045]):
            ir[round((t+.009*side)*R)]+=g
        wet=signal.oaconvolve(.76*mix[:,side]+.24*mix[:,1-side],ir.astype('f'))
        mix[:,side]+=wet[:len(mix)]
    audio=filt(filt(mix[:DURATION*R],32,'high'),8500,order=5)
    # Broad RMS ride (2 seconds) and a smooth crest limiter.
    v=audio.reshape(-1,R//10,2)
    levels=np.sqrt(np.mean(v*v,axis=(1,2)))
    env0=np.convolve(np.pad(levels,(12,12),mode='edge'),np.hanning(25)/12,'valid')
    gains=np.clip(.134/(.012+env0),.26,1.38)
    for j in range(len(v)):
        v[j]*=np.linspace(gains[j],gains[min(len(gains)-1,j+1)],R//10)[:,None]
    audio=.79*np.tanh(audio/.83)
    audio[:R*2]*=np.linspace(0,1,2*R)[:,None]**1.5
    audio[-R*4:]*=np.linspace(1,0,4*R)[:,None]**2
    print('RMS dB',20*np.log10(rms(audio)),'Peak dB',20*np.log10(np.max(np.abs(audio))))
    with wave.open('sound.wav','wb') as f:
        f.setparams((2,3,R,0,'NONE','NONE'))
        for i in range(0,len(audio),R):
            out=np.round(audio[i:i+R]*8388607).astype('<i4')
            f.writeframes(np.ascontiguousarray(out).view('u1').reshape(-1,4)[:,:3].tobytes())
if __name__=='__main__':make()
