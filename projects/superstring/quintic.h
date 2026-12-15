// Original animated linear projections of affine sections of the Fermat quintic.
// Include after definitions of V, C, line and dot. See QUINTIC.md.
#pragma once
#include <complex>
#include <vector>
#include <array>
#include <cmath>
#include <algorithm>

namespace fermat {
using Z = std::complex<double>;
constexpr double piq = 3.14159265358979323846;
constexpr double extent = 1.68;
constexpr int nx = 24, ny = 48;
inline double sq(double x) { return x*x; }
inline double S(double a, double b, double v){
    const double s=std::clamp((v-a)/(b-a),0.,1.);
    return s*s*s*(s*(6*s-15)+10);
}
inline C blend(C a,C b,double f) { return a*(1-f)+b*f; }
inline Z fifth(double angle) { return std::polar(1.,2*piq*angle/5); }
struct Root { Z p,q; double u,v; };
inline Root pair(double u,double v) {
    // Cluster samples near the singularities of the fifth-root coordinates.
    const double a=0.5*piq*u;
    const double x=0.5*piq*sq(std::sin(a)), y=extent*v*(0.44+0.56*std::abs(v));
    const Z cs{u==1 ? 0. : std::cos(x)*std::cosh(y), -std::sin(x)*std::sinh(y)};
    const Z sn{std::sin(x)*std::cosh(y),u==1 ? 0. : std::cos(x)*std::sinh(y)};
    return {std::pow(cs,.4),std::pow(sn,.4),u,v};
}
struct Atlas {
    int X,Y;
    std::vector<Root> roots;
    Atlas(int mul): X(nx*mul),Y(ny*mul){
        for (int j=0; j<=Y; ++j)
            for (int i=0; i<=X; ++i)
                roots.push_back(pair(double(i)/X, double(2*j-Y)/Y));
    }
};
struct Deform {
    double lambda, mu;
    explicit Deform(double t) {
        double f=1.42*S(44.,50.,t)*(1-S(59.,65.,t));
        lambda=f*(.5+.5*std::cos((t-50)*.57));
        mu=f*(.5-.5*std::cos((t-50)*.57));
    }
    double rescale(double a)const{ return std::pow(1+std::pow(a,5),-.2); }
    Z P(int a)const{ return fifth(a)*rescale(lambda); }
    Z Q(int b)const{ return fifth(b)*rescale(mu); }
};
struct Camera {
    double A,B,phase,twist,zoomx,zoomy,spin,center;
    double ca,sa,cb,sb,ct,st;
    Z p,q;
    explicit Camera(double t) {
        const double opening=S(5.5,15,t), late=S(60,76,t);
        const Deform d(t);
        A=.80+.37*std::sin(t*.22)*(1-late);
        B=1.3-.73*std::cos(t*.19+.6)-.44*std::sin(t*.28);
        B=B*(1-late)+.04*late;
        phase=t*.237;
        twist=.43*std::sin(t*.25)+.36*std::cos(t*.12);
        spin=.44*std::sin(.174*t);
        const double bound=std::pow(std::cosh(extent),.4)*std::sqrt(
            sq(d.rescale(d.lambda))*(1+sq(d.lambda))+
            sq(d.rescale(d.mu))*(1+sq(d.mu)));
        zoomx=5.4*(1-opening)+(5.01+.72*std::sin(t*.18-2.5))*opening/bound;
        zoomy=3.10*(1-opening)+2.99*opening/bound;
        center=1-opening;
        ca=std::cos(A); sa=std::sin(A);
        cb=std::cos(B); sb=std::sin(B);
        ct=std::cos(spin); st=std::sin(spin);
        p=std::polar(1.,phase);
        q=std::polar(1.,phase+twist);
    }
    inline V view(Z f,Z g)const {
        const Z U=f*ca+g*sa, W=f*sa-g*ca;
        const double x=U.real(), y=cb*U.imag()+sb*W.real(), z=cb*W.real()-sb*U.imag();
        return {(ct*x-st*y)*zoomx,(st*x+ct*y)*zoomy,z};
    }
};
struct Vertex {V pos; C tint; double bright;};
inline void sheet(const Atlas &grid,const Camera &camera,const Deform &d,
                  double t,int a,int b,double opacity,double level){
    if (opacity<1e-5) return;
    const int X=grid.X, Y=grid.Y;
    const Z p=camera.p*Z{1,d.lambda}*d.P(a), q=camera.q*Z{1,-d.mu}*d.Q(b);
    V anchor=camera.view(camera.p,camera.q)*camera.center;
    anchor.y-=.51; anchor.z=0;
    constexpr std::array<C,5> palette={C{.01,.79,1.},C{.03,.16,1.},C{.6,.07,1.},
                                        C{1.,.21,.025},C{1.,.63,.10}};
    const C base=palette[(5+a-b)%5];
    const C foil=palette[(a+2*b+1)%5];
    std::vector<Vertex> stripes(2*(X+1));
    auto *prev=stripes.data(), *curr=prev+X+1;
    const double phase=.57*t+.77*(a-b);
    const double raised=1.-S(8.,22.,t);
    const double scan=.91*std::sin(.46*t+.9*(a-b));
    for (int j=0; j<=Y; ++j) {
        const double v=double(2*j-Y)/Y;
        const double band=std::exp(-sq((v-scan)*10.));
        const double edge=(j==Y||j==0) ? .38 : 0.;
        const C edgeColor=v>0 ? C{1.,.66,.23}:C{.3,.9,1.};
        const double glow= .08*(1+std::cos(phase+v*8));
        for(int i=0;i<=X;++i) {
            const Root& r=grid.roots[j*(X+1)+i];
            const V pos=camera.view(r.p*p,r.q*q)-anchor;
            const double s=pos.z;
            const double light=std::exp(1.31*s-.33*s*s);
            const double mv=(1+std::cos(phase-8*r.u+6*v))*.5;
            const double opacity0=opacity*level*light*(.78+.22*mv);
            const C body=blend(base,foil,.37*mv);
            const C dye=blend(body,edgeColor,.65*band+glow);
            const double ink=(.054+.14*raised+.30*band+.24*glow)*opacity0;
            curr[i]={pos,dye*ink+edgeColor*(edge*opacity0),opacity0};
            if(i>0) line(curr[i-1].pos,pos,(curr[i-1].tint+curr[i].tint)*.5,edge>0 ? 1.45 : .88);
            if(j>0) {
                const double rim=(i==0||i==X) ? .22 : 0.;
                const C col=body*(.025+raised*.065+glow*.13)+edgeColor*rim;
                line(prev[i].pos,pos,col*opacity0,rim>0?1.12:.83);
            }
        }
        std::swap(curr,prev);
    }
    // Traveling points on the parameter grid give landmarks on each patch.
    const double total=opacity*level;
    for(int k=0;k<4;++k){
        const double theta=phase+k*piq*.5;
        const double v=std::sin(.87*theta+.72*k+.4*a);
        const double u=.5+.5*std::cos(theta+.6*b);
        const auto r=pair(u,v);
        const V pos=camera.view(r.p*p,r.q*q)-anchor;
        const C tint=k%2?C{1.,.68,.23}:C{.27,.92,1.};
        const double bright=total*(.66+.25*pos.z+.33*raised);
        dot(pos,tint*(.078*bright),8.);
        dot(pos,tint*(1.75*bright),2.65+.8*raised);
    }
    // Luminous junctions at u=0,1.
    for(int i:{0,X}){
        const auto &r=grid.roots[Y/2*(X+1)+i];
        const V pos=camera.view(r.p*p,r.q*q)-anchor;
        dot(pos,C{1.,.82,.52}*(opacity*(.75+raised)),3.2);
    }
}
} // namespace fermat
inline void quintic(double t) {
    using namespace fermat;
    static const Atlas fine(4),normal(1);
    const Camera c(t);
    const Deform d(t);
    for(int a=0;a<5;++a)
    for(int b=0;b<5;++b) {
        const int order=(a+2*b)%5*5 + (2*a+3*b)%5;
        const double alpha=order==0? 1.:S(12+.52*order,15.5+.52*order,t);
        const double hi=order==0?1.-S(11.,17.,t):0.;
        if(hi>0) sheet(fine,c,d,t,a,b,alpha*hi,.59);
        if(hi<1) sheet(normal,c,d,t,a,b,alpha*(1-hi),1.);
    }
}
