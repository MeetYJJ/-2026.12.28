#pragma once
#include "lazy.hpp"
namespace snake {
// Finite max-min bounds. A measured point that limits one heading
// is also an upper bound on the minimum clearance of every other one.
struct Bounded:Ordered {
    struct Beam {
        W u;
        V end,d;
        double inv;
        double bound=20;
        bool exact=false;
    };
    struct Feature {
        int ray;
        double feed,turn,axis;
        bool done=false;
        double penalty=0;
        bool fine=false;
    };
    vector<Beam> beams;
    vector<Feature> props;
    vector<int> cuts;
    explicit Bounded(Bank &v):Ordered(v){}
    void exact(int k){
        auto &g=beams[k];int hit;
        auto &c=r.mem.steering;auto &p=r.a.st.tip.p;
        double d2=c.near2(p,g.end,(20+c.r)*(20+c.r),hit);
        g.bound=std::sqrt(d2)-c.r;
        g.exact=true;rays++;
        if(hit<0)return;
        cuts.push_back(hit);
        V q=c.points[hit]-p;
        for(auto &b:beams)if(!b.exact){
            V v=q-b.d*sat(q.dot(b.d)*b.inv);
            double z=v.squaredNorm();
            if(z<(b.bound+c.r)*(b.bound+c.r))
                b.bound=std::min(b.bound,std::sqrt(z)-c.r+1e-8);
        }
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
        bool refine=law["method"].asString()=="R3";
        bool midpoint=law.get("mid",true).asBool();
        double threshold=law.get("buffer",.8).asDouble();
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
            if(refine&&!f.fine){
                f.fine=true;fine++;
                double g=r.mem.cloud.rawGap(p.x,threshold);
                if(midpoint)g=std::min(g,r.mem.cloud.rawGap(m.interp(a,p.x,.5),g));
                f.penalty=12*std::max(0.,1-g/threshold);
                p.terms["raw_gap_capped"]=g;p.terms["raw_cost"]=f.penalty;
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
        if(refine)b.extra["fine"]=fine;
        b.extra["cuts"]=int(cuts.size());b.extra["rounds"]=iterations;
        b.extra["deferred"]=int(options.size())-b.attempts;
        b.extra["slot"]=b.chosen>=0?b.actions[b.chosen].order:-1;
        if(b.details){
            for(int id:cuts)b.extra["witnesses"].append(arr(r.mem.steering.points[id]));
            for(int i=0;i<int(options.size());i++){
                auto &p=options[i];
                if(p.checked==-2){
                    JsonV j;j["u"]=arr(p.u);j["score"]=p.score;j["ds"]=p.ds;j["slot"]=i;
                    j["bound_only"]=!beams[props[i].ray].exact;
                    b.extra["deferred_list"].append(j);
                }else if(p.checked>=0&&!props[i].done){
                    auto &q=b.actions[p.checked];q.score=p.score;
                    q.terms["bound_only"]=!beams[props[i].ray].exact;
                    q.terms["ray_mm"]=p.margin;
                }
            }
        }
    }
};
} // namespace snake
