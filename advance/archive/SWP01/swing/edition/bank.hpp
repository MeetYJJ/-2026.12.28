#pragma once
#include "fit.hpp"
#include "perception.hpp"
#include <map>
namespace snake {
struct Candidate {
    Node x;
    W requested=W::Zero();
    double ds=0,score=-inf,clear=inf;
    int order=0,ref=-1,rank=-1,bridges=0;
    Reason why=OK;
    vector<Node> via;
    string origin;
    JsonV terms;
    JsonV json()const{
        JsonV j;
        j["end"]=x.json();j["u"]=arr(requested);j["ds"]=ds;j["score"]=score;j["gap"]=clear;
        j["order"]=order;j["ref"]=ref;j["rank"]=rank;j["why"]=label(why);j["bridges"]=bridges;
        j["origin"]=origin;j["terms"]=terms;
        for(auto &y:via)j["via"].append(y.json());
        return j;
    }
};
struct Request {
    const Model &m;
    const Node &a;
    const Memory &mem;
    const Track &track;
    W prior;
    int tick;
    uint64_t rng;
    int left()const{return m.budget-1-tick;}
};
struct Bank {
    Request r;
    vector<Candidate> actions;
    std::array<int,NREASON> count{};
    int attempts=0,nPath=0,evaluations=0,chosen=-1,initial=-1;
    double margin,hadGap;
    bool details;
    string error="";
    JsonV extra;
    vector<Node> path;
    Rng rand;
    std::map<double,Chain> shape;
    Bank(Request rq,bool detail=false):r(rq),details(detail),rand(r.rng){
        hadGap=r.mem.cloud.gap(r.a).d;
        margin=std::min(r.m.margin,std::max(0.,.6*hadGap));
        actions.reserve(228);
    }
    int reject(Reason e){count[int(e)]++;return -1;}
    int store(const Node &x,const W &vel,string origin,int id=-1){
        bool still=x.s-r.a.s<1e-6;
        if(still){
            if((x.st.cam.p-r.a.st.cam.p).norm()<2)return reject(REPEAT);
            for(auto &p:r.mem.visited)if((p.p-x.st.cam.p).norm()<2.5&&axisAngle(p,x.st.cam)<.06)return reject(REPEAT);
        }
        for(auto &p:actions)if(std::abs(x.s-p.x.s)<.03&&(p.x.q-x.q).squaredNorm()<2.5e-6)return reject(REPEAT);
        double g=r.mem.cloud.gap(x).d;
        if(g<=margin)return reject(OBS_END);
        Candidate p;p.x=x;p.requested=vel;p.ds=x.s-r.a.s;p.clear=g;
        p.order=attempts-1;p.origin=origin;p.ref=id;
        actions.push_back(p);count[0]++;
        return int(actions.size())-1;
    }
    int direct(const Q &q,double ds,string origin,int ref=-1){
        attempts++;
        if(r.m.stop(q)!=OK)return reject(ANGLE);
        auto b=r.m.node(q,r.a.s+ds);
        auto why=r.m.edge(r.a,b); if(why!=OK)return reject(why);
        return store(b,(side(b.st.tip.p)-side(r.a.st.tip.p))/std::max(ds,1.),origin,ref);
    }
    int add(W u,double ds,string origin="bank"){
        attempts++;
        double s=r.a.s+ds;
        if(ds<0||s>r.m.feedCap+1e-9||ds>r.m.stepCap+1e-9)return reject(REAR);
        if(r.m.fit.on){
            W h=side(r.a.st.tip.p)+u*(ds==0?r.m.step:ds);
            Node x;
            auto why=fitCommand(r.m,r.a,r.track,h,s,x);
            return why==OK?store(x,u,origin):reject(why);
        }
        auto pos=shape.find(ds);
        if(pos==shape.end())pos=shape.emplace(ds,follow(r.m,r.track,s)).first;
        W p=side(r.a.st.tip.p)+u*(ds==0?r.m.step:ds);
        Node x;
        auto state=forward(r.m,r.a,pos->second,p,s,x);
        if(state!=OK)return reject(state);
        return store(x,u,origin);
    }
    // Same full and half increments, zero-feed look options and
    // continuous proposal directions for all directional selectors.
    template<class Add> void enumerate(const vector<W> &targets,int n,Add emit)const{
        double maxD=std::min(r.m.step,r.m.feedCap-r.a.s);
        for(double d:{maxD,maxD*.5,0.}){
            if(d>0&&d<2.)continue;
            emit(W::Zero(),d,"axis");
            emit(slope(r.a.st.tip.front()),d,"tangent");
            emit(cap(r.prior,.87),d,"history");
            emit(cap(-side(r.a.st.tip.p)/std::max(42.,r.m.goal-r.a.st.tip.p.y()),.8),d,"center");
            for(auto &v:targets)emit(cap(v,.90),d,"target");
            for(double speed:{.16,.32,.51,.78}){
                if(d==0&&(speed==.16||speed==.51))continue;
                for(int i=0;i<n;i++)emit(speed*unit2(2*pi*i/n),d,"bank");
            }
        }
    }
    void sample(const vector<W> &targets={},int n=12){
        enumerate(targets,n,[&](W u,double d,const char *src){add(u,d,src);});
    }
    bool clear(const Node &a,const Node &b){
        auto z=sweep(r.m,r.mem.cloud,a,b,margin,.03,false);evaluations+=z.eval;return z.pass;
    }
    // Common local planner. A failed straight interpolation may still
    // route via a nearby midpoint subject to the same total motion caps.
    std::function<bool(Candidate&)> guard;
    bool useDeadline=false;
    int expired=0,initialLate=-1;
    double firstSlack=inf;
    // Record the first rejected feasible command. When it is rejected,
    // the queue continues with the original scoring and random stream.
    bool connect(Candidate &p){
        if(!geometric(p))return false;
        if(guard&&!guard(p))return false;
        if(!useDeadline)return true;
        int turns=r.left()-1;
        if(turns<0)throw std::logic_error("zero actions left");
        const auto &m=r.m;
        double carriage=std::min(m.feedCap,p.x.s+turns*m.stepCap);
        double y=turns==0?p.x.st.tip.p.y():m.arm.base.y()+carriage+5.*m.arm.L;
        double slack=y-m.goal;
        if(slack>=-1.e-7)return true;
        if(!expired++){initialLate=p.order;firstSlack=slack;}
        p.terms["expired"]=slack;
        return false;
    }
    bool geometric(Candidate &p){
        nPath++;
        if(clear(r.a,p.x))return true;
        auto &a=r.a;auto &b=p.x; auto &m=r.m;
        for(int j=0;j<m.bridges;j++){
            p.bridges++;
            double u=j%4==0?.21:(j%4==1?.79:.5);
            Q q=.5*(a.q+b.q);
            if(j>=2)q+=rand.noise().normalized()*(.011+.012*((j-2)/2));
            Node z=m.node(q,a.s+(b.s-a.s)*u);
            if((q-a.q).norm()+(q-b.q).norm()>m.move+1e-10||
               edgeTurn(q-a.q)+edgeTurn(q-b.q)>m.turn+1e-10||
               peak((z.l-a.l).cwiseAbs()+(b.l-z.l).cwiseAbs())>m.slew+1e-10||
               m.edge(a,z)!=OK||m.edge(z,b)!=OK||!m.cables(z,b,a.l))continue;
            if(clear(a,z)&&clear(z,b)){p.via.push_back(z);return true;}
        }
        p.why=OBS_PATH;count[OBS_PATH]++;
        return false;
    }
    void plan(){
        vector<int> rank(actions.size());std::iota(rank.begin(),rank.end(),0);
        std::stable_sort(rank.begin(),rank.end(),[&](int x,int y){return actions[x].score>actions[y].score;});
        for(int i=0;i<int(rank.size());i++)actions[rank[i]].rank=i;
        for(int k:rank){
            Candidate &p=actions[k];
            if(p.score<=-inf/2||!std::isfinite(p.score)){p.why=NO_VALUE;count[NO_VALUE]++;continue;}
            if(initial<0)initial=k;
            if(connect(p)){chosen=k;path=p.via;path.push_back(p.x);return;}
        }
        if(error.empty())error=initial>=0?"path_budget":(rank.empty()?"no_endpoint":"no_direction");
    }
    JsonV report()const{
        JsonV v;
        v["trials"]=attempts;v["n_path"]=nPath;v["sweep_queries"]=evaluations;
        v["chosen"]=chosen;v["first"]=initial;v["map_gap"]=hadGap;v["margin"]=margin;
        v["status"]=chosen<0?error:"ok";
        if(chosen>=0){
            auto &p=actions[chosen];
            v["rank"]=p.rank;v["score"]=p.score;v["u"]=arr(p.requested);v["ds"]=p.ds;
            v["origin"]=p.origin;v["bridges"]=p.bridges;v["ref"]=p.ref;v["terms"]=p.terms;
            v["straight_failed"]=p.bridges>0||p.rank>0;
        }
        for(int k=0;k<NREASON;k++)v["reasons"][label(Reason(k))]=count[k];
        v["extra"]=extra;
        if(details)for(auto &p:actions)v["candidates"].append(p.json());
        return v;
    }
};
} // namespace snake
