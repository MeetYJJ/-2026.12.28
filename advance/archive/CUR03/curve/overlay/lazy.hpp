#pragma once
#include "bank.hpp"
namespace snake {
struct Token {
    W u;
    double ds,score,margin;
    const char *source;
    int checked=-2;
};
struct Ordered {
    Bank &b;
    const Request &r;
    vector<Token> options;
    int rays=0;
    explicit Ordered(Bank &v):b(v),r(v.r){}
    int ensure(int k){
        auto &p=options[k];
        if(p.checked!=-2)return p.checked;
        // For fixed first four arcs retain ARC01. For the joint
        // fit a position change is bounded by L*sqrt(55)*||dq||.
        // Add 3e-6 mm for two inverse residuals and roundoff.
        double tol2=r.m.arm.L*r.m.arm.L*2.5e-6+1e-9;
        if(r.m.fit.on){
            double d=r.m.arm.L*std::sqrt(55.*2.5e-6)+3.e-6;
            tol2=d*d;
        }
        double scale=p.ds==0?r.m.step:p.ds;
        for(int i=0;i<k;i++){
            auto &q=options[i];
            if(q.checked==-2&&std::abs(p.ds-q.ds)<.03&&
                ((p.u-q.u)*scale).squaredNorm()<tol2)ensure(i);
        }
        p.checked=b.add(p.u,p.ds,p.source);
        if(p.checked>=0){
            Candidate &item=b.actions[p.checked];
            item.order=k;item.score=p.score;
            if(b.details)item.terms["ray_mm"]=p.margin;
        }
        return p.checked;
    }
    void run(const JsonV &law){
        double horizon=law.get("look",80).asDouble(),feed=law.get("feed",12).asDouble(),beta=law.get("beta",2).asDouble();
        auto &a=r.a;auto &m=r.m;
        W goal=cap(-side(a.st.tip.p)/std::max(50.,m.goal+20-a.st.tip.p.y()),.88);
        options.reserve(180);
        b.enumerate({cap(goal,.86)},law.get("angles",12).asInt(),[&](W u,double d,const char *src){
            double gap=-inf;
            for(auto &v:options)if(v.u==u){gap=v.margin;break;}
            if(gap==-inf){
                gap=r.mem.cloud.gapLine(a.st.tip.p,a.st.tip.p+up3(u,1)*horizon);rays++;
            }
            double f=((a.s+d)-a.s)/m.step;
            double score=feed*f+std::min(20.,gap)-beta*(u-r.prior).squaredNorm()-2*(u-goal).squaredNorm();
            options.push_back({u,d,score,gap,src});
        });
        vector<int> order(options.size());std::iota(order.begin(),order.end(),0);
        std::stable_sort(order.begin(),order.end(),[&](int i,int j){return options[i].score>options[j].score;});
        int rank=0;
        for(int k:order){
            int id=ensure(k);if(id<0)continue;
            auto &p=b.actions[id];p.rank=rank++;
            if(b.initial<0)b.initial=id;
            if(!b.connect(p))continue;
            b.chosen=id;b.path=p.via;b.path.push_back(p.x);break;
        }
        if(b.chosen<0)b.error=b.initial<0?"no_endpoint":"path_budget";
        b.extra["slots"]=int(options.size());
        b.extra["rays"]=rays;b.extra["deferred"]=int(options.size())-b.attempts;
        b.extra["slot"]=b.chosen>=0?b.actions[b.chosen].order:-1;
        if(b.details){
            for(int i:order){
                auto &p=options[i];
                if(p.checked==-2){
                    JsonV j;j["u"]=arr(p.u);j["score"]=p.score;j["ds"]=p.ds;j["slot"]=i;
                    b.extra["deferred_list"].append(j);
                }
            }
        }
    }
};
} // namespace snake
