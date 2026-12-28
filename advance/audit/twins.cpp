// Handcrafted witnesses of distinguishability. No free sensing or global geometry.
#include "engine.hpp"
#include "io.hpp"
using namespace bench;
using namespace snake;
struct Observe {
    JsonV law;
    explicit Observe(JsonV p):law(p){}
    void decide(Bank &v)const{
        auto &r=v.r;
        bool follow=law["follow"].asBool();
        double side=law["side"].asDouble();
        bool active=law["active"].asBool();
        int near=0;
        for(double x:r.mem.z)near+=(x>0&&x<30);
        v.extra["near"]=near;
        int idx;
        if(r.tick==0&&active){
            idx=v.add(W(side*.78,0),0,"bank");
            v.extra["peek"]=true;
        }else if(follow){
            if(active&&r.tick==1&&near>0){
                idx=v.add(W(-side*std::cos(pi/6)*.78,.39),0,"bank");
            }else{
                // The second look, when present, leaves a positive z offset.
                double s=r.a.s>0?(r.a.st.tip.p.x()>0?1.:-1.):
                         (active&&r.tick>1?-side:side);
                idx=v.add(W((r.a.s<44?.78:0.)*s,0),22,"bank");
            }
        }else{
            Q q=Q::Zero();
            double s=active&&near>0?-side:side;
            q[0]=r.a.s>0?r.a.q[0]:-.1*s;
            idx=v.direct(q,22,"tilt");
        }
        if(idx>=0)v.actions.at(idx).score=1;
        v.plan();
    }
};
int main(){
    auto cfg=jsonFile("config/arm.json");Model m(cfg);
    return streamio::run([&](const JsonV &j){
        auto w=World::parse(j["scene"]);
        Observe o(j["policy"]);
        return runEpisode(m,cfg["sensor"],w,o,j["stream"].asUInt64(),j["full"].asBool());
    });
}

