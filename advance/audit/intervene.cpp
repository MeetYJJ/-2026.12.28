#include "engine.hpp"
#include "io.hpp"
// Offline only. Interface permits a single change of heading at a fixed tick.
// No hidden world, distance oracle, or result enters the online policy.
namespace bench {
struct Change {
    Policy pi,all;
    int tick,slot;
    bool list;
    Change(const JsonV &j,const JsonV &p):pi(j["policy"],p),all(j["exhaustive"],p),
            tick(j["at"].asInt()),slot(j["order"].asInt()),list(j["list"].asBool()){
        if(pi.name!="R2"||all.name!="H0")throw std::runtime_error("unknown controller");
        JsonV q=all.law;q["method"]="R2";
        if(q!=pi.law)throw std::runtime_error("selected objectives differ");
    }
    void decide(Bank &v)const{
        if(!list && tick!=v.r.tick){pi.decide(v);return;}
        all.propose(v);
        if(list){
            v.plan();
            int winner=-1;
            for(int i=0;i<int(v.actions.size());++i){
                auto &p=v.actions[i];JsonV c;
                c["order"]=p.order;c["q"]=arr(p.x.q);c["u"]=arr(p.requested);
                c["ds"]=p.ds;c["rank"]=p.rank;c["score"]=p.score;c["gap"]=p.clear;
                c["origin"]=p.origin;v.extra["alternatives"].append(c);
                if(i==v.chosen)winner=p.order;
            }
            v.extra["chosen_order"]=winner;
            return;
        }
        if(slot<0)throw std::runtime_error("slot missing");
        for(int i=0;i<int(v.actions.size());++i){
            auto &p=v.actions[i];
            if(p.order!=slot)continue;
            v.initial=i;v.extra["forced"]=slot;
            if(v.connect(p)){
                v.chosen=i;v.path=p.via;v.path.push_back(p.x);
            }else v.error="path_budget";
            return;
        }
        throw std::runtime_error("no such alternative");
    }
    // Only used to configure the history point cache in runEpisode.
    const JsonV &law=pi.law;
};
}
int main(){
    using namespace bench;
    auto c=jsonFile("config/arm.json");Model m(c);
    auto p=jsonFile("baseline/config/p0.json")["policy"];
    p["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV &j){
        auto w=World::parse(j["scene"]);Change pred(j,p);
        return runEpisode(m,c["sensor"],w,pred,j["stream"].asUInt64(),j["full"].asBool());
    });
}

