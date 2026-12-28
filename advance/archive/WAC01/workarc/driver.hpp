#pragma once
#include "dual.hpp"
#include "cover.hpp"
#include "arcwork.hpp"
#include "p0.hpp"

namespace snake {
struct Ensemble:Horizon {
    using Horizon::Horizon;
#include "field.inc"
    void sense(Bank &v)const{
        if(name=="Work"||name=="VisualWork"){total(v);v.plan();return;}
        if(name=="LP"){continuousWork(v,law);v.plan();return;}
        if(name=="P0"||name=="P0F"){
            auto &r=v.r;const auto &a=r.a;const auto &m=r.m;
            // Use Arm solely for reach, frame origin and angle limits.
            // Replace both derived rigid states before generating even
            // the first frontier reference. No rigid Jacobian survives.
            Arm arm=m.at(a.s); P0 old(arm,m.cam,r.mem.grid,a.q,legacy,r.rng);
            old.current=a.st;old.j=lens(a,old.p.scale);
            transfer(old,v);v.plan();return;
        }
        static const std::set<string> allowed={"Dual","Sight","R2","R4","TBSc","Contour","Q8"};
        if(!allowed.count(name))throw std::runtime_error("unknown WAC01 policy");
        Horizon::decide(v);
    }
    void decide(Bank &v)const{
        if(!law.isMember("rule"))return sense(v);
        auto now=Clock::now();
        if(law["rule"].asString()!="ray")throw std::runtime_error("unknown WAC01 stop policy");
        JsonV z=Gated::line(v,law["tolerance"].asDouble());
        z["gate_ms"]=ms(now);
        if(z.isMember("stop")){v.error="stuck";v.extra=z;return;}
        sense(v);v.extra["gate_ms"]=z["gate_ms"];v.extra["tests"]=z["tests"];
    }
};
} // namespace snake

