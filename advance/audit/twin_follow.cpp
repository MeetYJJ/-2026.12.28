// Second constructive control. A slower lateral ramp stays on the F01 bank lattice.
#include "engine.hpp"
#include "io.hpp"
using namespace bench;
using namespace snake;
struct Ramp {
    JsonV law;
    explicit Ramp(JsonV p):law(p){}
    void decide(Bank &v)const{
        auto &r=v.r;
        int near=0;
        for(double x:r.mem.z)near+=(x>0&&x<30);
        v.extra["near"]=near;
        int j=int(std::lround(r.a.s/22));
        int looks=r.tick-j;
        double side=law["side"].asDouble();
        bool active=law["active"].asBool();
        W u(0.,0.);double ds=22;
        if(active&&r.tick==0){
            u[0]=side*.78;ds=0;
            v.extra["peek"]=true;
        }else if(active&&r.tick==1&&near>0){
            u=W(-side*std::cos(pi/6)*.78,.39);ds=0;
        }else if(looks==2){
            if(!j)u=W(-side*std::cos(pi/6)*.51,-.255);
            else if(j<4)u[0]=-side*.32;
        }else{
            if(!j)u[0]=side*(active?-.32:.51);
            else if(j<=2)u[0]=side*.32;
            else if(j==3)u[0]=side*.16;
        }
        // Check the commanded speed and direction are in the real discrete library.
        bool contained=false;
        v.enumerate({W::Zero()},12,[&](W w,double d,string){
            if((u-w).norm()<1e-12&&std::abs(ds-d)<1e-12){contained=true;u=w;}
        });
        if(!contained)throw std::runtime_error("not in bank");
        v.extra["speed"]=arr(u);v.extra["step"]=ds;
        auto idx=v.add(u,ds,"bank");
        if(idx>=0)v.actions[idx].score=1;
        v.plan();
    }
};
int main(){
    auto cfg=jsonFile("config/arm.json");Model m(cfg);
    return streamio::run([&](const JsonV &j){
        auto w=World::parse(j["scene"]);
        Ramp o(j["policy"]);
        return runEpisode(m,cfg["sensor"],w,o,j["stream"].asUInt64(),j["full"].asBool());
    });
}

