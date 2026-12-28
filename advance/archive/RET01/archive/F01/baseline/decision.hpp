#pragma once
#include "p0.hpp"

namespace nbv {
struct Candidate {
    Proposal x;
    Pose pose;
    Terms score;
    Check check;
    Route route;
    bool uniqueQ=true,uniqueView=true;
    double completed=0;
    bool accepted()const{return check.ok()&&uniqueQ;}
    JsonV json(const P0 &p,int id)const{
        JsonV o;o["id"]=id;o["ref"]=x.ref;o["q"]=arr(x.q);o["pose"]=pose.json();
        o["unique_q"]=uniqueQ;o["unique_view"]=uniqueView;o["check"]=check.json();
        if(x.ref>=0){
            const auto &ref=p.refs[x.ref].pose;
            o["err_mm"]=(ref.p-pose.p).norm();o["err_axis_deg"]=axisAngle(pose,ref)/deg;
            o["err_so3_deg"]=angle(pose,ref)/deg;
            o["alpha"]=x.alpha;o["iterations"]=x.iters;
            o["guide"]=arr(x.guide);o["epsilon"]=arr(x.eps);
            o["linear_error"]=(error(p.current.cam,pose,p.p.scale)-p.j*(x.q-p.qc)).norm();
        }
        if(accepted())o["terms"]=score.json();
        if(route.result!="untried")o["route"]=route.json();
        o["complete_ms"]=completed;
        return o;
    }
};
inline bool sameView(const Pose &a,const Pose &b,const Settings &p){
    return (a.p-b.p).squaredNorm()<=p.vd*p.vd&&angle(a,b)<=p.ad;
}
struct Decision {
    vector<Candidate> pool;
    int winner=-1,top=-1,attempted=0,cut=0,pathCalls=0;
    double prep=0,generate=0,screen=0,score=0,plan=0,total=0;
    string reason="no_feasible";
    JsonV json()const{
        JsonV o;o["top"]=top;o["winner"]=winner;o["outcome"]=reason;
        o["attempted"]=attempted;o["completed"]=int(pool.size());o["interrupted"]=cut;
        o["fallback"]=top>=0&&top!=winner;o["online_paths"]=pathCalls;
        int nq=0,nv=0,legal=0,na=0;
        for(auto &c:pool){
            nq+=c.uniqueQ;nv+=c.uniqueView;legal+=c.check.ok();na+=c.accepted();
            o["reasons"][c.check.reason]=o["reasons"][c.check.reason].asInt()+1;
        }
        o["distinct_q"]=nq;o["distinct_pose"]=nv;o["legal"]=legal;o["accepted"]=na;
        auto &t=o["timing_ms"];t["prepare"]=prep;t["generate"]=generate;t["screen"]=screen;
        t["score"]=score;t["path"]=plan;t["total"]=total;
        t["other"]=total-prep-generate-screen-score-plan;
        return o;
    }
};
// In timed runs maintain the best known path-feasible candidate online.
// A proposal crossing the deadline is not counted, even when already scored.
// Count runs perform the same top-first search lazily after sorting.
template<class Policy>
Decision decide(Policy &p,const LocalPlanner &local,double remaining,uint64_t planSeed,
                int attempts,double budget,Time start){
    Decision d;bool timed=budget>0;
    p.prepare();
    d.prep=ms(start);
    auto better=[&](int a,int b){return b<0||d.pool[a].score.S>d.pool[b].score.S;};
    auto path=[&](Candidate &c){
        Time t=Clock::now();
        c.route=local.plan(p.qc,c.x.q,remaining,planSeed);
        d.plan+=ms(t);d.pathCalls++;
    };
    if(!p.ready())d.reason="no_frontier";
    else for(int i=0;timed?ms(start)<budget:i<attempts;i++){
        d.attempted++;
        Candidate c;
        Time t=Clock::now();
        c.x=p.generate(i);
        d.generate+=ms(t);t=Clock::now();
        State s=p.arm.fk(c.x.q);c.pose=s.cam;
        c.check=local.check(c.x.q,s);
        if(!c.x.solved)c.check.reason="ik_residual";
        for(auto &old:d.pool){
            if(c.check.ok()!=old.check.ok())continue;
            if(old.uniqueQ&&(old.x.q-c.x.q).squaredNorm()<=p.p.qd*p.p.qd)c.uniqueQ=false;
            if(old.uniqueView&&sameView(old.pose,c.pose,p.p))c.uniqueView=false;
        }
        d.screen+=ms(t);
        if(c.accepted()){
            t=Clock::now();c.score=p.score(c.x,s);d.score+=ms(t);
            if(timed&&(d.winner<0||c.score.S>d.pool[d.winner].score.S)&&ms(start)<budget)path(c);
        }
        c.completed=ms(start);
        if(timed&&c.completed>budget){d.cut++;break;}
        d.pool.push_back(std::move(c));
        if(d.pool.back().accepted()){
            if(better(i,d.top))d.top=i;
            if(timed&&d.pool.back().route.ok())d.winner=i;
        }
    }
    if(d.top>=0&&!timed){
        vector<int> order;
        for(int i=0;i<int(d.pool.size());i++)if(d.pool[i].accepted())order.push_back(i);
        std::stable_sort(order.begin(),order.end(),better);
        for(int i:order){
            path(d.pool[i]);
            if(d.pool[i].route.ok()){d.winner=i;break;}
        }
    }
    if(d.winner>=0)d.reason="planned";
    else if(d.top>=0)d.reason="no_path";
    else if(timed&&d.pool.empty()&&p.ready())d.reason="timeout";
    d.total=ms(start);return d;
}
inline JsonV environmentLog(const Map &map,const P0 &p,bool detail){
    JsonV x;
    x["known"]=int(map.known.size());x["n_frontier"]=int(p.front.cells.size());
    x["components"]=arr(p.front.components);x["references"]=JsonV(Json::arrayValue);
    for(auto &r:p.refs)x["references"].append(r.json());
    for(auto &a:p.front.patches){
        JsonV z;z["center"]=arr(a.c);z["size"]=a.n;z["component"]=a.component;
        x["patches"].append(z);
    }
    if(detail){
        x["frontier"]=arr(p.front.cells);
        for(int k:map.known)x[map.label[k]==occupied?"occ":"free"].append(k);
    }
    return x;
}
} // namespace nbv
