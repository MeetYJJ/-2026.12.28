// Offline only. Replay recorded configurations and return the source of
// every thin-layer witness. No branch here ever submits an action.
#include "mixed.hpp"
#include "engine.hpp"
#include "io.hpp"
int main(){
    using namespace bench;
    auto cfg=jsonFile("config/arm.json");
    Model m(cfg);
    return streamio::run([&](const JsonV&j){
        bool empty=j.get("open",false).asBool();
        auto world=World::parse(j["scene"]);
        Memory mem(m,cfg["sensor"]);
        Track trail{{m.node().st.tip.p}};
        aperture::Sections<30> cells;
        int tick=0;
        JsonV out;
        for(auto &state:j["poses"]){
            Q q=state.isNumeric()?
              (state.asInt()<0?Q::Zero():aperture::motion(30.*unit2(state.asInt()*pi/4.),true)):
              readVec<10>(state);
            Node at=m.node(q,0.);
            if(m.check(at)!=OK)throw std::runtime_error("invalid probe");
            mem.z=empty?std::vector<double>(m.cam.rays.size(),600.):world.sense(m.cam,at.st);
            Request r{m,at,mem,trail,W::Zero(),tick,0};
            cells.add(r);
            JsonV row;
            row["q"]=arr(q);row["near_pixels"]=Relay::countNear(r);
            row["eye"]=arr(at.st.cam.p);row["f"]=arr(at.st.cam.R.col(1));
            row["up"]=arr(at.st.cam.R.col(2));
            if(!empty)row["depth"]=arr(mem.z);
            row["bound"]=arr(cells.row());
            ++tick;
            out["steps"].append(row);
        }
        out["grid"]=cells.details();
        return out;
    });
}

