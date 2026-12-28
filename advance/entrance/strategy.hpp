#pragma once
#include "policy.hpp"
namespace snake {
// E: experimental entrance-only motion with an explicitly assumed Y layer.
// The controller has no world, generator information or true collision monitor.
struct Entrance {
    JsonV law;
    Policy back;
    mutable bool committed=false;
    mutable double probeCost=0;
    int limit;
    bool adapt,delegate;
    Entrance(const JsonV &config,const JsonV &legacy):
        law(config),back(config["next"],legacy),limit(config["count"].asInt()),
        adapt(config["adapt"].asBool()),delegate(config["delegate"].asBool()){
        if(delegate&&back.name!="R2")throw std::runtime_error("unknown follower");
    }
    struct Center {
        W w=W::Zero();
        bool feasible=false;
        int points=0,calls=0;
        double clearance=0;
    };
    Center offset(const Memory &m)const{
        Center c;
        vector<W> points;
        m.cloud.box(V(-46,0,-46),V(46,12,46),[&](const V &p){
            W w=side(p);
            if(w.squaredNorm()<=46*46)points.push_back(w);
        });
        c.points=int(points.size());
        const double cap=32*32.,required=31.8*31.8;
        for(int i=0;i<=28;i++){
            double best=-1.;
            for(int j=0;j<(i?72:1);j++){
                W p=i*.5*unit2(j*2*pi/72);
                c.calls++;
                double d=cap;
                for(auto &q:points){
                    d=std::min(d,(q-p).squaredNorm());
                    if(d<required||d<=best)break;
                }
                if(d>=required&&d>best){
                    best=d;c.w=p;c.feasible=true;c.clearance=std::sqrt(best);
                }
            }
            if(c.feasible)return c;
        }
        return c;
    }
    vector<V> dark(const Request &r,const W &d)const{
        vector<V> miss;
        for(double y:{2.,6.,10.})for(int j=0;j<36;j++){
            V v=up3(d+30*unit2(j*2*pi/36),y);
            bool seen=false;
            for(auto &p:r.mem.visited)if(field(r.m.cam,p,v)){seen=true;break;}
            if(!seen)miss.push_back(v);
        }
        return miss;
    }
    // Absolute target on the circle, never allowing a transverse step > 17.16 mm.
    W velocity(const Request &r,double theta)const{
        return .78*unit2(theta)-side(r.a.st.tip.p)/r.m.step;
    }
    bool inspect(Bank &v,const Center &d)const{
        auto &r=v.r;
        if(!adapt){
            W u=velocity(r,pi*r.tick/3);
            if(u.norm()>.78000001)throw std::runtime_error("circle step");
            int j=v.add(u,0,"entry_look");
            if(j>=0)v.actions[j].score=1;
            v.plan();v.extra["peek"]=true;
            return true;
        }
        auto missing=dark(r,d.w);
        // A temporary bank allows an exhausted look set and the first forward
        // action to be processed by the production planner at the same tick.
        // All tested look requests are retained in extra, including failures.
        Bank pool(r);
        JsonV tests(Json::arrayValue);
        int top=0;
        for(int i=0;i<12;i++){
            W u=velocity(r,pi*i/6.);
            if(u.norm()>.78000001)continue;
            auto count=pool.count;
            int j=pool.add(u,0,"entry_look");JsonV detail;
            detail["angle"]=i*30;detail["u"]=arr(u);detail["accepted"]=j;
            if(j<0){
                for(int z=1;z<NREASON;z++)if(count[z]!=pool.count[z])detail["why"]=label(Reason(z));
            }else{
                auto &p=pool.actions[j];int n=0;
                for(auto &w:missing)n+=field(r.m.cam,p.x.st.cam,w);
                top=std::max(top,n);p.score=n;
                detail["opportunities"]=n;
            }
            tests.append(detail);
        }
        v.extra["tests"]=tests;v.extra["unseen"]=int(missing.size());
        v.extra["best_coverage"]=top;
        if(top<=0){
            v.extra["skipped_requests"]=pool.attempts;
            return false;
        }
        // Same bank order, including invalid requests. Only a positive score
        // permits changing the camera pose. Reuse computed endpoints.
        v.actions=std::move(pool.actions);v.count=pool.count;v.attempts=pool.attempts;
        for(auto &p:v.actions)if(p.score<=0)p.score=-inf;
        v.plan();v.extra["peek"]=true;
        return true;
    }
    void decide(Bank &v)const{
        auto &r=v.r;Center d;
        if(!committed){
            if(adapt||r.tick>=limit){
                d=offset(r.mem);
                v.extra["offset"]=arr(d.w);v.extra["fit"]=d.feasible;
                v.extra["layer_points"]=d.points;v.extra["offset_trials"]=d.calls;
                v.extra["offset_clear"]=d.clearance;
            }
            if(r.tick<limit&&inspect(v,d))return;
            committed=true;
        }
        if(delegate){
            v.extra["handoff"]=true;back.decide(v);return;
        }
        if(r.a.s>0.){
            const V axis=(r.a.st.p[1]-r.a.st.p[0])/r.m.arm.L;
            if(axis.y()<.9)throw std::runtime_error("entry slope");
            d.w=(476.-r.a.s)*side(axis)/axis.y();d.feasible=true;
        }
        if(!d.feasible){
            v.extra["no_offset"]=true;v.error="no_endpoint";return;
        }
        if(d.w.norm()>14+1e-8||r.a.s+22>352.0000001)throw std::runtime_error("lateral plan outside range");
        double D=476.-r.a.s-22;
        Q q=Q::Zero();q[0]=std::atan2(-d.w.x(),D);q[1]=std::atan2(d.w.y(),std::hypot(D,d.w.x()));
        int j=v.direct(q,22,"through_aperture");
        v.extra["target"]=arr(d.w);
        if(j>=0)v.actions[j].score=1;
        v.plan();
    }
};
} // namespace snake

