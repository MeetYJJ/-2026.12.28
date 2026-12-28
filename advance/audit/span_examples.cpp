// Endpoints alone can miss drive motion even if they suffice for the limits.
#include "model.hpp"
#include <stdexcept>
using namespace snake;
void verify(bool c,const char* s){if(!c)throw std::logic_error(s);}
int main(){
    auto cfg=jsonFile("config/arm.json");
    Model m(cfg);JsonV d;
    Q q=Q::Zero();q[0]=.125;q[2]=-.125;
    auto x=m.node(q),y=m.node(-q);
    verify(m.check(x)==OK&&m.check(y)==OK&&m.edge(x,y)==OK,"example");
    auto v=x;double tv=0.,error=0;
    for(int j=0;j<=100;j++){
        double t=j/100.;auto u=m.interp(x,y,t);
        double cl=64*(std::cos(.125*(2*t-1)/2)-1);
        error=std::max(error,std::abs(cl-u.l[8]));
        tv+=std::abs(v.l[8]-u.l[8]);v=u;
        JsonV row;row["t"]=t;row["value"]=u.l[8];row["analytic"]=cl;
        d["edge"].append(row);
    }
    d["a"]=x.json(true);d["b"]=y.json(true);
    d["variation"]=tv;d["error"]=error;
    d["net"]=y.l[8]-x.l[8];
    verify(error<1e-11&&tv>.24&&std::abs(y.l[8]-x.l[8])<1.e-12,"cross check");
    for(double angle:{.08,.12,.15,.18,.22,.26,.3,.42}){
        q.setZero();
        for(int i=0;i<5;i++)q[2*i]=angle;
        auto b=m.node(q);JsonV r;
        r["q"]=arr(q);r["angle"]=angle;r["peak_deg"]=maxBend(q)/deg;
        r["peak_mm"]=peak(b.l);r["local"]=b.local;r["result"]=label(m.check(b));
        d["uniform"].append(r);
        verify(b.local<11&&maxBend(q)/deg<25,"local");
    }
    Q z=Q::Zero();z[0]=z[2]=z[4]=z[6]=z[8]=.115;
    auto a=m.node(),b=m.node(z);
    verify(m.check(b)==OK&&m.edge(a,b)==SLEW,"slew example");
    d["change"]=b.json(true);d["rejected"]=label(m.edge(a,b));
    std::cout<<d<<'\n';
}

