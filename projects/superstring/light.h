#pragma once
#include <bits/stdc++.h>
using std::sin; using std::cos; using std::sqrt; using std::exp; using std::pow;
constexpr double PI=M_PI, TAU=2*M_PI;
struct V{
 double x,y,z;
 V operator+(V p)const{return {x+p.x,y+p.y,z+p.z};}
 V operator-(V p)const{return {x-p.x,y-p.y,z-p.z};}
 V operator*(double f)const{return {x*f,y*f,z*f};}
};
using C=V;
inline V rot(V p,double x,double y,double z){
 double a=p.y*cos(x)-p.z*sin(x), b=p.y*sin(x)+p.z*cos(x);
 double c=p.x*cos(y)+b*sin(y);
 return {c*cos(z)-a*sin(z),c*sin(z)+a*cos(z),b*cos(y)-p.x*sin(y)};
}
namespace light {
#ifndef HEIGHT
#define HEIGHT 1080
#endif
constexpr int H=HEIGHT,W=H*16/9,S=8,M=W/S,N=H/S;
constexpr double unit=H/9.,px=H/720.;
struct RGB{
 float r,g,b;
 RGB operator+(RGB p)const{return {r+p.r,g+p.g,b+p.b};}
 RGB operator*(float f)const{return {r*f,g*f,b*f};}
 void add(RGB p,float f){r+=p.r*f;g+=p.g*f;b+=p.b*f;}
};
inline RGB rgb(C c){return {(float)c.x,(float)c.y,(float)c.z};}
RGB buf[H*W], gl[N*M], tmp[N*M], haze[N*M],back[N*M];
unsigned char bytes[W*H*3], lut[65536];
inline void splat(float x,float y,RGB c){
 if(x<0||y<0||x>=W-1||y>=H-1)return;
 int i=int(x),j=int(y);float u=x-i,v=y-j;
 RGB *q=buf+j*W+i;
 q[0].add(c,(1-u)*(1-v));q[1].add(c,u*(1-v));
 q[W].add(c,(1-u)*v);q[W+1].add(c,u*v);
}
void init(){
 for(int i=0;i<65536;i++){
 double f=i/4096.;lut[i]=std::round(255*pow(1-exp(-1.85*f),.54));}
 for(int y=0;y<N;y++)for(int x=0;x<M;x++){
 double u=double(x)/M-.5,v=double(y)/N-.42;
 double m=exp(-6*u*u-5*v*v),n=exp(-18*(u+.32)*(u+.32)-14*(v+.13)*(v+.13));
 back[y*M+x]=rgb(C{.0006,.00085,.0021}+C{.001,.0024,.005}*m+C{.0003,.0017,.0022}*n);
 }
}
void clear(){memset(buf,0,sizeof(buf));}
void blur(RGB* a,int k){
 for(int y=0;y<N;y++)for(int x=0;x<M;x++){
 RGB s={}; for(int i=-k;i<=k;i++)s=s+a[y*M+std::clamp(x+i,0,M-1)];
 tmp[y*M+x]=s*(1.f/(2*k+1));
 }
 for(int y=0;y<N;y++)for(int x=0;x<M;x++){
 RGB s={}; for(int i=-k;i<=k;i++)s=s+tmp[std::clamp(y+i,0,N-1)*M+x];
 a[y*M+x]=s*(1.f/(2*k+1));
 }
}
inline unsigned char tone(float a){return lut[std::clamp(int(a*4096+.5f),0,65535)];}
void finish(float fade=1){
 for(int j=0;j<N;j++)for(int i=0;i<M;i++){
 RGB s={};for(int y=j*S;y<j*S+S;y++)for(int x=i*S;x<i*S+S;x++)s=s+buf[y*W+x];
 gl[j*M+i]=s*(1.f/64);
 }
 blur(gl,1);memcpy(haze,gl,sizeof(gl));blur(haze,5);blur(haze,6);
 for(int i=0;i<N*M;i++)gl[i]=back[i]+(gl[i]*.31f+haze[i]*.52f)*fade;
 for(int y=0;y<H;y++){
 float v=(y-3.5f)/S;int j=std::clamp((int)floor(v),0,N-2);v=std::clamp(v-j,0.f,1.f);
 RGB row[M];for(int i=0;i<M;i++)row[i]=gl[j*M+i]*(1-v)+gl[(j+1)*M+i]*v;
 for(int i=-1;i<M;i++){
 RGB a=row[std::max(i,0)],b=row[std::min(i+1,M-1)];
 for(int k=0;k<S;k++){
 int x=i*S+4+k;if(x<0||x>=W)continue;
 float u=(k+.5f)/S;
 int ix=y*W+x; RGB c=buf[ix]*fade+a*(1-u)+b*u;
 auto out=bytes+3*ix;out[0]=tone(c.r);out[1]=tone(c.g);out[2]=tone(c.b);
 }}}
}
void dump(const char*name){auto f=fopen(name,"wb");fprintf(f,"P6\n%d %d\n255\n",W,H);fwrite(bytes,1,sizeof(bytes),f);fclose(f);}
}
inline void line(V a,V b,C col,double width=1.0){
 using namespace light;
 double x=a.x*unit+W*.5,y=H*.5-a.y*unit,dx=(b.x-a.x)*unit,dy=(a.y-b.y)*unit;
 double d=sqrt(dx*dx+dy*dy); if(d<.00001||d>100000)return;
 int L=int(d*1.18)+1;double w=width*px;
 int K=1+int(w*.82);RGB c=rgb(col*(d*w/(K*L)));
 for(int k=0;k<K;k++){
 double offset=w*((k+.5)/K-.5)/d;
 double x0=x-dy*offset,y0=y+dx*offset;
 for(int i=0;i<L;i++){
 double u=(i+.5)/L;splat(x0+dx*u,y0+dy*u,c);
 }}
}
inline void dot(V a,C col,double diameter=3.0){
 using namespace light;
 double x=a.x*unit+W*.5,y=H*.5-a.y*unit,s=std::max(.52,diameter*px*.36);
 int r=ceil(s*3);RGB c=rgb(col);
 for(int j=std::max(0,int(y)-r);j<=std::min(H-1,int(y)+r);j++)for(int i=std::max(0,int(x)-r);i<=std::min(W-1,int(x)+r);i++)
 buf[j*W+i].add(c,exp(-.5*((i-x)*(i-x)+(j-y)*(j-y))/(s*s)));
}
