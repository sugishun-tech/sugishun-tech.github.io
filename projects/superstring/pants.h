#pragma once
// Three-punctured sphere. Coordinates on the auxiliary diagram are
// (Re z, stretch * Re rho, -Im z) with rho = -log(z^2-1).
namespace trousers {
constexpr double h=.68;
inline double ease(double a,double b,double u) {
    double p=std::clamp((u-a)/(b-a),0.,1.);
    return p*p*(3.-2.*p);
}
inline double sq(double u){return u*u;}
inline double fract(double x){return x-std::floor(x);}
inline double seed(unsigned i) {
    unsigned x=0x9e3779b9u*(i+1u);
    x=(x^(x>>16))*0x7feb352du;
    x=(x^(x>>15))*0x846ca68bu;
    return double(x^(x>>16))/4294967296.;
}
inline double level(double t){
    return (t<25?-h:h)*sq(sin(.5*PI*std::clamp((std::abs(t-25.)-.78)/18.8,0.,1.)));
}
// theta in [-pi,pi]. For s<0 the two sheets join crosswise at the cut.
// Both endpoints are evaluated via exact sin(theta)=0, retaining its sign.
inline V root(double s, double theta, int side) {
    double r=exp(-s);
    double a=1.+r*cos(theta), b=std::abs(theta)>=PI?0.:r*sin(theta);
    double d=sqrt(a*a+b*b);
    double major=sqrt(.5*(d+std::abs(a)));
    double minor=major>0.?std::abs(b)/(2.*major):0.;
    double x=a>=0.?major:minor, y=a>=0.?minor:major;
    if(theta<0)y=-y;
    return {side*x,s,-side*y};
}
inline C tint(V q){
    double p=ease(-.52,.48,q.y),r=ease(-.68,.68,q.x);
    return C{.055,.46,1.}*(1-p)+(C{1.,.093,.145}*r+C{.054,1.,.72}*(1.-r))*p;
}
// Quadratic spacing near each cut endpoint compensates for the inverse square root.
inline double theta_grid(double v){return PI*(1.5*v-.5*v*v*v);}
struct Camera{
    double t,s,focus,scale,dy,k,open,dissolve,tail;
    V X,Y,Z;
    Camera(double time):t(time),s(level(t)) {
        focus=ease(15,24,t)*(1-ease(29,39,t));
        tail=ease(31,46,t);
        open=ease(.15,3.,t);
        dissolve=ease(46,52,t);
        double lift=1.39-1.68*ease(-2,12,t)+(PI*.5+.29)*ease(12,23,t)-1.20*ease(29,45,t);
        double pan=-.13-.55*ease(0,9,t)+.68*ease(9,23,t)+.58*ease(27,40,t)-1.09*ease(40,53,t);
        double roll=.21*ease(0,10,t)-.21*ease(10,21,t)-1.57*ease(31,45,t);
        k=2.29+1.41*tail;
        X=rot({1,0,0},0,pan,0); Y={0,k,0}; Z=rot({0,0,1},0,pan,0);
        X=rot(X,lift,0,roll); Y=rot(Y,lift,0,roll); Z=rot(Z,lift,0,roll);
        // Camera framing (the surface is stationary in chart coordinates)
        scale=1.54+.25*(1-ease(0,9,t))+.32*tail+2.41*focus;
        double lo=10.,hi=-10.;
        for(int a=0;a<=12;a++) for(int side:{-1,1}) for(int j=0;j<=84;j++) {
            V q=root(h*(a/6.-1.),theta_grid(2.*j/84.-1.),side);
            double y=X.y*q.x+Y.y*q.y+Z.y*q.z;
            lo=std::min(lo,y);hi=std::max(hi,y);
        }
        double cap=5.54/(hi-lo);
        double center=(1-focus)*ease(1,5,t);
        double corrected=.5*(scale+cap-sqrt(sq(scale-cap)+.006));
        scale+=center*(corrected-scale);
        dy=.48-.5*(hi+lo)*center*scale;
    }
    inline V project(V p) const {
        V v=X*p.x+Y*p.y+Z*p.z;
        return {v.x*scale,v.y*scale+dy,v.z};
    }
    inline double opacity(V p)const{
        return (1-ease(2.67,3.22,std::abs(p.y-.48)))*(1-ease(7.,7.78,std::abs(p.x)));
    }
    inline double reveal(double u)const{
        double a=ease(-.26,.09,1.62*ease(0,10,t)-u-h);
        return open*a*(1.-.97*focus)*(1.-.9*dissolve);
    }
};
inline void draw(const Camera& cam) {
    const double t=cam.t,s=cam.s;
    const C amber{1.,.55,.12};
    // Latitude threads; light traveling along the surface follows constant arg.
    constexpr int N=96, A=143;
    for(int i=0;i<=N;i++){
        double u=h*(2.*i/N-1.);
        double a=cam.reveal(u);
        if(a<.0001)continue;
        double wave=std::pow(.5+.5*cos(12*u-1.5*t),5.);
        double light=a*(i%12==0?.173:.053+.057*wave);
        for(int side:{-1,1}){
            V last{};
            for(int j=0;j<=A;j++){
                V q=root(u,theta_grid(2.*j/A-1.),side), p=cam.project(q);
                if(j){
                    C c=tint(q);
                    double spec=.75+.49*sin(3*q.x-2*q.z+u*6-.56*t);
                    double f=std::max(.12,.75+.34*p.z)*light*(.55+.7*spec);
                    if(i==0||i==N){f+=a*.34;c=c+C{.04,.09,.09};}
                    line(last,p,c*(f*cam.opacity(p)),.83);
                }
                last=p;
            }
        }
    }
    // Longitude threads on each sheet.
    constexpr int L=55, B=84;
    for(int side:{-1,1}) for(int j=0;j<L;j++){
        double theta=TAU*(j+.5)/L-PI;
        V last{};
        for(int i=0;i<=B;i++) {
            double u=h*(2.*i/B-1.);
            V q=root(u,theta,side),p=cam.project(q);
            if(i){
                double a=cam.reveal(u)*cam.opacity(p);
                double wave=.5+.5*cos(9*u-2.2*t+4*theta);
                double b=.046+.12*sq(sq(wave));
                line(last,p,(tint(q)+C{.13,.1,.12})*(a*b*std::max(.12,.82+.33*p.z)),.72);
            }
            last=p;
        }
    }
    // Tracers on constant-argument lines. Fade as the crop is crossed.
    for(int i=0;i<1950;i++){
        double u=h*(2.*fract(seed(i*3)+t*(.035+.054*seed(i*3+1)))-1.);
        double theta=TAU*seed(i*3+2)-PI;
        V q=root(u,theta,i%2?1:-1),p=cam.project(q);
        double a=cam.reveal(u)*cam.opacity(p)*(1.-ease(.57,.68,std::abs(u)));
        if(a<.0002)continue;
        double f=sq(sq(.5+.5*cos(i*11.05+t*(1.1+fract(i*.7324)))));
        C c=tint(q)*.64+C{.27,.33,.33};
        dot(p,c*(a*(.12+1.7*f)*std::max(.12,.72+.32*p.z)),1.35+1.8*f);
    }
    // Selected contour plus neighbouring constant-s contours.
    double contour=(1-ease(41,46,t))*.91+.09;
    double spread=.078+.037*cam.focus;
    for(int i=-11;i<=11;i++){
        double d=i/11., u=s+spread*d;
        if(std::abs(u)>h)continue;
        bool main=i==0;
        double a=main?1.73:(.14*sq(1.-std::abs(d))*ease(0,2,t)*ease(0,.024,h-std::abs(u)));
        if(!main)a*=1.-ease(0.,.75,cam.focus)*.46;
        for(int side:{-1,1}){
            V last{};
            int n=main?512:149;
            for(int j=0;j<=n;j++){
                double theta=theta_grid(2.*j/n-1.);
                V q=root(u,theta,side),p=cam.project(q);
                if(j){
                    C c=amber*(1.04-.69*ease(26,34,t))+tint(q)*(.09+.78*ease(26,34,t));
                    double b=.82+.23*p.z+.1*cos(3.*theta-1.7*t);
                    if(!main)c=c*.46+tint(q)*.54;
                    line(last,p,c*(a*b*contour*cam.opacity(p)),main?2.18:.93);
                }
                last=p;
            }
        }
    }
    // Advect points around the contour. Four-pi period before splitting.
    for(int i=0;i<120;i++){
        double arg=2*fract(i*.61803398875+.043*t);
        int side=(t>25.?fract(i*.61803398875+.043*25.):arg*.5)<.5?-1:1;
        double theta=TAU*fract(arg)-PI;
        V p=cam.project(root(s,theta,side));
        double w=.52+.47*sin(i*4.33+1.21*t);
        double f=contour*cam.opacity(p);
        dot(p,C{1.,.74,.45}*(f*w*1.46),2.65+2.25*w);
        if(i%4==0)dot(p,amber*(f*.105*w),12.+4.*w);
    }
    double flash=exp(-sq((t-25.)/1.08));
    V o=cam.project({0.,0.,0.});
    if(flash>.0001){
        dot(o,amber*(.052*flash),78.);
        dot(o,amber*(.25*flash),28.);
        dot(o,C{1.,.82,.61}*(2.8*flash),9.);
    }
}
}
inline void pants(double t){trousers::draw(trousers::Camera(t));}
