#include "controller.hpp"
#include "engine.hpp"
#include "io.hpp"
int main(int argc,char **argv){
    using namespace bench;
    auto config=jsonFile(argc>1?argv[1]:"config/arm.json");
    auto legacy=jsonFile("baseline/config/p0.json")["policy"];
    legacy["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV&j){
        auto c=config;if(j.isMember("override"))merge(c,j["override"]);
        Model m(c);
        auto world=World::parse(j["scene"]);
        auto evaluate=[&](const auto &p){
            return runEpisode(m,c["sensor"],world,p,j["stream"].asUInt64(),j["full"].asBool(),j["one"].asBool());
        };
        if(j["policy"]["method"]=="Survey")return evaluate(snake::Survey(j["policy"],legacy));
        return evaluate(Swing(j["policy"],legacy));
    });
}

