#pragma once
#include "strategy.hpp"

namespace snake {
// The original Entrance is used for offset recovery, progression, all
// adaptive evaluations, and the post-inspection R2 control. This wrapper
// adds two controls: a replay of fixed headings and an observed-point switch.
struct Handoff {
    JsonV law;
    mutable Entrance active;
    Handoff(JsonV opt,const JsonV &legacy):law(opt),active(opt,legacy){
        if(active.back.name!="R2"||active.delegate)throw std::runtime_error("control settings");
        if(!active.adapt&&active.limit!=int(law["degrees"].size()))throw std::runtime_error("scan length");
    }
    void decide(Bank &v)const{
        auto &r=v.r;
        if(!active.committed){
            if(r.tick<active.limit){
                if(!active.adapt){
                    double a=law["degrees"][r.tick].asDouble();
                    W u=active.velocity(r,a*pi/180.);
                    if(u.norm()>.78000001)throw std::runtime_error("bad scan step");
                    int i=v.add(u,0,"entry_look");
                    if(i>=0)v.actions[i].score=1;
                    v.plan();v.extra["peek"]=true;
                    return;
                }
                auto d=active.offset(r.mem);
                v.extra["offset"]=arr(d.w);v.extra["fit"]=d.feasible;
                v.extra["layer_points"]=d.points;v.extra["offset_trials"]=d.calls;
                v.extra["offset_clear"]=d.clearance;
                if(active.inspect(v,d))return;
                // No positive feasible look. LIP01 would commit on this tick.
                active.limit=r.tick;
            }
            if(law.get("gate",false).asBool()){
                auto d=active.offset(r.mem);
                v.extra["at_switch"]=d.points;
                active.delegate=(d.points==0);
                v.extra["use_r2"]=active.delegate;
            }
        }
        active.decide(v);
    }
};
} // namespace snake

