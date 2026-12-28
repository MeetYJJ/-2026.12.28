#include "gate.hpp"
#include "io.hpp"
int main(){
    using namespace snake;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV &in){
        Cloud map(m);
        for(const auto &z:in["cloud"])map.add(readVec<3>(z));
        map.build();
        V p=readVec<3>(in["p"]);
        double h=in["h"].asDouble();
        JsonV out;
        for(auto mode:{"line","arc","dense"}){
            JsonV start;
            start["stop"]="ray";start["tests"]=0;start["max_gap"]=-30.;
            out[mode]=tube::evaluate(map,p,h,-1.5,mode,start);
        }
        if(in.get("echo",false).asBool())for(auto &z:map.points)out["cloud"].append(arr(z));
        return out;
    });
}
