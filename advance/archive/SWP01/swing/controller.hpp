#pragma once
#include "envelope.hpp"
#include "../sil/sweepview.hpp"
namespace snake {
struct Swing:Relay {
    using Relay::Relay;
    mutable bool past=false;
    void decide(Bank &v)const{
        using namespace aperture;
        if(name!="Transit"||!law.isMember("swing"))return Relay::decide(v);
        if(law["picker"]!="Even"||law["scans"].asInt()!=8||law["ring"].asDouble()!=30.||
           law["phase"].asDouble()!=0.||!law["thin"].asBool()||law["reserve"].asBool())
            throw std::runtime_error("SWP01 unexpected profile");
        const JsonV &sw=law["swing"];
        const auto &r=v.r;
        if(!committed){
            if(r.tick>8||r.a.s!=0.)throw std::logic_error("SWP01 scan");
            thin.add(r);
            Row h=thin.row();
            int added=countNear(r);close+=added;
            double centered=*std::min_element(h.begin(),h.end())-32.62;
            double fan=chamber::room(thin);
            bool allowed=sw["revoke"].asBool()||!close||(sw["fan"].asBool()&&fan>1.e-6);
            center=r.tick>0&&centered>1.e-6&&allowed;
            Offset cert=Support::certify(h);
            bool ok=cert.worst>1.e-6;
            int num=0;W c=estimated(r.mem,num).d;
            v.extra["found"]=ok;v.extra["surplus"]=cert.worst;
            v.extra["certified_d"]=arr(cert.d);v.extra["predicted"]=arr(c);
            v.extra["layer_points"]=num;v.extra["near_pixels"]=added;v.extra["near_total"]=close;
            v.extra["center_slack"]=centered;v.extra["eligible"]=center;
            v.extra["fan_slack"]=fan;
            if(v.details)v.extra["current_bound"]=arr(h);
            if(!center&&r.tick<8){
                v.extra["phase"]="scan";
                if(sw["stagger"].asBool())return stagger(v,c);
                v.extra["scheduled"]=r.tick;
                return inspect(v,c,h);
            }
            v.extra["phase"]="commit";v.extra["gate_ok"]=ok;
            v.extra["released"]=center;
            if(v.details)v.extra["proof"]=thin.details();
            if(!ok&&!center){
                v.error="stuck";v.extra["stop"]="missing_support";return;
            }
            W d=center?W::Zero():cert.d;
            aligned=motion(d,false);committed=true;
            v.extra["axis"]=arr(d);v.extra["rho"]=radius(d);
        }else{
            if(r.a.st.tip.p.y()>=limit+r.m.arm.r)past=true;
            const bool slide=sw["slide"].asBool();
            if(center||turning||past||slide){
                turning=true;
                if(slide&&!past&&close&&!sw["open"].asBool()){
                    chamber::Envelope g(r.m,thin.row());
                    // Candidate testing is synchronous. Do not retain the callback.
                    v.guard=[&](Candidate &p){return g.path(r.a,p);};
                    rear.decide(v);v.guard={};
                    g.log(v.extra["envelope"]);
                }else rear.decide(v);
                v.extra["phase"]="steer";v.extra["released"]=center;
                return;
            }
            v.extra["phase"]="insert";
        }
        int j=v.direct(aligned,r.a.s==0?2.:22.,"through_aperture");
        if(j>=0)v.actions[j].score=1.;
        v.plan();
    }
};
} // snake

