from art import *
from maps import rim
@cache
def galaxy():
    rng=np.random.default_rng(152)
    y,x=np.mgrid[0:H,0:W]
    field=0
    for d,w in [(64,1),(32,.6),(16,.32),(8,.19),(3,.15)]:
        field+=w*np.array(Image.fromarray(rng.standard_normal((H//d,W//d)).astype('float32')).resize(size,Image.Resampling.BICUBIC))
    river=np.exp(-((y+.46*x-230+field*28)/84)**2)
    a=np.stack([6+22*river+20*np.clip(field,0,2)*river,6+18*river+10*np.clip(-field,0,2),23+67*river+30*abs(field)*river],-1)
    b=Image.fromarray(a.astype('uint8'))
    for i in range(900):
        box(b,int(rng.integers(W)),int(rng.integers(H)),1,1,rng.choice(['#979fec','#6772a6','#88aaee',white,'#e5c1ce']))
    return b
def sky(t):
    a=galaxy().copy()
    for i in range(32):
        x=(197*i+33)%480;y=(143*i+71)%270;star(a,x,y,int(3.3*sin(i*8+t*3.8)),white)
    return a
@cache
def emblem():
    a=layer((460,84));s='小便ジャーズ'
    f=font(62,1)
    mask=Image.new('L',a.size)
    ImageDraw.Draw(mask).text((230,37),s,anchor='mm',font=f,fill=255)
    edge=mask.filter(ImageFilter.MaxFilter(9));ring=mask.filter(ImageFilter.MaxFilter(5))
    for y in range(7,-1,-1):
        a.paste('#190b29',(y//2,y,460+y//2,84+y),edge)
        a.paste('#a21224' if y else '#fa4424',(y//2,y,460+y//2,84+y),ring)
    b=new('#ffffff',a.size)
    for j,(a1,a2,k,v) in enumerate([(0,22,'#ffe57b','#fffce6'),(22,39,'#ffffff','#fcd65a'),(39,47,'#df620c','#ffbc1c'),(47,71,'#ffbc1c','#ffffbe')]):
        put(b,gradient(460,a2-a1,k,v),0,a1)
    a.paste(b,(0,0),mask)
    return a
def title(t):
    a=sky(t)
    put(a,goldwc(round(t*11)+45),240,64+3*sin(t*2),True)
    for j in range(11):
        ang=j*3+t*.53;star(a,240+66*cos(ang),71+60*sin(ang),5*sin(3*t+j*2))
    if t>.78:
        z=1+1.32*(1-smooth((t-.78)/.49))
        put(a,scale(emblem(),460*z),240,131,True)
    if t>1.27:
        for i in range(7):star(a,80+i*51,110+i%3*14,7*sin(t*4+i*1.3))
    if t>1.91:mid(a,240,175,'尿意は、国境を越える。',16,white,1,ink,2)
    if t>3.1:
        ui(a,156,196,168,66)
        j=int(5.7<=t<6.64)
        box(a,167,206+23*j,146,22,'#485eb9','#9aafe3')
        for i,s in enumerate(['はじめから','もらしてから']):text(a,195,209+i*23,s,15)
        if t<7.55 or int(t*12)%2:pointer(a,175+int(1.7*sin(t*7)),216+j*23)
    return tint(a,'black',max(1-t*2,(t-7.68)/.74))
@cache
def terrain(ice=True):
    w,h=480,240
    a=gradient(w,h,'#23437a','#3869a1')
    shape=Image.new('L',(w,h))
    for p in [
    [(-168,65),(-152,71),(-136,68),(-120,73),(-98,69),(-81,73),(-78,62),(-98,60),(-85,53),(-66,60),(-55,51),(-71,45),(-79,34),(-81,24),(-87,30),(-96,27),(-98,19),(-89,20),(-84,11),(-79,8),(-85,9),(-106,20),(-120,36),(-124,49),(-133,55),(-145,60),(-161,57)],
    [(-80,9),(-70,12),(-53,6),(-50,1),(-35,-6),(-41,-20),(-54,-29),(-59,-39),(-67,-49),(-65,-55),(-75,-50),(-72,-29),(-76,-16),(-82,-7)],
    [(-73,81),(-46,84),(-15,78),(-22,67),(-44,59),(-56,67)],
    [(-17,14),(-15,25),(-4,36),(12,37),(25,32),(33,32),(43,12),(51,11),(44,1),(39,-8),(40,-16),(34,-22),(28,-33),(18,-35),(11,-18),(13,-6),(9,3),(-2,5),(-11,5)],
    [(-9,36),(-1,44),(-5,49),(8,55),(7,58),(3,62),(22,71),(34,70),(41,65),(66,68),(71,73),(99,77),(112,73),(123,73),(145,70),(165,69),(180,65),(171,60),(161,60),(156,50),(156,59),(139,54),(140,45),(127,39),(129,35),(122,37),(121,26),(108,19),(106,10),(99,17),(103,2),(97,9),(93,22),(88,22),(78,7),(72,19),(64,25),(54,26),(57,20),(45,13),(35,32),(26,40),(24,36),(18,43),(16,37),(8,44),(3,42),(0,37)],
    [(-8,50),(-5,59),(1,52)],[(130,31),(142,41),(144,45),(141,36)],[(113,-23),(125,-16),(130,-11),(138,-16),(144,-11),(154,-26),(147,-39),(132,-32),(115,-35)],[(47,-14),(50,-17),(46,-26),(43,-22)],[(166,-48),(175,-37),(179,-38),(173,-45)],[(98,4),(106,-5),(118,-7),(112,-9),(102,-6)],[(108,2),(117,7),(120,-3),(113,-4)],[(130,-2),(144,-4),(152,-11),(139,-8)]]:
        poly(shape,[(round((x+180)*4/3),round((90-y)*4/3)) for x,y in p],255)
    if ice:poly(shape,[(0,215),(53,219),(117,221),(148,203),(155,214),(197,218),(253,214),(298,216),(323,208),(370,212),(421,215),(454,222),(480,218),(480,240),(0,240)],255)
    noise=np.random.default_rng(58);yy,xx=np.mgrid[0:240,0:480]
    r=lambda n:np.asarray(Image.fromarray(noise.normal(size=(240//n,480//n)).astype('float32')).resize((480,240),Image.Resampling.BICUBIC))
    land=np.array(shape)[(yy+r(3)*1.05).astype(int).clip(0,239),(xx+r(3)*1.35).astype(int).clip(0,479)]>10
    b=np.array(a).astype(float)
    mat=r(12)*.65+r(4)*.5+r(2)*.3
    dry=(np.abs(np.abs(yy-120)-31)<15+mat*9)&(xx>215)
    cold=(np.abs(yy-120)+mat*4>89)|((xx<220)&(yy<33))
    b[land]=[86,159,85];b[land&dry]=[203,176,95];b[land&cold]=[211,235,247]
    b+=((land*13+5)*mat)[:,:,None]
    return Image.fromarray(b.clip(0,255).astype('uint8'))
def world(t):
    a=new('#0b1228');m=terrain(t<1.65)
    put(a,m,0,15)
    for x in range(0,480,40):box(a,x,15,1,240,'#93c7d6')
    for y in range(15,256,40):box(a,0,y,480,1,'#6694b6')
    for x in range(0,480,10):box(a,x,255,1,6 if x%40==0 else 3,'#6993bb')
    text(a,6,2,'WORLD    /    01',10,'#87e9f4');text(a,420,2,'南極大陸',10)
    if t<1.65:
        if int(t*6)%2:box(a,1,222,478,32,None,'#f7f494')
    else:
        r=random.Random(41)
        for i in range(100):
            j=t-1.65-r.random()*.43;x=r.randrange(480)
            if 0<j<1.65:
                y=239-r.uniform(40,180)*j+100*j*j
                star(a,x,y,round((1.65-j)*r.random()*3),white)
        a=tint(a,white,1-(t-1.65)*2.1)
    return a
@cache
def globe_texture():
    a=np.array(terrain(False)).astype(float);rng=np.random.default_rng(836)
    for i in range(300):
        x=rng.integers(480);y=rng.integers(240)
        for j in range(rng.integers(6,42)):
            x+=1;y+=int(1.7*cos(j/8+i))
            if rng.random()<.65:a[y%240:y%240+2,x%480:x%480+3]=[210,227,253]
    return a
def globe(t,w):
    y,x=np.mgrid[-w:w+1,-w:w+1]/w;rr=x*x+y*y
    z=np.sqrt(np.clip(1-rr,0,1))
    u=((np.arctan2(x,z)/(2*pi)+.68+t*.058)*480).astype(int)%480
    v=((np.arcsin(y)/pi+.5)*239).astype(int)
    tx=globe_texture()[v,u]
    shades=(np.clip(-.57*x-.43*y+.72*z,.0,1)*1.1+.17)[...,None]
    b=tx*shades+np.clip((rr-.8)*5,0,1)[...,None]*[42,102,171]
    a=Image.fromarray(b.clip(0,255).astype('uint8'))
    a.putalpha(Image.fromarray((255*(rr<=1)).astype('uint8')));return a
def space(t):
    a=sky(t);q=smooth((t-4.76)/6.4)
    w=round(88*(1-q)**1.36)
    cx=156+round(q*84);cy=134
    if w>0:
        for i in range(5):oval(a,cx,cy,w+7-i,w+7-i,None,['#24295a','#293163','#345080','#3074b4','#5599cd'][i])
        put(a,globe(t,w),cx,cy,True)
    if t>4.8:
        for i in range(76):
            theta=i*9+t*4;r=(w+57*((i*.31-t*.8)%1))*(1-smooth((t-10.4)/.9))
            line(a,[(cx+r*cos(theta),cy+r*sin(theta)),(cx+(r+3)*cos(theta-.15),cy+(r+3)*sin(theta-.15))],['#68bfff','#c2fbff','#46a0d5'][i%3],2)
        star(a,cx,cy,int(13*max(0,1-abs(t-11.02)*3)))
    if 1<t<6.45:
        x=376+int(221*(1-smooth((t-1)/.68))+236*smooth((t-5.3)/1.08))
        rim(a,x-25,59,51,146,'#586077','#dcedff','#352c47')
        rim(a,x-9,77,19,107,ink,'#0b0c18','#9999c8')
        for yy in [65,192]:
            for xx in [x-17,x+17]:oval(a,xx,yy,3,3,'#bcbed3',ink)
        for yy in range(83,186,11):box(a,x+12,yy,7,2,white)
        y=80+int(98*smooth((t-4)/.57))
        for c,m in [(ink,14),('#cccde4',10),('#ffffff',3)]:line(a,[(x,131),(x-39,y)],c,m)
        oval(a,x-39,y,17,17,'#960f33',ink);oval(a,x-42,y-3,13,13,'#e42b35');oval(a,x-46,y-7,5,5,'#ffbd94')
        if t>2.1:
            put(a,scale(enemy('v'),70,76,AA),x-84,y-22-int(90*(1-smooth((t-2.1)/.65))),True)
    return tint(a,'black',smooth((t-11.4)/.7))

