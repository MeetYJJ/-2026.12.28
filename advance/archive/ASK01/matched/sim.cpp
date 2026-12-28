// Unmodified R4 trigger. Counterfactual controls for the single stop only.
// All decisions still use the ordinary geometric model, solver and sensor.
#include "engine.hpp"
#include "io.hpp"
namespace bench {
struct Condition: Policy {
    string control;
    mutable bool spent=false;
    Condition(const JsonV &a,const JsonV &p):Policy(a,p),control(a.get("condition","").asString()){}
    void decide(Bank &b)const{
        if(control.empty()){Policy::decide(b);return;}
        if(name!="R4")throw std::runtime_error("unexpected trigger");
        if(spent){Bounded(b).run(law);return;}
        Policy::decide(b);
        if(!b.extra.get("peek",false).asBool())return;
        spent=true;
        const int original=b.chosen,before=b.extra["before"].asInt();
        auto &prev=b.actions[before];
        auto &r=b.r;
        if(prev.ds<=0||b.actions[original].ds!=0)throw std::runtime_error("bad stop");
        auto take=[&](int i){
            b.chosen=i;
            auto &v=b.actions[i];
            b.path=v.via;b.path.push_back(v.x);
            b.extra["slot"]=v.order;b.extra["intervention"]=control;
        };
        b.extra["original_slot"]=b.actions[original].order;
        if(control=="Drop"){take(before);return;}
        // Inspect materializes every legal zero-feed candidate before a peek.
        // Reuse the same endpoints and the same local solver. Keep the exact
        // R4 route to its own candidate even when its path needed a bridge.
        vector<int> ids;
        for(int i=0;i<int(b.actions.size());i++)if(b.actions[i].ds==0)ids.push_back(i);
        std::sort(ids.begin(),ids.end(),[&](int i,int j){return b.actions[i].order<b.actions[j].order;});
        b.extra["eligible"]=int(ids.size());
        auto a=r.m.at(r.a.s);
        P0 p(a,r.m.cam,r.mem.grid,r.a.q,legacy,r.rng);
        Rng rng(r.rng+11521573ULL*law.get("repeat",1).asUInt());
        for(int k:ids){
            auto &v=b.actions[k];Proposal prop;prop.q=v.x.q;
            if(control=="PS"||control=="PF"){
                auto g=p.score(prop,v.x.st);v.score=control=="PS"?g.S:g.F;
                v.terms["original_terms"]=g.json();
            }else if(control=="Align")v.score=-(side(v.x.st.tip.p)-side(prev.x.st.tip.p)).squaredNorm();
            else if(control=="Small")v.score=-(v.x.q-r.a.q).squaredNorm();
            else if(control=="Draw")v.score=rng.uniform();
            else throw std::runtime_error("unknown stop regime");
        }
        std::stable_sort(ids.begin(),ids.end(),[&](int a,int d){return b.actions[a].score>b.actions[d].score;});
        int rank=0;
        for(int k:ids){
            auto &v=b.actions[k];v.rank=rank++;
            if(k!=original){
                v.bridges=0;v.via.clear();v.why=OK;
                b.rand=Rng(r.rng);
                if(!b.connect(v))continue;
            }
            v.origin="matched";
            take(k);return;
        }
        throw std::runtime_error("original opportunity missing");
    }
};
}
int main(){
    using namespace bench;
    auto cfg=jsonFile("config/arm.json");Model model(cfg);
    auto p=jsonFile("baseline/config/p0.json")["policy"];
    p["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV &j){
        auto w=World::parse(j["scene"]);Condition selector(j["policy"],p);
        return runEpisode(model,cfg["sensor"],w,selector,j["stream"].asUInt64(),j["full"].asBool(),j["one"].asBool());
    });
}

