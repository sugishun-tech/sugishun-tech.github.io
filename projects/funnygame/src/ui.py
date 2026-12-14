from art import *
from story import cast,cuts
def linesplit(s,sz=17,limit=338):
    f=font(sz);out=[]
    for line0 in s.split('|'):
        if f.getlength(line0)<=limit:out.append(line0);continue
        breaks=[]
        for i in range(2,len(line0)-1):
            if line0[i] in '！、。？ゃょっゅ' or (line0[i-1].isdigit() and line0[i].isdigit()):continue
            left,right=line0[:i],line0[i:]
            wl,wr=f.getlength(left),f.getlength(right)
            if wl>limit or wr>limit:continue
            cost=abs(wl-wr)*.09
            if left[-1] in 'がにはをのへ、。もで！と':cost-=11
            if left[-1] in '、。！':cost-=20
            breaks.append((cost,left,right))
        assert breaks,s
        out.extend(min(breaks)[1:])
    return out
@cache
def typeset(actor,s):
    system=actor=='-'
    sz=16 if system else 17
    width=425 if system else (235 if actor=='a' else 343)
    lines=linesplit(s,sz,width)
    if len(lines)>2 and actor=='a':lines=linesplit(s,16,width);sz=16
    assert len(lines)<=(2 if system else 3),(s,lines)
    out=[]
    for v in lines:
        width1=font(sz).getlength(v)
        assert width1<=width,(s,width1,width)
        out.append(letters(v,sz,white))
    return lines,out,sz
def writer(im,x,y,a,s,t,span):
    lines,pieces,sz=typeset(a,s)
    count=len(s.replace('|',''))
    chars=max(0,(t-.07)*max(21,count/(span*.47)))
    for i,(v,b) in enumerate(zip(lines,pieces)):
        ypos=y+i*(sz+5)
        if chars>=len(v):put(im,b,x-2,ypos-2)
        elif chars>=1:put(im,b.crop((0,0,round(font(sz).getlength(v[:int(chars)]))+2,b.height)),x-2,ypos-2)
        chars-=len(v)
    return chars>=0
def arrow(im,x,y,t):
    y+=int(2*sin(t*7))
    poly(im,[(x-5,y),(x+5,y),(x,y+5)],gold)
def message(im,cut,t):
    a,s=cut.actor,cut.line;duration=cut.n/30
    if not s:return
    if a=='-':
        battle=cut.stage in ('lemon','waste','last')
        y=144 if battle else 184
        ui(im,9,y,462,60 if battle else 74)
        multi=len(typeset(a,s)[0])==2
        if writer(im,26,y+(11 if multi else 21)+(0 if battle else 7),a,s,t,duration):arrow(im,449,y+(44 if battle else 55),t)
        return
    y=166
    if cut.fx in ('price','storeend','full'):
        ui(im,22,194,436,68);text(im,42,204,cast[a],13,gold)
        if writer(im,43,227,a,s,t,duration):arrow(im,432,241,t)
        return
    if t<.067:
        h=32 if t<.032 else 71
        ui(im,9,y+48-h//2,462,h);return
    ui(im,9,y,462,97)
    pw=183 if a=='a' else 78
    b=portrait(a)
    if cut.fx=='scream':b=b.crop((58,88,302,332))
    b=scale(b,pw,78,AA)
    box(im,17,y+8,pw+3,81,'#050d29','#7589c2')
    put(im,b,19,y+10)
    x=31+pw
    name=cast[a];text(im,x,y+10,name,14,gold)
    if a=='s' and cut.pos:
        text(im,x+64,y+12,'第%d席'%[0,3,7,12][int(cut.pos)],11,'#a6cfef')
    lines=typeset(a,s)[0]
    top=y+(39 if len(lines)==1 else 33 if len(lines)==2 else 27)
    if writer(im,x,top,a,s,t,duration):arrow(im,448,245,t)
def party(im,k,t,u):
    ui(im,9,205,462,60)
    health=[76,118,1,840,92];mp=[999,45,0,12,36]
    for j,name in enumerate(['田中','レッド','ブルー','イエロー','ブラック']):
        x=19+90*j
        if j==4 and k in ('mental','exit'):health[j]=0
        if j==0 and k=='comfort':health[j]=99
        if j>0:box(im,x-4,213,1,44,'#6374b3')
        text(im,x+2,212,name,12,[white,'#ff9681','#8cd3ff',gold,'#d9cdee'][j])
        for y,tag,value,col in [(228,'HP',health[j],'#8ff6cb'),(243,'尿意',mp[j],'#ffe86a')]:
            text(im,x+2,y,tag,11,col);text(im,x+44,y,str(value).rjust(3),12,white if value else '#ff8064')
def command(im,t):
    ui(im,18,132,182,129);ui(im,204,154,258,107)
    row=sum(t>=a for a in [.4,.8,1.3,2.1])%4
    box(im,29,143+27*row,159,26,'#4359b5','#93a8e5')
    for j,s in enumerate(['たたかう','ぼうぎょ','すいぶん補給','退職']):
        text(im,53,147+j*27,s,16)
    pointer(im,35+round(2*sin(t*7)),155+row*27)
    put(im,scale(portrait('t'),74,74,AA),219,170)
    text(im,308,168,'田中',15,gold);text(im,308,190,'ＨＰ　76／76',14)
    text(im,308,212,'尿意　999',14)
    text(im,308,234,'状態　健康',13,'#97ffd0')
def reward(im,t):
    ui(im,70,53,340,167)
    mid(im,240,75,'戦闘に勝利した！',17,gold)
    box(im,87,95,306,1,'#a2b7dc')
    for j,(title,value) in enumerate([('経験値','0'),('獲得金額','-830万円')]):
        if t>.45+.67*j:
            text(im,106,107+j*29,title,16);text(im,263,107+j*29,value,17,'#ff9188' if j else white)
    if t>2.0:
        box(im,87,166,306,1,'#a2b7dc')
        mid(im,240,188,'田中はビタミンCを手に入れた！',16)
        arrow(im,384,198,t)
def audit():
    for c in cuts:
        if c.line:
            typeset(c.actor,c.line)
            assert c.n/30>=len(c.line.replace('|',''))/10+1,(c.line,c.n/30)
    print('Text fit OK')
if __name__=='__main__':audit()

