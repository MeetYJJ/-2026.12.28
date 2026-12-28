#pragma once
#include "dual.hpp"
#include "gate.hpp"

namespace snake {
// Preserve the CUR01 queue, tie ordering and path budget. A nonnegative
// second term can only lower the score of a proposal, so it is evaluated
// lazily. Cache by heading, since the long line starts at the same point.
struct Adaptive:Bounded {
    explicit Adaptive(Bank &v):Bounded(v){}
    void run(const JsonV &law){
        const double horizon=law["look"].asDouble(),feed=law["feed"].asDouble(),beta=law["beta"].asDouble();
        const double far=law["long_mm"].asDouble(),w=law["loss"].asDouble(),limit=law["cap_mm"].asDouble();
        if(!(0<=w&&w<100&&0<limit&&limit<=100&&0<horizon&&horizon<far))
            throw std::runtime_error("inconsistent dual horizon rule");
        const auto &a=r.a;const auto &m=r.m;
        W goal=cap(-side(a.st.tip.p)/std::max(50.,m.goal+20-a.st.tip.p.y()),.88);
        options.reserve(160);beams.reserve(60);props.reserve(160);
        b.enumerate({cap(goal,.86)},law.get("angles",12).asInt(),[&](W u,double ds,const char *src){
            int id=0;
            while(id<int(beams.size())&&beams[id].u!=u)id++;
            if(id==int(beams.size())){
                V end=a.st.tip.p+up3(u,1)*horizon,d=end-a.st.tip.p;
                beams.push_back({u,end,d,1/std::max(1e-16,d.squaredNorm())});
            }
            options.push_back({u,ds,-inf,20.,src});
            props.push_back({id,feed*(((a.s+ds)-a.s)/m.step),beta*(u-r.prior).squaredNorm(),2*(u-goal).squaredNorm()});
        });
        int rank=0,iterations=0,fine=0,anchor=-1;bool farMode=false;
        vector<double> cache(beams.size(),inf);
        for(;;){
            double best=-inf;int first=-1;iterations++;
            for(int i=0;i<int(options.size());i++){
                const auto &s=props[i];if(s.done)continue;
                auto &v=options[i];
                v.margin=beams[s.ray].bound;
                v.score=s.feed+v.margin-s.turn-s.axis-s.penalty;
                if(v.score>best){best=v.score;first=i;}
            }
            if(first<0)break;
            auto &f=props[first];
            if(!beams[f.ray].exact){exact(f.ray);continue;}
            int id=ensure(first);
            if(id<0){f.done=true;continue;}
            auto &p=b.actions[id];
            if(anchor<0){
                anchor=first;
                farMode=branch(law,beams[f.ray].bound,a.st.tip.p.y());
                b.extra["anchor"]=first;
                b.extra["space_mm"]=beams[f.ray].bound;
                b.extra["far_mode"]=farMode;
                b.extra["anchor_u"]=arr(p.requested);
            }
            if(!farMode)f.fine=true;
            if(!f.fine){
                f.fine=true;
                double &g=cache[f.ray];
                if(g==inf){
                    V end=a.st.tip.p+up3(p.requested,1)*far;
                    g=r.mem.cloud.gapLine(a.st.tip.p,end);
                    fine++;
                }
                f.penalty=w*std::min(limit,std::max(0.,-g));
                p.terms["long_gap"]=g;
                p.terms["long_cost"]=f.penalty;
                p.terms["near_capped"]=beams[f.ray].bound;
                p.terms["near_score"]=options[first].score;
                if(f.penalty>0)continue;
            }
            f.done=true;
            p.score=options[first].score;p.rank=rank++;
            if(b.details){p.terms["ray_mm"]=beams[f.ray].bound;p.terms["bound_only"]=false;}
            if(b.initial<0)b.initial=id;
            if(!b.connect(p))continue;
            b.chosen=id;b.path=p.via;b.path.push_back(p.x);break;
        }
        if(b.chosen<0)b.error=b.initial<0?"no_endpoint":"path_budget";
        b.extra["slots"]=int(options.size());b.extra["beams"]=int(beams.size());b.extra["rays"]=rays;
        b.extra["long_rays"]=fine;
        b.extra["cuts"]=int(cuts.size());b.extra["rounds"]=iterations;
        b.extra["deferred"]=int(options.size())-b.attempts;
        b.extra["slot"]=b.chosen>=0?b.actions[b.chosen].order:-1;
        if(b.details){
            for(int id:cuts)b.extra["witnesses"].append(arr(r.mem.cloud.points[id]));
            for(int i=0;i<int(options.size());i++){
                auto &p=options[i];auto &f=props[i];
                if(p.checked==-2){
                    JsonV j;j["u"]=arr(p.u);j["score"]=p.score;j["ds"]=p.ds;j["slot"]=i;
                    j["bound_only"]=true;
                    b.extra["deferred_list"].append(j);
                }else if(p.checked>=0&&!f.done){
                    auto &q=b.actions[p.checked];q.score=p.score;
                    q.terms["bound_only"]=!beams[f.ray].exact||!f.fine;
                    q.terms["ray_mm"]=p.margin;
                }
            }
        }
    }
};
struct Selector:Horizon {
    using Horizon::Horizon;
    void decide(Bank &v)const{
        if(name!="Space")return Horizon::decide(v);
        if(!law.get("brute",false).asBool())return Adaptive(v).run(law);
        // Full evaluation for equivalence tests. No reuse of either line.
        const auto &r=v.r;
        W goal=cap(-side(r.a.st.tip.p)/std::max(50.,r.m.goal+20-r.a.st.tip.p.y()),.88);
        v.sample({cap(goal,.86)},law.get("angles",12).asInt());
        v.extra["slots"]=v.attempts;
        V p=r.a.st.tip.p;
        Candidate *anchor=nullptr;
        for(auto &u:v.actions){
            V d=up3(u.requested,1);
            double g=r.mem.cloud.gapLine(p,p+d*law["look"].asDouble());
            double gd=r.mem.cloud.gapLine(p,p+d*law["long_mm"].asDouble());
            double loss=law["loss"].asDouble()*std::min(std::max(0.,-gd),law["cap_mm"].asDouble());
            u.score=law["feed"].asDouble()*(u.ds/r.m.step)+std::min(20.,g)
                    -law["beta"].asDouble()*(u.requested-r.prior).squaredNorm()-2*(u.requested-goal).squaredNorm();
            if(!anchor||anchor->score<u.score)anchor=&u;
            u.terms["near_capped"]=std::min(20.,g);u.terms["long_gap"]=gd;u.terms["long_cost"]=loss;
        }
        if(anchor){
            double room=anchor->terms["near_capped"].asDouble();
            v.extra["anchor"]=anchor->order;
            v.extra["space_mm"]=room;
            v.extra["far_mode"]=branch(law,room,p.y());
            if(v.extra["far_mode"].asBool()){
                for(auto &u:v.actions)u.score-=u.terms["long_cost"].asDouble();
            }
        }
        v.plan();
    }
};
} // namespace snake

