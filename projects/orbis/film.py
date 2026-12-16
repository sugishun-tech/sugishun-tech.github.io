from PIL import Image,ImageDraw,ImageFont,ImageFilter
import ctypes as c, numpy as np, math, random, functools,sys,subprocess,time,os
from math import sin,cos,pi,exp
cache=functools.lru_cache
lib=c.CDLL('./draw.so')
V,I,F=c.c_void_p,c.c_int,c.c_float
for fun,args in ((lib.paint,[V,V,I,I,V]),(lib.over,[V,V,I,I,I,I,I]),(lib.wash,[V,I,I]),(lib.dots,[V,F,I,I,F])):
 fun.argtypes=args;fun.restype=None
W,H=1920,1080
frame=np.empty((H,W,4),np.uint8)
dst=frame.ctypes.data
def clip(t):return min(1,max(t,0))
def smooth(t):
 t=clip(t);return t*t*(3-2*t)
def ease(t):return 1-(1-clip(t))**3
@cache(24)
def art(a):
 im=Image.open('art/'+a[0]+'.png')
 w,h=im.width//2,im.height//2
 k=int(a[1])-1;x=k%2*w;y=k//2*h
 im=im.crop((x+6,y+6,x+w-6,y+h-6)).convert('RGBA')
 return np.asarray(im)
def paint(a,x=0,y=0,w=W,h=H,k=0,z=1,u=.5,v=.5,t=0,wave=0,shake=0,rim=0):
 buf=art(a);p=(F*12)(x,y,w,h,k,z,u,v,t,wave,shake,rim)
 lib.paint(dst,buf.ctypes.data,buf.shape[1],buf.shape[0],p)
def over(arr,x,y,alpha=1):
 lib.over(dst,arr.ctypes.data,arr.shape[1],arr.shape[0],round(x),round(y),round(clip(alpha)*256))
def wash(alpha,col=0x110809):
 if alpha>0:lib.wash(dst,col,round(clip(alpha)*256))
def show():return Image.fromarray(frame[:,:,:3])
def enc(path,fps=30):
 return subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-r',str(fps),'-i','-','-vf','scale=in_range=full:out_color_matrix=bt709,format=yuv420p,fps=30','-c:v','libx264','-threads','5','-preset','veryfast','-crf','18','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','90',path],stdin=subprocess.PIPE)
if __name__=='__main__' and sys.argv[1]=='bench':
 p=enc('test.mp4');start=time.time()
 for i in range(300):
  paint('a1',z=1+i*.0004);p.stdin.write(frame)
 p.stdin.close();p.wait();print(time.time()-start)
 quit()
@cache(90)
def font(size,style='b'):
 return ImageFont.truetype('/usr/share/fonts/opentype/noto/Noto'+{'b':'SansCJK-Bold','r':'SansCJK-Regular','s':'SerifCJK-Bold'}[style]+'.ttc',int(size))
ink='#120f1b';cream='#fffcef';gold='#ffe2a2';sky='#a3fff7'
def text(d,xy,words,size,fill=cream,style='b',anchor='mm',sw=0,sc=ink):
 d.text(xy,words,font=font(size,style),fill=fill,anchor=anchor,stroke_width=sw,stroke_fill=sc,language='ja')
