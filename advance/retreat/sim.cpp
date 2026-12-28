#include "lift.hpp"
#include "engine.hpp"
#include "io.hpp"
int main(int argc,char **argv){
    using namespace bench;
    JsonV config=jsonFile(argc>1?argv[1]:"config/arm.json");
    auto legacy=jsonFile("baseline/config/p0.json")["policy"];
    legacy["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV &j){
        auto c=config;if(j.isMember("override"))merge(c,j["override"]);
        Model m(c);auto world=World::parse(j["scene"]);
        BackView p(j["policy"],legacy);
        const std::set<string> allowed={"Aperture","Retreat","R2","R4","TBSc","Contour","Q8"};
        if(!allowed.count(p.name))throw std::runtime_error("unknown policy");
        return runEpisode(m,c["sensor"],world,p,j["stream"].asUInt64(),j["full"].asBool(),j["one"].asBool());
    });
}

