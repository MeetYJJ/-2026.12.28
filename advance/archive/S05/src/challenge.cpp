#include "external.hpp"
#include "io.hpp"
// Supplemental below-design widths, independent of final out-of-family set.
namespace bench {
inline JsonV narrow(const Model &m,const JsonV &job){
    int seed=job["seed"].asInt();string type=job["type"].asString();
    Source r(seed);
    for(int tries=1;tries<=3000;tries++){
        JsonV out;
        if(type=="slim"){
            Family f;if(!f.make(m,r))continue;
            for(auto &g:f.g){
                g.thick=r.u(1.5,4.);
                W center=midTrack(f.traj,g.c.y());
                W offset=unit2(r.u(0,2*pi))*r.u(.10,.85);
                g.c=up3(center+offset,g.c.y());
            }
            auto d=verify(m,f.frames(6,65),f.traj,.10);if(!d.ok)continue;
            out["cert"]=d.json();out["cert"]["source_attempts"]=f.tries;
            out["cert"]["attempts"]=tries;out["witness"]=trajectory(f.traj);
            for(int n:{2,6})for(double w:{65.,67.,69.}){
                auto b=f.frames(n,w);
                b.meta["n"]=n;b.meta["width"]=w;
                out["scenes"].append(b.json());
            }
        }else if(type=="weave"){
            Duct f;f.make(m,r);
            int i=0;
            for(auto &rod:f.ribs){
                rod.angle=(i++%2==0?pi:0)+r.u(-.08,.08);
                rod.depth=r.u(7.8,10.);
            }
            auto d=verify(m,f.build(10,84),f.traj,.10);if(!d.ok)continue;
            out["cert"]=d.json();out["cert"]["source_attempts"]=f.stats["attempts"];
            out["cert"]["attempts"]=tries;out["witness"]=trajectory(f.traj);
            for(int n:{4,10})for(double w:{84.,88.,92.}){
                auto b=f.build(n,w);auto u=verify(m,b,f.traj,.10);
                if(!u.ok)throw std::runtime_error("weave certificate failed");
                b.meta["cert"]=u.json();
                out["scenes"].append(b.json());
            }
        }else throw std::runtime_error("unsupported stress family");
        out["type"]=type;out["seed"]=seed;return out;
    }
    throw std::runtime_error("no narrow certificate within generation cap");
}
}
int main(){
    using namespace bench;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV &j){return narrow(m,j);});
}
