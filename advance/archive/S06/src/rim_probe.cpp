#include "world.hpp"
#include "observed.hpp"
#include "io.hpp"
int main(){
    using namespace bench;
    auto c=jsonFile("config/arm.json");Model m(c);Grid g(c["sensor"]);Integrator integrator(g);
    return streamio::run([&](const JsonV &j){
        auto w=World::parse(j["scene"]);
        std::set<int> wanted;
        for(auto &p:j["rim"])wanted.insert(g.key(readVec<3>(p)));
        JsonV v;v["unique"]=int(wanted.size());v["total"]=int(j["rim"].size());
        for(auto name:{"base","peek"}){
            auto &s=j[name];
            if(s.isNull()){v[name]=0;continue;}
            Node a=m.node(readVec<10>(s["q"]),s["feed"].asDouble());
            auto f=integrator.observe(m.cam,a.st.cam,w.sense(m.cam,a.st));
            int count=0;
            for(int k:f.hit)count+=wanted.count(k);
            for(int k:f.cleared)count+=wanted.count(k);
            if(count>int(wanted.size()))throw std::runtime_error("duplicate visible cells");
            v[name]=count;
        }
        return v;
    });
}
