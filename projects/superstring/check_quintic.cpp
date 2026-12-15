// Numerical audit. g++ -std=c++17 -O3 check_quintic.cpp -o check_quintic && ./check_quintic
#include <iostream>
#include <iomanip>
#include "light.h"
#include "quintic.h"

namespace audit {
using namespace fermat;
double worst=0, relative=0, seam=0, coordinate=0;
long long count=0;
Z power5(Z a) { return (a*a)*(a*a)*a; }
void check(const Root& r, const Z &pa,const Z &qb,const Deform& d) {
    const Z z1=pa*r.p, z2=qb*r.q,z3=d.lambda*z1,z4=d.mu*z2;
    const Z t1=power5(z1), t2=power5(z2), t3=power5(z3),t4=power5(z4);
    const double residual=std::abs(-1.+t1+t2+t3+t4);
    const double norm=1.+std::abs(t1)+std::abs(t2)+std::abs(t3)+std::abs(t4);
    if(!std::isfinite(residual)||!std::isfinite(norm)) throw std::runtime_error("F nonfinite");
    worst=std::max(worst,residual);
    relative=std::max(relative,residual/norm);
    ++count;
}
void check_grid(const Atlas& g) {
    // Compare with an independent expression in terms of cos(2w).
    for(auto &r:g.roots){
        const double x=piq*(1.-std::cos(piq*r.u))/4.;
        const double y=extent*r.v*(.44+.56*std::abs(r.v));
        const Z u=(1.+std::cos(Z{2*x,2*y}))*.5;
        coordinate=std::max({coordinate,std::abs(power5(r.p)-u),std::abs(power5(r.q)-(1.-u))});
    }
    for(int j=g.Y/2; j<=g.Y; ++j) {
        const auto top=j*(g.X+1), bottom=(g.Y-j)*(g.X+1);
        // At x=0, q(y>0) = omega q(-y). At x=pi/2, p(y>0) = omega^-1 p(-y).
        seam=std::max({seam,
            std::abs(g.roots[top].p-g.roots[bottom].p),
            std::abs(g.roots[top].q-fifth(1)*g.roots[bottom].q),
            std::abs(g.roots[top+g.X].p-fifth(-1)*g.roots[bottom+g.X].p),
            std::abs(g.roots[top+g.X].q-g.roots[bottom+g.X].q)});
    }
}
int run() {
    const Atlas coarse(1),fine(4);
    check_grid(coarse);check_grid(fine);
    for(const auto &r:fine.roots)check(r,{1,0},{1,0},Deform(0.));
    // Test all branches even in frames where the opacity is zero.
    for(int frame=0;frame<80*24;++frame){
        const double t=frame/24.;
        const Deform d(t);
        for(int a=0;a<5;++a)for(int b=0;b<5;++b){
            const Z pa=d.P(a),qb=d.Q(b);
            for(const auto &r:coarse.roots) check(r,pa,qb,d);
        }
    }
    std::cout<<std::scientific<<std::setprecision(5)
        <<"samples "<<count<<"\nmax |F| "<<worst
        <<"\nmax |F| / sum |z_j|^5 "<<relative
        <<"\nmax chart component error "<<coordinate
        <<"\nmax seam gap "<<seam<<'\n';
    return worst<1e-11 && relative<1e-12 && coordinate<1e-11 && seam<1e-12 ? 0:1;
}
}
int main(){ return audit::run(); }
