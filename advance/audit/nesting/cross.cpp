// Offline check of an unchanged successful motion against additional solids.
// No policy, PRNG, map or camera observations are linked to the solver.
#include "world.hpp"
#include "io.hpp"
using namespace bench;
int main(){
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV &query){
        auto world=World::parse(query["extra"]);
        JsonV results(Json::arrayValue);
        if(world.geom.empty())throw std::runtime_error("expected obstacles");
        for(auto &trial:query["motions"]){
            Node a=m.node();
            JsonV o;double low=inf;
            if(world.gap(a).d<=0.)throw std::runtime_error("invalid start");
            int k=0,j=-1,n=0,queries=0;
            bool ok=true;
            for(auto &action:trial){
                j=-1;
                for(auto &p:action){
                    ++j;++n;
                    auto b=m.node(readVec<10>(p["q"]),p["feed"].asDouble());
                    if(m.edge(a,b)!=OK)throw std::runtime_error("invalid edge");
                    auto v=sweep(m,world,a,b);
                    queries+=v.eval;
                    low=std::min(low,v.lower);
                    if(!v.pass){
                        o["status"]=v.uncertain?"uncertified":"contact";
                        o["tick"]=k;o["piece"]=j;
                        o["safe_t"]=v.last;o["until_t"]=v.first;
                        o["obj"]=v.obj;o["link"]=v.link;
                        a=m.interp(a,b,v.last);
                        o["stop"]=a.json();
                        ok=false;
                        break;
                    }
                    a=b;
                }
                if(!ok)break;
                ++k;
            }
            if(ok){
                if(a.st.tip.p.y()<310.||!(low>0.))throw std::runtime_error("original did not succeed");
                o["status"]="success";
            }
            o["y"]=a.st.tip.p.y();o["steps"]=n;o["lower"]=low;
            o["queries"]=queries;results.append(o);
        }
        return results;
    });
}

