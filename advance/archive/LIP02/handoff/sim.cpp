#include "rule.hpp"
// The already frozen constructive witness is also run verbatim.
#define main ramp_console_not_invoked
#include "../audit/twin_follow.cpp"
#undef main
int main(){
    auto cfg=jsonFile("config/arm.json");Model m(cfg);
    auto legacy=jsonFile("baseline/config/p0.json")["policy"];
    legacy["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV &j){
        auto w=World::parse(j["scene"]);
        auto law=j["policy"];
        auto evaluate=[&](const auto &user){
            return runEpisode(m,cfg["sensor"],w,user,j["stream"].asUInt64(),j["full"].asBool());
        };
        if(law["method"]=="Handoff")return evaluate(Handoff(law,legacy));
        if(law["method"]=="Entrance")return evaluate(Entrance(law,legacy));
        if(law["method"]=="Ramp")return evaluate(Ramp(law));
        return evaluate(Policy(law,legacy));
    });
}

