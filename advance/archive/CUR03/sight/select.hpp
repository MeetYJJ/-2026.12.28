#pragma once
#include "policy.hpp"
namespace snake {
// All headings in a decision evaluate the same, measured-data-only set.
// It is frozen after finding the highest scoring admissible endpoint.
struct Shell {
    std::vector<int> ids;
    vector<V> targets;
    void make(const Request &r,const W &u,bool far){
        auto &g=r.mem.grid;
        M frame=look(up3(u,1));
        std::array<double,3> h=far?std::array<double,3>{86,112,138}:std::array<double,3>{66,80,96};
        for(double y:h)for(int j=0;j<16;j++){
            V p=r.a.st.tip.p+y*up3(u,1)+r.m.arm.r*(frame*up3(unit2(j*2*pi/16)));
            int k=g.g.key(p);
            if(k<0||g.label[k]!=unknown||p.y()>r.m.goal+r.m.arm.r)continue;
            if(std::find(ids.begin(),ids.end(),k)!=ids.end())continue;
            ids.push_back(k);targets.push_back(g.g.center(k));
        }
    }
    double examine(const Request &r,Candidate &p,double weight)const{
        int n=observable(r,targets,p.x.st.cam);
        double cost=weight*(int(ids.size())-n)/48.;
        p.terms["presumed"]=n;p.terms["unseen_cost"]=cost;
        return cost;
    }
};
struct Sight:Bounded {
    explicit Sight(Bank &v):Bounded(v){}
    void run(const JsonV &law){
        const double weight=law["weight"].asDouble();
        if(!(0<=weight&&weight<1.e6))throw std::runtime_error("visibility weight");
        bool far=law["far"].asBool();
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
        int rank=0,iterations=0,fine=0,anchor=-1;
        Shell key;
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
            if(anchor<0){
                anchor=first;
                key.make(r,p.requested,far);
                b.extra["shell"]=arr(key.ids);
                b.extra["anchor"]=anchor;
                b.extra["anchor_u"]=arr(p.requested);
            }
            if(!f.fine){
                f.fine=true;fine++;
                f.penalty=key.examine(r,p,weight);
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
        b.extra["projections"]=fine;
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
// Independent exhaustive order for regression tests. No upper bounds.
struct Optical:Policy {
    using Policy::Policy;
    void decide(Bank &v)const{
        if(name!="Sight")return Policy::decide(v);
        if(!law.get("brute",false).asBool())return Sight(v).run(law);
        auto &r=v.r;
        W goal=cap(-side(r.a.st.tip.p)/std::max(50.,r.m.goal+20-r.a.st.tip.p.y()),.88);
        v.sample({cap(goal,.86)},law.get("angles",12).asInt());
        Candidate *anchor=nullptr;
        for(auto &p:v.actions){
            V end=r.a.st.tip.p+up3(p.requested,1)*law.get("look",80).asDouble();
            p.score=law.get("feed",12).asDouble()*(p.ds/r.m.step)+std::min(20.,r.mem.cloud.gapLine(r.a.st.tip.p,end))
                    -law.get("beta",2).asDouble()*(p.requested-r.prior).squaredNorm()-2*(p.requested-goal).squaredNorm();
            if(!anchor||anchor->score<p.score)anchor=&p;
        }
        if(anchor){
            Shell key;
            key.make(r,anchor->requested,law["far"].asBool());
            v.extra["anchor"]=anchor->order;v.extra["shell"]=arr(key.ids);
            for(auto &p:v.actions)p.score-=key.examine(r,p,law["weight"].asDouble());
        }
        v.plan();
    }
};
} // namespace snake

