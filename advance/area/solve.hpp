#pragma once
#include "driver.hpp"
#include "margin.hpp"
namespace snake {
struct Area:Bounded {
    using Bounded::Bounded;
    static double assess(const Request &r, Candidate &candidate,const JsonV &law,int &calls){
        const string form=law["family"].asString();
        double c=std::min(4.,candidate.clear),price=law["scale"].asDouble();
        MeasuredSpace g{r.mem.cloud};
        if(form=="tip")c=g.tip(candidate.x);
        else if(form!="coarse" && c<4.)c=g.whole(candidate.x);
        calls+=g.calls;
        double cost=reservePenalty(c,form,price);
        candidate.terms["room"]=c;
        candidate.terms["cost"]=cost;
        return cost;
    }
    void run(const JsonV &law){
        double horizon=law.get("look",80).asDouble(),feed=law.get("feed",12).asDouble(),beta=law.get("beta",2).asDouble();
        auto &a=r.a;auto &m=r.m;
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
        int rank=0,iterations=0,fine=0;
        int queries=0;

        for(;;){
            double best=-inf;int first=-1;iterations++;
            for(int i=0;i<int(options.size());i++){
                auto &s=props[i];if(s.done)continue;
                auto &v=options[i];v.margin=beams[s.ray].bound;v.score=s.feed+v.margin-s.turn-s.axis-s.penalty;
                if(v.score>best){best=v.score;first=i;}
            }
            if(first<0)break;
            auto &f=props[first];
            if(!beams[f.ray].exact){exact(f.ray);continue;}
            int id=ensure(first);
            if(id<0){f.done=true;continue;}
            auto &p=b.actions[id];
            if(!f.fine){
                f.fine=true;fine++;
                f.penalty=assess(r,p,law,queries);
                p.terms["base_score"]=options[first].score;
                if(!b.extra.isMember("anchor")){
                    b.extra["anchor"]=first;
                    b.extra["score0"]=options[first].score;
                    b.extra["room0"]=p.terms["room"];
                    b.extra["cost0"]=f.penalty;
                    b.extra["step0"]=p.ds;
                }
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
        b.extra["fine"]=fine;b.extra["checks"]=queries;
        if(b.chosen>=0){
            auto &p=b.actions[b.chosen];
            b.extra["room"]=p.terms["room"];
            b.extra["cost"]=p.terms["cost"];
            b.extra["base_score"]=p.terms["base_score"];
            b.extra["coarse"]=p.clear;
            b.extra["score"]=p.score;
        }
        b.extra["cuts"]=int(cuts.size());b.extra["rounds"]=iterations;
        b.extra["deferred"]=int(options.size())-b.attempts;
        b.extra["slot"]=b.chosen>=0?b.actions[b.chosen].order:-1;
        if(b.details){
            for(int id:cuts)b.extra["witnesses"].append(arr(r.mem.cloud.points[id]));
            for(int i=0;i<int(options.size());i++){
                auto &p=options[i];
                if(p.checked==-2){
                    JsonV j;j["u"]=arr(p.u);j["score"]=p.score;j["ds"]=p.ds;j["slot"]=i;
                    j["bound_only"]=true;
                    b.extra["deferred_list"].append(j);
                }else if(p.checked>=0&&!props[i].done){
                    auto &q=b.actions[p.checked];q.score=p.score;
                    q.terms["bound_only"]=!beams[props[i].ray].exact||!props[i].fine;
                    q.terms["ray_mm"]=p.margin;
                }
            }
        }
    }

};
struct Chosen:Ensemble {
    using Ensemble::Ensemble;
    void decide(Bank &v)const{
        if(name!="Area")return Ensemble::decide(v);
        const string form=law["family"].asString();
        if((form!="tip"&&form!="coarse"&&form!="linear"&&form!="disk")||
           !law.isMember("scale")||law["scale"].asDouble()<0)
            throw std::logic_error("invalid reserve rule");
        if(!law.get("brute",false).asBool())return Area(v).run(law);
        // Complete enumeration: no shared bound pruning or score cache.
        const auto &r=v.r;
        V p=r.a.st.tip.p;
        W g=cap(-side(p)/std::max(50.,r.m.goal+20-p.y()),.88);
        v.sample({cap(g,.86)},12);
        int calls=0;
        for(auto &q:v.actions){
            V u=up3(q.requested,1.);
            double d=r.mem.cloud.gapLine(p,p+u*law["look"].asDouble());
            q.score=law["feed"].asDouble()*(q.ds/r.m.step)+std::min(20.,d)-
              law["beta"].asDouble()*(q.requested-r.prior).squaredNorm()-2*(q.requested-g).squaredNorm();
            q.score-=Area::assess(r,q,law,calls);
        }
        v.plan();
        if(v.chosen>=0){
            auto &q=v.actions[v.chosen];
            v.extra["slot"]=q.order;v.extra["room"]=q.terms["room"];v.extra["cost"]=q.terms["cost"];
            v.extra["score"]=q.score;
        }
    }
};
} // namespace snake
