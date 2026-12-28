#include "cones.hpp"
#include "io.hpp"

namespace tests {
using namespace snake;
using namespace silhouette;
void ensure(bool pass,const string&msg){if(!pass)throw std::runtime_error(msg);}
void verify(const Model &m){
    double r=88.*(1.-std::cos(.16))/.08+30.*std::sin(.16);
    double y=88.*std::sin(.16)/.08-176.+30.*(std::cos(.16)-1.);
    double largest=0.;
    for(int i=0;i<n;i++){
        auto p=m.node(posture(i));
        W s=unit2(2*pi*i/n);
        ensure((p.st.cam.p-up3(s*r,y)).norm()<1.e-9,"eye position");
        ensure((p.st.cam.front()-up3(s*std::sin(.16),std::cos(.16))).norm()<1.e-12,"optical axis");
        ensure(m.check(p)==OK&&m.edge(m.node(),p)==OK&&m.edge(p,m.node(Q::Zero(),2.))==OK,"start or center");
        for(int j=0;j<n;j++)if(i!=j){
            auto q=m.node(posture(j));ensure(m.edge(p,q)==OK,"inter-view edge");
            largest=std::max(largest,peak(q.l-p.l));
        }
    }
    std::cout<<"arm 16 views 240 transitions, excursion "<<largest<<" mm eye offset "<<r<<" mm axial "<<y<<" mm\n";
}
void grid(const Model &m){
    std::array<Pose,n+1> frames;
    for(int j=0;j<n;j++)frames[j]=m.node(posture(j)).st.cam;
    frames[n]=m.node().st.cam;
    auto inside=[](const Pose &cam,const V &p){
        V t=cam.R.transpose()*(p-cam.p);
        return t.y()>0&&std::abs(t.x())<=1.1*t.y()&&std::abs(t.z())<=.825*t.y()&&t.norm()<600.;
    };
    Rng rng(2800400);
    for(int k=0;k<64;k++){
        double angle=k<8?pi*k/4.:rng.uniform()*2*pi;
        double norm=k<8?0.:k<16?.78:rng.uniform();
        W u=unit2(angle)*norm;
        Union c(m,u);
        auto pair=c.best();
        int bins=k%8==0?131072:16384;
        std::array<std::array<int,n>,n> count{};
        int initial=0;
        // Independent construction by principal axes. The midpoint rule is
        // diagnostic only; analytic coverage drives the online policy.
        W ex=unit2(angle),ez(-ex.y(),ex.x());
        double axis=30.*std::hypot(1.,norm);
        V d=up3(u,1.).normalized();
        for(int j=0;j<bins;j++){
            double h=2*pi*(j+.5)/bins;
            W side0=axis*std::cos(h)*ex+30.*std::sin(h)*ez;
            for(int k=0;k<5;k++){
                double y=22.+11.*k;
                V x=up3((y+30.)*u+side0,y);
                V s=x+V(0.,30.,0.);
                ensure(std::abs(s.cross(d).norm()-30.)<1.e-9,"ellipse to ray");
                if(inside(frames[n],x)){initial++;continue;}
                std::array<bool,n> in;
                for(int a=0;a<n;a++)in[a]=inside(frames[a],x);
                for(int a=0;a<n;a++)for(int b=a;b<n;b++)count[a][b]+=in[a]||in[b];
            }
        }
        double delta=std::abs(initial/(5.*bins)-c.initial),alt=0.;
        for(int i=0;i<n;i++){
            auto next=c.best(i);
            ensure(i==next.first&&i!=next.second,"constrained choice");
            for(int j=i;j<n;j++){
                delta=std::max(delta,std::abs(count[i][j]/(5.*bins)-c.gain[i][j]));
                if(i!=j){
                    ensure(c.gain[pair.first][pair.second]>=c.gain[i][j]-1.e-10,"pair optimality");
                    ensure(c.gain[i][next.second]>=c.gain[i][j]-1.e-10,"second optimality");
                    alt=std::max(alt,count[i][j]/(5.*bins));
                }else ensure(c.gain[i][i]<=c.gain[c.one()][c.one()]+1.e-10,"single");
            }
        }
        double top=c.gain[pair.first][pair.second];
        ensure(delta<12./bins&&std::abs(top-alt)<12./bins,"dense agreement");
        std::cout<<k<<","<<u.x()<<","<<u.y()<<","<<bins<<","<<delta<<","<<c.initial<<","<<pair.first<<","<<pair.second<<","<<top<<","<<alt<<","<<c.pieces<<"\n";
    }
    std::cout<<"PASS 64 angular profiles, 8704 singleton/pair gains\n";
}
}
int main(){
    using namespace tests;
    std::cout<<std::setprecision(15);
    Model m(jsonFile("config/arm.json"));
    verify(m);grid(m);
}

