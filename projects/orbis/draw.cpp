#include <algorithm>
#include <cmath>
#include <cstdint>
using namespace std;
using U=uint32_t;
using L=uint64_t;
static const int W=1920,H=1080;
inline U mix(U a,U b,U f){
 U x=(a&0xff00ff),y=(a&0xff00);
 return ((x+((((b&0xff00ff)-x)*f)>>8))&0xff00ff)|((y+((((b&0xff00)-y)*f)>>8))&0xff00);
}
inline L expand(U a){return (a | (L(a)<<24))&0x00ff00ff00ffULL;}
inline L m(L a,L b,U f){return (a+(((b-a)*f)>>8))&0xff00ff00ffULL;}
inline U bil(U *s,int w,int fx,int fy){
 L p=m(m(expand(s[0]),expand(s[1]),fx),m(expand(s[w]),expand(s[w+1]),fx),fy);
 return (p&0xff00ff)|((p>>24)&0xff00);
}
extern "C" void paint(U *out,U *src,int sw,int sh, float *p){
 float X=p[0],Y=p[1],width=p[2],height=p[3],lean=p[4],zoom=p[5],cx=p[6],cy=p[7],t=p[8],wave=p[9],shake=p[10],rim=p[11];
 float scale=min((sw-2)/(width+fabsf(lean)),(sh-2)/height)/zoom;
 float offx=X+width*.5f,offy=Y+height*.5f;
 int dx=round(65536*scale);
 float ox=(sw-2)*.5f+(sw-2-scale*(width+fabsf(lean)))*(cx-.5f);
 float oy=(sh-2)*.5f+(sh-2-scale*height)*(cy-.5f);
 for(int y=max(0,(int)Y);y<min(H,(int)(Y+height));++y){
  float k=lean*((y-Y)/height-.5f),l=X+k,r=l+width;
  int start=max(0,(int)l),end=min(W,(int)r);
  if(start>=end)continue;
  U *row=out+y*W;
  int c=0;
  if(rim>0) {
    c=(y-Y<rim||Y+height-y<=rim);int e=min(end,int(l+rim)),f=max(start,int(r-rim));
    if(c){fill(row+start,row+end,0xDAEEEf);continue;}
    if(start<e)fill(row+start,row+e,0xdaeeef);
    if(end>f)fill(row+f,row+end,0xdaeeef);start=max(start,e);end=min(end,f);
  }
  float a=0,b=0;
  if(wave!=0){
   a=wave*(sin(y*.015+t*4)*.5+sin(y*.037-t*6)*.23+sin(y*.005+t*1.4)*.68);
   b=wave*.26*sin(y*.019+t*3);
  }
  if(shake!=0){a+=shake*sin(t*103);b+=shake*cos(t*73);}
  float sy=clamp(oy+(y-offy+b)*scale,0.f,sh-2.001f);
  int iy=int(sy),fy=int((sy-iy)*256);
  U *s=src+sw*iy;
  int ix=int(65536*(ox+(start-offx+a)*scale));
  for(int x=start;x<end;x++,ix+=dx){
    int j=clamp(ix,0,(sw-2)<<16);
    row[x]=bil(s+(j>>16),sw,(j>>8)&255,fy);
  }
 }
}
extern "C" void over(U *out,U *src,int sw,int sh,int x,int y,int alpha){
 int start=max(0,-x),end=min(sw,W-x);
 for(int j=max(0,-y);j<min(sh,H-y);j++){
  U *d=out+(j+y)*W+x;U *s=src+j*sw;
  for(int i=start;i<end;i++){
   int a=((s[i]>>24)*alpha)>>8;
   if(a)d[i]=a>=255?s[i]:mix(d[i],s[i],a);
  }
 }
}
extern "C" void wash(U *out,int color,int a){
 for(int i=0;i<W*H;i++)out[i]=mix(out[i],color,a);
}
extern "C" void dots(U *o,float tm,int n,int mode,float power){
 auto rand=[](U &s){s=1664525*s+1013904223;return (s>>8)/16777216.f;};
 U seed=14734;
 for(int i=0;i<n;i++){
  float x=rand(seed),y=rand(seed),v=rand(seed),a=rand(seed),p=rand(seed);
  int rad=1+v*v*6;
  float t=tm*(.1+v*v);
  int xx=fmodf(x*2030+t*33,2030)-55,yy=fmodf(y*1200+12000-t*88,1200)-60;
  float lum=(.57+.43*sin(a*10+tm*(1.5+v*2)))*power;
  if(mode==1){
    float k=fmodf(p+t*.44f,1.f);
    xx=960+cos(a*6.283)*k*k*1450;yy=540+sin(a*6.283)*k*k*980;
    lum*=min(1.f,5*k);
  }
  if(mode==2){xx=x*W;yy=y*H;rad=(rad+1)/2;}
  if(xx<30||xx>W-30||yy<30||yy>H-30)continue;
  int R=3*rad;
  U color=(i%3)?0xc6efff:0xfff39a;
  for(int j=-R;j<=R;j++)for(int k=-R;k<=R;k++){
    float q=(j*j+k*k)/float(rad*rad);float str=.7/(.82+q)-.07;
    if(mode!=0&&(j==0||k==0))str+=.5/(1+q);
    if(str>.01){U &d=o[xx+k+W*(yy+j)];d=mix(d,color,min(255,int(str*lum*255)));}
  }
 }
}
