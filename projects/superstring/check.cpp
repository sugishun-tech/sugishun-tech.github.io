// Compare the actual, pre-projection C++ solutions to the worldsheet equations.
#include "optics.h"
#include "second.h"
using namespace film;
using A=std::array<double,4>;
A spatial(V p){return {p.x,p.y,p.z,0};}
std::map<std::string,double> worst;
void check(std::string s,double d,double tol){
 if(!std::isfinite(d)||std::abs(d)>tol)throw std::runtime_error(s+" residual too large");
 worst[s]=std::max(worst[s],std::abs(d));
}
long long samples=0;
template<class F> void wave(F f,double k,bool closed){
 constexpr double h=.0007;
 for(int i=0;i<91;i++)for(int j=0;j<=132;j++){
 double t=TAU*(i+.031)/91.,a=(closed?TAU:PI)*j/132.;
 A x=f(a,t),l=f(a-h,t),ll=f(a-2*h,t),r=f(a+h,t),rr=f(a+2*h,t),
 b=f(a,t-h),bb=f(a,t-2*h),u=f(a,t+h),uu=f(a,t+2*h);
 double vp=-k*k,vm=-k*k,orth=0;
 for(int n=0;n<4;n++){
 double d=(ll[n]-8*l[n]+8*r[n]-rr[n])/(12*h);
 double v=(bb[n]-8*b[n]+8*u[n]-uu[n])/(12*h);
 double eq=((-bb[n]+16*b[n]+16*u[n]-uu[n])-(-ll[n]+16*l[n]+16*r[n]-rr[n]))/(12*h*h);
 check("wave_FD4",eq,2e-7);
 vp+=(v+d)*(v+d);vm+=(v-d)*(v-d);orth+=v*d;
 if(closed)check("periodicity",f(a+TAU,t)[n]-x[n],1e-12);
 else if(j==0||j==132)check("boundary_NN_or_DD",(n==2?v:d),1e-10);
 }
 check("Virasoro_plus_FD4",vp,1e-8);check("Virasoro_minus_FD4",vm,1e-8);
 check("orthogonality_FD4",orth,1e-9);samples++;
 }}
int main(){
 for(auto s:std::vector<State>{{1,2,1.25},{2,3,1.25},{3,5,1.25},{3,5,1.34}})
 wave([&](double a,double t){return spatial(s.X(a,t));},1,true);
 wave([](double a,double t){return spatial(xy(a)*cos(t));},1,true);
 wave([](double a,double t){return A{cos(a)*cos(t),sin(a)*cos(t),cos(a)*sin(t),sin(a)*sin(t)};},sqrt(2.),true);
 for(auto [amp,d,k]:std::vector<std::tuple<double,double,int>>{{3.15,0,1},{1.69,3.35,1},{2.05,2.58,1},{1.69,3.49,2}})
 wave([&](double a,double t){return spatial(open(a,t,amp,d,k));},hypot(amp*k,d/PI),false);
 std::cout<<"PDE sample points "<<samples<<"\n";
 for(int w:{1,3}){
 double total=0;
 for(int i=0;i<720;i++){
 V p=cylinder(TAU*i/720,w),q=cylinder(TAU*(i+1)/720,w);
 total+=atan2(p.y*q.z-p.z*q.y,p.y*q.y+p.z*q.z);
 }
 check("winding_number",total/TAU-w,1e-11);}
 for(int i=0;i<1440;i++){
 double r=radius(360+i/24.);
 for(int n=-42;n<=42;n++)for(int w=-42;w<=42;w++){
 auto p=lattice(n,w,r),q=lattice(w,n,1/r);
 check("T_left",p.x-q.x,1e-12);check("T_right",p.y+q.y,1e-12);
 }
 auto p=lattice(2,1,r);
 check("NSNS_M2_match",p.x*p.x-(p.y*p.y+4*(2.5-.5)),1e-12);
 }
 for(int j=1;j<=8;j++){
 auto phase=std::polar(1.,-TAU*(j*.5));
 check("R_NS_phase",std::abs(phase-double(j%2?-1:1)),1e-12);}
 int kept=0;
 for(int i=0;i<16;i++){
 auto w=spinweight(i);int sign=1;for(double s:w)sign*=int(2*s);
 if(sign==1)kept++;
 assert((sign==1)==(parity(i)==0));}
 assert(kept==8);
 for(int k=0;k<480;k++){
 Pol p(k/24.);double tr=0;
 for(int i=0;i<8;i++){
 tr+=p.part(1,i,i);
 for(int j=0;j<8;j++){
 check("polarization_sum",p.part(0,i,j)-p.part(1,i,j)-p.part(2,i,j)-p.part(3,i,j),1e-13);
 check("symmetric",p.part(1,i,j)-p.part(1,j,i),1e-13);
 check("antisymmetric",p.part(2,i,j)+p.part(2,j,i),1e-13);
 }}
 check("graviton_trace",tr,1e-13);}
 std::cout<<std::scientific<<std::setprecision(7);
 for(auto [name,val]:worst)std::cout<<name<<" "<<val<<"\n";
}
