"""Render text mattes once. No external graphics."""
import numpy as np, matplotlib as mpl
from matplotlib.mathtext import math_to_image
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import io,pathlib
P=pathlib.Path('build')
P.mkdir(exist_ok=True)
f=(P/'cues.txt').open('w')
mpl.rcParams['mathtext.fontset']='cm'
white=(245,247,251)
gold=(255,203,134)
blue=(158,214,236)
serif='/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'
sans='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
roman='/usr/share/texmf/fonts/opentype/public/lm/lmroman10-regular.otf'
def letters(s,font,size,kern=0):
 ft=ImageFont.truetype(font,size)
 im=Image.new('L',(5000,500))
 d=ImageDraw.Draw(im)
 if kern:
  x=5
  for ch in s:
   d.text((x,15),ch,font=ft,fill=255)
   x+=ft.getlength(ch)+kern
 else:d.text((5,15),s,font=ft,fill=255)
 return im.crop(im.getbbox())
def formula(s):
 b=io.BytesIO()
 math_to_image('$'+s+'$',b,dpi=360,format='png')
 a=Image.open(b).convert('RGBA')
 im=Image.new('L',a.size,255)
 im.paste(a.convert('L'),mask=a.getchannel('A'))
 im=Image.fromarray(255-np.array(im))
 return im.crop(im.getbbox())
def add(a,b,im,y,col=white,x=960,fade=.55,wmax=1680,scale=1,shadow=.8):
 r=min(scale,wmax/im.width,108/im.height if y==889 else 2.)
 im=im.resize((round(im.width*r),round(im.height*r)),Image.Resampling.LANCZOS)
 bg=Image.new('RGBA',(im.width+48,im.height+48),(0,0,0,0))
 m=Image.new('L',bg.size)
 m.paste(im,(24,24))
 bg.putalpha(m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(5)).point(lambda p:int(p*shadow)))
 layer=Image.new('RGBA',bg.size,col)
 layer.putalpha(m)
 bg=Image.alpha_composite(bg,layer)
 path=P/('%04d.bin'%add.id);add.id+=1
 path.write_bytes(bg.tobytes())
 print(a,b,fade,int(x-bg.width*.5),int(y-bg.height*.5),*bg.size,path,file=f)
add.id=0
add(.5,9.5,letters('SUPERSTRING',roman,122,19),488,fade=1.8,shadow=1)
add(1.8,9.5,letters('超弦の幾何',serif,43,17),628,gold,fade=1.4)
chapters=[(0,'序'),(40,'開弦と閉弦'),(90,'左右の波'),(150,'世界面'),(200,'三つの穴'),(250,'Ｄブレーン'),(300,'円への巻き付き'),(360,'Ｔ双対性'),(420,'フェルマー五次超曲面'),(500,'世界面のフェルミオン'),(550,'重力子と閉弦')]
for i,(a,name) in enumerate(chapters):
 b=chapters[i+1][0] if i+1<len(chapters) else 590
 if i:
  im=letters('%02d    %s'%(i,name),serif,30,4)
  add(a+.15,b,im,71,blue,x=89+im.width//2,fade=.85)
with open('captions.txt') as stream:
 rows=[v.strip().split('|',2) for v in stream if v.strip()]
for (a,jp,eq),end in zip(rows,[r[0] for r in rows[1:]]+['590']):
 a=float(a);b=float(end)
 if a>=590:break
 if eq:add(a,b,formula(eq),889,gold,scale=.96)
 if jp:add(a,b,letters(jp,sans,39),990)
for a in [90,110,130]:
 for x,e,c in [(375,'L',gold),(1545,'R',(123,255,208))]:
  add(a+.1,a+8.6,formula(e),199,c,x=x,scale=.8,fade=1.)
add(590,599.6,letters('SUPERSTRING',roman,78,15),500,fade=1.7)
add(591,599.4,letters('超弦の幾何',serif,33,13),606,gold,fade=1.5)
with open('chapters.ffmeta','w') as m:
 print(';FFMETADATA1\ntitle=SUPERSTRING — 超弦の幾何',file=m)
 for (t,name),end in zip(chapters,[a for a,_ in chapters[1:]]+[600]):
  print('[CHAPTER]\nTIMEBASE=1/1000\nSTART=%d\nEND=%d\ntitle=%s'%(1000*t,1000*end,name),file=m)
def label(a,b,s,x,y,c=white,scale=.72):
 add(a,b,formula(s),round(540-y*120),c,round(960+x*120),scale=scale)
label(360,380,'r',-3.55,3.52)
label(360,380,"1/r",3.55,3.52)
for o,prime in [(-3.73,''),(3.73,"'")]:
 label(380,400,'P_R'+prime,o,3.58)
 label(380,400,'P_L'+prime,o+3.31,.32)
for text,y,c in [('2/r',2.40,blue),('r',.30,gold),(r"\sqrt{\alpha'}M",2.93,white)]:
 label(400,420,text,-6.51 if text!='r' else 5.91,y,c)
for i in range(-2,3):
 label(400,420,str(i),2.72*i,-2.2)
for i in [0,2,4,6,8]:
 label(400,420,str(i),-5.71,-1.88+.535*i,scale=.57)
label(400,420,'\\log_2 r',6.36,-2.18)
for s,y,col in [('R',1.96,blue),('NS',-1.06,gold)]:
 label(500,520,r'\mathrm{'+s+'}',-5.86,y,col,.92)
 for i in range(8):
  v=i%4
  label(500+2.5*i,502.5+2.5*i,'r='+ (str(v+1) if s=='R' else str(2*v+1)+'/2'),5.98,y,col)
label(536,550,r'\mathbf{8}_v',-3.34,3.39,blue,.9)
label(536,550,r'\mathbf{8}_s',3.34,3.39,gold,.9)
for x,s in [(-5,'h_{ij}'),(0,'B_{ij}'),(5,r'\Phi')]:label(558,570,s,x,3.02,white,.9)
