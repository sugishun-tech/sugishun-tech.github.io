// Additive two-emulsion film. Coordinates are at 1920 x 1080 reference scale.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
#include <cstring>
using namespace std;
constexpr float pi=3.14159265f;
struct P{
 float x,y;
 P operator+(P a)const{return{x+a.x,y+a.y};}
 P operator-(P a)const{return{x-a.x,y-a.y};}
 P operator*(float a)const{return{x*a,y*a};}
};
static int W,H;
static float scale;
static vector<unsigned> film,colors;
static vector<unsigned char> bg;
static float sn(float t){return sinf(t);}
static float cs(float t){return cosf(t);}
static P polar(float a){return {cs(a),sn(a)};}
static float sq(float a){return a*a;}
static float sat(float a){return clamp(a,0.f,1.f);}
static float ease(float a){a=sat(a);return a*a*(3-2*a);}
static P mix(P a,P b,float t){return a+(b-a)*t;}
static float hash1(unsigned a){a^=a>>16;a*=0x7feb352d;a^=a>>15;a*=0x846ca68b;a^=a>>16;return (a&65535)/65535.f;}
static int ink(float pow,float cold){
 int k=max(0,int(pow*256+.5f)),b=int(k*sat(cold)+.5f);
 return (k-b)+(b<<16);
}
// Two 16-bit channels. Each exposure increment has 8 bits of subpixel coverage.
static inline void paint(unsigned &p,unsigned c){
 unsigned old=p;
 unsigned v=(old&0x7fff7fff)+c;
 unsigned u=v&0x80008000;
 p=v| (u-(u>>15));
}
static inline void line(P a,P b,int c){
 a=a*scale;b=b*scale;
 float dx=b.x-a.x,dy=b.y-a.y;
 bool steep=fabsf(dy)>fabsf(dx);
 if(steep){swap(a.x,a.y);swap(b.x,b.y);}
 if(a.x>b.x)swap(a,b);
 float d=b.x-a.x;
 if(d<.00001f)return;
 int m=steep?H:W,n=steep?W:H;
 if(b.x<=0||a.x>=m-1)return;
 int l=max(0,(int)ceilf(a.x)),h=min(m-1,(int)ceilf(b.x));
 if(l>=h)return;
 float grad=(b.y-a.y)/d;
 int incr=int(grad*65536),y=int((a.y+grad*(l-a.x))*65536);
 int stride=steep?1:W;
 for(int x=l;x<h;++x,y+=incr){
    int v=y>>16;
    if(unsigned(v)>=unsigned(n-1))continue;
    auto p=film.data()+(steep?x*W+v:v*W+x);
    unsigned e=(y>>8)&255; unsigned q=(((c&65535)*e)>>8)|((((c>>16)*e)>>8)<<16);
    paint(*p,c-q);
    paint(p[stride],q);
 }
}
static void dot(P p,float r,float amp,float cold,bool glow=true){
 p=p*scale;
 r=max(.88f,r*scale);
 float R=glow?4*r:r,r2=1/(r*r);
 int xl=max(0,int(p.x-R)),xh=min(W-1,int(p.x+R));
 for(int y=max(0,int(p.y-R));y<=min(H-1,int(p.y+R));++y){
  float dy=sq(y-p.y);
  for(int x=xl;x<=xh;++x){
    float a=(dy+sq(x-p.x))*r2;
    if(a>16)continue;
    float v=(max(0.f,1-a)+ (glow?.23f/(1.f+a):0.f))*amp;
    int t=int(v*32),b=int(t*cold);
    paint(film[y*W+x],(t-b)+(b<<16));
  }
 }
}
static P screen(P p){return {960+649*p.x,482+293*p.y};}
static void curve(P a,P b,float lift,int c,int steps=32){
 P p=a;
 for(int i=1;i<=steps;i++){
    float u=float(i)/steps;
    P q=mix(a,b,u);q.y-=4*u*(1-u)*lift;
    line(p,q,c);p=q;
 }
}
extern "C" void setup(int w,int h){
 W=w;H=h;scale=w/1920.f;
 film.resize(w*h);colors.resize(65536);bg.resize(w*h);
 for(int j=0;j<h;j++)for(int i=0;i<w;i++){
    float x=(i-w*.5f)/w,y=(j-h*.455f)/h;
    bg[j*w+i]=int(1+6.0f*expf(-10*x*x-8*y*y)+1.4f*hash1(j*w+i));
 }
}
extern "C" void palette(float *c){
 for(int a=0;a<256;a++)for(int b=0;b<256;b++){
  float rgb[3];
  for(int k=0;k<3;k++){
    float z=(a*c[k]+b*c[3+k])/255.f;
    rgb[k]=234*(1-expf(-z*.107f));
  }
  float R=rgb[0],G=rgb[1],B=rgb[2],v=.2126f*R+.7152f*G+.0722f*B;
  int Y=min(203,int(.859f*v)),U=129+int(.473f*(B-v)),V=126+int(.558f*(R-v));
  colors[a*256+b]=Y+(U<<8)+(V<<20);
 }
}
extern "C" void beginframe(){
 memset(film.data(),0,W*H*4);
}
extern "C" void develop(unsigned char* out){
 unsigned char *u=out+W*H,*v=u+W*H/4;
 for(int i=0;i<H;i+=2){
  for(int j=i*W;j<(i+1)*W;j+=2){
   auto lut=[](unsigned k){
    return colors[((k<<1)&0xff00)|((k>>23)&255)];
   };
   unsigned a=lut(film[j]),b=lut(film[j+1]),c=lut(film[j+W]),d=lut(film[j+W+1]);
   out[j]=18+bg[j]+(a&255);out[j+1]=18+bg[j+1]+(b&255);
   out[j+W]=18+bg[j+W]+(c&255);out[j+W+1]=18+bg[j+W+1]+(d&255);
   unsigned s=(a&~255U)+(b&~255U)+(c&~255U)+(d&~255U);
   *u++=(s>>10)&255; *v++=s>>22;
  }
 }
}
extern "C" void overlay(unsigned char* out,unsigned char* mask,int x,int y,int w,int h,float alpha,int val){
 int a=clamp(int(alpha*256+.5),0,256);
 if(!a)return;
 for(int j=max(0,-y);j<min(H-y,h);j++)for(int i=max(0,-x);i<min(W-x,w);i++){
    int z=mask[j*w+i];if(!z)continue;
    auto &b=out[(j+y)*W+i+x];
    b+=((val-b)*a*z)>>16;
 }
}
struct Item{
 float s,v,lit,life,ox,oy,aux,depth,group,mark,dup,color;
};
struct Edge{float i,j,alpha,type;};
// s is current normalized address, v the centre of the equal-key quantile.
// A filament joins the physical address to that quantile via a ruled surface.
static P form(int id,const Item &m,float u,float strand,float time,float I,float progress){
 float s=m.s,v=m.v,d=v-s,z=2*u-1,e=u*u*(3-2*u),a=s+d*e;
 float h=sn(pi*u),t=time*.59f,tt=pi*u,fold=sn(2*tt),f=strand;
 float w=f*(.095f+.055f*sn(t+3*v)),b=h*(.31f+.23f*I);
 float x,y,angle,r;
 if(id==0){
   angle=pi*(1.3f*v+.68f*u+.12f*t+.2f*s);
   r=(.52f+.34f*sn(tt+pi*a)+.12f*f);
   x=1.03f*r*cs(angle)+.46f*z;
   y=.93f*r*sn(angle)+.17f*a;
 }else if(id<=7){
   float q=t+pi*a;
   switch(id){
   case 1:x=z*(.9f+.2f*cs(q))+a*.18f;
          y=.78f*a*cs(tt)+.61f*sn(tt*2+q)*h+.17f*sn(q)*z;break;
   case 2:x=z+.27f*sn(tt*2+q)*h;
          y=.68f*a*cs(tt*2)+.48f*sn(2*tt+t)*h+.18f*sn(q);break;
   case 3:x=a+.38f*sn(tt+q)*h; y=z*.84f+.35f*fold*sn(q)+.11f*sn(q*2);break;
   case 4:x=.96f*z+.31f*a*fold;
          y=.7f*a+.44f*sn(tt*2+4*a+t)*h*cs(m.group*3);break;
   case 5:angle=q*.68f+tt*(1.7f+m.group);x=z+.26f*sn(angle);
          y=.39f*a+.68f*cs(angle)+.08f*z;break;
   case 6:x=a*cs(tt)+.45f*sn(tt+q)*h;y=.8f*z+.37f*sn(tt*2+q)*h;break;
   default:x=.92f*a+.35f*cs(q)*fold;
          y=z*.66f+.62f*sn(tt*1.5f+q)*h+.25f*z*cs(q);
   }
 }else if(id<=13){
   float q=pi*a+t;
   if(id==8){x=.9f*z+.32f*sn(q)*h;y=.8f*a-.54f*h*cs(q)*z+.15f*sn(q);}
   else if(id==9){
     angle=pi*(a*.91f+u*(1.18f+fabsf(d))+.2f*t);r=.75f+.24f*cs(q+tt*2);
     x=r*cs(angle)+z*.23f;y=r*sn(angle);
   }else if(id<=11){
     x=.94f*a+.35f*h*sn(q+(id==11?4:2)*tt);
     y=z*(.63f+.32f*cs(q))+.41f*h*sn(2*tt+q+(id==11?1.5f:0));
   }else{
     x=(1-e)*s+e*m.ox+.21f*fold*cs(t+a*4);
     y=(1-e)*(-.8f+.22f*sn(4*s+t))+m.oy*e+.48f*h*sn(q);
   }
 }else if(id<=18||id==48||id==49){
   float dep=m.depth;
   float sh= (id==15?3.f:id==16?1.5f:id==48?4.f:2.f);
   float q=(a+1)*sh*pi*.5f+t*.5f+dep*.63f;
   x=.94f*a*(1-.32f*h)+.41f*sn(tt+q)*h+.17f*z*cs(q);
   y=z*(.72f+.23f*cs(q))+.44f*sn(q+tt*(1+id%3))*h+.11f*sn(3*v+t);
   if(id==17||id==49){swap(x,y);x*=1.11f;y*=.92f;}
   if(id==18 && m.aux>0){x=x*(1-u)+m.ox*u;y=y*(1-u)+m.oy*u;}
 }else if(id<=25){
   float q=(v+1)*pi*.91f+t*.54f;
   float m1=id==21?.46f:id==22?.36f:.26f;
   x=(1-e)*m.ox+e*(1.08f*v)+m1*h*cs(q+tt*(1+(id%3)));
   y=(1-e)*m.oy+e*(.83f-.31f*v*v+.105f*sn(q))+.31f*h*sn(q+tt);
 }else if(id<=34){
   float g=m.group;
   float q=pi*(a*(id==30?2:1)+g*.46f)+t*.82f;
   float radius=.37f+.16f*cs(q)+.07f*sn(tt*2+t);
   if(id==26||id==29||id==31){
      x=1.03f*a+radius*h*sn(tt*(id==31?3:1)+q);
      y=.8f*z+.33f*h*cs(q+tt)+.15f*sn(q)*z;
   }else if(id==27||id==28||id==30){
      x=.98f*z+.19f*sn(q)*fold;
      y=.68f*a+radius*sn((id-25)*tt+q)*h+.17f*z*cs(q);
   }else{
      float tilt=(id-33)*.3f;
      x=z*.9f+.28f*cs(q)*h+tilt*a;
      y=.74f*a+.43f*h*sn(q+(id-31)*tt)-.16f*cs(q)*z;
   }
 }else if(id<=43){
    float g=m.group,q=pi*(a+.25f*t);
    if(id<=36){
       angle=pi*(.9f*a+.34f*z)+.29f*t;
       r=.64f+.36f*cs(tt+(id-34)*pi*g);
       x=cs(angle)*r+.23f*z;
       y=sn(angle)*r+.1f*a;
    }else if(id==43){
       x=a+.15f*sn(tt+q)*h;y=z*.84f+.22f*cs(q)*h;
    }else{
       float l=(id-37)*.63f;
       x=(1-h)*a+h*(g*.93f+.16f*sn(q+tt+l));
       y=z*(.78f+.18f*cs(q+l))+.38f*fold*sn(l+g*3+t*.5f);
       if(id==38||id==41){swap(x,y);x*=1.09f;y*=.93f;}
       if(id==39||id==42){ x+=.21f*cs(l+tt*2+q)*h;y+=.21f*sn(q)*h;}
    }
 }else if(id<=47){
    float q=a*2.9f+t;
    if(id==45){x=(1-e)*m.ox+e*v+.2f*sn(tt+q)*h;y=(1-e)*m.oy+.84f*e-.56f*h*cs(q+tt*2);}
    else{
      x=.99f*z+.16f*fold*cs(q);
      y=.75f*a+.25f*sn(q)*fold+.29f*h*cs(tt*(id-43)+2*q);
      if(id==47)y=.73f*a*cs(tt)+.52f*sn(q+2*tt)*h;
    }
 }else{
   angle=pi*(v*.74f+u*(id==50?1.65f:2.25f)+.15f*t)+s*2;
   r=.68f+.22f*sn(3*tt+s+t)+w*2.7f;
   x=r*cs(angle)+z*.34f;
   y=r*sn(angle)+.12f*cs(3*a+t);
   if(id==52){x=a+.17f*h*sn(3*a+t);y=z*.83f+.27f*cs(tt+a*4+t)*h;}
 }
 float q=3*a+t+tt*(2+(id%4));
 float widen=(id==50||id==51?1.7f:1.f);
 x+=h*w*cs(q)*widen;
 y+=h*w*sn(q)*1.34f*widen;
 // A settled surface folds into a common ranked strand. At the next
 // entrance it opens again, now parametrized by that film's permutation.
 if(id!=0){
    float fold=ease((progress-.878f)/.122f)+1-ease(progress/.068f);
    float lineX=v+.12f*z,lineY=.04f*sn(v*7+z*2)+f*.014f;
    x+=(lineX-x)*fold;y+=(lineY-y)*fold;
 }
 return {x,y};
}
static void motes(float time,float opacity,float I){
 for(int i=1;i<1350;i++){
   float x=hash1(i*41),y=hash1(i*47),z=hash1(i*53);
   float l=sn(time*.53f+40*z),p=opacity*(.5f+.5f*l)*(.2f+.8f*z);
   P a={80+1760*x+12*I*sn(31*z+time*.17f),100+800*y-27*z*cs(time*.11f+19*y)};
   dot(a,1.1f+.5f*z,p*16,hash1(i*13),false);
 }
}
static void flare(P a,float amp,float color,float size){
 dot(a,size*3.5f,amp*6,color);
 dot(a,size*1.28f,amp*35,color);
 dot(a,size*.76f,amp*350,.5f);
}
extern "C" void draw(int id,int n,Item* items,int ne,Edge* edges,float time,float progress,float inv,float alpha,int special){
 float I=min(1.f,inv);
 motes(time,alpha,I);
 float open=(id==0?1.f:ease(progress/.068f)*ease((1-progress)/.122f));
 if(id>0)for(int i=0;i<n;i++){
    Item m=items[i];
    float gain=m.life*alpha*open;
    P p{960+477*m.mark,68};
    dot(p,4.3f+1.6f*m.lit,135*gain,m.color);
    if(m.dup>0)for(int b=0;b<7;b++)if((i+1)&(1<<b))
       dot(p+P{(b-3)*1.9f,9},1.05f,110*gain,m.color,false);
    if(m.lit>.1f)dot(p,11,5*m.lit*gain,.45f);
 }
 int M=n<10?55:(n<20?25:(n<36?13:n<=54?10:7));
 const int K=94;
 P docks[256],tips[256],mids[256];
 for(int i=0;i<n;i++){
    Item &m=items[i];
    docks[i]=screen(form(id,m,0,0,time,I,progress));
    tips[i]=screen(form(id,m,1,0,time,I,progress));
    mids[i]=screen(form(id,m,.5,0,time,I,progress));
 }
 for(int i=0;i<n;i++){
    Item &m=items[i];float warm=m.color;
    float life=m.life*alpha*(.15f+.85f*open);
    if(life<.001f)continue;
    float p=(.64f+.36f*cs(7*m.v+time*.53f))*life;
    for(int j=0;j<M;j++){
       float g=2.f*j/(M-1)-1;
       float u0=hash1(7919*i+31*j+59*id);
       float w=.23f+.77f*sq(u0);
       P prev=docks[i];
       float lum=(j==0?2.75f:w*1.8f)*(n<12?1.36f:1.79f);
       float bright=(.72f+.5f*p+.72f*m.lit);
       for(int h=1;h<=K;h++){
          float u=float(h)/K;
          P a=screen(form(id,m,u,g,time,I,progress));
          float z=sn(12*u+6*m.v+time*.81f+g);
          float intensity=life*lum*bright*(.58f+.42f*z*z);
          line(prev,a,ink(intensity,sat(warm+.14f*g+.125f*sn(5*u+2*m.s+time*.37f))));
          prev=a;
       }
    }
    // Discrete motes travel along the actual transfer to auxiliary space.
    int stars=n<15?90:22;
    for(int j=0;j<stars;j++){
       float u=hash1(529*i+41*j);
       u+=time*(.047f+.045f*hash1(131*i+29*j))+.06f*m.lit;
       u-=floorf(u);
       float r=hash1(1129*i+13*j);
       P pos=screen(form(id,m,u,(2*r-1)*1.4f,time,I,progress));
       dot(pos,.95f+1.35f*r,life*(8+38*r*r),warm,false);
    }
    if(m.aux>.001f && id!=18){
       P dest=screen(P{m.ox,m.oy});
       if(id<19||id>25)curve(mids[i],dest,30,ink(life*m.aux*2.3f,.12f));
       flare(dest,life*m.aux*.7f,.17f,2.8f);
    }
 }
 for(int e=0;e<ne;e++){
    int i=edges[e].i,j=edges[e].j,kind=edges[e].type;
    if(i<0||i>=n||j<0||j>=n)continue;
    float v=edges[e].alpha*alpha*open;
    if(v<=.001f)continue;
    P a=docks[i],b=docks[j];
    if(kind==5){line(a,b,ink(2.55f*v,.45f));continue;}
    if(kind==6){a=screen({items[i].ox,items[i].oy});b=screen({items[j].ox,items[j].oy});line(a,b,ink(4*v,.38f));continue;}
    if(kind==3||kind==4){if(id==45){a=screen({items[i].ox,items[i].oy});b=screen({items[j].ox,items[j].oy});}}
    float ht=(kind==1?-1:1)*(22+min(132.f,.24f*fabsf(b.x-a.x)+.18f*fabsf(b.y-a.y)));
    if((a.y+b.y)*.5f<260)ht=-fabsf(ht);
    if((a.y+b.y)*.5f>715)ht=fabsf(ht);
    float color=(kind==1||kind==4)?.09f:kind==2?.84f:.52f;
    for(int q=-2;q<=2;q++)curve(a,b,ht*(1+.072f*q),ink(v*(q==0?7.f:1.4f),color));
    flare(mix(a,b,.5f)+P{0,-ht},v,color,2.3f);
 }
 for(int i=0;i<n;i++){
    Item &m=items[i];float v=m.life*alpha*(.15f+.85f*open);
    if(v<.002f)continue;
    float c=m.color;
    flare(docks[i],v*(.77f+.6f*m.lit),c,(2.7f+3.2f*m.lit));
    flare(tips[i],v*.79f,c,2.65f);
    if(m.lit>.01f){
       P p=docks[i];
       for(int j=-3;j<=3;j++){
          float a=(1-.22f*abs(j))*m.lit*v;
          line(p+P{8.f*j,0},p+P{8.f*(j+1),0},ink(3*a,c));
       }
    }
    if(m.dup>0){
       // Engraved ID: six dots at an address, a separate hue shared by all ties.
       for(int b=0;b<7;b++)if((i+1)&(1<<b)){
          dot(docks[i]+P{(b-3)*3.f,11.f},1.36f,v*68,c,false);
       }
    }
 }
}
extern "C" void beads(int n,int w,float *grid,float a){
 for(int y=0;y<n;y++)for(int x=0;x<w;x++){
    float k=grid[y*w+x];
    if(k<0)continue;
    P p={369+1182.f*y/(n-1),790-575.f*x/(w-1)};
    dot(p,4.f,145*a,k);
 }
}
// Final canon. Each of the six voices has exactly the same two boundary conditions.
extern "C" void canon(Item* v,int n,float time,float t,float alpha){
 float join=ease((t-.71f)/.19f),open=ease(t/.14f)*(1-join);
 motes(time,alpha,open);
 for(int k=0;k<6;k++){
    float phi=2*pi*k/6;
    float ang=phi+.16f*time;
    float col=.5f+.49f*cs(phi+time*.19f);
    for(int i=0;i<n;i++){
       Item m=v[k*n+i];
       for(int strand=-2;strand<=2;strand++){
          P prev;
          for(int j=0;j<=94;j++){
             float u=j/94.f,z=sn(pi*u);
             float v=m.v,s=m.s,a=s+(v-s)*ease(u);
             float q=pi*a+time*.32f;
             float twist=pi*.62f*u+z*.43f*sn(v*4+time*.4f);
             float f=.014f*strand;
             float r=.32f+.29f*z+.085f*cs(q*3+twist)+f;
             P b=polar(q+twist)*(r+.38f*cs(2*pi*u)*(.65f+.24f*join));
             P p=polar(ang+u*1.43f+z*a*.54f)*(.16f+u*.72f+f*(1+z));
             p=p+polar(q+ang+twist)*(.14f+.24f*z);
             P pos=mix(b,p,open);
             pos.x*=1.08f;pos.y*=.985f;
             pos=screen(pos);
             if(j)line(prev,pos,ink(alpha*(.26f+.81f*open)*(1.26f+.66f*cs(u*10+i))*(1+.5f*m.lit),open*col+(1-open)*m.color));
             if(strand==0 && (j==0||j==94))flare(pos,alpha*(.35f+open*.67f),col,2.7f+1.8f*m.lit);
             prev=pos;
          }
       }
    }
 }
}
