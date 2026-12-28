#include "intervene.hpp"
#include "engine.hpp"
#include "io.hpp"
int main(){
    using namespace bench;
    auto cfg=jsonFile("config/arm.json");
    auto p=jsonFile("baseline/config/p0.json")["policy"];
    p["compare"]=jsonFile("baseline/config/comparison.json");
    Camera source(cfg["sensor"]);
    if(source.w!=64||source.h!=48)throw std::logic_error("W64 must be nominal");
    return streamio::run([&](const JsonV &j){
        JsonV c=cfg;if(j.isMember("override"))merge(c,j["override"]);
        Model model(c);
        auto &a=model.cam;
        if(a.w==40&&a.h==30&&a.tx==.6875&&a.tz==.515625){
            for(int y=0;y<a.h;y++)for(int x=0;x<a.w;x++){
                auto &d=a.rays[y*40+x];
                const auto &u=source.rays[(y+9)*64+(x+12)];
                if((u-d).norm()>1.e-14)throw std::logic_error("cropped rays");
                d=u;
            }
        }
        auto w=World::parse(j["scene"]);Condition selector(j["policy"],p);
        return runEpisode(model,c["sensor"],w,selector,j["stream"].asUInt64(),j["full"].asBool(),j["one"].asBool());
    });
}
