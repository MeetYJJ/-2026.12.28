// Additional timing arm for the mobile tentacle adaptation. Prebuild all
// stationary stencils in an empty map. Carry no measurements across episodes.
#include "engine.hpp"
#include "io.hpp"
int main(){
    using namespace bench;
    JsonV cfg=jsonFile("config/arm.json");
    auto settings=jsonFile("baseline/config/p0.json")["policy"];
    settings["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV &j){
        Model m(cfg);Policy p(j["policy"],settings);
        if(j["warm"].asBool()){
            if(p.name!="TBSc")throw std::runtime_error("unexpected precompute");
            Node x=m.node();Memory empty(m,cfg["sensor"]);
            Track track{{x.st.tip.p}};Bank b({m,x,empty,track,W::Zero(),0,0});
            Tentacle t(b.r,p.law,&p.stencils);
            b.enumerate({},12,[&](W u,double,const char*){t.features(u);});
            if(p.stencils.value.size()!=49)throw std::runtime_error("stencil count");
        }
        auto world=World::parse(j["scene"]);
        return runEpisode(m,cfg["sensor"],world,p,j["stream"].asUInt64());
    });
}

