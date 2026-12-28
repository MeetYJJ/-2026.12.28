// First decision and subsequent decisions can use different frozen laws.
#include "solve.hpp"
#include "engine.hpp"
#include "io.hpp"
namespace snake {
struct Switch {
    Chosen old,next;
    JsonV law;
    int tick;
    bool now,later;
    Switch(const JsonV &opt,const JsonV &legacy):old(opt["old"],legacy),next(opt["next"],legacy),
        law(opt),tick(opt["tick"].asInt()),now(opt["now"].asBool()),later(opt["later"].asBool()){
        if(old.name!="R2"||next.name!="Area"||tick<0||tick>24)throw std::runtime_error("invalid substitution");
    }
    void decide(Bank &b)const{
        int k=b.r.tick;
        if(k<tick||(k==tick?!now:!later))old.decide(b);
        else next.decide(b);
    }
};
}
int main(){
    using namespace bench;
    auto config=jsonFile("config/arm.json");
    auto legacy=jsonFile("baseline/config/p0.json")["policy"];
    legacy["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV &j){
        auto c=config;if(j.isMember("override"))merge(c,j["override"]);
        Model m(c);
        auto world=World::parse(j["scene"]);
        Switch p(j["policy"],legacy);
        return runEpisode(m,c["sensor"],world,p,j["stream"].asUInt64(),false,false);
    });
}
