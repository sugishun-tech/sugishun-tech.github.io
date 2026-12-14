from maps import *
from cosmos import *
from effects import *
from ui import *
def route(a,k,path,u,t):
    total=sum(abs(x-z)+abs(y-w) for (x,y),(z,w) in zip(path,path[1:]));dist=u*total
    for (x,y),(z,w) in zip(path,path[1:]):
        span=abs(x-z)+abs(y-w)
        if dist<=span:
            person(a,k,int(x+(z-x)*dist/span),int(y+(w-y)*dist/span),t,3 if w<y else 0 if w>y else 1 if z<x else 2,True);return
        dist-=span
def shopscene(c,t,u,T):
    fx=c.fx;g=c.stage
    a=shop().copy()
    if g=='shop':
        person(a,'m',191,96,T,2 if fx in ('call','look','out') or (fx=='go' and t>.67) else (1 if c.actor=='t' and 18<T<22 else 0),False,round(3*sin(clamp(t*4)*pi)) if c.actor=='m' else 0)
        if fx=='enter':route(a,'t',[(287,271),(287,156),(191,156)],u,t)
        elif fx=='go':route(a,'t',[(191,156),(287,156),(287,114),(409,114),(409,96)],u,t)
        elif fx in ['call','look','out']:
            person(a,'t',409,97,T,3 if fx=='call' and t<.47 else 1)
            if fx=='call':exclaim(a,409,48)
        else:person(a,'t',191,156,T,3)
    elif g=='late':
        if fx=='clean':route(a,'m',[(191,96),(409,96),(409,76)],u,t)
        elif fx not in ['shut','disaster']:
            person(a,'m',191,96,T,int((T//1.35)%3))
            if fx=='tap':exclaim(a,191,48,'?')
        if fx=='disaster':a=blast(a,u,409,69)
    else:
        if fx=='leave':route(a,'m',[(409,99),(291,99),(291,163)],u,t)
        else:person(a,'m',409,99,T)
    return a
def bathroomscene(c,t,u,T):
    z=c.fx;house=c.stage=='sushi'
    a=bathroom(house).copy()
    if house:
        toilet(a,240,86,True)
        rim(a,123,92,234,27,'#b9774c','#fed38a','#683733')
        rim(a,132,95,215,12,'#f4cd8c','#ffe7bc','#ac7240')
        if z in ('fish','here','serve'):
            for i,col in enumerate(['#d2253a','#ff8d42','#f2c44c','#ed4a59','#f4733b']):
                dt=t-.22*i if z=='fish' else 1
                if dt<0:continue
                x=162+i*39;y=101-int(43*(1-smooth(dt*5)))
                oval(a,x,y+4,14,3,'#725444')
                oval(a,x,y,12,6,white,ink);oval(a,x,y-4,14,5,col,ink)
                for j in range(-7,10,6):line(a,[(x+j-3,y-2),(x+j+2,y-6)],'#ffe4c1')
                if i==2:box(a,x-3,y-8,6,13,'#172938')
                if dt<.8:star(a,x+10,y-10,sin(dt*4)*5)
        person(a,'t',240,159,T,3,False,int(17*abs(sin(t*11))*max(0,1-t)) if z=='scream' else 0)
        if z=='serve':rays(a,t,240,96)
    else:
        toilet(a,240+int(3*sin(73*T)),91+int(2*cos(T*46)))
        for j in range(3):
            x=205-j*5+int(sin(T*24)*2)
            line(a,[(x,54),(x-4,66),(x,80)],'#5e80a8')
            line(a,[(480-x,54),(484-x,66),(480-x,80)],'#5e80a8')
        if z=='arrive':route(a,'t',[(240,230),(240,144)],u,t)
        else:person(a,'t',240,144,T,3,False,int(17*sin(clamp(t*2.3)*pi)) if z=='jump' else 0)
        if z=='warp':
            sparks(a,240,113,t,'#fffda0',120)
            for i in range(15):
                x=190+(i*31)%100;y=int(165-(t*150+i*11)%180)
                line(a,[(x,y),(x,y-24)],'#f1fcff',2)
            a=tint(a,'#efffff',smooth(u))
    return a
def science(c,t,u,T):
    z=c.fx;team=c.stage=='team'
    a=lab(team).copy()
    for x in [33,392]:
        for y in [107,162,217]:
            for i in range(4):
                box(a,x+9*i,y,4,3,'#7affc7' if (i+int(T*5)+y)%4 else '#ff4560')
    if not team:
        person(a,'p',240,91,T,0,False,round(3*sin(clamp(t*4)*pi)) if c.actor=='p' else 0);person(a,'t',240,144,T,3,False,round(2*sin(clamp(t*4)*pi)) if c.actor=='t' else 0)
        for j in range(10):
            x=int(240+59*cos(j*.628+T));y=int(130+17*sin(j*.628+T));star(a,x,y,int(2.8*sin(j+T*4)),'#70e7ff')
    else:
        person(a,'p',240,74,T)
        for i,k in enumerate('rbyk'):
            if i>=(c.pos or 4):break
            x=[161,213,274,325][i]
            entering=z=='show' and i+1==c.pos
            if k=='y':
                digger(a,x-int(310*(1-smooth(t/2.25))) if entering else x,116,t if entering else 0)
            else:person(a,k,x,112,T,0,False,round(128*(1-smooth(t*1.85))) if entering else 0)
            if entering:sparks(a,x,96,t,[gold,'#87cfff',gold,white][i],37)
        if c.actor in 'rbyk' and c.actor and z!='show':
            ex=[161,213,274,325]['rbyk'.index(c.actor)]
            if t<.8:star(a,ex,63,5*sin(t*4))
        if T<52.5 or z=='clear' and t<1.5:
            if z!='clear' or int(t*10)%2:person(a,'t',240,156,T,3)
        else:
            shadow(a,240,154)
            ghost=actor('t',3).copy()
            ghost.putalpha(ghost.getchannel('A').point(lambda v:v*.22))
            put(a,ghost,226,121)
        if z=='clear':sparks(a,240,134,t,'#9df6ff',70)
        if z=='up':floating(a,240,145,'+999',t,gold)
        if z=='down':floating(a,240,145,'−12 円',t,'#ff614c')
    if z=='land':
        sparks(a,240,125,t,'#acf4ff');a=tint(a,white,1-u*1.6)
    if z in ('horse','price','thunder'):
        w=int(76+432*smooth(u)) if z=='horse' else 508
        put(a,scale(portrait('p'),w,w,AA),240,130-round(103*clamp((w-76)/432)),True)
        if z=='thunder':a=lightning(a,t,u)
    return a
def meeting(c,t,u,T):
    a=summit().copy()
    if c.fx=='summit':a=zoom(a,1+.65*(1-smooth(u)),240,50)
    if c.fx=='reps':
        x,y=[(0,0),(134,71),(390,71),(182,117)][int(c.pos)]
        exclaim(a,x,y,'?' if c.pos==3 else '!')
    if c.fx=='applause':
        for j,x in enumerate([38,86,134,182,294,342,390,438]):
            for y in [111,157,203,249]:
                jump=int(abs(sin(T*10+j*2.39+y))*13)
                put(a,actor('s',0),x-14,y-29-jump)
                if jump>=11:star(a,x+12,y-45,4)
        a=shake(a,T,2)
    return a
def hall(c,t,u,T):
    a=desk(c.stage=='bare').copy();z=c.fx
    if z=='queue':route(a,'t',[(228,278),(228,149)],u,t)
    else:
        shift=int(42*min(1,u*2)) if z=='take' else 42 if z=='ticket' else 0
        person(a,'t',228+shift,149,t,3,z=='take')
    if c.stage=='desk':
        if z=='take' and u>.46:box(a,276,101-round(24*(u-.46)),14,15,white,ink)
        if z=='ticket':
            ui(a,53,125,374,122)
            mid(a,240,147,'番号札',14,'#96e2ff')
            mid(a,240,178,'500000001 番',25,gold)
            if t>=1.93:mid(a,240,220,'現在お呼びしている番号　2 番',17)
        else:
            for i,k in enumerate('rbk'):person(a,k,125+33*i,153,t,3)
            x=353-round(56*smooth(u)) if z=='reverse' else (297 if z=='boom' else 353)
            digger(a,x,151-round(42*smooth(u)) if z=='reverse' else 109 if z=='boom' else 151,t if z=='reverse' else 0,1)
    else:
        for i,k in enumerate('rbk'):person(a,k,125+33*i,153,t,3)
        digger(a,297,109,0,1)
        if z=='smoke':dust(a,u,113)
    return a
def mapframe(c,t,u,T):
    g,z=c.stage,c.fx
    if g in ('shop','late','done'):return shopscene(c,t,u,T)
    if g in ('lab','ops','team'):return science(c,t,u,T)
    if g in ('wc','sushi'):return bathroomscene(c,t,u,T)
    if g=='summit':return meeting(c,t,u,T)
    if g in ('desk','bare'):return hall(c,t,u,T)
    if g=='park':
        a=park().copy()
        x=int(46+239*u) if z=='parade' else 285
        for j,k in enumerate('trbyk'):
            if k=='y':digger(a,x-122,149,t if z=='parade' else 0,1)
            else:person(a,k,x-[0,34,67,0,172][j],149,t,2,z=='parade')
        if z=='stop':exclaim(a,251,95)
        if z!='parade' or u>.88:put(a,scale(enemy('L'),23,16,AA),330,141,True)
        return a
    if g=='home':
        a=home().copy()
        if z=='wake' and u<.43:put(a,actor('t',0).crop((0,0,28,19)),184,89)
        else:
            x=199+int(67*smooth((u-.43)*2)) if z=='wake' else 266
            person(a,'t',x,134,T,2 if T>4.1 else 0,z=='wake',round(13*sin(t*7)) if z=='jump' and t<.45 else 0)
        if z=='mother':route(a,'h',[(396,83),(396,126),(317,126)],min(1,t/1.7),t)
        elif T>6.8:person(a,'h',317,126,T,1)
        return a
    if g=='title':return title(t)
    if g=='world':return world(t)
    if g=='space':return space(T)
    if g=='logo':
        a=sky(T)
        if t<1:a=blast(a,t*.68)
        z=1+2*(1-smooth(t*2.8));put(a,scale(emblem(),460*z),240,130,True)
        sparks(a,240,126,T,gold,224)
        return shake(a,t,5*max(0,1-t))
    if g=='castle':
        a=zoom(plate(2),1+.26*smooth(u),240,150)
        return tint(a,white,.48*max(0,1-t*3))
    if g=='memory':
        j=int(c.pos);m=panel('memory',j)
        u=(t+(2.3 if c.line else 0))/5.5 if j==3 else u
        w=int(480*(1.02+u*.086));h=round(w*9/16);x=round((w-480)*[.55,.6,.4,.71][j])
        a=scale(m,w,h,Image.Resampling.BILINEAR).crop((x,(h-270)//2,x+480,(h-270)//2+270))
        box(a,0,0,480,10,'#160b08');box(a,0,260,480,10,'#160b08')
        for i in range(6):
            box(a,(int(T*11)*227+i*133)%480,((int(T*9)+i*41)*47)%249+10,1,2,'#f6ddaa')
        return tint(a,'#ffefc5',max(0,.62-u*7))
    if g=='throne':
        if z in ['boss','full']:
            q=smooth(u) if z=='boss' else 1
            w=int(685-205*q)
            b=scale(portrait('v'),w,w,AA)
            y=round(w*(.13+.25*q))
            a=b.crop(((w-480)//2,y,(w-480)//2+480,y+270))
            return shake(a,t,round(6*(1-u))) if z=='boss' else a
        a=plate(3).copy()
        x=240+round(340*smooth(u)) if z=='away' else 240
        oval(a,x,108,43,10,'#170e28');put(a,scale(enemy('v'),87,103,AA),x,58+round(2*sin(T*3)),True)
        for i,k in enumerate('rbtk'):person(a,k,[126,182,240,298][i],153,t,3)
        digger(a,351,153)
        if z=='dream':a=tint(a,'#feebc6',smooth((u-.65)/.35))
        if z=='away':a=tint(a,'black',smooth((u-.7)/.3))
        return a
    if g=='credits':
        a=tint(sky(t),'black',.58)
        # A quiet procession accompanies the actual rolling titles.
        for j,k in enumerate('trbyk'):
            x=round(t*54-j*45)-25
            if k=='y':digger(a,x-10,252,t,1)
            else:person(a,k,x,252,t,2,True)
        toilet(a,round(t*54)-274,251-int(abs(sin(t*6))*4),True)
        for j,(term,name) in enumerate([('監督','田中'),('脚本','田中'),('音楽','田中'),('便器','田中'),('その他','田中以外'),('Special Thanks','上下水道局')]):
            y=round(247-t*44+j*56+(20 if j==5 else 0))
            if -12<=y<=219:
                s=letters(term,17,gold,1)
                put(a,s,222-s.width,y-s.height//2)
                text(a,260,y-9,name,18,white,False,1)
        return tint(a,'black',max(0,(u-.944)*18))
    if g=='end':
        b=portrait('m');w=480+int(100*(smooth(u) if z=='scare' else 1))
        b=scale(b,w,w,AA)
        a=b.crop(((w-480)//2,round(.09*w),(w-480)//2+480,round(.09*w)+270))
        return shake(a,t,6*(1-u)) if z=='scare' else a
    if g=='gameover':
        a=new()
        mid(a,240,109,'GAME OVER',44,'#bf182a',1,'#551b25',1)
        if t>1.5:mid(a,240,185,'このゲームを終了するには水を流してください。',12,'#cec8cc',2)
        return tint(a,'black',max(1-t*1.9,(t-6.6)/.98))
    if g=='black':
        a=new()
        if z=='later':mid(a,240,130,'５ 分 後',24,white,1)
        return a
    raise KeyError(g)

