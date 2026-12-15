#pragma once
#include "light.h"
namespace film {
constexpr C ice{.12,.75,1.1},salt{.83,.94,1},rose{1,.14,.21},sun{1,.49,.105},lil{.52,.22,1},sea{.045,1,.68};
constexpr V O{0,.45,0};
double sat(double x){return std::clamp(x,0.,1.);}
double ease(double a,double b,double t){double u=sat((t-a)/(b-a));return u*u*(3-2*u);}
C mix(C a,C b,double u){return a*(1-u)+b*u;}
V xy(double u){return {cos(u),sin(u),0};}
void fire(V p,C c,double s=1){
 dot(p,c*.022,22*s);dot(p,c*.18,8*s);dot(p,c*2.6,3.6*s);
}
template<class F> void arc(F fn,C c,double w=1,int n=256,double a=0,double b=TAU){
 V p=fn(a);for(int i=1;i<=n;i++){V q=fn(a+(b-a)*i/n);line(p,q,c,w);p=q;}
}
template<class F> void ring(F fn,C c,int n=320){
 arc(fn,c*.045,7,n);arc(fn,c*.23,3.1,n);arc(fn,c*1.65,1.25,n);
}
template<class F> void silk(F fn,C c0,C c1,int rows=88,int cols=220,double gain=1,double end=TAU){
 for(int j=0;j<=rows;j++){
 double u=double(j)/rows;C col=mix(c0,c1,u)*gain;
 auto f=[&](double a){return fn(a,u);};
 arc(f,col*((j%10==0)?.094:.029),.76,cols,0,end);
 }
 for(int i=0;i<cols;i+=2){
 double a=end*i/cols;auto f=[&](double u){return fn(a,u);};
 arc(f,mix(c0,c1,.5)*((i%16==0?.052:.012)*gain),.67,rows/2,0,1);
 }
}
void grid(V o,double r,double alpha){
 for(int i=0;i<120;i++){
 V v=xy(i*TAU/120);
 line(o+v*r,o+v*(r+(i%10?.04:.12)),ice*(alpha*(i%10?.08:.36)),.8);
 }
}
struct State{
 int m,n; double beta;
 V L(double u)const{return xy(m*u)*(.5/m);}
 V R(double v)const{return rot(xy(n*v),beta,0,0)*(.5/n);}
 V X(double a,double t)const{return L(t+a)+R(t-a);}
 double scale()const{return 2./(1./m+1./n);}
};
V open(double a,double t,double A,double d,int k){
 return xy(k*t)*(A*cos(k*a))+V{0,0,d*(a/PI-.5)};
}
void prologue(double t){
 if(t<10){
 State s{3,5,1.34};double h=t*.115+.45;
 auto f=[&](double a,double u){return V{0,.13,0}+rot(s.X(a,h+u*.86)*s.scale(),.24,t*.115,.075*t)*5.65;};
 double g=ease(0,2,t)*ease(10,8,t);
 silk(f,rose,ice,144,448,g*.67);
 arc([&](double a){return f(a,1);},ice*(.54*g),1.3,600);
 return;}
 if(t<20){
 double q=(t-10)/10;
 auto f=[&](double u){return O+rot({.66*(u-.5),6*(u-.5),0},.25,.9*q,-.51);};
 double h=ease(0,.84,q);
 for(int i=0;i<220;i++){double u=i/220.;line(f(h*u),f(h*(u+1./220)),mix(ice,sun,u),1.6);}
 fire(f(h),sun,2.3);
 for(int i=0;i<=10;i++)if(i*.1<h)fire(f(i*.1),ice*.4,.48);
 for(int i=0;i<=16;i++){
 V p=f(i/16.);double d=1.65+1.6*cos(2*q);
 V a=rot({d,0,0},.25,.9*q,-.51),b=rot({0,0,d},.25,.9*q,-.51);
 line(p-a,p+a,ice*.052,.8);line(p-b,p+b,ice*.05,.8);
 }
 return;}
 double q=(t-20)/20,h=.015+.985*ease(0,.61,q);
 auto f=[&](double a,double u){double v=u*h;double r=1.65*cos(2.63*(v-.5));
 return O+rot({r*cos(a),5.55*(v-.5),r*sin(a)},.32+.18*sin(q*6),q*2,-.51+.97*q);};
 silk(f,sun,ice,135,240);
 ring([&](double a){return f(a,1);},ice);
 fire(f(0,1),sun);
 for(int i=0;i<16;i++){
 double v=fmod(q+i/16.,1.);
 arc([&](double u){return f(i*PI/8+2.63*h*u,u);},sun*(.07*ease(.45,.8,q)),1,80,0,1);
 if(q>.45)dot(f(i*PI/8+2.63*h*v,v),sun*ease(.45,.8,q),2);
 }
}
void basics(double t){
 if(t<60){
 double h=(t-40)*.37;
 auto f=[&](double a,double u){return O+rot(open(a,h+u*1.58,3.15,0,1),.55+.2*sin(h*.6),-.35,.44);};
 silk(f,lil,ice,104,130,1,PI);
 arc([&](double a){return f(a,1);},ice*.17,5,120,0,PI);
 arc([&](double a){return f(a,1);},salt,1.5,120,0,PI);
 for(int i=0;i<=20;i++)dot(f(PI*i/20,1),sun,2.3);
 for(double a:{0.,PI}){
 arc([&](double u){return f(a,u);},sun*.76,1.35,80,0,1);fire(f(a,1),sun,1.55);}
 return;}
 if(t<75){
 double h=(t-60)*PI/5;
 auto f=[&](double a,double u){return O+rot(xy(a)*(3.1*cos(h-.77*(1-u))),.38+.44*sin(h*.46),.15*h,.23);};
 silk(f,sun,ice,80,210,.59);
 ring([&](double a){return f(a,1);},ice);fire(f(0,1),sun);
 return;}
 double h=(t-75)*.38;
 auto f=[&](double a,double u){
 double b=h-(1-u)*1.65;
 V p{cos(a)*cos(b),sin(a)*cos(b),cos(a)*sin(b)};
 return O+rot(p,.62+.3*sin(h),.55*h,.29)*3.06;};
 silk(f,lil,sea,122,200);ring([&](double a){return f(a,1);},sea);
 for(int i=0;i<24;i++){double a=i*PI/12;
 dot(f(a,1),mix(ice,sun,.5+.5*sin(a)*sin(h)),4);}
 fire(f(0,1),sun);
}
void chiral(double t){
 int j=int((t-90)/20);double u=t-90-20*j;
 State s{1+j,2+j+(j==2),1.25};
 double h=(u*.38+.55)/s.m;
 auto cam=[&](V p){return rot(p,-.7+.48*sin(.32*u),-.47+.07*u,.13*u);};
 double intro=ease(11,5,u);
 auto f=[&](double a,double b){return O+cam(s.X(a,h-(1-b)*1.61/s.n)*s.scale())*(3.07-.65*intro);};
 silk(f,j==1?rose:lil,ice,102,364,1-.55*intro);
 ring([&](double a){return f(a,1);},ice,520);
 V p=O+cam(s.L(h)*s.scale())*(3.07-.65*intro);
 line(O,p,sun*(.55*intro),1.35);line(p,f(0,1),sea*(.55*intro),1.35);
 fire(f(0,1),salt,1.5);
 if(intro>0)for(int k:{-1,1}){
 C c=(k<0?sun:sea)*intro;V o=O+V{4.88*k,0,0};
 auto fn=[&](double x){return o+cam(k<0?s.L(x)*(2.92*s.m):s.R(x)*(2.92*s.n));};
 grid(o,1.71,intro);
 arc(fn,c*.39,1.4,200,0,TAU/(k<0?s.m:s.n));
 line(o,fn(h),c*.92,1.2);fire(fn(h),c,1.4);
 for(int i=0;i<54;i++)dot(fn(h-.008*i/s.m),c*(.7-.012*i),2.4);
 }
}
void sheet(double t){
 int j=t<166?0:(t<182?1:2);double q=t-(j==0?150:j==1?166:182);
 double hi=.01+.99*ease(0,11,q),a0=-.62+.66*sin(q*.23);
 State s{2,3,1.25};
 auto f=[&](double a,double u){
 double v=hi*u, h=(v-.5)*(j==2?4.71:6.28);
 V p=j==0?xy(a)*cos(h):j==1?open(a,h,1,0,1):s.X(a,h)*s.scale();
 return O+rot({2.08*p.x,4.48*(v-.5),2.08*p.y},.29+.16*sin(q*.45),q*.26,a0);
 };
 C c=j==0?sea:j==1?sun:ice;
 silk(f,j==1?rose:lil,c,168,248,.86,j==1?PI:TAU);
 double v=1-.92*ease(11,18,q);
 arc([&](double a){return f(a,v);},c*.25,4,400,0,j==1?PI:TAU);
 arc([&](double a){return f(a,v);},c*1.6,1.5,400,0,j==1?PI:TAU);
 for(int k=0;k<(j==1?2:8);k++)
 arc([&](double u){return f(k*(j==1?PI:PI/4),u);},j==1?ice*.76:sun*.25,1,156,0,1);
 fire(f(0,v),salt);
}
}
