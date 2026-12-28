#include "duet.hpp"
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
        if(in.isMember("probe")){
            const auto &s=in["probe"];W v=readVec<2>(s["v"]);
            double a=s["a"].asDouble(),x=s["x"].asDouble(),y=s["y"].asDouble();
            double C=tube::curvatureEnvelope();
            auto u=duet::make(readVec<3>(in["cloud"][0]),0,p,v,a,x,h,C);
            auto w=duet::make(readVec<3>(in["cloud"][1]),1,p,v,a,y,h,C);
            auto q=duet::combine(u,w,s["w"].asDouble(),a,h,C);
            out["B"]=q.B;out["separate"]=q.separate;
            out["one"]=u.solo;out["two"]=w.solo;
            return out;
        }
        for(auto mode:{"line","arc","solo","joint"}){
            JsonV start;
            start["stop"]="ray";start["tests"]=0;start["max_gap"]=-30.;
            string k=mode;
            if(k=="line"||k=="arc")out[k]=tube::evaluate(map,p,h,-1.5,k,start);
            else out[k]=duet::decide(map,p,h,k,start);
        }
        if(in.get("echo",false).asBool())for(auto &z:map.points)out["cloud"].append(arr(z));
        return out;
    });
}
