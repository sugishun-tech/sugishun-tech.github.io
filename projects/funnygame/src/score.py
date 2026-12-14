"""Original GM score. Each arrangement is scored in half-beat cells, played through FluidSynth."""
import ctypes as c,ctypes.util,os,math
import numpy as np
from story import scores,clock
SR=48000
lib=c.CDLL(ctypes.util.find_library('fluidsynth') or 'libfluidsynth.so.3')
def pointer(f,*a):
    f.restype=c.c_void_p
    return c.c_void_p(f(*a))
# tempo, chord roots (negative sign = minor), melody as sequences of (pitch, length in quavers)
songs={
'store':(128,[60,55,-57,-52,53,60,50,55],
'76:2 79 81 79:2 72:2/74:2 71:2 67:3 0/69 72 76:2 79:2 76 72/71:3 72 71:2 0:2/69:2 72 76 77:2 76:2/79 76 72:2 67:3 0/69 71 74:2 78:2 81:2/79:3 74 71:2 0:2'),
'plumb':(82,[-50,-50,46,45],'62 0:5 81:2/0:5 65 64:2/62:3 0:4 77/73:2 0:6'),
'organ':(77,[-50,46,53,48,-55,-50,46,45],
'69:4 74:3 76/77:5 76 74:2/72:3 69 72:2 77:2/76:6 72:2/74:3 72 70:2 67:2/69:4 65:4/65:2 70:2 74:3 76/73:8'),
'overture':(138,[-50,46,48,45,-50,53,46,45],
'62:2 69:3 69 74:2/77:4 76:2 74:2/79:3 76 72:2 67:2/69:6 73:2/74:3 69 77:3 74/81:6 79:2/77:2 74:3 70 74:2/73:8'),
'march':(126,[48,55,-57,52,53,48,50,55],
'67:2 67 67 72:3 76/74:3 71 67:2 0:2/69:2 69 69 76:2 79:2/80:6 0:2/81:3 79 77:2 72:2/76:3 74 72:3 67/69:2 74 76 78:2 81:2/79:6 0:2'),
'anthem':(94,[51,46,-48,-55,44,51,-53,46],
'70:2 75:4 74 72/70:4 65:4/67:3 68 70:2 72:2/74:6 67:2/68:4 72:3 70/67:2 63:4 67:2/65:3 67 68:2 72:2/70:8'),
'alarm':(116,[-52,48,-50,47],
'64:6 71:2/72:3 71 67:4/69:4 65:3 62/63:4 66:2 71:2'),
'battle':(164,[-52,48,55,50,-52,-57,48,47],
'76:3 79 78:2 76 71/72 76 79:2 83:2 81:2/79:2 74:2 71:3 74/78:3 76 74:2 69:2/71 76 79:2 83:2 86:2/84:3 83 81:2 76:2/79 76 72:2 67:2 72:2/71:4 75:3 78'),
'final':(152,[-50,46,-55,45,-50,48,46,45],
'74:3 69 74 76 77:2/82:3 81 77:2 74:2/79:2 74 70 67:2 70:2/73:6 69:2/74 76 77 81 86:3 84/79:4 76:2 72:2/74 77 82:2 81:2 77:2/76:4 73:3 69'),
'castle':(106,[-48,-55,44,43,-53,-48,44,43],
'72:3 67 63 65 67:2/70:3 68 67:2 62:2/63:3 65 68:2 72:2/71:3 69 67:3 0/65:2 68:2 72:2 77:2/75:3 74 72:2 67:2/68 72 75:2 80:2 75:2/74:3 72 71:4'),
'piano':(72,[-57,53,48,55,-50,-57,53,52],
'0:2 76:2 79:3 76/72:6 69:2/67:2 72:3 74 76:2/74:6 0:2/77:3 76 74:2 69:2/72:5 71 69:2/65:3 67 69:2 72:2/71:7 0'),
'ending':(132,[53,55,-52,-57,-50,55,48],
'69:2 72:2 77:3 76/74:2 79:4 77 74/76:4 71:2 67:2/69 71 72:2 76:3 74/77:4 76:2 74:2/79:3 77 74:2 71:2/72:8'),
'win':(144,[48,53,55,48],
'67 67 67 72 76:2 79:2/81:3 79 77:2 72:2/74:2 79:2 83:4/84:8')}
def arrange(name,seconds):
    bpm,roots,mel=songs[name]; beat=30/bpm
    instruments=[60,48,42,47,52,46,56,49,14,0]
    if name=='store':instruments=[71,45,32,11,24,12,73,4,9,0]
    if name=='plumb':instruments=[11,96,45,11,45,9,14,48,14,0]
    if name=='organ':instruments=[52,19,19,14,49,46,60,48,14,0]
    if name=='piano':instruments=[0,49,0,0,0,0,0,0,0,0]
    if name=='ending':instruments=[40,48,33,46,52,0,60,49,9,0]
    if name=='castle':instruments=[19,48,42,47,52,6,60,49,14,0]
    if name=='march':instruments[0]=56
    if name=='battle':instruments[0]=48
    if name=='final':instruments[0]=61
    events=[]
    def note(ch,q,pitch,span,vol):
        if not pitch:return
        events.append((int((bar*8+q)*beat*SR),1,ch,pitch,vol))
        events.append((int((bar*8+q+span)*beat*SR),0,ch,pitch,0))
    for bar in range(math.ceil(seconds/beat/8)):
        j=bar%len(roots);rep=bar//len(roots)
        root=abs(roots[j]);third=3 if roots[j]<0 else 4
        bass=root-12 if root<56 else root-24
        mid=bass+12
        triad=[mid,mid+third,mid+7]
        q=0
        for symbol in mel.split('/')[j].split():
            p,_,w=symbol.partition(':');p=int(p);w=int(w or 1)
            if p:
                note(0 if name!='store' or rep%2==0 else 6,q,p,w*(.86 if name in ['march','store'] else .98),87 if name!='piano' else 75)
                if name in ['overture','win','final','ending','battle'] or name=='anthem' and rep%2:note(6,q,p-12 if name!='ending' else p,w*.91,73)
                if name=='store' and j%2==0:note(5,q,p+12,w*.65,62)
                if name=='castle':note(5,q+.04,p,w*.95,84)
            q+=w
        assert q==8,(name,j,q)
        if name=='store':
            for q in [0,4]:note(2,q,bass+(7 if q else 0),1.55,93)
            for q in [2,5.5,7]:
                for p in triad:note(1,q,p+12,.49,77)
            for q in [0,2,4,6]:note(9,q,42,.25,44)
            for q in [2,6]:note(9,q,37,.35,54)
            if j==7:
                for q,p in enumerate([0,0,0,0,67,69,71,74]):note(3,q,p,.6,67)
            continue
        if name=='plumb':
            note(2,0,bass,1.4,60);note(1,0,mid,7.8,60);continue
        if name!='piano' or bar>=4:
            for p in triad:note(1,0,p,7.95,47 if name=='piano' else 68)
        if name in ('piano','organ','ending'):
            note(2,0,bass,7.9,72)
            for q,p in enumerate([0,7,12,12+third,19,12+third,12,7]):
                note(5,q,mid+p,2.8 if name=='piano' else 1.55,53+9*(q%4==0))
            if name=='organ' and j%4==0:note(3,0,mid+12,7,62)
            if name!='ending':continue
        else:
            for q in range(0,8,2):
                note(2,q,bass+(7 if q==6 else 0),1.75,92)
                note(3,q,bass+12,.9,78 if q in [0,4] else 47)
        if name in ('castle','anthem','final','overture','ending','alarm'):
            for p in triad:note(4,0,p+12,7.95,60 if name!='final' else 85)
            if j%2==0:note(8,0,mid+12,6,70)
        if name in ('battle','final','alarm','castle','overture'):
            for q,p in enumerate([0,7,12,7,12+third,12,7,12]):
                note(7,q,mid+p,.72,81)
                if name in ['battle','final']:note(7,q+.5,mid+7,.41,64)
        if name=='castle':continue
        for q in [0,4] if name not in ('battle','final') else [0,1.5,4,5]:
            note(9,q,36,.35,103)
        if name!='anthem' or rep:
            for q in [2,6]:note(9,q,38,.55,87)
            for q in range(8):note(9,q,42,.25,49 if q%2 else 64)
        if name=='march' or j%4==3:
            for q in ([1,3,3.5,5,7,7.5] if j%4!=3 else [4.5,5,5.5,6,6.5,7,7.25,7.5,7.75]):note(9,q,38,.2,67)
        if j%4==0:note(9,0,49,2,87)
    return instruments,events

