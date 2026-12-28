#pragma once
#include "policy.hpp"
namespace snake {
struct Priced:Policy{
    using Policy::Policy;
    // A policy instance is single-use for one simulation. All completed
    // commands were executed in full if another frame is available.
    mutable double committed=0;
    void decide(Bank &v)const{
        const double price=par("price",0.),limit=par("allowance",-1.);
        if(price<0)throw std::runtime_error("negative price");
        if(name=="R2"||name=="TBSc"){
            if(price!=0)throw std::runtime_error("lazy control must be unchanged");
            Policy::decide(v);
        }else{
            propose(v);
            const double stepAward=par("feed",name=="TBS"?1.:.44);
            if(name=="H0"&&!law.isMember("feed"))throw std::runtime_error("missing score scale");
            if(price>0)for(auto &p:v.actions){
                double cost=price*stepAward*(p.x.q-v.r.a.q).norm()/.26;
                if(v.details){p.terms["original"]=p.score;p.terms["joint_cost"]=cost;}
                p.score-=cost;
            }
            v.plan();
        }
        if(v.chosen<0)return;
        Q old=v.r.a.q;
        double cost=0;
        for(auto &goal:v.path){
            cost+=(goal.q-old).norm();
            old=goal.q;
        }
        v.extra["required_rad"]=cost;
        v.extra["before_rad"]=committed;
        if(limit>=0&&committed+cost>limit+1e-12){
            v.extra["insufficient"]=true;
            v.extra["rejected"]=v.chosen;
            for(auto &goal:v.path)v.extra["debt"].append(arr(goal.q));
            v.path.clear();v.chosen=-1;v.error="stuck";
            return;
        }
        committed+=cost;
    }
};
} // namespace snake

