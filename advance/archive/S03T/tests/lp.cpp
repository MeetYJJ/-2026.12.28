#include "work_lp.hpp"
#include "io.hpp"
using namespace snake;
int main(){
    auto cfg=jsonFile("config/arm.json");
    Model m(cfg);Rng rng(64529);
    double err=0;
    for(int i=0;i<500;i++){
        Q q=.13*rng.noise();Q v=rng.noise().normalized();double h=2e-6;
        auto a=m.node(q),u=m.node(q+v*h),w=m.node(q-v*h);
        for(int k=0;k<20;k++){
            double num=(u.l[k]-w.l[k])/(2*h);
            err=std::max(err,std::abs(num-cordJac(m,a,k).head<10>().dot(v)));
        }
    }
    if(err>2e-6)return 2;
    std::cerr<<"PASS 10000 analytical cable derivatives, maximum error "<<err<<std::endl;
    return streamio::run([&](const JsonV &j){
        LinearWork lp;
        if(j.isMember("target")){
            lp.target=readVec<11>(j["target"]);
            for(auto &p:j["rows"])lp.le(readVec<11>(p[0]),p[1].asDouble());
        }else{
            Node x=m.node();
            if(j["type"].asInt()>0){
                do{x=m.node(.19*rng.noise(),150*rng.uniform());}while(m.check(x)!=OK);
            }
            Track f{{x.st.tip.p}};Memory mem(m,cfg["sensor"]);
            for(int k=0;k<250;k++){
                V p(70*rng.gaussian(),120*rng.gaussian(),70*rng.gaussian());
                if(p.norm()>34)mem.cloud.add(p+x.st.tip.p);
            }
            mem.cloud.build();
            Bank b({m,x,mem,f,W::Zero(),0,0});
            Work field(x,mem.cloud,V(0,330,0),M::Identity(),67,8700);
            lp=maxWork(b,field,25,.14,true);
        }
        JsonV v=lp.solve().json();v["target"]=arr(lp.target);v["rhs"]=arr(lp.rhs);
        for(auto &x:lp.lhs)v["lhs"].append(arr(x));
        return v;
    });
}
