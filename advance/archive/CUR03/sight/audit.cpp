#include "inspect.hpp"
#include "world.hpp"
#include "io.hpp"
// Offline only. Recover the common prefix from raw executed states and
// the hidden scene, then cast the sensor from both actually reached poses.
int main(){
    using namespace bench;
    auto c=jsonFile("config/arm.json");Model m(c);Grid g(c["sensor"]);Integrator integrator(g);
    return streamio::run([&](const JsonV &x){
        auto w=World::parse(x["scene"]);
        auto decode=[&](const JsonV &s){
            return m.node(readVec<10>(s["q"]),s["feed"].asDouble());
        };
        Memory mem(m,c["sensor"]);mem.grid.init(m.node().st,"optimistic");
        for(auto &s:x["states"]){
            auto p=decode(s);
            mem.update(m,p,w.sense(m.cam,p.st));
        }
        if(mem.roi!=x["seen"].asInt())throw std::runtime_error("ROI mismatch");
        std::set<int> ids;
        for(auto &k:x["shell"]){
            int i=k.asInt();
            if(i<0||i>=g.size||mem.grid.label[i]!=unknown||!ids.insert(i).second)
                throw std::runtime_error("shell point violates history");
        }
        JsonV out;
        for(string tag:{"active","zero"}){
            auto &e=x[tag];
            int hit=0,open=0,predicted=0,both=0;
            if(!e["command"].isNull()){
                auto p=decode(e["command"]);
                std::set<int> rays;
                for(int i:ids){
                    V a=g.center(i);
                    if(field(m.cam,p.st.cam,a)&&predictedClear(mem,p.st.cam,a))rays.insert(i);
                }
                predicted=int(rays.size());
                if(e["arrived"].asBool()){
                    auto f=integrator.observe(m.cam,p.st.cam,w.sense(m.cam,p.st));
                    for(int i:f.hit)if(ids.count(i)){hit++;both+=int(rays.count(i));}
                    for(int i:f.cleared)if(ids.count(i)){open++;both+=int(rays.count(i));}
                }
            }
            if(hit+open>int(ids.size()))throw std::runtime_error("duplicate cell");
            out[tag+"_hit"]=hit;out[tag+"_free"]=open;out[tag+"_actual"]=hit+open;
            out[tag+"_predicted"]=predicted;out[tag+"_both"]=both;
        }
        return out;
    });
}
