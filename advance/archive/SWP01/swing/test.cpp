// Numerical regression independent of the closed-loop labels.
#include "controller.hpp"
#include "io.hpp"
#include <random>
#include <cassert>
#include <iostream>
int main(){
    using namespace snake;
    using chamber::Envelope;
    Model m(jsonFile("config/arm.json"));
    std::mt19937_64 rnd(801127);
    auto u=[&](double lo,double hi){return lo+(hi-lo)*std::generate_canonical<double,53>(rnd);};
    auto sample=[&](double peak){
        Q q;
        for(int j=0;j<5;j++)q.segment<2>(2*j)=unit2(u(-pi,pi))*u(0.,peak);
        return q;
    };
    double maxRatio=0,least=inf;
    int probes=0,ndisk=0;
    // Check the continuous interpolation bound for arcs and edge time
    // at arbitrary rectangular cells up to 25 degrees combined bend.
    for(int j=0;j<1024;j++){
        Node a=m.node(sample(25*deg),u(0.,280.));
        Node b=m.node(sample(25*deg),a.s+u(0.,22.));
        double t0=u(0.,.65),t1=u(t0,1.);
        Node x=m.interp(a,b,t0),y=m.interp(a,b,t1);
        int i=int(rnd()%5);
        double l=u(0.,.75),r=u(l,1.);
        double error=Envelope::temporal(x,y,i)+Envelope::curved(x,y,i,r-l);
        for(int k=0;k<8;k++){
            double f=u(0.,1.);
            auto node=m.interp(a,b,t0+f*(t1-t0));
            for(int step=0;step<8;step++){
                double v=u(0.,1.);
                V interp=(1.-f)*((1.-v)*x.arc[i].at(l)+v*x.arc[i].at(r))+
                         f*((1.-v)*y.arc[i].at(l)+v*y.arc[i].at(r));
                double q=(node.arc[i].at(l+v*(r-l))-interp).norm();
                assert(q<=error+1.e-9);
                maxRatio=std::max(maxRatio,q/error);
                probes++;
            }
        }
    }
    aperture::Row h;
    Node home=m.node(Q::Zero(),0.),out=m.node(Q::Zero(),100.);
    h.fill(30.001);assert(Envelope(m,h).edge(home,out));
    h.fill(29.999);assert(!Envelope(m,h).edge(home,out));
    // Both endpoints pass. A deliberately crooked bridge does not.
    Q q=Q::Zero();q[0]=.064;
    Candidate p;p.x=out;p.via={m.node(q,52.)};
    h.fill(32.);
    Envelope bad(m,h);
    assert(!bad.path(home,p)&&bad.denied==1&&bad.tried==1&&bad.first==p.order);
    // All bends and depths allowed in ordinary feedback. Validate every
    // acceptance against additional direct center samples and normals.
    int accepted=0,reject=0,limits=0;
    for(int j=0;j<400;j++){
        W off=unit2(u(0.,2*pi))*u(0.,12.);
        double gap=u(31.,46.);
        for(int k=0;k<144;k++)h[k]=gap+aperture::normal(k).dot(off);
        Node a=m.node(sample(.045),u(2.,92.));
        Node b=m.node(a.q+.4*sample(.05),a.s+u(0.,22.));
        Envelope g(m,h);
        if(!g.edge(a,b)){++reject;limits+=g.stops;continue;}
        accepted++;
        for(int it=0;it<=17;it++){
            Node x=m.interp(a,b,it/17.);
            for(auto &arc:x.arc)for(int n=0;n<=24;n++){
                V v=arc.at(n/24.);
                double dy=std::abs(v.y()-21.);
                double d2=std::max(0.,dy-15.);
                if(d2>30.)continue;
                double r=std::sqrt((30.-d2)*(30.+d2));
                W w=side(v);
                for(int k=0;k<144;k+=3){
                    W norm=unit2(2*pi*(k+u(0.,1.))/144.);
                    double margin=h[k]-norm.dot(w)-r;
                    assert(margin>0.);
                    least=std::min(margin,least);
                    ++ndisk;
                }
            }
        }
    }
    assert(accepted>20&&reject>20&&ndisk>10000);
    aperture::Sections<30> gate;
    for(auto &x:gate.lower)x.fill(42.);
    double r=30.*std::hypot(1.,.16)+2.62+36.*.16;
    assert(std::abs(chamber::room(gate)-(42.-r))<1.e-10);
    gate.lower[29][51]=r;
    assert(!(chamber::room(gate)>1.e-6));
    gate.lower[29][51]+=1.01e-6;
    assert(chamber::room(gate)>1.e-6);
    std::cout<<"PASS "<<probes<<" positions "<<maxRatio<<" largest ratio, "
       <<accepted<<" accepted "<<reject<<" rejected "<<limits<<" at cap "
       <<ndisk<<" disk probes "<<least<<" smallest spare mm, bridge rejected\n";
}

