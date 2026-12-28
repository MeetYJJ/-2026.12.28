#pragma once
#include "envelope.hpp"
#include "../archive/HG02/hull/new/choice.hpp"
#include "../archive/WAC01/workarc/driver.hpp"
namespace snake {
// Eight observations use the HG02 scanner without modification.
// Fine changes the thickness used to certify the chosen offset only.
// The original ray support remains responsible for the Cycle scan order.
struct Navigate:GateVision {
    Ensemble next;
    mutable aperture::Sections<30> thin;
    mutable bool turning=false;
    mutable aperture::Dispatch schedule;
    Navigate(const JsonV &l,const JsonV &p):
        GateVision(l,p),next(l["method"].asString()=="Transit"?l["controller"]:l,p){}
    void decide(Bank &v)const{
        using namespace aperture;
        const auto &r=v.r;
        if(name!="Transit")return next.decide(v);
        if(!committed){
            const bool fine=law["thin"].asBool(),brief=law["brief"].asBool();
            string picker=law["picker"].asString();
            // Cycle needs the original 5 mm observation record for ranking.
            // The other orders do not use the measured bound for proposals.
            if(!fine||picker=="Cycle")map.observe(r);
            if(fine)thin.add(r);
            Row h=fine?thin.row():map.lower();
            Offset cert=brief?untilTurn(h):Support::certify(h);
            bool ok=cert.worst>1.e-6;
            int num=0;Offset pilot=estimated(r.mem,num);
            W c=pilot.d;
            if(!law.get("center",true).asBool())c.setZero();
            int k=law["scans"].asInt();
            if(k<0||k>8)throw std::runtime_error("scan budget");
            v.extra["found"]=ok;v.extra["surplus"]=cert.worst;
            v.extra["certified_d"]=arr(cert.d);
            v.extra["layer_points"]=num;v.extra["predicted"]=arr(c);
            if(v.details)v.extra["current_bound"]=arr(h);
            int cap=law["max_scans"].asInt();
            if(cap<6||cap>k)throw std::logic_error("scan cap");
            if(!schedule.decide(law,v,cert,cap)){
                v.extra["phase"]="scan";
                return inspect(v,c,picker=="Cycle"?map.lower():h);
            }
            v.extra["phase"]="commit";v.extra["gate_ok"]=ok;
            if(v.details)v.extra["proof"]=fine?thin.details():map.proof();
            if(!ok&&!law.get("try",false).asBool()){
                v.error="stuck";v.extra["stop"]="missing_support";return;
            }
            W d=ok?cert.d:pilot.d;
            if(law["stop_when"].asString()=="cache"){
                if(schedule.first<0)throw std::logic_error("invalid cache");
                d=schedule.saved.d;
            }
            aligned=motion(d,false);committed=true;
            v.extra["axis"]=arr(d);
            v.extra["rho"]=brief?30.02:radius(d);
        }else if(turning||r.a.st.tip.p.y()>=limit+r.m.arm.r){
            turning=true;
            v.useDeadline=law["reserve"].asBool();
            next.decide(v);
            v.extra["phase"]="steer";
            v.extra["expired"]=v.expired;
            if(v.expired){
                v.extra["first_late"]=v.initialLate;v.extra["first_slack"]=v.firstSlack;
                if(v.chosen<0){v.error="stuck";v.extra["stop"]="deadline";}
            }
            return;
        }else v.extra["phase"]="insert";
        int j=v.direct(aligned,r.a.s==0?2.:22.,"through_aperture");
        if(j>=0)v.actions[j].score=1.;
        v.plan();
    }
};
} // snake
