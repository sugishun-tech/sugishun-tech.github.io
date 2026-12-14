"""Maps: 24 pixel floor tiles, layered furniture and character paths."""
from art import *
def rim(a,x,y,w,h,c,bright,dark,edge=ink):
    box(a,x,y,w,h,c,edge)
    line(a,[(x+1,y+h-2),(x+1,y+1),(x+w-2,y+1)],bright)
    line(a,[(x+2,y+h-2),(x+w-2,y+h-2),(x+w-2,y+2)],dark)
def grid(im,colors,step=24):
    for j,y in enumerate(range(-4,H,step)):
        for i,x in enumerate(range(0,W,step)):
            c,h,b,s=colors
            box(im,x,y,step,step,c if (j+i)%2 else h,b)
            line(im,[(x+1,y+step-2),(x+1,y+1),(x+step-2,y+1)],s)
def plant(a,x,y):
    oval(a,x,y,15,4,'#4d4c56')
    poly(a,[(x-10,y-17),(x+10,y-17),(x+6,y),(x-6,y)],'#9c5244',ink)
    box(a,x-11,y-17,23,5,'#e99861',ink)
    for n in range(10):
        angle=(n*2.4);X=int(14*cos(angle));Y=int(12*sin(angle)-28)
        line(a,[(x,y-15),(x+X,y+Y)],'#21432f',2)
        oval(a,x+X,y+Y,5,7,'#23724c','#163b41');oval(a,x+X-1,y+Y-2,3,4,'#51ae55')
        box(a,x+X-2,y+Y-4,2,2,'#b3ea69')
def clockface(a,x,y):
    oval(a,x,y,11,11,'#f4eddd',ink);oval(a,x,y,9,9,None,'#83909a')
    line(a,[(x-4,y+2),(x,y),(x+1,y+7)],ink,2);oval(a,x,y,1,1,'#db411d')
