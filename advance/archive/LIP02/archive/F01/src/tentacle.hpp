#pragma once
#include "lazy.hpp"
namespace snake {
struct Weights {
    struct Cell {int index,bin;double beta;};
    struct Kernel {vector<Cell> cells;double total=0;};
    std::map<std::pair<double,double>,Kernel> value;
};
// Supplementary adaptation of Akmandor & Padir (IRC 2020, Sections
// III.C-F). A robot-centered voxel grid, linear sampled tentacles, priority
// and support weights, first occupied bin and the four reported costs.
// This mobile-robot comparator is not a snake-arm reproduction.
struct Tentacle {
    struct Values {
        W u;double obs,clutter,close,smooth;
    };
    double length=80,g=6,priority=30,support=45;
    int count=0,n=0,sideCount=0,threshold=1;
    vector<unsigned char> label;
    vector<Values> computed;
    const Request &r;
    V goal;
    Weights *cache;
    explicit Tentacle(const Request &req,const JsonV &cfg,Weights *reuse=nullptr):r(req),goal(0,req.m.goal+30,0),cache(reuse){
        length=cfg.get("horizon",80.).asDouble();g=cfg.get("grid",6.).asDouble();
        priority=req.m.arm.r+cfg.get("pad",0.).asDouble();
        support=priority+cfg.get("belt",15.).asDouble();
        threshold=cfg.get("threshold",1).asInt();
        count=int(std::ceil(length/g));n=int(std::ceil((length+support)/g))+2;sideCount=2*n+1;
        label.resize(sideCount*sideCount*sideCount,0);
        V p=r.a.st.tip.p,h=V::Constant(n*g);
        r.mem.cloud.box(p-h,p+h,[&](const V &x){
            I v=((x-p)/g).array().round().cast<int>();
            label[index(v.x(),v.y(),v.z())]=1;
        });
    }
    int index(int x,int y,int z)const{return (z+n)*sideCount*sideCount+(y+n)*sideCount+x+n;}
    Values features(W u){
        for(auto &c:computed)if(c.u==u)return c;
        const V axis=up3(u,1).normalized(),end=length*axis;
        double step=length/count,om=0,all=0;
        vector<int> bins(count+1,0);
        Weights::Kernel *mask=cache?&cache->value[{u.x(),u.y()}]:nullptr;
        if(mask&&mask->total>0){
            all=mask->total;
            for(auto &v:mask->cells)if(label[v.index]){
                om+=v.beta;
                if(v.bin>=0)bins[v.bin]++;
            }
        }else{
        // Slice the capsule's voxel cover at each longitudinal grid plane.
        double lmin=std::max(-n,int(std::floor(-support/g)));
        double lmax=std::min(n,int(std::ceil((end.y()+support)/g)));
        for(int j=int(lmin);j<=int(lmax);j++){
            double y=j*g;
            V center=axis*(y/axis.y());
            double span=support/axis.y();
            int x0=std::max(-n,int(std::ceil((center.x()-span)/g)));
            int x1=std::min(n,int(std::floor((center.x()+span)/g)));
            int z0=std::max(-n,int(std::ceil((center.z()-span)/g)));
            int z1=std::min(n,int(std::floor((center.z()+span)/g)));
            for(int k=z0;k<=z1;k++)for(int i=x0;i<=x1;i++){
                V x(i*g,y,k*g);
                int bin=std::max(0,std::min(count,int(std::floor(.5+x.dot(axis)/step))));
                double z=(x-axis*(bin*step)).squaredNorm();
                if(z>=support*support)continue;
                bool core=z<priority*priority;
                double weight=core?1.:priority/std::sqrt(z);
                all+=weight;
                if(mask)mask->cells.push_back({index(i,j,k),core?bin:-1,weight});
                if(label[index(i,j,k)]){
                    om+=weight;
                    if(core)bins[bin]++;
                }
            }
        }
        if(mask)mask->total=all;
        }
        int first=0;while(first<count&&bins[first]<threshold)first++;
        double obs=first*step;
        V target=r.a.st.tip.p+end;
        double close=(goal-target).norm()/length;
        double smooth=(axis-up3(r.prior,1).normalized()).norm();
        Values v{u,obs,om/std::max(1.,all),close,smooth};
        computed.push_back(v);return v;
    }
    void score(Bank &b,const JsonV &cfg){
        auto w=cfg["weights"];if(!w.isArray())w=arr(std::array<double,4>{1.,10.,.4,.2});
        double crash=cfg.get("crash",r.m.step).asDouble();
        for(auto &p:b.actions){
            auto h=features(p.requested);
            double miss=h.obs<crash?1.:0.;
            double clear=1-h.obs/length;
            // Feasible full feeds have priority over slowing down along
            // the same contour. If all are blocked, keep guarded options.
            double cost=w[0].asDouble()*clear+w[1].asDouble()*h.clutter+
                        w[2].asDouble()*h.close+w[3].asDouble()*h.smooth;
            p.score=-cost-100*miss+cfg.get("feed",1.).asDouble()*p.ds/r.m.step;
            if(b.details){
                p.terms["clear_cost"]=clear;p.terms["clutter"]=h.clutter;
                p.terms["close"]=h.close;p.terms["smooth"]=h.smooth;p.terms["blocked"]=int(miss);
            }
        }
        b.extra["tentacles"]=int(computed.size());
    }
};
struct FastTentacle:Ordered{
    explicit FastTentacle(Bank &b):Ordered(b){}
    void run(const JsonV &law,Weights &reuse){
        Tentacle t(r,law,&reuse);
        auto &m=r.m;auto &a=r.a;
        W goal=cap(-side(a.st.tip.p)/std::max(50.,m.goal+20-a.st.tip.p.y()),.88);
        auto w=law["weights"];if(!w.isArray())w=arr(std::array<double,4>{1.,10.,.4,.2});
        double crash=law.get("crash",m.step).asDouble(),feed=law.get("feed",1.).asDouble();
        b.enumerate({cap(goal,.86)},law.get("angles",12).asInt(),[&](W u,double d,const char *src){
            auto h=t.features(u);
            double miss=h.obs<crash?1.:0.,clear=1-h.obs/t.length;
            double cost=w[0].asDouble()*clear+w[1].asDouble()*h.clutter+
                        w[2].asDouble()*h.close+w[3].asDouble()*h.smooth;
            double s=-cost-100*miss+feed*((a.s+d)-a.s)/m.step;
            options.push_back({u,d,s,0.,src});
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
        b.extra["slots"]=int(options.size());b.extra["tentacles"]=int(t.computed.size());
        b.extra["kernels"]=int(reuse.value.size());b.extra["deferred"]=int(options.size())-b.attempts;
        if(b.details)for(auto &p:b.actions){
            auto h=t.features(p.requested);p.terms=JsonV();
            p.terms["clear_cost"]=1-h.obs/t.length;p.terms["clutter"]=h.clutter;
            p.terms["close"]=h.close;p.terms["smooth"]=h.smooth;p.terms["blocked"]=int(h.obs<crash);
        }
    }
};
} // namespace snake
