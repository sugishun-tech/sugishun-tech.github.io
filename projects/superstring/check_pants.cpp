// Compile independently with g++ -std=c++17 -O2 check_pants.cpp -o check_pants
#include "light.h"
#include "pants.h"
int main() {
    using namespace trousers;
    using Z=std::complex<double>;
    auto z=[](V p)->Z{return {p.x,-p.z};};
    double max_error=0., seam=0., high=0., wide=0., old=-h;
    int points=0;
    for(int frame=0;frame<1200;frame++) {
        Camera c(frame/24.);
        if (c.s<old || (frame==600 && c.s!=0.))return 1;
        old=c.s;
        for (int b:{-1,1}) {
            Z end=z(root(c.s,PI,b)), start=z(root(c.s,-PI,c.s<0?-b:b));
            seam=std::max(seam,std::abs(end-start));
            for(int j=0;j<=512;++j) {
                double th=theta_grid(j/256.-1.);
                V q=root(c.s,th,b),p=c.project(q);
                double e=std::abs(z(q)*z(q)-1.-std::polar(std::exp(-c.s),th));
                if(!std::isfinite(e+p.x+p.y))return 1;
                max_error=std::max(max_error,e);
                high=std::max(high,std::abs(p.y-.48));
                wide=std::max(wide,std::abs(p.x));
                points++;
            }
        }
    }
    std::cout<<"sampled vertices "<<points<<" max complex residual "<<max_error
        <<" seam distance "<<seam<<" projected max |x| "<<wide
        <<" max |y-0.48| "<<high<<"\n";
    return (max_error>1e-9 || seam>1e-10 || wide>7.6 || high>3.1);
}
