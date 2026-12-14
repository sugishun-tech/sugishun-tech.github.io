"""Run python movie.py after python audio.py. Output is in the parent folder."""
import os,sys,subprocess as sp,time
from battle import *
from story import clock,marks
def render(c,i):
    u=i/c.n;t=i/30;T=(c.at+i-c.origin)/30
    if c.stage in ('lemon','waste','last'):a=battle(c,t,u,T)
    else:a=mapframe(c,t,u,T)
    z=c.fx
    if z=='boom':a=blast(a,u)
    if z=='encounter':a=transition(a,t,u)
    if z=='in':a=tint(a,'black',1-smooth(u))
    if z=='out':a=dissolve(a,u)
    if z in ('jump','scream','anger'):a=shake(a,t,(4 if z=='jump' else 7)*max(0,1-t*1.16))
    if z=='scream':rays(a,t)
    message(a,c,t)
    return a
def preview(step=1):
    audit()
    for part in range(0,len(cuts),30):
        b=new('#202124',(5*338,6*205))
        for j,c in enumerate(cuts[part:part+30]):
            r=render(c,int(.68*c.n))
            x=j%5*338;y=j//5*205
            put(b,scale(r,334,188,AA),x,y)
            text(b,x+4,y+188,f'{part+j}    {c.at/30:.2f}   {c.stage}   {c.fx}',11)
        b.save('../board%d.png'%(part//30))
def metadata():
    with open('../chapter.txt','w') as f:
        f.write(';FFMETADATA1\ntitle=娘が作ったゲーム「小便ジャーズ」\n')
        ends=list(marks.values())[1:]+[clock]
        for (title,start),end in zip(marks.items(),ends):
            f.write(f'[CHAPTER]\nTIMEBASE=1/30\nSTART={start}\nEND={end}\ntitle={title}\n')
def encode():
    audit();metadata()
    args=['ffmpeg','-nostdin','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','rgb24','-s','480x270','-r','30','-i','pipe:0','-i','../audio.wav','-i','../chapter.txt','-map','0:v','-map','1:a','-map_metadata','2','-map_chapters','2','-vf','scale=480:270:out_color_matrix=bt709:out_range=tv,format=yuv444p,scale=1920:1080:flags=neighbor,format=yuv420p','-filter_threads','2','-c:v','libx264','-threads:v','7','-preset','veryfast','-crf','15','-tune','animation','-g','60','-profile:v','high','-level:v','4.1','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart','../Shobenjars.mp4']
    t0=time.monotonic()
    with sp.Popen(args,stdin=sp.PIPE) as p:
        try:
            for j,c in enumerate(cuts):
                if j%5==0:print(j,c.at,c.stage,round(time.monotonic()-t0,2),flush=True)
                for i in range(c.n):
                    a=render(c,i)
                    assert a.size==size and a.mode=='RGB'
                    p.stdin.write(a.tobytes())
        finally:p.stdin.close()
        if p.wait():raise RuntimeError('ffmpeg exited with error')
    print('done',clock,round(time.monotonic()-t0,2))
if __name__=='__main__':
    if '--preview' in sys.argv:preview()
    else:encode()

