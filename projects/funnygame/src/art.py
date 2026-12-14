"""480 x 270 pixel primitives, portraits and sprite sheets."""
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter,ImageEnhance,ImageChops
import os,math,random
from functools import lru_cache
import numpy as np
from math import sin,cos,pi
W,H=480,270
size=(W,H);cache=lru_cache(None)
NN=Image.Resampling.NEAREST;AA=Image.Resampling.LANCZOS
white='#fffef4';ink='#17152b';navy='#131a37';gold='#ffe87a'
def rgb(c):return tuple(bytes.fromhex(c.strip('#'))) if isinstance(c,str) else c
def new(c='black',wh=size):return Image.new('RGB',wh,c)
def layer(wh=size):return Image.new('RGBA',wh)
def box(im,x,y,w,h,c,e=None):
    if w>0 and h>0:ImageDraw.Draw(im).rectangle((int(x),int(y),int(x+w-1),int(y+h-1)),fill=c,outline=e)
def line(im,p,c,w=1):ImageDraw.Draw(im).line(p,c,w)
def poly(im,p,c,e=None):ImageDraw.Draw(im).polygon(p,c,e)
def oval(im,x,y,rx,ry,c,e=None):ImageDraw.Draw(im).ellipse((x-rx,y-ry,x+rx,y+ry),fill=c,outline=e)
def put(im,b,x,y,center=False):
    if center:x-=b.width/2;y-=b.height/2
    im.paste(b,(round(x),round(y)),b if b.mode=='RGBA' else None)
def clamp(a):return max(0,min(a,1))
def smooth(a):
    a=clamp(a);return a*a*(3-2*a)
def scale(im,w,h=None,method=NN):return im.resize((max(1,round(w)),max(1,round(h if h else im.height*w/im.width))),method)
def zoom(im,z,x=240,y=135):
    w=round(W/z);h=round(H/z);x=round(max(0,min(W-w,x-w/2)));y=round(max(0,min(H-h,y-h/2)))
    return im.crop((x,y,x+w,y+h)).resize(size,NN)
def tint(im,color,alpha):
    if alpha<=0:return im
    return Image.blend(im,new(color,im.size),clamp(alpha))
def gradient(w,h,c1,c2):
    g=np.linspace(rgb(c1),rgb(c2),h).astype('uint8')
    return Image.fromarray(g[:,None,:]).resize((w,h),NN)
@cache
def font(sz,kind=0):
    label=['gothic','mincho','regular'][kind]
    path='assets/'+label+'.otf'
    if not os.path.exists(path):path='/usr/share/fonts/opentype/noto/'+['NotoSansCJK-Bold','NotoSerifCJK-Bold','NotoSansCJK-Regular'][kind]+'.ttc'
    return ImageFont.truetype(path,sz,index=0)
@lru_cache(3800)
def letters(text,sz,col,kind=0,shadow=ink,stroke=0):
    f=font(sz,kind);x0,y0,x1,y1=f.getbbox(text,anchor='lt')
    a=stroke+2
    b=layer((x1-x0+2*a,y1-y0+2*a))
    d=ImageDraw.Draw(b)
    if shadow and not stroke:d.text((a-x0+1,a+1),text,font=f,fill=shadow,anchor='lt')
    d.text((a-x0,a),text,font=f,fill=col,anchor='lt',stroke_width=stroke,stroke_fill=shadow)
    return b
def text(im,x,y,s,sz=14,c=white,center=False,kind=0,sh=ink,stroke=0):
    v=letters(s,sz,c,kind,sh,stroke)
    if center:put(im,v,x,y,True)
    else:put(im,v,x-2-stroke,y-2-stroke)
def mid(im,x,y,s,sz=14,c=white,kind=0,sh=ink,stroke=0):text(im,x,y,s,sz,c,True,kind,sh,stroke)
@cache
def window(w,h):
    v=layer((w+2,h+2))
    for i,c in enumerate(['#05081d','#515274','#e9eff2','#9faed5','#222750']):
        d=ImageDraw.Draw(v)
        if i==0:d.rounded_rectangle((2,2,w+1,h+1),5,'#0a091daa')
        d.rounded_rectangle((i,i,w-1-i,h-1-i),max(1,5-i),c)
    put(v,gradient(w-10,h-10,'#20368e','#100d44'),5,5)
    for y in range(6,h-5,3):box(v,5,y,w-10,1,'#1e2969f3')
    for x in [3,w-5]:
        for y in [3,h-5]:box(v,x,y,2,2,'#ffffff')
    return v
def ui(im,x,y,w,h):put(im,window(w,h),x,y)
def pointer(im,x,y):
    poly(im,[(x-1,y-7),(x+10,y),(x-1,y+7)],gold,ink);line(im,[(x,y-5),(x+6,y-1)],white)
