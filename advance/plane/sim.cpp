#include "section.hpp"
#include "engine.hpp"
#include "io.hpp"
int main(){
    using namespace bench;
    const auto config=jsonFile("config/arm.json");
    auto legacy=jsonFile("baseline/config/p0.json")["policy"];
    legacy["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV &j){
        auto c=config;if(j.isMember("override"))merge(c,j["override"]);
        Model m(c);
        SectionPolicy policy(j["policy"],legacy);
        if(j.isMember("synthetic")){
            int tick=0;
            JsonV z;
            for(auto &f:j["synthetic"]){
                vector<V> pts;M R;
                for(auto &p:f["points"])pts.push_back(readVec<3>(p));
                for(int i=0;i<3;i++)R.col(i)=readVec<3>(f["R"][i]);
                z.append(policy.section(pts,readVec<3>(f["o"]),R,tick++).json());
            }
            return z;
        }
        if(!m.fit.on)throw std::runtime_error("shared fitting required");
        auto w=World::parse(j["scene"]);
        return runEpisode(m,c["sensor"],w,policy,j["stream"].asUInt64(),j["full"].asBool(),j["one"].asBool());
    });
}
