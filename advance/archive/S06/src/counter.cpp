#include "engine.hpp"
#include "io.hpp"
// Offline interventions change one choice, then resume the original
// controller with the acquired observations. Never linked into bin/sim.
namespace bench {
struct Override : Policy {
    int tick,index;
    Override(const JsonV &p,const JsonV &legacy,int step,int k):Policy(p,legacy),tick(step),index(k){}
    void decide(Bank &v)const{
        propose(v);
        if(v.r.tick==tick){
            if(index<0||index>=int(v.actions.size()))throw std::runtime_error("alternative missing");
            // Do not fall back to a different direction after a forced
            // request. Path failure belongs to this intervention.
            auto &p=v.actions[index];
            v.initial=index;
            if(v.connect(p)){
                v.chosen=index;v.path=p.via;v.path.push_back(p.x);
            }else v.error="path_budget";
        }else v.plan();
    }
};
}
int main(){
    using namespace bench;
    JsonV c=jsonFile("config/arm.json");
    auto legacy=jsonFile("baseline/config/p0.json")["policy"];
    legacy["compare"]=jsonFile("baseline/config/comparison.json");
    Model m(c);
    return streamio::run([&](const JsonV &j){
        auto w=World::parse(j["scene"]);
        Override o(j["policy"],legacy,j["tick"].asInt(),j["index"].asInt());
        return runEpisode(m,c["sensor"],w,o,j["stream"].asUInt64(),j["full"].asBool());
    });
}