def star(im,x,y,k,c=white):
    k=int(k)
    if k<1:return
    line(im,[(x-k,y),(x+k,y)],c);line(im,[(x,y-k),(x,y+k)],c)
    if k>3:oval(im,x,y,k//3,k//3,c)
@cache
def sheet(name):
    return Image.open('assets/'+name+'.png').convert('RGB')
@cache
def panel(name,j):
    b=sheet(name);w,h=b.width//2,b.height//2;x=j%2*w;y=j//2*h
    return b.crop((x+3,y+3,x+w-3,y+h-3))
@cache
def plate(j):return panel('scenes',j).resize(size,AA)
@cache
def portrait(k):
    if k=='f':return panel('memory',0).crop((280,119,467,306))
    if k=='i':return panel('memory',3).crop((574,6,815,247))
    if k=='l':
        v=gradient(80,80,'#4897cc','#abe2e9');put(v,scale(actor('l',0,0),78),40,56,True);return v
    j='tmrbykpavhsL'.index(k)
    x=round(j%4*362);y=[0,361,723][j//4]
    return sheet('faces').crop((x+3,y+3,x+359,y+358))
@cache
def enemy(k):
    a=portrait(k).convert('RGBA')
    if k=='L':
        a.putalpha(a.convert('L').point(lambda v:255 if v>35 else 0))
        a=a.crop((10,53,346,306))
    else:
        # Silhouette cut-out, reconstructed around the porcelain, lapels and shoulders.
        mask=Image.new('L',a.size)
        poly(mask,[(24,356),(31,313),(39,289),(56,269),(121,239),(144,223),(154,200),(144,176),(134,147),(135,136),(145,130),(122,103),(112,73),(111,40),(119,21),(141,3),(191,0),(210,10),(224,26),(238,53),(240,84),(236,128),(272,139),(292,151),(295,168),(286,188),(266,209),(255,225),(251,252),(278,268),(300,291),(321,354)],255)
        a.putalpha(mask)
        a=a.crop((23,0,324,355))
    return a
@cache
def goldwc(j):
    a=Image.open('assets/turn/%02d.png'%(j%96)).convert('RGBA')
    return a.filter(ImageFilter.MedianFilter(3)).resize((132,132),AA)
def shadow(im,x,y,w=11):oval(im,x,y,w,3,'#242345' if im.mode=='RGB' else '#11102777')
# Miniature chibi figures. Directions front, west, east, back. Four walking phases.
suits={'t':('#168473','#69e2ae','#174369'),'m':('#2f5684','#74ace2','#1b2c5b'),'p':('#e4e2d8','#fcfffe','#8b9aac'),'r':('#d92b3a','#ff7754','#731b40'),'b':('#1660cb','#61d7ff','#222576'),'k':('#262641','#515066','#121125'),'y':('#f5a91e','#ffe178','#91502a'),'h':('#cc607a','#ffbbb0','#80375c'),'l':('#5460ae','#7cb8fc','#2e305e'),'s':('#303457','#646679','#161931'),'a':('#373b67','#686890','#161936')}
@cache
def actor(k,d=0,phase=0):
    if d==2:return ImageOps.mirror(actor(k,1,phase))
    a=layer((28,36))
    def r(x,y,w,h,col,edge=None):box(a,x,y,w,h,col,edge)
    def e(x,y,w,h,col,edge=None):oval(a,x,y,w,h,col,edge)
    def l(p,c,w=1):line(a,p,c,w)
    c,hi,shade=suits[k];skin='#ffcf97';lo='#d77c56'
    side=d==1;back=d==3
    # boots and trousers
    for j,(x,o) in enumerate([(7,1),(15,-1)]):
        n=((phase==1)-(phase==3))*o
        u=x+(-n*3 if side else 0)
        r(u,26,6,7-2*(n==1),'#21213f',ink);r(u+1,26,2,5,shade if k in 'rb' else '#51567c')
        y=31-2*(n==1)
        r(u-1,y,7,4,ink);r(u,y+1,5,1,'#87584f')
    r(6,16,16,12,shade,ink);r(7,18,12,8,c);r(8,18,2,7,hi)
    r(7,26,14,2,'#272341')
    if not back:
        for j in range(4):r(10+j-(3 if side else 0),18+j,8-2*j,1,white)
        r(13-(3 if side else 0),19,2,5,'#c13b43' if k in 'aks' else shade)
        r(13,26,3,2,'#efbc66')
    for j,x in enumerate([3,19] if not side else [13]):
        y=18+(1-j*2)*((phase==3)-(phase==1))*2
        r(x,y,6,10,shade,ink);r(x+1,y+1,4,5,c);r(x+1,y+1,3,2,hi);r(x+1,y+6,4,2,white)
        r(x+1,y+8,5,4,lo,ink);r(x+2,y+8,3,2,skin)
    # heads
    e(13,12,10,8,lo,ink);r(6,8,15,10,skin);r(7,17,12,2,skin)
    if side:r(2,13,4,4,skin,ink);r(4,11,5,6,skin)
    for x in ([6] if side else [8,17]):
        r(x,12,3,4,ink);r(x,12,1,1,white);r(x-1,16,3,1,'#e99773')
    r(6 if side else 12,17,3,1,'#934d45')
    hc,h1,h2={'p':('#a2abc1','#dae5eb',white),'m':('#443147','#745168','#bb8090'),'l':('#59324a','#a14e46','#e78649'),'h':('#603453','#94415a','#d67667'),'r':('#711530','#cb1f31','#ff6543'),'b':('#1a2966','#2057a9','#559de2'),'a':('#995b35','#dd873b','#ffca74')}.get(k,('#242237','#42354d','#74617b'))
    if k=='k':hc,h1,h2='#593735','#a57353','#e3ae73'
    if k=='s':hc,h1,h2='#757790','#adaabc','#e8e7ee'
    if k=='p' and not back:
        for x in ([7] if side else [9,18]):e(x,13,4,3,'#bbe6ec',ink);r(x-2,12,3,2,white)
        r(9,17,10,2,white)
    e(13,8,11,8,hc,ink);r(3,6,21,5,hc)
    e(13,6,9,5,h1);r(6,4,7,2,h2);r(16,5,4,1,h2)
    if back:
        e(13,12,10,7,hc,ink);e(13,10,10,6,h1);r(6,4,9,2,h2)
    else:
        r(5,11,16,5,skin)
        for x in ([6] if side else [8,17]):
            r(x,12,3,4,ink);r(x,12,1,1,white)
            if k=='p':e(x+1,13,4,3,'#bbe6ec',ink);r(x,12,3,2,white)
        for x in [4,11,20]:
            l([(x,8),(x+1,11),(x+1,13 if x!=11 else 11)],hc,2)
        if side:
            r(14,8,10,8,hc);r(15,11,4,5,lo);r(15,11,3,4,skin)
        if k in 'rb':
            r(4,10,19,6,ink);r(5,11,16,2,'#434962');r(8,11,3,1,white);r(11,3,5,5,gold)
        if k=='m':r(9,16,10,2,hc)
        if k=='k':
            e(6,5,3,3,hc,ink);e(21,5,3,3,hc,ink);e(13,16,5,4,h1,ink);r(11,13,5,2,ink)
        if k=='s':
            e(13,15,5,3,'#dddfe6');r(12,14,3,2,ink)
            for x in [1,20]:r(x,15,6,1,ink);r(x,17,5,1,hc)
    return a
def person(im,k,x,y,t=0,d=0,moving=False,jump=0):
    phase=int(t*7.6)%4 if moving else 0
    shadow(im,x,y-1,10)
    top=y-35-(phase%2)-jump
    put(im,actor(k,d,phase),x-14,top)
    if d==0 and not moving and k in 'mtahl' and .07<(t+.014*x)%3.75<.23:
        for eye in [-6,3]:
            box(im,x+eye,top+12,3,4,'#ffcf97')
            box(im,x+eye,top+14,3,1,ink)
def digger(im,x,y,t=0,facing=0):
    a=layer((66,46))
    def r(x,y,w,h,c,e=ink):box(a,x,y,w,h,c,e)
    def l(p,c,w):line(a,p,c,w)
    r(23,36,41,9,'#373447')
    for n in range(5):oval(a,28+n*7,40,3,3,'#767088',ink)
    for n in range(8):r(24+n*5+int(t*20)%4,43,2,1,'#aaa8aa',None)
    r(25,27,39,10,'#f4a61a');r(30,12,18,19,'#ec8d24')
    r(32,14,13,12,'#325476');l([(33,24),(41,15)],'#91d7f0',3)
    r(48,22,14,9,'#ffcb33')
    for j in range(3):r(51,24+j*2,9,1,'#9c4b13',None)
    p=[(34,29),(21,6),(12,11),(7,32)]
    for c,w in [(ink,7),('#e18c1d',5),('#ffdf47',2)]:l(p,c,w)
    for q in p:oval(a,*q,2,2,'#ffda36',ink)
    poly(a,[(1,31),(11,31),(17,38),(18,41),(4,41)],'#be7027',ink)
    if facing:a=ImageOps.mirror(a)
    put(im,a,x-33,y-45)

