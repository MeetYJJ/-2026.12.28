#pragma once
#include "driver.hpp"
#include <openssl/sha.h>

namespace snake {
struct Cross:Ensemble {
    using Ensemble::Ensemble;
    // No hidden data: summarize only the public headings, endpoint indices,
    // admissible configurations, feed, and known-space gaps BEFORE scoring.
    struct Signature {
        SHA256_CTX ctx;
        Signature(){SHA256_Init(&ctx);}
        void put(double x){SHA256_Update(&ctx,&x,sizeof x);}
        string end(){
            unsigned char hash[32];SHA256_Final(hash,&ctx);
            std::ostringstream out;
            for(unsigned i=0;i<32;i++)out<<std::hex<<std::setfill('0')<<std::setw(2)<<unsigned(hash[i]);
            return out.str();
        }
    };
    void decide(Bank &v)const{
        if(name!="Cross")return Ensemble::decide(v);
        auto &r=v.r;auto &m=r.m;auto &a=r.a;auto &mem=r.mem;
        string pool=law["pool"].asString(),score=law["score"].asString();
        W goal=cap(-side(a.st.tip.p)/std::max(50.,m.goal+20-a.st.tip.p.y()),.88);
        W track=goal;
        const auto &force=law["F"];
        Image im(m.cam,a,mem.z);
        Aim aim=im.nearest(force.get("edge",.06).asDouble(),force.get("area",.025).asDouble());
        if(aim.valid){
            double smooth=force.get("smooth",.12).asDouble();
            track=(1-smooth)*force.get("gain",1.).asDouble()*aim.velocity+smooth*r.prior;
        }
        track=cap(track,.86);
        vector<W> targets;
        if(pool=="G"||pool=="U")targets.push_back(cap(goal,.86));
        if(pool=="V"||pool=="U")targets.push_back(track);
        if(targets.empty())throw std::logic_error("cross group");
        Signature events;
        v.enumerate(targets,12,[&](const W& u,double ds,const char *src){
            int id=v.add(u,ds,src);
            events.put(u.x());events.put(u.y());events.put(ds);events.put(id);
            if(id>=0){
                const auto &p=v.actions[id];
                events.put(p.order);events.put(p.x.s);events.put(p.clear);
                for(int k=0;k<10;k++)events.put(p.x.q[k]);
            }
        });
        v.extra["signature"]=events.end();
        v.extra["full_pool"]=int(v.actions.size());
        v.extra["g"]=arr(cap(goal,.86));v.extra["v"]=arr(track);
        v.extra["unique"]=int((track-cap(goal,.86)).squaredNorm()>1.e-14);
        if(score=="R"){
            const auto &c=law["R"];
            for(auto &p:v.actions){
                W u=p.requested;
                V end=a.st.tip.p+up3(u,1)*c["look"].asDouble();
                double margin=mem.cloud.gapLine(a.st.tip.p,end);
                p.score=c["feed"].asDouble()*(p.ds/m.step)+std::min(20.,margin)-
                         c["beta"].asDouble()*(u-r.prior).squaredNorm()-2*(u-goal).squaredNorm();
                if(v.details)p.terms["ray_mm"]=margin;
            }
        }else if(score=="F"){
            V goalPoint=V(0,m.goal+30,0),f=V::UnitY();
            if(aim.valid){
                f=up3(track,1).normalized();
                goalPoint=a.st.tip.p+up3(track,1)*force["range"].asDouble();
            }
            PccWork apf(a,mem.cloud,goalPoint,look(f),force["rho"].asDouble(),force["ratio"].asDouble());
            v.extra["active"]=apf.active;
            for(auto &p:v.actions)p.score=apf(a,p.x);
        }else if(score=="T"){
            Tentacle t(r,law["T"],&stencils);
            t.score(v,law["T"]);
        }else throw std::logic_error("score");
        v.plan();
        if(v.chosen>=0)v.extra["used"]=v.actions[v.chosen].order;
    }
};
} // namespace snake

