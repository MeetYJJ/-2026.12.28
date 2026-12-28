#include "engine.hpp"
#include "io.hpp"
// Compiled once for each constitutive model. Only the path search order of
// the first two ranked proposals on tick zero changes.
namespace snake {
struct Opening {
    Policy later,full;
    JsonV law;
    bool swap;
    Opening(JsonV value,const JsonV &legacy):later(value["r2"],legacy),full(value["h0"],legacy),
        law(value),swap(value["swap"].asBool()){
        JsonV a=full.law;
        a["method"]="R2";
        if(later.name!="R2"||full.name!="H0"||a!=later.law)
            throw std::runtime_error("different policy settings");
    }
    void decide(Bank &b)const{
        if(b.r.tick!=0){later.decide(b);return;}
        full.base(b);
        vector<int> rank(b.actions.size());
        std::iota(rank.begin(),rank.end(),0);
        std::stable_sort(rank.begin(),rank.end(),[&](int x,int y){return b.actions[x].score>b.actions[y].score;});
        for(int k=0;k<int(rank.size());k++){
            auto &u=b.actions[rank[k]];
            if(!std::isfinite(u.score)||u.score<=-inf/2)throw std::runtime_error("not a ranked heading");
            if(k<2){
                JsonV v;
                v["order"]=u.order;v["score"]=u.score;v["ds"]=u.ds;v["u"]=arr(u.requested);
                b.extra["before"].append(v);
            }
        }
        if(rank.size()>=2&&swap)std::swap(rank[0],rank[1]);
        for(int k=0;k<int(rank.size());k++)b.actions[rank[k]].rank=k;
        for(int i:rank){
            auto &u=b.actions[i];
            if(b.initial<0)b.initial=i;
            if(b.connect(u)){
                b.extra["slot"]=u.order;
                b.chosen=i;b.path=u.via;b.path.push_back(u.x);return;
            }
        }
        if(b.error.empty())b.error=rank.empty()?"no_endpoint":"path_budget";
    }
};
}
int main(){
    using namespace bench;
    auto params=jsonFile("config/arm.json");
    auto original=jsonFile("baseline/config/p0.json")["policy"];
    original["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV &j){
        auto c=params;if(j.isMember("override"))merge(c,j["override"]);
        Model m(c);
        Opening pi(j["policy"],original);
        auto w=World::parse(j["scene"]);
        return runEpisode(m,c["sensor"],w,pi,j["stream"].asUInt64(),j["full"].asBool(),j["one"].asBool());
    });
}

