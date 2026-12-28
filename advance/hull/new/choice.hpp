#pragma once
#include "../support.hpp"
#include "spacing.hpp"
namespace snake {
struct GateVision:Policy {
    using Policy::Policy;
    mutable aperture::Support map;
    mutable Q aligned=Q::Zero();
    mutable bool committed=false;
    mutable vector<int> turns;
    vector<V> missing(const Request &r,const W &c)const{
        vector<V> m;
        for(double y:{6.,16.,26.,36.})for(int i=0;i<72;i++){
            V p=up3(c+aperture::radius(c)*unit2(i*pi/36.),y);
            bool seen=false;
            for(auto &s:r.mem.visited)if(field(r.m.cam,s,p)){seen=true;break;}
            if(!seen)m.push_back(p);
        }
        return m;
    }
    void inspect(Bank &v,const W& c,const aperture::Row &h)const{
        using namespace aperture;
        const auto &r=v.r;
        auto aim=needFor(c);
        string mode=law["picker"].asString();
        const double angle=par("phase",0.)*pi/180.;
        const double mag=par("ring",27.);
        const double scheduled=angle+r.tick*2*pi/law["scans"].asInt();
        W axis=unit2(scheduled);
        vector<V> unknown;
        if(mode=="Rim")unknown=missing(r,c);
        for(int j=0;j<24;j++){
            W n=unit2(angle+pi*j/12.);
            W target=c+mag*n;
            Q q=motion(target,true);
            int i=v.direct(q,0.,"entry_look");
            if(i<0)continue;
            auto &a=v.actions[i];auto &x=a.x.st.cam;
            if((side(x.p)-target).norm()>1.e-7)throw std::runtime_error("probe optical center");
            if(mode=="Cycle"){
                if(int(turns.size())!=r.tick)throw std::logic_error("unrecorded scan");
                auto plan=turns;plan.push_back(j);
                int left=law["scans"].asInt()-r.tick-1;
                int gap=aperture::fairGap(plan,left);
                double g=map.value(r,x,h,aim);
                if(!(g>=-1.e-6&&g<=45.*aperture::count+1.e-6))throw std::logic_error("prediction out of range");
                a.terms["objective"]=g;
                a.terms["remaining"]=left;
                a.terms["gap"]=gap;
                a.score=g-(45.*aperture::count+1.)*gap;
            }else if(mode=="Hull"){
                a.score=map.value(r,x,h,aim);
            }else if(mode=="Even"){
                a.score=axis.dot(n);
            }else if(mode=="Rim"){
                a.score=0.;
                for(auto &u:unknown)if(field(r.m.cam,x,u))a.score++;
            }else throw std::runtime_error("unrecognized observation objective");
            a.terms["sector"]=j;a.terms["target"]=arr(target);
        }
        v.extra["peek"]=true;
        v.plan();
        if(mode=="Cycle"&&v.chosen>=0)turns.push_back(v.actions[v.chosen].terms["sector"].asInt());
    }
    static aperture::Row needFor(const W& c){return aperture::Support::need(c);}
    void decide(Bank &v)const{
        using namespace aperture;
        if(name!="Aperture")return Policy::decide(v);
        const auto &r=v.r;
        if(!committed){
            map.observe(r);auto h=map.lower();
            int num=0;auto estimate=estimated(r.mem,num);
            W c=estimate.d;
            if(!law.get("center",true).asBool())c.setZero();
            int k=law["scans"].asInt();
            if(k<0||k>8)throw std::runtime_error("scan budget");
            v.extra["layer_points"]=num;v.extra["predicted"]=arr(c);
            v.extra["crossed"]=map.returns;
            if(v.details){v.extra["current_bound"]=arr(h);}
            if(r.tick<k)return inspect(v,c,h);
            auto cert=Support::certify(h);
            bool proven=cert.worst>1.e-6;
            v.extra["gate_ok"]=proven;v.extra["surplus"]=cert.worst;
            v.extra["certified_d"]=arr(cert.d);
            if(v.details)v.extra["proof"]=map.proof();
            if(!proven&&!law.get("try",false).asBool()){
                v.error="stuck";
                v.extra["stop"]="missing_support";
                return;
            }
            W d=proven?cert.d:estimate.d;
            aligned=motion(d,false);
            committed=true;
            v.extra["axis"]=arr(d);v.extra["enclosure"]=radius(d);
        }
        double ds=r.a.s==0.?2.:std::min(22.,341.-r.a.s);
        if(ds<=0.)throw std::runtime_error("should finish by 341 mm");
        int i=v.direct(aligned,ds,"through_aperture");
        if(i>=0)v.actions[i].score=1.;
        v.plan();
    }
};
} // namespace snake

