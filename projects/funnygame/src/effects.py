from art import *
def shake(a,t,d=4):
    n=max(0,round(d));r=random.Random(int(t*30.001))
    return ImageChops.offset(a,r.randint(-n,n),r.randint(-n,n))
def exclaim(a,x,y,s='!'):
    oval(a,x,y,10,10,white,ink)
    poly(a,[(x-4,y+7),(x,y+14),(x+3,y+8)],white)
    mid(a,x,y,s,15,'#c32d25',0,None)
def sparks(a,x,y,t,clr=gold,rad=88):
    for j in range(32):
        angle=j*2.4;t1=(t+j*.043)%1
        star(a,x+rad*t1*cos(angle),y+rad*t1*sin(angle),round(4*sin(pi*t1)),clr)
def dust(a,u,y=129):
    rng=random.Random(101)
    b=layer()
    for j in range(95):
        x=rng.randrange(480);q=clamp(u+rng.uniform(-.15,.1))
        oval(b,x+q*40,y+rng.randrange(-36,26)-q*65,round(16*q+5),round(18*q+8),(217,197,169,int(230*(1-q))))
    put(a,b,0,0)
def blast(a,u,x=240,y=120):
    rng=random.Random(729)
    a=shake(a,u,10*(1-u))
    for j in range(110):
        ang=j*2.4;r=rng.uniform(120,440)*u
        p=x+r*cos(ang);q=y+r*sin(ang)
        line(a,[(p,q),(p-10*cos(ang),q-10*sin(ang))],rng.choice([gold,white,'#f98723']),int(1+(1-u)*3))
    for j in range(32):
        k=clamp(u*1.3-rng.uniform(0,.3));v=x+rng.uniform(-162,162)*k;w=y+rng.uniform(-130,50)*k
        R=rng.uniform(25,72)*sin(k*pi)
        for rad,c in [(1,'#b5311b'),(.84,'#ee6213'),(.67,'#ff9826'),(.5,'#ffe452'),(.33,white)]:
            oval(a,v,w,R*rad,R*rad,c)
    return tint(a,white,max(1-4*u,smooth((u-.59)*2.42)))
def lightning(a,t,u):
    rng=random.Random(round(t*14));a=shake(a,t,6*(1-u))
    if u<.47:
        for x in [70,270,390]:
            p=[(x,0)]
            for j in range(13):p.append((p[-1][0]+rng.randrange(-23,23),22*(j+1)))
            for w,c in [(6,'#8c7aff'),(3,'#aeeaff'),(1,white)]:line(a,p,c,w)
    return tint(a,white,max(1-2.1*u,.56-abs(.41-u)*6))
def transition(a,t,u):
    if u<.44:a=zoom(a,1+u*1.44)
    w,h=24,15
    for j in range(18):
        for i in range(20):
            d=math.hypot(i-9.5,j-8.5)
            n=round(w*clamp((u-.12-d*.037)*3.4))
            if n:box(a,i*w+(w-n)//2,j*h,n,h,'#040316')
    return tint(a,white,max(0,.62-abs(u-.09)*6))
def floating(a,x,y,s,t,c=white,sz=30):
    if t>1.92:return
    dy=int(abs(sin(t*6.4))*37*math.exp(-1.7*t))
    mid(a,x,y-dy,s,sz,c,0,ink,2)
def rays(a,t,x=240,y=120):
    r=random.Random(round(t*12))
    for j in range(48):
        w=r.random()*.023;ang=r.random()*6.283
        q=r.randrange(75,216)
        pts=[(x+cos(ang+v)*rad,y+sin(ang+v)*rad) for v,rad in [(0,q),(-w,310),(w,310)]]
        poly(a,pts,r.choice([gold,'#ef632e',white]))
def dissolve(a,u):
    return tint(a,'black',smooth(u))

