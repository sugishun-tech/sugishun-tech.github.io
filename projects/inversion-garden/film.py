import ctypes as C
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import subprocess,sys,time,os,shutil,math
from score import *
from sorts import apply,inversions
from bisect import bisect_right
F=C.c_float;N=C.c_int;P=C.c_void_p
def ptr(a):return a.ctypes.data
class Light:
    def __init__(self,width):
        self.w=width;self.h=width*9//16
        self.s=width/1920
        self.raw=np.empty((3*self.h//2,self.w),np.uint8)
        self.lib=L=C.CDLL('./light.so')
        for key,args in dict(setup=[N,N],beginframe=[],develop=[P],draw=[N,N,P,N,P,F,F,F,F,N],palette=[P],overlay=[P,P,N,N,N,N,F,N],canon=[P,N,F,F,F],beads=[N,N,P,F]).items():
            f=getattr(L,key)
            f.argtypes=args;f.restype=None
        L.setup(self.w,self.h)
    def palette(self,c):
        a=np.array(c,np.float32)
        self.lib.palette(ptr(a))
    def finish(self):
        self.lib.develop(ptr(self.raw))
    def txt(self,x,y,text,size,font=0,align='l',value=218,a=1,track=0):
        if a<=0 or not text:return
        mask=raster(text,int(size*self.s+.5),font,int(track*self.s+.5))
        h,w=mask.shape
        self.lib.overlay(ptr(self.raw),ptr(mask),int(x*self.s)-{'l':0,'r':w,'c':w//2}[align],int(y*self.s-h/2),w,h,a,value)
fonts=['type/CormorantGaramond_400Regular.ttf','type/DMMono_400Regular.ttf','type/NotoSerifCJK-Regular.ttc']
@lru_cache(100)
def face(font,sz):
    return ImageFont.truetype(fonts[font],sz)
@lru_cache(384)
def raster(text,sz,font,track):
    f=face(font,sz)
    a=Image.new('L',(int(f.getlength(text)+len(text)*track+sz*3),sz*3))
    pen=ImageDraw.Draw(a)
    if track:
        x=sz
        for ch in text:
            pen.text((x,0),ch,font=f,fill=255);x+=f.getlength(ch)+track
    else:pen.text((sz,0),text,font=f,fill=255)
    return np.array(a.crop(a.getbbox() or (0,0,1,1)))
palettes=[
[255,96,40,42,176,255],[255,168,60,37,222,185],[255,86,91,105,128,255],
[251,157,54,69,161,231],[255,132,93,61,228,208],[255,190,63,155,95,254],
[218,60,83,38,210,255],[255,92,36,155,151,215],[255,135,50,43,205,239]]
def ease(a):
    a=min(1.,max(0.,a))
    return a*a*(3-2*a)
def window(t,l,r,h=.45):return ease((t-l)/h)*ease((r-t)/h)
def norm(x,n):return 2*x/max(1,n-1)-1
def position_heap(j,n,arity=2):
    depth=int(math.log(j*(arity-1)+1,arity)+1e-7)
    a=arity**depth
    return (j-(a-1)//(arity-1)+.5)*2/a-1,-.97+1.31*depth/max(1,int(math.log(n*(arity-1),arity)))
class Shot:
    def __init__(self,tr,sec,fps):
        k=tr['keys'];fn=tr['fn']
        self.k=k;self.n=n=len(k);self.fn=fn
        self.ev=ev=tr['events'];self.sec=sec
        self.times=timing(tr,sec)
        self.fps=fps
        self.grids={};self.stats=[];self.edges=[];self.struct=[];self.special=[]
        a=list(range(n))
        states=[]
        inv=inversions(k,a)
        self.inv0=max(1,inv)
        V=np.zeros((n,12),np.float32)
        r=sorted(k)
        for i,x in enumerate(k):
            v=norm(r.index(x)+(k.count(x)-1)/2,n)
            V[i]=[norm(i,n),v,0,1,norm(i,n),.75,0,0,0,0,int(k.count(x)>1),.5+.46*v]
        # Full logs retain element identity. Rendering interpolates only geometry.
        phase=0;treepos=[];layers=0;depth=0;fix=n;tree=[];labels=''
        if fn=='bead':
            grid=np.array([[.98 if x>j else -1 for j in range(max(k))]for x in k],np.float32)
            self.grids[0]=grid.copy()
        if fn in ['heap','intro','ternary','weak']:
            ar=3 if fn=='ternary' else 2
            heap_xy=np.array([position_heap(i,n,ar)for i in range(n)])
            if fn=='weak':heap_xy=np.array([(0,-1)]+[position_heap(i-1,n-1) for i in range(1,n)])
            bit=[0]*n
        if fn=='shear':
            m=math.isqrt(n)
            grid_xy=np.array([(norm(i%m,m)*.97,norm(i//m,m)*.71-.15) for i in range(n)])
            tree=[(i,j,.54,6) for i in range(n) for j in (i+1,i+m) if j<n and (j!=i+1 or (i+1)%m)]
        if fn in ('block','grail','wiki'):
            B=math.isqrt(n)
            for i in a:V[i,8]=norm(i//B,math.ceil(n/B))
        def hid(i):return a[i] if 0<=i<len(a) else -1
        for tick,event in enumerate(ev):
            op,i,j,d,c,s,z=event
            depth=max(depth,d)
            p,q=hid(i),hid(j)
            links=[]
            if op=='layer':
                layers+=1
                links=[(a[x],a[y],1,4 if b else 3)for x,y,b in z]
            elif op in ('swap','carry','slide','compare','seek','rotate','bit'):
                links=[(p,q,1,2 if op=='seek' else 0 if op=='compare' else 1)]
            elif op in ('split','merge','reverse','run','block','equal','pivot','forest','digit','gap'):
                links=[(p,q,1,2)]
                if op!='gap':
                    V[a[i:j+1],7]=d+1
                    if op in ('merge','run','block'):
                        V[a[i:j+1],8]=norm((i+j)*.5,n)*2
                else:V[:,8]=j/n
            elif p>=0:links=[(p,-1,.85,0)]
            if op=='put' or op=='winner':
                if fn not in ('tree','avl','patience','library','tournament'):
                    V[p,4:6]=[norm(j,n)*1.1,.92]
                V[p,6]=1
            if op in ('bin','read'):
                M={'count':max(k)+1,'pigeon':max(k)+1,'bead':max(k)+1,'flash':max(2,int(.32*n)),'bucket':math.isqrt(n),'radix_exchange':2}.get(fn,4)
                V[p,8]=norm(z,M)
                V[p,4:7]=[V[p,8]*.95,(i%6-3)*.045,.8]
            if op=='digit':
                phase=z
                labels=f'BIT  {z:02}'
                V[a[i:j+1],6]=0
            if op=='write':V[z,6]=0
            if op=='fall':
                grid[:,z[0]]=-1;grid[i:,z[0]]=.03
                self.grids[tick]=grid.copy()
            if op=='tree':
                tree=[]
                def branch(x,d,l,r):
                    if x<0:return
                    V[x,4:6]=[(l+r)/2,-.91+.126*d]
                    for b,y in enumerate(z[x]):
                        if y<0:continue
                        tree.append((x,y,1,5))
                        if b:branch(y,d+1,(l+r)/2,r)
                        else:branch(y,d+1,l,(l+r)/2)
                branch(i,0,-1.22,1.22)
            if op=='winner':
                tree=[]
                for h,x in enumerate(z):
                    if x>=0:
                        X,Y=position_heap(h,len(z))
                        V[x,4:6]=[X,Y]
                for h in range(len(z)-1,0,-1):
                    x=z[h];y=z[(h-1)//2]
                    if x>=0 and y>=0 and x!=y:tree.append((x,y,1,5))
                for h,x in reversed(list(enumerate(z))):
                    if x>=0:V[x,4:6]=position_heap(h,len(z))
            if op=='pile':
                for b,col in enumerate(z):
                    for h,x in enumerate(col):V[x,4:6]=[norm(b,len(z)),.96-.116*h]
            if op=='shelf':
                for b,x in enumerate(z):
                    if x!=None:V[x,4:6]=[norm(b,len(z)),.79 if b%2==0 else .58]
            if op=='fallback':labels='HEAP';V[:,6]=1
            if op=='break':labels='PATTERN BREAK'
            if op=='gallop':labels='GALLOP'
            if op=='fix':fix=i
            if op=='bit':bit[j]=z
            if op=='forest':
                L=[1,1]
                while L[-1]<n:L.append(1+L[-2]+L[-1])
                treepos=[]
                def subtree(x,h,y):
                    V[a[x],4:6]=[norm(x-(L[h]-1)*.5,n)*1.03,-.94+y*.21]
                    if h<2:return
                    for child,hh in [(x-1,h-2),(x-1-L[h-2],h-1)]:
                        treepos.append((x,child))
                        subtree(child,hh,y+1)
                for x,h in z:subtree(x,h,0)
                tree=[(a[x],a[y],1,5)for x,y in treepos]
            change=apply(a,event)
            if change or tick==0:
                inv=inversions(k,a)
                V[:,3]=0
                for j0,x in enumerate(a):
                    V[x,0]=norm(j0,n);V[x,3]=1
            if fn in ('heap','intro','ternary','weak'):
                V[a,4:6]=heap_xy
                if fn!='intro' or labels:
                    def parent(b):
                        if fn!='weak':return (b-1)//ar
                        while (b&1)==bit[b//2]:b//=2
                        return b//2
                    tree=[(a[parent(b)],a[b],.85,5)for b in range(1,fix)]
            if fn=='shear':V[a,4:6]=grid_xy
            if fn=='smooth' and tick:tree=[(a[x],a[y],1,5)for x,y in treepos if x<fix]
            self.edges.append(links);self.struct.append(tree)
            states.append(V.copy())
            self.stats.append((inv,c,s,layers,len(a),depth))
            self.special.append(labels)
        self.states=np.stack(states)
        self.gridkeys=list(self.grids)
    def get(self,sec):
        i=max(0,bisect_right(self.times,sec)-1)
        V=self.states[i].copy()
        times=self.times
        # Motion blur through time, leaving integer counters unsmoothed.
        delta=.14 if self.n<16 or self.fn in ('bitonic','batcher','odd') else .103
        for z in [-.96,-.7,-.43,-.21,.21,.43,.7,.96]:
            V+=self.states[max(0,bisect_right(times,sec+delta*z)-1)]
        V/=9
        V[:,10:12]=self.states[i,:,10:12]
        V[:,9]=self.states[i,:,0]
        E=list(self.struct[i])
        for j in range(i,max(-1,i-64),-1):
            age=sec-times[j]
            life=.47 if self.ev[j][0]=='layer' else .29
            if age>life:break
            a=(1-age/life)**2
            if self.ev[j][0]=='layer' and j<i and self.ev[i][0]=='layer':a*=.17
            for p,q,w,k in self.edges[j]:
                if p>=0:V[p,2]=max(a,V[p,2])
                if q>=0:V[q,2]=max(a,V[q,2])
                if p>=0 and q>=0:E.append((p,q,a*w,k))
        return V,np.array(E,np.float32),i
    def plot(self,L,idx,sec,alpha):
        V,E,i=self.get(sec)
        inv,c,s,layers,left,depth=self.stats[i]
        L.lib.draw(idx,self.n,ptr(V),len(E),ptr(E),sec,sec/self.sec,min(1,inv/self.inv0),alpha,0)
        if self.grids:
            g=self.grids[self.gridkeys[bisect_right(self.gridkeys,i)-1]]
            L.lib.beads(self.n,g.shape[1],ptr(g),alpha*.8*window(sec,0,self.sec,.64))
        return i
def info(L,sc,sh,i,t,a):
    tx=L.txt
    n=sc['n'];iv,cmp,swap,layer,left,depth=sh.stats[i]
    k,title,jp=CH[sc['ch']]
    tx(81,68,k+'   /   '+title,23,1,value=183,a=a,track=3)
    tx(1840,68,f'{sc["id"]:02}    /    {len(SCENES):02}',22,1,'r',167,a,2)
    tx(78,923,sc['name'],66 if len(sc['name'])<24 else 55,0,a=a)
    tx(82,1000,sc['jp'],27,2,value=192,a=a,track=1)
    fields=[('N',str(left)),('CMP',str(cmp)),('INV',str(iv))]
    if sc['ch']==6:fields[0]=('LAYER',str(layer))
    if sc['fn']=='stalin':fields[0]=('KEPT',f'{left}/{n}')
    for j,(title,value) in enumerate(fields):
        x=1460+j*188
        tx(x,918,title,20,1,'r',153,a,3)
        tx(x,981,value,39,1,'r',215,a)
    if sh.special[i]:
        tx(1836,840,sh.special[i],20,1,'r',182,a,3)
    if sc['fn']=='stalin':
        tx(1836,840,'SUBSEQUENCE   /   DELETION',20,1,'r',182,a,2)
def intro(L,sh,t):
    tx=L.txt
    # The overture is the opening of the same Bubble run, recorded at another scale.
    sh.plot(L,0,t,window(t,0,10,1.4)*(.23+.58*ease((t-4)/3)))
    L.finish()
    a=window(t,.2,5.7,1.23)
    tx(960,461,'転倒の庭',121,2,'c',230,a,28)
    tx(960,593,'THE GARDEN OF INVERSIONS',26,1,'c',210,a,9)
    a=window(t,5.3,10,.8)
    tx(960,930,'同じ色は同じ値。糸の一端は今の位置、もう一端は値の順位。',31,2,'c',219,a,2)
    tx(960,1001,'N   要素数         CMP   比較回数         INV   逆順に並ぶ対の数',24,2,'c',199,a,2)
def finale(L,shots,t):
    tx=L.txt
    t0=max(0,t-1.5)
    rows=[sh.get(t0) for sh in shots]
    parts=np.stack([w[0]for w in rows])
    L.lib.canon(ptr(parts),32,t,t/32,window(t,0,30,1.65))
    L.finish()
    a=window(t,.2,27,1.1)
    tx(81,68,'IX   /   UNISON',23,1,value=183,a=a,track=3)
    tx(1840,68,'N    32',22,1,'r',167,a,2)
    a=window(t,0,5.8,1)
    tx(960,927,'ひとつの順列から',55,2,'c',220,a,7)
    tx(960,1004,'SIX PATHS THROUGH THE SAME PERMUTATION',21,1,'c',170,a,4)
    a=window(t,5.1,24.3,.88)
    for j,(sh,(_,_,i)) in enumerate(zip(shots,rows)):
        x=210+300*j
        tx(x,937,['BUBBLE','SHELL','QUICK','HEAP','LSD RADIX','BITONIC'][j],23,1,'c',188,a,3)
        tx(x,993,'INV  %03d'%sh.stats[i][0],27,1,'c',215,a,1)
    a=window(t,24,29.7,1.18)
    tx(960,933,'六つの経路が、同じ順列に重なる。',37,2,'c',214,a,4)
    tx(960,1002,'0    1    2    3    ·  ·  ·    28    29    30    31',22,1,'c',180,a,2)
    a=window(t,28.5,31.95,.9)
    tx(960,513,'転倒の庭',69,2,'c',222,a,17)
    tx(960,601,'THE GARDEN OF INVERSIONS',20,1,'c',182,a,6)

def compile_engine():
    subprocess.run(['g++','-std=c++17','-Ofast','-march=native','-shared','-fPIC','light.cpp','-o','light.so'],check=True)
def shotframes(j,l,doc,fps):
    if j==0:
        sh=Shot(doc['scenes'][0],10,fps)
        dur=10;ch=0
    elif j==53:
        sh=[Shot(tr,23,fps)for tr in doc['end']]
        dur=32;ch=8
    else:
        sc=SCENES[j-1];dur=sc['dur'];ch=sc['ch']
        sh=Shot(doc['scenes'][j-1],dur,fps)
    l.palette(palettes[ch])
    for f in range(dur*fps):
        t=f/fps
        l.lib.beginframe()
        if j==0:intro(l,sh,t)
        elif j==53:finale(l,sh,t)
        else:
            i=sh.plot(l,j,t,1)
            l.finish()
            info(l,sc,sh,i,t,window(t,.025,dur,.34))
        yield l.raw
def render_one(cfg):
    j,w,fps,prefix,rate,preset=cfg
    path=Path(prefix)/f'{j:02}.mp4'
    if path.exists():return
    l=Light(w)
    tmp=path.with_suffix('.temp.mp4')
    arg=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s',f'{w}x{w*9//16}','-pix_fmt','yuv420p','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset',preset,'-threads','2','-crf','18','-maxrate',str(rate)+'k','-bufsize',str(int(rate*.96))+'k','-g',str(2*fps),'-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-x264-params','aq-mode=3:aq-strength=0.78:rc-lookahead=13','-video_track_timescale','60000',str(tmp)]
    t=time.time()
    with subprocess.Popen(arg,stdin=subprocess.PIPE)as proc:
        for frame in shotframes(j,l,read(),fps):
            proc.stdin.write(memoryview(frame).cast('B'))
        proc.stdin.close()
        if proc.wait():raise RuntimeError(j)
    tmp.rename(path)
    print(f'{j:02}   {time.time()-t:5.1f} s   {path.stat().st_size/1e6:6.2f} MB',flush=True)
def render():
    import argparse,multiprocessing
    p=argparse.ArgumentParser()
    p.add_argument('--width',type=int,default=1920)
    p.add_argument('--fps',type=int,default=60)
    p.add_argument('--jobs',type=int,default=3)
    p.add_argument('--rate',type=int,default=8400)
    p.add_argument('--preset',default='veryfast')
    p.add_argument('--scenes',type=int,nargs='+',default=[53]+list(range(53)))
    p.add_argument('--dir',default='frames')
    args=p.parse_args()
    assert args.width%32==0
    compile_engine()
    Path(args.dir).mkdir(exist_ok=True)
    with multiprocessing.Pool(args.jobs)as pool:
        list(pool.imap_unordered(render_one,[(i,args.width,args.fps,args.dir,args.rate,args.preset)for i in args.scenes]))
if __name__=='__main__':render()