def balloon(kind,words):
 cols=words.split('/');n=len(cols);m=max(map(len,cols))
 loud='!' in kind
 side=kind[0] in 'Ll'
 S=min(75 if loud else (66 if m<7 else 61),int(720/m),int(415/n))
 wid=round(max(230,n*S*1.49+91));height=round(max(290,m*S*1.17+118))
 if loud:wid+=22
 w=wid+370;h=height+180;cx=w//2;cy=h//2
 im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
 sign=1 if side else -1
 pts=[];rand=random.Random(231)
 for j in range(78 if loud else 200):
  a=2*pi*j/(78 if loud else 200)
  r=(1+rand.uniform(.03,.18) if j%2 else .92) if loud else (1+.004*sin(5*a)+.004*sin(9*a))
  powr=.78 if n<3 else .63
  x=math.copysign(abs(cos(a))**powr,cos(a))*wid/2
  y=math.copysign(abs(sin(a))**powr,sin(a))*height/2
  pts.append((cx+x*r,cy+y*r))
 v=-1 if kind[0].islower() else 1
 tip=(cx+sign*(wid//2+117),cy+v*min(220,height*.38))
 tail=[(cx+sign*(wid//2-45),cy+v*height*.08),(cx+sign*wid/2,cy+v*height*.12),tip,(cx+sign*wid/2,cy+v*height*.22),(cx+sign*(wid//2-60),cy+v*height*.28)]
 for dx,dy,shade in [(9,11,(15,7,23,155)),(0,0,ink)]:
  poly=[(x+dx,y+dy) for x,y in pts]
  d.polygon(poly,fill=shade);d.line(poly+[poly[0]],fill=shade,width=11,joint='curve')
  if not loud and '?' not in kind:
   poly=[(x+dx,y+dy) for x,y in tail]
   d.polygon(poly,fill=shade);d.line(poly,fill=shade,width=10,joint='curve')
 d.polygon(pts,fill=cream)
 if not loud and '?' not in kind:d.polygon(tail,fill=cream)
 for i,s in enumerate(cols):
  x=cx+((n-1)/2-i)*S*1.22
  d.text((x,cy-(m-len(s))*S*.4),s,font=font(S,'b' if loud else 's'),direction='ttb',language='ja',anchor='mm',fill=ink,stroke_width=1 if loud else 0)
 return im
def card(kind,words):
 lines=words.split('/');n=len(lines);big=max(map(len,lines))
 if kind=='TITLE':
  im=Image.new('RGBA',(1900,470));d=ImageDraw.Draw(im)
  for y in (71,386):
   d.line((306,y,1594,y),fill=gold,width=3)
   for x in (292,1608,950):d.polygon([(x-13,y),(x,y-7),(x+13,y),(x,y+7)],gold)
  text(d,(950,181),'O R B I S   A E T E R N A',118,gold,'s',sw=3)
  text(d,(950,311),'オ ル ビ ス ・ ア エ テ ル ナ',55,cream,'s',sw=2)
  return im
 if kind.startswith('FX'):
  size=min(164,int(1160/big))
  im=Image.new('RGBA',(size*big+80,size+110));d=ImageDraw.Draw(im)
  text(d,(im.width/2,im.height/2),words,size,ink,sw=17,sc=cream)
  text(d,(im.width/2,im.height/2),words,size,'#ff542d' if '!' in kind else gold,sw=10)
  return im.rotate(7 if '!' in kind else -6,expand=True,resample=Image.Resampling.BICUBIC)
 if kind[0]=='N':
  size=min(51,int(1400/big))
  w=round(max(font(size,'s').getlength(k) for k in lines))+86;h=n*70+45
  im=Image.new('RGBA',(w+10,h+10));d=ImageDraw.Draw(im)
  d.rectangle((8,9,w+8,h+9),fill=ink)
  d.rectangle((0,0,w,h),fill='#fff5d9',outline=ink,width=5)
  d.rectangle((9,9,w-9,h-9),outline=ink,width=1)
  for i,s in enumerate(lines):text(d,(w/2,20+70*i+33),s,size,ink,'s')
  return im
 if kind[0]=='B':
  code=lines[0];lines=lines[1:]
  size=47;w=round(max(font(size).getlength(k) for k in lines))+98;h=98+len(lines)*62
  im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
  d.rounded_rectangle((1,1,w-2,h-2),radius=14,fill=(12,17,34,249),outline='#8094ac',width=3)
  text(d,(45,43),code,30,sky,'b','lm')
  for i,s in enumerate(lines):text(d,(45,104+62*i),s,size,cream,'r','lm')
  return im
 if kind[0]=='P':
  size=min(82,int(1530/big));h=n*(size+25)+60
  im=Image.new('RGBA',(1880,h));d=ImageDraw.Draw(im)
  for i,l in enumerate(lines):text(d,(940,28+(size+25)*(i+.5)),l,size,cream,'s',sw=4)
  return im
 size=min(55,int((1440 if kind[-1]=='C' else 1020)/big));w=round(max(font(size).getlength(k) for k in lines))+144;h=n*(size+27)+76
 im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
 color='#ff9c77' if '!' in kind else sky
 pol=[(1,30),(30,2),(w-3,2),(w-3,h-30),(w-31,h-3),(1,h-3),(1,30)]
 d.polygon(pol,fill=(4,19,35,239));d.line(pol,fill=color,width=3)
 d.line((42,10,w*.44,10),fill=color,width=5)
 for y in range(15,h-12,6):d.line((26,y,w-26,y),fill=(13,34,47,236),width=1)
 for i,l in enumerate(lines):
  text(d,(w/2,37+(size+27)*(i+.5)),l,size,color if i==0 else cream,'b' if i==0 else 'r')
 return im
@cache(60)
def layer(kind,words):
 im=balloon(kind,words) if kind[0] in 'RLrl' else card(kind,words)
 return np.asarray(im)
def titles(labs,t,duration):
 for start,kind,s,x,y,*opts in labs:
  end=opts[0] if opts else duration
  if t<start or t>=end:continue
  buf=layer(kind,s);h,w=buf.shape[:2];dt=t-start
  loud='!' in kind
  v=ease(dt/(.135 if loud else .29));z=clip((end-t)*11) if end<duration else 1
  dx=0;dy=0
  if kind[0] in 'LlRr':dx=(-1 if kind[0] in 'Ll' else 1)*92*(1-v)
  elif kind.startswith('FX'):dy=-68*(1-v)+4*sin(dt*23)*exp(-dt*3)
  elif kind not in ['TITLE','P']:dy=(1-v)*32
  else:v=smooth(dt/.72)
  over(buf,x-w/2+dx,y-h/2+dy,v*z)
# Shot compositor. Time units are seconds. Single letters address a four-panel plate.
def lab(start,k,msg,x=960,y=540,*end):
 return start,k,msg,x,y,*end
def b(k,msg,start=.28,x=None,y=None,*end):
 if x is None:x=295 if k[0] in 'Ll' else 1625
 if y is None:y=540 if k.isupper() else 630
 return start,k,msg,x,y,*end
shots=[]
def shot(start,imgs,style,*labs):
 shots.append((start,imgs.split(),style,labs))
@cache(8)
def flares(mode):
 buf=Image.new('RGBA',(W,H));d=ImageDraw.Draw(buf)
 rnd=random.Random(mode)
 for i in range(186):
  a=rnd.uniform(0,2*pi)
  def pt(a,v):return (960+1250*v*cos(a),540+692*v*sin(a))
  s=rnd.uniform(.42,1.13);da=rnd.uniform(.001,.016)
  d.polygon([pt(a,s),pt(a+da,1.24),pt(a-da*.3,1.24)],fill=(255,246,190,rnd.randint(60,230)))
 return np.asarray(buf)
@cache(2)
def halo():
 im=Image.new('RGBA',(1080,1080));d=ImageDraw.Draw(im)
 for i in (18,22,90,135,141,193,315):
  d.ellipse((i,i,1080-i,1080-i),outline='#9cffffa0',width=3 if i!=90 else 6)
 for j in range(80):
  a=j*pi/40;x=cos(a);y=sin(a);r=493 if j%5 else 456
  d.line((540+512*x,540+512*y,540+r*x,540+r*y),fill=sky,width=3)
 return np.asarray(im)
def draw(idx,t,d):
 st,imgs,style,labs=shots[idx];A=imgs[0];u=t/d;v=.45*u+.55*smooth(u);f=style.split()
 # C++ rasterizer uses normalized free crop margins
 zoom=1.005+.13*v;cx=.5;cy=.46
 if 'out' in f:zoom=1.175-.17*v
 if 'still' in f:zoom=1+.04*v
 if 'pan' in f:zoom=1.23;cx=v
 if 'back' in f:zoom=1.24;cx=1-v
 if 'up' in f:cy=1-v
 if 'down' in f:cy=v
 if 'near' in f:zoom+=.28
 if 'punch' in f:zoom+=.32*(1-ease(t/.37))
 if 'dive' in f:zoom=1+.4*v+.98*u**6
 if 'left' in f:cx=.16
 if 'right' in f:cx=.84
 if 'sky' in f:cy=.09
 if 'floor' in f:cy=.87
 shake=(24*exp(-t*4) if 'hit' in f else 0)+(4 if 'quake' in f else 0)
 wave=(4+3*sin(t*4) if 'dream' in f else 0)+(30*u*u if 'bend' in f else 0)
 if 'glitch' in f:wave+=60*max(0,1-abs(t-d+.46)*4)
 if A=='black':frame.fill(0)
 else:paint(A,z=zoom,u=cx,v=cy,t=t,wave=wave,shake=shake)
 if 'split' in f or 'slash' in f:
  # The second panel carves through the first
  btime=next((float(g[1:]) for g in f if g.startswith('@')),d*.34 if 'slash' in f else 0)
  a=1 if 'split' in f else ease((t-btime)/.51)
  if a>0:
   s=(-1 if 'rev' in f else 1)
   lean=185*s if 'straight' not in f else 0
   divide=930+80*v
   where=(divide-1920 if s>0 else divide)
   if s>0:
    paint(A,-180*a,-4,W+(divide+180-W)*a,H+8,lean*a,zoom,cx,cy,t,0,shake)
    paint(imgs[1],W+125+(divide-W-125)*a+14,-5,W-divide+160,H+10,lean,1.13-.125*v,.92 if "right" in f else .5,.45,t,0,shake,6)
   else:
    paint(A,divide*a,-4,W-(divide-170)*a,H+8,lean*a,zoom,cx,cy,t,0,shake)
    paint(imgs[1],-165-(divide+125)*(1-a),-5,divide+154,H+10,lean,1.1-.09*v,.5,.37,t,0,shake,6)
 if 'box' in f or 'stack' in f:
  btime=next((float(g[1:]) for g in f if g.startswith('@')),.58)
  for j,im in enumerate(imgs[1:]):
   a=ease((t-btime-j*(d-btime)/len(imgs))/.45)
   if a>0:
    s=1 if 'rev' in f else 0
    px=(78 if s else 1108);py=(65 if 'top' in f else 532)
    if 'stack' in f:py=48+j*501
    paint(im,px+(1-a)*940*(1-2*s),py,732,460,45 if s else -45,1.14-.13*v,.5,.42,t,0,0,7)
 if 'trip' in f:
  for j,img in enumerate(imgs[:3]):
   a=ease((t-.04-j*(d*.23))/.41)
   if a>0:paint(img,641*j-41+(j-1)*60,(1-a)*H*(1-2*(j%2))-9,691,H+18,-160,1.02+.096*v,.5,.45,t,0,0,6)
 if 'mult' in f:
  for j in range(1,23):
   q=(t-j*.23)
   if q<0:break
   rng=random.Random(71+j)
   ww=rng.randint(380,670);hh=ww*.61
   xx=rng.randrange(-40,1910-ww);yy=rng.randrange(0,1080-int(hh))
   paint(imgs[j%len(imgs)],xx,yy-(1-ease(q/.27))*1100,ww,hh,rng.randrange(-55,55),1+.14*sin(q*2)**2,.5,.4,t,0,0,6)
 if 'fractal' in f:
  # repeated nested returns within a single panel
  for j in range(5):
   scale=.72**(j+1-v)
   x=960-960*scale;y=540-540*scale
   paint(imgs[(j+1)%len(imgs)],x,y,W*scale,H*scale,0,1,.5,.5,t,0,0,6)
 if 'scan' in f:
  over(halo(),420,0,.5+.2*sin(t*4))
  y=int(H*(t*.4%1))
  frame[y:min(y+4,H),:,:3]=[180,255,240]
 if 'dust' in f:lib.dots(dst,st+t,180,0,.9)
 if 'star' in f:lib.dots(dst,st+t,350,2,1.2)
 if 'warp' in f:lib.dots(dst,t*.9,530,1,1.4)
 if 'rush' in f:over(flares(int(t*8)%4),0,0,.25+.65*exp(-t*1.9))
 if 'alert' in f:wash(.15+.14*cos(8*t),0x1913fc)
 if 'dim' in f:wash(.49)
 if 'dark' in f:wash(.72)
 if 'enter' in f:wash(1-smooth(t/.85))
 if 'shine' in f:wash(1-ease(t/.72),0xf0ffff)
 if 'hit' in f:wash(.7*(1-ease(t/.21)),0xfffafa)
 titles(labs,t,d)
 if 'flash' in f:wash(smooth(1-(d-t)/.46),0xf0ffff)
 if 'fade' in f:wash(smooth(1-(d-t)/.65),0)
 if 'glitch' in f and abs(t-d+.46)<.22:
  rng=random.Random(int(50*t))
  for a in range(13):
   j=rng.randint(0,1040);z=rng.randint(4,46)
   frame[j:j+z]=np.roll(frame[j:j+z],rng.randint(-145,145),axis=1)
  wash(.13,0xffff55)
def run():
 from bisect import bisect_right
 exec(open('cuts.py').read(),globals())
 times=[s[0] for s in shots]+[600]
 assert times==sorted(set(times)),times
 def at(t):
  j=bisect_right(times,t)-1;draw(j,t-times[j],times[j+1]-times[j])
 start,stop=map(int,sys.argv[2:4]);mode=sys.argv[1]
 if mode=='sheet':
  z=[(k,t,times[k+1]) for k,t in enumerate(times[:-1]) if start<=t<stop]
  sheet=Image.new('RGB',(4*384,241*((len(z)+3)//4)))
  dr=ImageDraw.Draw(sheet)
  for i,(idx,s,e) in enumerate(z):
   at(e-min(.85,(e-s)*.16));x=(i%4)*384;y=i//4*241
   sheet.paste(show().resize((382,215)),(x,y))
   dr.text((x+10,y+215),str(s)+'  '+shots[idx][1][0],font=font(16),fill='white')
  sheet.save('check%d.jpg'%start,quality=88)
 elif mode=='test':
  at(float(sys.argv[2]));show().save('one.png')
 else:
  p=enc('clip%d.mp4'%start);tt=time.time()
  for i in range(30*start,30*stop):
   at(i/30);p.stdin.write(frame)
   if i%300==0:print(start,i/30,round(time.time()-tt,1),flush=True)
  p.stdin.close();assert p.wait()==0
if __name__=='__main__':run()
