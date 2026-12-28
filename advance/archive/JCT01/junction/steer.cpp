#include "transfer.hpp"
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
        Transfer p(j["policy"],legacy);
        auto world=World::parse(j["scene"]);
        return runEpisode(m,c["sensor"],world,p,j["stream"].asUInt64(),j["full"].asBool(),j["one"].asBool());
    });
}