def sign(a,x,y,w,label,c='#197579'):
    rim(a,x-w//2,y-10,w,21,c,'#f7fff0','#236068')
    mid(a,x,y,label,12)
def door(a,x,name='WC',c='#587e87'):
    rim(a,x-24,24,49,55,c,'#daffff','#27374f')
    rim(a,x-19,29,39,49,'#ced8d2',white,'#76879d')
    sign(a,x,43,30,name);box(a,x+10,58,5,4,gold,ink)
    box(a,x-23,79,47,5,'#53515e')
def shelf(a,x,y,w,rows=3):
    r=random.Random(x+y)
    rim(a,x,y,w,14*rows+6,'#424468','#d2ddeb','#4f6174')
    for i in range(rows):
        Y=y+i*14+3
        for X in range(x+4,x+w-6,6):
            c=r.choice(['#51ba97','#edd764','#ef5051','#4c81ca','#db7738','#edf4e8','#ed8cba'])
            h=r.randint(6,10);box(a,X,Y+10-h,5,h,c,'#282c44');box(a,X+1,Y+11-h,1,h-2,white)
            box(a,X+1,Y+7,3,2,r.choice([white,gold,'#7abe71']))
        box(a,x+2,Y+10,w-4,3,'#e1e3ea');box(a,x+3,Y+12,w-6,1,'#9492ac')
        for X in range(x+10,x+w-9,18):box(a,X,Y+10,7,3,'#e4b43c')
    box(a,x+1,y+rows*14+6,w-2,4,'#777989')
@cache
def shop():
    a=new();grid(a,('#d1d7d0','#e5e3ce','#a2afb6','#f6f4e3'))
    box(a,0,0,480,78,'#ffeccd')
    for y,c,h in [(0,'#242d44',4),(4,'#008b7e',8),(12,white,2),(14,'#fa9333',4),(74,'#43706b',7)]:box(a,0,y,480,h,c)
    for x in [7,74,141,208,275]:
        shelf(a,x,26,66)
        box(a,x+3,25,60,3,'#ffffff')
    door(a,409);clockface(a,362,43);plant(a,460,87)
    for y in (126,203):
        for x in [10,302,391]:shelf(a,x,y,78,2)
    for x in [100,191]:
        rim(a,x,195,87,43,'#a5a6aa',white,'#5a637a');shelf(a,x,195,87,3)
    box(a,118,128,155,6,'#6e707e')
    rim(a,116,99,159,31,'#56888c','#eeeeed','#2f4e5b')
    box(a,118,119,155,3,'#f0b84b')
    rim(a,115,96,162,20,'#e7d9bc','#fffdf1','#baa79b')
    for x in [134,220]:
        rim(a,x,85,26,25,'#c9d0c8',white,'#81849b')
        box(a,x+3,87,19,10,'#193947',ink);box(a,x+6,90,12,2,'#5eef8a')
        for i in range(4):box(a,x+4+i*5,101,3,4,'#71778b')
    sign(a,194,124,42,'レジ')
    box(a,306,236,79,32,'#428785','#125155')
    for y in range(239,266,4):box(a,309,y,73,1,'#6bb29a')
    return a
def toilet(a,x,y,king=False):
    oval(a,x,y,21,5,'#383246')
    rim(a,x-12,y-26,25,25,'#dae3f0',white,'#6e81a3')
    rim(a,x-17,y-48,35,24,'#d2e3ee',white,'#91a2bc')
    box(a,x-18,y-48,37,5,white,ink)
    oval(a,x,y-36,14,17,'#f1f0fa','#44516a');oval(a,x,y-36,11,13,'#bdcde0','#7184a4')
    oval(a,x,y-19,19,12,'#bbc7dc',ink);oval(a,x,y-23,20,9,white,'#4f6581')
    oval(a,x,y-23,15,6,'#5e87a4','#82879e');oval(a,x,y-21,13,4,'#4dcce8')
    box(a,x-8,y-23,12,1,white)
    if king:
        poly(a,[(x-16,y-60),(x-7,y-55),(x,y-65),(x+7,y-55),(x+16,y-60),(x+12,y-47),(x-12,y-47)],'#ffbe36',ink)
        box(a,x-11,y-51,23,2,gold);oval(a,x,y-53,3,3,'#ea2154',ink)
        poly(a,[(x-5,y-11),(x+5,y-11),(x+3,y-7),(x+5,y-3),(x,y+1),(x-5,y-3)],'#af163b',ink)
@cache
def bathroom(house):
    a=new('#141320')
    b=new();grid(b,('#e6c190','#efcf9d','#b68064','#ffeda3') if house else ('#a2c2d9','#86b6ce','#5884a9','#c6e9e8'))
    for y in range(0,74,12):
        for x in range(0,480,24):box(b,x,y,24,12,'#faefe1' if house else '#dcecf0','#aaabbe')
    box(b,0,56,480,6,'#d28161' if house else '#3e7caa');box(b,0,72,480,6,'#34415e')
    for x in [83,386]:
        rim(b,x,0,11,203,'#9794a0',white,'#434153')
    for x in [127,295]:
        rim(b,x,8,60,38,'#7cb6de',white,'#656080')
        poly(b,[(x+7,42),(x+26,11),(x+39,11),(x+19,42)],'#cbf8ff')
        box(b,x+28,9,4,36,'#535b70')
    rim(b,107,72,65,34,'#dcdbd5',white,'#8282a1')
    oval(b,139,87,24,10,'#83a4b9',ink);oval(b,139,89,20,8,white)
    rim(b,136,68,7,17,'#8fa4bc',white,'#4c4f69')
    rim(b,293,72,21,20,white,'#e6eee8','#717790');box(b,296,86,14,9,'#f2f0df')
    plant(b,356,121)
    for x in range(105,380,68):
        rim(b,x,183,59,7,'#504561',white,'#252036')
    if house:
        box(b,94,172,292,18,'#7d4234');box(b,95,173,290,4,'#efbc66')
    put(a,b.crop((83,0,397,204)),83,0)
    return a
def console(a,x,y,w):
    rim(a,x,y,w,48,'#3c446d','#999ac6','#1d1b3d')
    rim(a,x+4,y+4,w-8,26,'#0b2439','#3d5a70','#271f41')
    for i in range(5):box(a,x+11,y+9+i*3,random.Random(i+x).randint(8,w-23),1,'#45efc6')
    for i in range((w-10)//9):rim(a,x+6+i*9,y+35,7,6,['#df4165','#61c7eb','#fcd85d'][i%3],white,'#3b3d72')
@cache
def lab(team):
    a=new();grid(a,('#334166','#383f60','#202038','#51618b'))
    for x in range(0,480,48):
        rim(a,x,0,48,62,'#38395e','#676994','#1e1e40')
        for j in range(3):box(a,x+6,8+j*4,36,2,'#1e2340')
        box(a,x+15,48,19,3,'#51c8d8')
    for x in [8,367]:
        console(a,x,9,105)
        for y in [70,125,180]:console(a,x+12,y,78)
    for x in [117,341]:
        for y in range(0,270,32):
            rim(a,x,y,21,32,'#52618b','#929bbc','#252a56')
            box(a,x+7,y+2,6,25,'#36cede');box(a,x+8,y+2,2,25,'#b9fffc')
    rim(a,145,0,190,51,'#0c2440','#8c9ebe','#29284c')
    for x in range(155,328,9):box(a,x,4,1,42,'#174665')
    for y in range(6,46,7):box(a,150,y,180,1,'#174665')
    if team:
        mid(a,240,21,'小 便 ジ ャ ー ズ',18,'#9dfbfe')
        mid(a,240,39,'S T A N D   B Y',8,'#65ace6')
    else:
        for i in range(5):oval(a,240,25,54-i*7,19-i*3,None,'#4488a9')
        mid(a,240,22,'国際小便研究機構',16,'#befaff')
        mid(a,240,40,'B 4 8 0 0   K M',8,'#81e3da')
    if team:
        for x in [132,348]:
            for y in range(65,162,24):rim(a,x-9,y,18,22,'#374265','#6576a4','#111c34')
        for x in [161,213,274,325]:
            oval(a,x,113,24,10,'#171529','#939ec7');oval(a,x,111,20,7,'#546381','#29cdd0')
    else:
        for j in range(4):oval(a,240,137-j*2,69,22,'#33385e','#94a0b7')
        oval(a,240,130,59,18,None,'#50dcf6')
    for x in [8,365]:console(a,x,225,107)
    return a
@cache
def summit():
    a=new();grid(a,('#823455','#98384d','#682440','#b34d4c'))
    for x in range(0,W,24):
        rim(a,x,0,24,63,'#79513b','#c58a56','#543436')
    for j,x in enumerate([15,54,93,132,312,351,390,429]):
        box(a,x,1,33,44,white,ink)
        color=['#dd2432','#1e53a5','#278951','#21355f'][j%4]
        if j==0:oval(a,x+16,22,8,8,'#bd1534')
        elif j%2:box(a,x+1,2,10,42,color);box(a,x+22,2,10,42,'#cf3d36')
        else:box(a,x+1,2,31,14,color);box(a,x+1,29,31,15,'#d59833')
        box(a,x-2,0,37,4,'#ffc46b',ink)
    rim(a,176,0,128,58,'#153962','#8ebedd','#27324e')
    for w in [7,15,23]:oval(a,240,26,w,21,None,'#f6d279')
    box(a,217,25,47,1,gold);box(a,220,15,41,1,gold);box(a,220,35,41,1,gold)
    for i in range(3):
        rim(a,150-i*10,61+i*10,180+i*20,12,'#b88358','#ffd280','#55303a')
    person(a,'a',240,72)
    rim(a,204,58,72,30,'#89462e','#ffbb65','#3b1c2d')
    mid(a,240,72,'議 長',12,gold)
    for y in [111,157,203,249]:
        for x in [16,64,112,160,272,320,368,416]:
            person(a,'s',x+22,y+6)
            rim(a,x,y-5,47,21,'#89513c','#f0b460','#572f35')
            box(a,x+11,y-3,22,7,white,'#715048');box(a,x+14,y,14,1,'#565269')
    return a
@cache
def desk(bare):
    a=new();grid(a,('#ccc9b2','#d6d6c5','#b5b5ab','#e8e8d8'))
    for x in range(0,480,48):rim(a,x,0,48,58,'#bbccbd','#e1edde','#8fa39f')
    for x in [20,375]:shelf(a,x,6,85)
    clockface(a,125,28);door(a,330,'奥')
    sign(a,220,18,132,'市民課　総合窓口','#305380')
    rim(a,181,33,77,25,ink,'#7b7c8a','#39394a');mid(a,220,45,'２ 番',15,'#ff8050')
    for x in [75,152,283]:console(a,x,57,56)
    person(a,'l',228,92)
    if not bare:
        for x in [25,114,203,292,381]:
            rim(a,x,85,89,31,'#909391','#d2d1b6','#565669');rim(a,x-1,81,91,17,'#e1d9b5','#fffcda','#767180')
            box(a,x+15,83,19,10,white,'#96927f')
            sign(a,x+56,89,24,str(1+x//89),'#248669')
        rim(a,270,92,25,39,'#ecac68','#ffe7b5','#b34745');box(a,274,101,17,5,ink);box(a,279,104,8,8,white)
    plant(a,44,147);plant(a,432,147)
    for y in [177,222]:
        for x in [32,126,296,390]:
            for i in range(3):rim(a,x+i*26,y,26,31,'#43718c','#94bcba','#21445d')
    return a
@cache
def home():
    a=new();grid(a,('#dcb977','#d4b16e','#c7a963','#e9ca7a'),32)
    for y in range(64,270,3):box(a,0,y,480,1,'#e7c780')
    for x in range(0,480,96):box(a,x,0,5,270,'#4c7553')
    for x in range(0,480,48):
        rim(a,x,0,48,61,'#ecc393','#ffe7af','#916044')
    for x in [130,206]:
        rim(a,x,4,76,50,'#98daed','#fffade','#74482c')
        for j in range(4):box(a,x+1,13+j*11,74,2,'#bd8556')
        for j in range(3):box(a,x+18+j*19,5,2,48,'#bd8855')
    shelf(a,18,22,86,4);plant(a,105,106);door(a,395,'廊下','#9e663e')
    rim(a,167,81,65,85,'#f5f0d4',white,'#bc867b')
    rim(a,178,85,42,20,'#cfe2e7',white,'#8bafbf')
    rim(a,171,112,58,49,'#5389bf','#84c9e7','#39538b')
    for j in range(5):box(a,173,118+j*9,54,2,'#ade2e4')
    rim(a,295,171,112,44,'#b8794b','#ffd48a','#643934')
    shelf(a,19,170,80);plant(a,445,102)
    return a
@cache
def park():
    a=new('#88c948');rng=random.Random(34)
    for j in range(2800):
        x=rng.randrange(480);y=rng.randrange(270)
        box(a,x,y,3,2,rng.choice(['#599946','#abd955','#74b948']))
    for y in [110,188]:
        box(a,0,y,480,52,'#dba95c');box(a,0,y+3,480,46,'#f4d085')
    box(a,310,61,50,209,'#edc377')
    for j in range(300):
        box(a,rng.randrange(480),rng.randrange(113,158),3,1,'#dfac67')
    for y in [27,74,232,282]:
        for x in range(0,510,43):
            if 263<x<407 and y<150:continue
            oval(a,x,y,27,9,'#33753e')
            rim(a,x-6,y-36,13,36,'#935231','#cd8d4c','#643141')
            for i,j in [(-12,-29),(10,-31),(0,-43)]:
                for h,c in enumerate(['#1a5047','#248451','#4faa42','#9dce53']):
                    oval(a,x+i,y+j-h*3,17-h*2,16-h*2,c)
    rim(a,273,15,121,77,'#bcbab2','#fcf2d9','#867e73')
    for x in [289,344]:
        rim(a,x,41,33,51,'#354658','#647886','#17273a')
        box(a,x+3,43,26,3,'#0d2033')
    rim(a,264,9,140,16,'#4e7774','#bcecad','#255665')
    sign(a,333,32,80,'公衆便所')
    return a