def synth(programs,events,length):
    settings=pointer(lib.new_fluid_settings)
    lib.fluid_settings_setnum(settings,b'synth.sample-rate',c.c_double(SR))
    lib.fluid_settings_setnum(settings,b'synth.gain',c.c_double(.46))
    lib.fluid_settings_setint(settings,b'synth.chorus.active',0)
    lib.fluid_settings_setint(settings,b'synth.threadsafe-api',0)
    engine=pointer(lib.new_fluid_synth,settings)
    sf=lib.fluid_synth_sfload(engine,b'assets/TimGM6mb.sf2',1)
    assert sf>=0
    for k,pr in enumerate(programs):
        lib.fluid_synth_program_select(engine,k,sf,128 if k==9 else 0,pr)
        lib.fluid_synth_cc(engine,k,10,[66,45,64,65,82,46,75,88,50,64][k])
    wave=np.empty((length,2),'float32')
    ptr=c.c_void_p(wave.ctypes.data)
    prev=0
    for t,on,ch,key,v in sorted(events)+[(length,0,0,0,0)]:
        t=min(t,length)
        if t>prev:
            lib.fluid_synth_write_float(engine,t-prev,ptr,prev*2,2,ptr,prev*2+1,2)
            prev=t
        if t==length:break
        if on:lib.fluid_synth_noteon(engine,ch,key,v)
        else:lib.fluid_synth_noteoff(engine,ch,key)
    lib.delete_fluid_synth(engine);lib.delete_fluid_settings(settings)
    return wave
def musictrack():
    result=np.zeros((clock*1600,2),'float32')
    for (a,name),(b,_) in zip(scores,scores[1:]+[(clock,'')]):
        if not name:continue
        length=(b-a)*1600
        w=synth(*arrange(name,length/SR),length)
        vol=dict(store=.081,plumb=.042,piano=.066,ending=.122,final=.114,battle=.102,overture=.114,anthem=.085).get(name,.092)
        w*=vol/max(.0001,np.sqrt(np.mean(w*w)))
        n=9600 if name=='ending' else 1100
        w[-n:]*=np.linspace(1,0,n)[:,None]
        result[a*1600:b*1600]=w
        print(name,length/SR,round(float(abs(w).max()),3),flush=True)
    return result
if __name__=='__main__':
    np.save('../score.npy',musictrack())

