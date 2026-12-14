from stage import *
@cache
def foe(k,w):
    return scale(enemy(k),w,None,AA)
def battle(c,t,u,T):
    z=c.fx;boss=c.stage=='last'
    a=plate(3 if boss else 1 if c.stage=='waste' else 0).copy()
    if z in ('result','won','out'):a=tint(a,'#08021d',.29)
    if z=='result':
        reward(a,t)
        return a
    x=240;y=73 if boss else 92
    y+=int(3*sin(T*3.45))
    k='v' if boss else 'L'
    w=114 if boss else 96
    if z=='spawn':w=round(w*(.2+.8*smooth(t/.45)))
    if z=='exit':x+=round(353*smooth((t-.58)/1.5));y-=int(abs(sin(t*11))*10)
    if z in ('three','anger'):x+=int(sin(70*t)*10*max(0,1-1.3*t))
    if z=='charge':w+=int(25*max(0,sin(t*pi)))
    if z not in ('won','out'):
        if boss:oval(a,x,138,59,6,'#1f102a')
        else:
            v=layer((110,24));oval(v,55,12,48,8,'#26193699');put(a,v,x,128,True)
        if z!='three' or t>.42 or int(t*14)%2:put(a,foe(k,w),x,y,True)
    if z=='command':
        command(a,t)
        return a
    if z=='slash':
        q=clamp((t-.55)*2.2)
        if 0<q<1:
            line(a,[(130+186*q,13+120*q),(186+174*q,57+150*q)],'#004a9d',12)
            line(a,[(130+186*q,13+120*q),(186+174*q,57+150*q)],'#ebfefc',6)
            sparks(a,240,83,t,white,80)
    if z=='three':floating(a,243,78,'3',t,white,33)
    if z in ('vitamin','skin','comfort'):
        for j in range(12):
            q=(t*.8+j*.331)%1
            r=q*190 if z=='vitamin' else (1-q)*133
            dx=240+cos(j*2.39)*r;dy=88+sin(j*2.39)*r*.57
            star(a,dx,dy,4*sin(q*pi),gold)
            if z=='vitamin' and j%3==0:mid(a,dx+8,dy,'C',14,gold)
        if z!='vitamin':
            b=portrait('t').resize((75,75),AA)
            put(a,tint(b,'#ffebc7',.1+.18*abs(sin(3*t))),66,76,True)
            for j in range(6):star(a,66+36*cos(j),76+36*sin(j),int(6*sin(5*t+j)),gold)
    if z in ('toss','fall','dig'):
        if z=='toss':
            q=smooth(u);y=179-137*q-48*sin(pi*q);x=35+109*q
        else:
            x=144;y=42+round(85*smooth(t/.35)) if z=='fall' else 127
        b=scale(portrait('b'),59,36,AA).rotate(360*u if z=='toss' else -6,expand=True)
        put(a,b,x,y,True)
        if z=='fall' and .3<t<.61:sparks(a,144,124,t,gold,23)
        if z=='dig':digger(a,533-round(225*smooth(u)),132,t)
    if z=='dust':dust(a,min(1,u*1.8))
    if z=='phone':
        ui(a,14,13,147,39)
        text(a,29,25,'銀行',14,gold);text(a,72,25,'・'*(1+int(t*3)%4),14)
    if z=='mental':
        a=shake(a,t,5*max(0,1-t*1.4))
        put(a,scale(portrait('k'),95,95,AA),352,18)
        floating(a,399,105,'999',t,'#ff705e')
    if z=='warm':
        a=tint(a,'#ff7520',.19*abs(sin(t*3)))
        for i in range(6):
            p=[(210+12*i+int(3*sin(.22*q-8*t+i)),71-q) for q in range(33)]
            line(a,p,'#ffd79c',2)
    if z=='power':
        a=tint(a,'#a20716',.25);rays(a,t)
        put(a,scale(portrait('r'),148,132,AA),240,73,True)
    if z=='special':
        a=tint(a,'#10021d',.68);rays(a,t)
        mid(a,240,126,'水道料金未納',52,gold,1,'#610c1c',4)
        return shake(a,t,round(5*(1-u)**3))
    if z=='tapoff':
        for j in range(8):
            q=clamp(t*1.4-.07*j);oval(a,209+j*9,88+q*q*228,2,5,'#7be8ff')
        line(a,[(192,23),(289,125)],'#cb1739',7);line(a,[(289,23),(192,125)],'#cb1739',7)
    if z=='dry':
        put(a,scale(portrait('b'),115-63*smooth(u),89-81*smooth(u),AA),115,93,True)
        for j in range(9):star(a,80+j*9,95-75*((t*.6+j*.23)%1),3,'#fff5d8')
    if z=='tax':
        q=smooth(u*1.95);ui(a,290,20,174,97)
        text(a,305,32,'固定資産税',15,white)
        for i in range(7):
            h=round(q*((i+1)**1.85)*1.25)
            box(a,308+i*19,105-h,14,h,'#e96344',gold)
    if z=='stamp':
        rim(a,47,18,101,116,'#fbf2d0',white,'#897d77')
        mid(a,97,38,'保証契約書',14,ink,1,None)
        for i in range(7):box(a,59,57+i*8,77,1,'#958584')
        if t>1.15:
            oval(a,120,105,22,22,'#fff3d8','#cd1d26');oval(a,120,105,20,20,None,'#cd1d26')
            mid(a,120,105,'黒',23,'#bf1223',1,None)
    if z=='rage':a=lightning(a,t,u)
    if c.actor=='-':party(a,z,t,u)
    return a

