#pragma once
namespace film{
void branes(double t){
 int k=t<285?1:2;
 double q=t<270?t-250:t<285?t-270:t-285;
 double h=t<270?.38*q:t<285?.47*q:.255*q;
 double d=t<270?3.35:t<285?2.58:3.49;
 double tilt=t<270?-.28+.10*sin(.35*q):t<285?-.45+.12*sin(.36*q):-.25;
 auto proj=[&](V v){return O+rot(v,-PI/2+tilt,0,(t<270?-.23:.18)*cos(.21*q));};
 double A=t>=270&&t<285?2.05:1.69;
 for(int side:{-1,1}){
 C c=side<0?ice:rose;
 auto f=[&](double a,double r){return proj({r*cos(a),r*sin(a),side*d*.5});};
 for(int i=-32;i<=32;i++){
 double x=.125*i,b=sqrt(16-x*x);
 C cc=c*((i%4==0?.12:.044)*(1-.52*std::abs(x)/4));
 line(proj({x,b,side*d*.5}),proj({x,-b,side*d*.5}),cc,.74);
 line(proj({b,x,side*d*.5}),proj({-b,x,side*d*.5}),cc,.74);
 }
 for(int i=0;i<9;i++)
 arc([&](double a){return f(a,4.-.044*i);},c*(.1/(i+1)),.92);
 arc([&](double a){return f(a,A);},c*.58,1.2);
 for(int i=0;i<5;i++)arc([&](double a){return f(a,A+.06*(i-2));},c*.042,1.5);
 for(int i=0;i<96;i++)dot(f(TAU*i/96,A),c*.7,1.6);
 }
 auto f=[&](double a,double u){return proj(open(a,h-(1-u)*1.54/k,A,d,k));};
 silk(f,lil,sun,105,194,.97,PI);
 arc([&](double a){return f(a,1);},sun*.17,6,240,0,PI);
 arc([&](double a){return f(a,1);},sun*2,1.45,240,0,PI);
 for(double a:{0.,PI}){fire(f(a,1),salt,1.65);arc([&](double u){return f(a,u);},salt*.83,1.4,80,0,1);}
 for(int j=0;j<31;j++)dot(f(PI*j/30,1),salt,2.5);
 if(t>=270&&t<285){
 for(int j:{-1,1}){
 V p=f(j==-1?0:PI,1);
 line(p,proj({-j*A*cos(h),-j*A*sin(h),j*(d/2+.7)}),salt*.7,1.35);
 }}
}
V cylinder(double a,int w){return {4.45*cos(a),1.62*cos(w*a),1.62*sin(w*a)};}
void compact(double t){
 double q=fmod(t-300,20),u=q/20;
 if(t<340){
 int w=t<320?1:3;
 auto project=[&](V p){return O+rot(p,q*.29,-.56+.85*sin(q*.22),.21*cos(q*.36));};
 auto f=[&](double a){return project(cylinder(a,w));};
 for(int i=0;i<=112;i++){
 double x=9.5*(i/112.-.5);
 arc([&](double a){return project({x,1.62*cos(a),1.62*sin(a)});},mix(ice,lil,i/112.)*(i%14==0?.25:.048),.74,124);
 }
 for(int i=0;i<100;i++){
 double a=i*TAU/100;line(project({-4.75,1.62*cos(a),1.62*sin(a)}),project({4.75,1.62*cos(a),1.62*sin(a)}),ice*(i%10==0?.105:.023),.65);
 }
 double end=TAU*(.0001+.9999*ease(0,13,q));
 arc(f,sun*.17,6,670,0,end);arc(f,sun*1.6,1.6,670,0,end);
 for(int i=1;i<=w;i++)if(end>=TAU*i/w)fire(f(TAU*i/w),ice,1.12);
 fire(f(end),sun,1.25);
 for(int i=0;i<80;i++)dot(f(end*i/80),salt,2.2);
 return;}
 // Real and imaginary parts are encoded as normal-plane offsets about a reference circle.
 auto proj=[&](V p){return O+rot(p*.94,.7+.48*sin(.31*q),.4*cos(.27*q),q*.15);};
 auto f=[&](double a,double phase){
 double b=2*a-phase;return proj({(2.51+.65*cos(b))*cos(a),(2.51+.65*cos(b))*sin(a),.65*sin(b)});};
 double b=.51*q;
 silk([&](double a,double u){return f(a,b-(1-u)*2.14);},lil,ice,120,296);
 ring([&](double a){return f(a,b);},ice);
 arc([&](double a){return proj(xy(a)*2.51);},sun*.67,1);
 for(int i=0;i<128;i++){
 double a=TAU*i/128;
 line(proj(xy(a)*2.51),f(a,b),sun*(i%8==0?.59:.09),.8);
 }
 for(double a:{0.,PI})fire(f(a,b),sun);
}
double radius(double t){return pow(2.,2*cos(TAU*(t-360)/60));}
V lattice(double n,double w,double r){return {n/r+w*r,n/r-w*r,0};}
void dual(double t){
 double r=radius(t),q=fmod(t-360,20);
 if(t<380){
 for(int j:{-1,1}){
 double R=(j<0?r:1/r)*2.55/std::max(r,1/r);
 int n=j<0?2:1,w=j<0?1:2;
 V o=O+V{3.55*j,-.14,0};
 grid(o,2.77,.82);
 auto f=[&](double a,double u){
 double phase=n*a-.58*q-u;
 double rad=R*(1+.095*cos(phase));
 return o+V{rad*cos(a),rad*sin(a),0};};
 arc([&](double a){return o+xy(a)*R;},salt*.53,1.1);
 silk(f,ice,sea,53,150,.72,TAU);
 ring([&](double a){return f(a,0);},ice*.85,220);
 for(int k=0;k<w;k++)arc([&](double a){return o+xy(a)*(R*(.78-.12*k));},sun*.74,1.06,180);
 for(int k=0;k<120;k++){
 double a=.54*q*w-.027*k;
 double off=(w==1?.78:.72+.06*cos(.5*a));
 dot(o+xy(a)*(R*off),sun*(1.-k/120.),2.17);
 }
 for(int i=0;i<n;i++)fire(f((.58*q+TAU*i)/n,0),ice,.74);
 }
 return;}
 if(t<400){
 for(int side:{-1,1}){
 V o=O+V{3.73*side,-.12,0};
 auto p=[&](double n,double w,double u){return o+lattice(side<0?n:w,side<0?w:n,side<0?u:1/u)*.304;};
 grid(o,2.99,.85);
 for(int i:{-1,1}){line(o,o+V{2.94*i,0,0},salt*.27,1);line(o,o+V{0,2.94*i,0},salt*.27,1);}
 for(int i=-42;i<=42;i++)for(int j=-42;j<=42;j++){
 auto amp=[&](V v){V a=v-o;return ease(8.54,5.17,a.x*a.x+a.y*a.y);};
 V v=p(i,j,r);double k=amp(v); if(k<.001)continue;
 C c=(i*j==0?sea:ice)*k;
 dot(v,c*.98,2.38);dot(v,c*.047,7);
 for(int d=0;d<=1;d++){
 V b=p(i+d,j+1-d,r);line(v,b,c*(.12*amp(b)),.81);}
 }
 arc([&](double b){return p(2,1,pow(2.,b));},sun*.49,1.3,125,-2,2);
 fire(p(2,1,r),sun,1.4);
 }
 return;}
 auto v=[&](double x,double y){return V{2.72*x,-1.88+.535*y,0};};
 for(int j=0;j<=8;j++)line(v(-2,j),v(2,j),ice*(j==0?.31:.05),.82);
 for(int i=-8;i<=8;i++)line(v(.25*i,0),v(.25*i,8.55),ice*(i==0?.29:.048),.73);
 double x=log2(r);
 for(int k=0;k<3;k++){
 auto fn=[&](double z){
 double a=pow(2.,z);return v(z,k==0?2/a:k==1?a:2/a+a);};
 C c=k==0?ice:k==1?sun:salt;
 arc(fn,c*.13,5,210,-2,2);arc(fn,c,1.38,210,-2,2);
 for(int i=0;i<40;i++){
 double y=x-i*.003;
 if(y>=-2)dot(fn(y),c*(.7-.017*i),3);
 }
 line(v(x,0),fn(x),c*.36,1);
 fire(fn(x),c,1.18);
 }
}
void spin(double t){
 double q=t-500;
 for(int j:{1,-1}){
 C c=j>0?ice:sun;
 V o=O+V{0,j*1.51,0};
 auto basis=[&](double a,double phase){
 return o+V{8.68*(a/TAU-.5)+.52*cos(phase),1.02*sin(phase),0};
 };
 for(int k=0;k<=40;k++){
 double a=TAU*k/40;
 arc([&](double phi){return basis(a,phi);},c*((k==0||k==40)?.49:.044),.77,98);
 }
 for(int k=0;k<4;k++){
 double r=j==1?k+1:k+.5;
 double d=std::remainder(q-(2.5*k+1.25),10.);
 double g=ease(1.38,1.10,std::abs(d));
 auto f=[&](double a,double b){return basis(a,-r*a-.85*q+.86*(1-b));};
 arc([&](double a){return f(a,1);},c*.087,.92,250);
 if(g>0){
 silk(f,j<0?rose:lil,c,46,180,g*.82);
 arc([&](double a){return f(a,1);},c*(1.62*g),1.5,280);
 for(double a:{0.,TAU}){
 line(basis(a,PI/2)-V{0,1.02,0},f(a,1),salt*(.78*g),1.16);
 fire(f(a,1),c*g,1.39);
 }}
 }
 }
}
using Weight=std::array<double,4>;
Weight spinweight(int i){
 Weight w;for(int k=0;k<4;k++)w[k]=((i>>k)&1)?.5:-.5;return w;
}
Weight vecweight(int i){
 Weight w{};w[i/2]=(i%2==0?1.:-1.);return w;
}
V weightpos(Weight w,double h){
 double a=.36*h,b=.21*h;
 return rot({w[0]*cos(a)+w[3]*sin(a),w[1]*cos(b)-w[2]*sin(b),w[1]*sin(b)+w[2]*cos(b)},.21*h,.37*h,-.23*h);
}
int parity(int i){return __builtin_parity((unsigned)i);}
void gso(double t){
 double h=t-520;
 bool pair=t>=536;
 for(int side:{-1,1}){
 if(!pair&&side==1)continue;
 V o=O+V{(pair?side*3.34:0.),-.08,0};double scale=pair?2.53:2.92;
 C c=pair&&side==-1?ice:sun;
 auto wt=[&](int i){
 if(!pair)return spinweight(i);
 if(side==-1)return vecweight(i);
 return spinweight((i<<1)|parity(i));};
 auto pos=[&](int i,double q){return o+weightpos(wt(i),q)*scale;};
 double cut=pair?1:ease(7,12,h);
 int count=pair?8:16;
 for(int i=0;i<count;i++){
 C ci=(!pair&&parity(i))?lil*(1-cut):c;
 for(int j=0;j<i;j++){
 double d=0;for(int k=0;k<4;k++)d+=pow(wt(i)[k]-wt(j)[k],2);
 if(d==1||d==2){
 C a=(d==1?lil*(1-cut):c*((!pair&&parity(i))?0:cut));
 line(pos(i,h),pos(j,h),a*.42,1.2);
 for(int k=0;k<22;k++){
 double q=h-k*.009;
 line(pos(i,q),pos(j,q),a*(.018*(1-k/22.)),.84);
 }
 }}
 for(int k=0;k<135;k++){
 double q=h-k*.013;
 dot(pos(i,q),ci*(.72*pow(1-k/135.,3)),3.2);
 }
 fire(pos(i,h),ci,1.65);
 }
 }
}
struct Pol{
 double e[8][8],tr=0;
 Pol(double q){
 for(int i=0;i<8;i++)for(int j=0;j<8;j++){
 e[i][j]=.62*sin(.74*q+1.47*i+.34*j)+.48*cos(1.16*q+.35*i*j)+.5*(i==j);
 if(i==j)tr+=e[i][j];
 }}
 double part(int k,int i,int j) const{
 double sc=i==j?tr/8:0;
 return k==0?e[i][j]:k==1?(e[i][j]+e[j][i])*.5-sc:k==2?(e[i][j]-e[j][i])*.5:sc;
 }
};
void tensor(double t){
 double q=t-550;Pol p(q);
 double cut=ease(4,8,q);
 for(int k=0;k<=3;k++){
 if((k==0&&cut==1)||(k>0&&cut==0))continue;
 double g=k==0?1-cut:cut;
 double scale=.50+.14*(1-cut);
 for(int i=0;i<8;i++)for(int j=0;j<8;j++){
 V o=O+V{(k?(k-2)*5*cut:0)+(j-3.5)*scale,(3.5-i)*scale+.02,0};
 double val=p.part(k,i,j),r=scale*.36*sqrt(std::abs(val));
 C c=(val>=0?ice:sun)*g;
 dot(o,salt*(g*.4),1.75);
 if(r<.002)continue;
 for(int b=1;b<=12;b++)arc([&](double a){return o+xy(a)*(r*b/12.);},c*(b==12?.94:.16),1.,40);
 dot(o,c*.36,r*104);
 }
 }
}
void coda(double t){
 double q=t-570;
 State s{3,5,1.25};
 double u=q*.084+.51;
 auto f=[&](double a,double b){
 double s0=q<20?3.12:4.9;
 return V{0,q<20?.48:.12,0}+rot(s.X(a,u-.83*(1-b))*s.scale(),.54+.4*cos(.25*q),q*.14-.25,.2*q)*s0;};
 double g=q<20?1:.32;
 silk(f,lil,sun,154,448,g*.98);
 arc([&](double a){return f(a,1);},ice*(.12*g),5,556);
 arc([&](double a){return f(a,1);},ice*(1.63*g),1.5,556);
 for(int i=0;i<8;i++){
 double a=TAU*i/8;
 arc([&](double b){return f(a,b);},ice*(g*.32),.94,120,0,1);
 fire(f(a,1),ice*g,.76);
 }
}
void second(double t){
 if(t<300)branes(t);else if(t<360)compact(t);else if(t<420)dual(t);
 else if(t<520)spin(t);else if(t<550)gso(t);else if(t<570)tensor(t);else coda(t);
}
}
