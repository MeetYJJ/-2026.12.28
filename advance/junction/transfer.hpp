#pragma once
#include "../archive/HG02/hull/new/choice.hpp"
#include "dual.hpp"
namespace snake {
struct Transfer:GateVision {
    const Horizon ordinary;
    mutable bool have=false,free=false;
    mutable W saved=W::Zero();
    mutable int when=-1;
    static JsonV secondary(const JsonV &law){
        if(law["method"].asString()!="Transfer")return law;
        return law["controller"];
    }
    Transfer(const JsonV&law,const JsonV&p):GateVision(law,p),ordinary(secondary(law),p){}
    void decide(Bank &v)const{
        using namespace aperture;
        if(name=="Aperture"){
            GateVision::decide(v);
            if(v.extra.isNull())v.extra=JsonV(Json::objectValue);
            return;
        }
        if(name!="Transfer")return ordinary.decide(v);
        const auto &r=v.r;
        if(!committed){
            map.observe(r);
            Row h=map.lower();Offset cert=Support::certify(h);
            int num=0;Offset fallback=estimated(r.mem,num);
            W c=fallback.d;
            if(!law.get("center",true).asBool())c.setZero();
            int k=law["scans"].asInt();
            if(k<0||k>8)throw std::runtime_error("scan budget");
            bool ok=cert.worst>1.e-6;
            if(!have&&ok){have=true;when=r.tick;saved=cert.d;}
            v.extra["found"]=ok;v.extra["first_ok"]=when;
            v.extra["surplus"]=cert.worst;v.extra["certified_d"]=arr(cert.d);
            v.extra["layer_points"]=num;v.extra["predicted"]=arr(c);
            if(v.details){v.extra["current_bound"]=arr(h);}
            if(r.tick<k&&!(ok&&law["early"].asBool())){
                v.extra["phase"]="scan";
                return inspect(v,c,h);
            }
            v.extra["phase"]="commit";v.extra["gate_ok"]=ok;
            if(v.details)v.extra["proof"]=map.proof();
            if(!ok&&!law.get("try",false).asBool()){
                v.error="stuck";v.extra["stop"]="missing_support";return;
            }
            W d=ok?cert.d:fallback.d;
            if(have&&law.get("save",false).asBool())d=saved;
            aligned=motion(d,false);committed=true;
            v.extra["axis"]=arr(d);v.extra["rho"]=radius(d);
        }else if(free||r.a.st.tip.p.y()>=limit+r.m.arm.r){
            if(ordinary.name!="R2")throw std::runtime_error("unexpected successor");
            free=true;
            ordinary.decide(v);
            v.extra["phase"]="steer";
            v.extra["held"]=r.m.fit.anchor;
            if(r.m.fit.anchor&&v.chosen>=0){
                double e=(v.actions.at(v.chosen).x.q.head<4>()-aligned.head<4>()).norm();
                if(e>1.e-10)throw std::runtime_error("held endpoint mismatch");
                v.extra["hold_error"]=e;
            }
            return;
        }else v.extra["phase"]="insert";
        int j=v.direct(aligned,r.a.s==0?2.:22.,"through_aperture");
        if(j>=0)v.actions[j].score=1.;
        v.plan();
    }
};
} // namespace snake

