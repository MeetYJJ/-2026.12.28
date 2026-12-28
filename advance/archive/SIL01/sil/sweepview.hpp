#pragma once
#include "driver.hpp"
#include "cones.hpp"

namespace snake {
// Every episode owns one instance. No prior hidden scene or measurement
// beyond the public Request is used even in the direction consultation.
struct Survey:Ensemble {
    Ensemble tail;
    Horizon advice;
    string rule;
    mutable std::vector<int> order;
    mutable int second=-1;
    Survey(const JsonV &l,const JsonV &legacy):Ensemble(l,legacy),
        tail(l["method"]=="Survey"?l["rear"]:l,legacy),
        advice(l["method"]=="Survey"?l["advice"]:l,legacy),
        rule(l.get("scan","").asString()){}
    W slopeAtStart(Bank &v)const{
        const auto &r=v.r;
        auto begin=Clock::now();
        Node c=r.m.node();
        Bank aux({r.m,c,r.mem,r.track,W::Zero(),r.tick,r.rng},v.details);
        advice.decide(aux);
        W u=W::Zero();
        if(aux.chosen>=0)u=aux.actions[aux.chosen].requested;
        v.extra["advice_ms"]=ms(begin);v.extra["advice"]=aux.report();
        return u;
    }
    void pick(Bank &v,bool revise)const{
        using namespace silhouette;
        if(!revise){
            if(rule=="Reset"){order={};return;}
            if(rule=="Vertical"){order={4,12};return;}
            if(rule=="Horizontal"){order={0,8};return;}
            if(rule=="Four"){order={4,12,8,0};return;}
            if(rule=="Draw"){
                Rng draw(v.r.rng);
                int i=int(draw.uniform()*n),j=int(draw.uniform()*(n-1));
                order={i,j+(j>=i)};return;
            }
        }
        if(rule!="Pair"&&rule!="Adjust"&&rule!="FixedAim"&&rule!="One")
            throw std::runtime_error("unknown SIL01 scan");
        W u=W::Zero();
        if(rule!="FixedAim")u=slopeAtStart(v);
        auto start=Clock::now();
        Union support(v.r.m,u);
        if(rule=="One")order={support.one()};
        else{
            auto pair=support.best(revise?order.at(0):-1);
            order={pair.first,pair.second};
            if(!revise)second=pair.second;
            v.extra["intended"]=second;
            v.extra["revised"]=second!=pair.second;
        }
        v.extra["cones_ms"]=ms(start);
        v.extra["slope"]=arr(u);v.extra["initial"]=support.initial;v.extra["pieces"]=support.pieces;
        v.extra["gain"]=support.gain[order.front()][order.back()];
        v.extra["one_gain"]=support.gain[order.front()][order.front()];
        if(v.details){
            for(int i=0;i<n;i++)for(int j=i;j<n;j++){
                JsonV w;w["first"]=i;w["second"]=j;w["delta"]=support.gain[i][j];v.extra["pairs"].append(w);
            }
        }
    }
    void decide(Bank &v)const{
        if(name!="Survey")return tail.decide(v);
        int k=v.r.tick;
        if(k==0)pick(v,false);
        if(k==1&&rule=="Adjust")pick(v,true);
        int m=int(order.size());
        if(k>m){
            tail.decide(v);
            v.extra["phase"]="steer";
            return;
        }
        if(v.r.a.s!=0.)throw std::logic_error("SIL01 expected zero feed");
        bool looking=k<m;
        int target=looking?order.at(k):-1;
        Q q=Q::Zero();
        if(looking)q=silhouette::posture(target);
        int id=v.direct(q,looking?0.:2.,looking?"sweep_view":"sweep_center",target);
        if(id>=0)v.actions[id].score=1.;
        v.extra["phase"]=looking?"side":"reset";
        v.extra["target"]=target;v.extra["schedule"]=arr(order);
        // The common engine blanks the next image only with both flags on.
        v.extra["peek"]=looking&&(!law.get("last_only",false).asBool()||k==m-1);
        v.plan();
    }
};
}

