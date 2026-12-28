#pragma once
#include "policy.hpp"   // public planner interface; independent of world.hpp
#include "world.hpp"
namespace bench {
struct Cost {
    double feed=0,curve=0,cord=0,cam=0,q=0,bend=0,peakmm=0;
    void add(const Node &a,const Node &b){
        feed+=b.s-a.s;curve+=(b.st.tip.p-a.st.tip.p).norm();cam+=(b.st.cam.p-a.st.cam.p).norm();
        q+=(b.q-a.q).norm();cord+=(b.l-a.l).cwiseAbs().sum();
        bend=std::max(bend,maxBend(b.q)/deg);peakmm=std::max(peakmm,peak(b.l));
    }
    JsonV json()const{
        JsonV v;
        v["feed"]=feed;v["tip_motion"]=curve;v["cam_motion"]=cam;v["q_motion"]=q;
        v["sum_abs_spool"]=cord;v["max_deg"]=bend;v["max_spool"]=peakmm;return v;
    }
};
inline JsonV auditFields(const snake::Audit &z){
    JsonV v;
    v["lower"]=z.lower;v["sample"]=z.min_sample;v["queries"]=z.eval;
    if(!z.pass){v["obj"]=z.obj;v["link"]=z.link;v["uncertified"]=z.uncertain;v["safe_t"]=z.last;v["until_t"]=z.first;}
    return v;
}
inline JsonV fov(const Map &g,const Frame &f){
    JsonV j;j["valid"]=f.valid;j["free"]=int(f.cleared.size());j["hits"]=int(f.hit.size());
    int roi=0;
    for(int k:f.hit)roi+=g.isROI[k];
    for(int k:f.cleared)roi+=g.isROI[k];
    j["roi_visible"]=roi;return j;
}
template<class Selector> JsonV runEpisode(const Model &m,const JsonV &sensor,const World &world,const World &optical,const Selector &pi,uint64_t stream,
                        bool full=false,bool one=false){
    auto clock=Clock::now();
    Node current=m.node();
    if(m.check(current)!=OK||world.gap(current).d<=0)throw std::runtime_error("initial condition");
    double gap0=world.gap(current).d;
    double senseMs=0,fuseMs=0,decideMs=0,guardMs=0,minSample=gap0,minLower=gap0;
    double farthest=current.st.tip.p.y();
    int frames=0,actions=0,looks=0,half=0,paths=0,falls=0,attempts=0,valid=0,firstROI=-1,nROI=0;
    auto start=Clock::now();Memory mem(m,sensor);mem.grid.init(current.st,"optimistic");
    mem.cloud.retain=pi.law["method"].asString()=="R3";
    Track track{{current.st.tip.p}};
    W prior=W::Zero();Cost cost; JsonV out;
    string status;
    bool maskNext=false;
    fuseMs+=ms(start);
    for(int tick=0;tick<m.budget;tick++){
        JsonV row;row["state"]=current.json(full);
        int priorROI=mem.roi;
        auto t=Clock::now();auto z=optical.sense(m.cam,current.st);
        if(maskNext){
            std::fill(z.begin(),z.end(),-1.);
            row["masked"]=true;maskNext=false;
        }
        double tm=ms(t);row["sensor_ms"]=tm;senseMs+=tm;
        t=Clock::now();
        Frame f=mem.update(m,current,std::move(z));tm=ms(t);fuseMs+=tm;row["fusion_ms"]=tm;
        frames++;
        if(tick==0)nROI=mem.roi;
        else if(mem.roi>nROI&&firstROI==-1)firstROI=tick;
        row["observation"]=fov(mem.grid,f);
        row["seen"]=mem.roi;row["new"]=mem.roi-priorROI;row["points"]=int(mem.cloud.points.size());
        if(full){
            row["range"]=arr(mem.z);row["known"]=int(mem.grid.known.size());
            row["free"]=arr(f.cleared);row["hit"]=arr(f.hit);
            auto frontier=mem.grid.frontier();row["front"]=arr(frontier.cells);
            for(auto &c:frontier.patches)row["patch"].append(arr(c.c));
        }
        if(current.st.tip.p.y()>=m.goal)status="success";
        else if(tick+1>=m.budget)status="budget";
        else if(current.s+2>m.feedCap)status="feed_cap";
        if(status!=""){out["steps"].append(row);break;}
        t=Clock::now();
        Bank b({m,current,mem,track,prior,tick,stream+uint64_t(tick)*1000033ULL},full);
        pi.decide(b);
        tm=ms(t);decideMs+=tm;row["decision_ms"]=tm;
        row["plan"]=b.report();
        maskNext=b.extra.get("peek",false).asBool()&&pi.law.get("mask_peek",false).asBool();
        attempts+=b.attempts;valid+=b.count[0];paths+=b.nPath;
        if(b.chosen<0){status=b.error;out["steps"].append(row);break;}
        auto &p=b.actions[b.chosen];
        falls+=p.rank>0;
        // Execution only. A hidden violation terminates the run. Nothing
        // from this section may affect a subsequent planning decision.
        double ds=p.ds;
        if(ds<=1e-6)looks++;else if(ds<m.step-.01)half++;
        double y=current.st.tip.p.y();
        t=Clock::now();
        for(auto &goal:b.path){
            if(m.edge(current,goal)!=OK)throw std::runtime_error("invalid planned edge");
            auto hit=sweep(m,world,current,goal);
            JsonV probe=auditFields(hit);probe["command"]=goal.json(full);
            minSample=std::min(minSample,hit.min_sample);minLower=std::min(minLower,hit.lower);
            if(!hit.pass){
                status=hit.uncertain?"uncertified":"contact";
                Node stop=m.interp(current,goal,hit.last);
                cost.add(current,stop);current=stop;
                probe["stop"]=stop.json(full);
                row["execution"].append(probe);break;
            }
            cost.add(current,goal);current=goal;
            row["execution"].append(probe);
        }
        tm=ms(t);guardMs+=tm;row["monitor_ms"]=tm;
        row["dy"]=current.st.tip.p.y()-y;
        farthest=std::max(farthest,current.st.tip.p.y());
        actions++;
        out["steps"].append(row);
        if(!status.empty())break;
        if(ds>1e-6){
            auto &prev=track.path.back();double dy=current.st.tip.p.y()-prev.y();
            if(dy>1.)prior=cap((side(current.st.tip.p)-side(prev))/dy,.95);
            track.put(current.st.tip.p);
        }
        if(one){status="one";break;}
    }
    if(status.empty())throw std::runtime_error("no stop reason");
    JsonV summary=cost.json();
    summary["status"]=status;summary["success"]=int(status=="success");summary["frames"]=frames;
    summary["actions"]=actions;summary["looks"]=looks;summary["half"]=half;summary["paths"]=paths;
    summary["attempts"]=attempts;summary["valid"]=valid;summary["fallback"]=falls;
    summary["min_sample"]=minSample;summary["min_lower"]=minLower;
    summary["y"]=current.st.tip.p.y();summary["max_y"]=farthest;
    summary["roi_init"]=nROI;summary["roi_after"]=mem.roi;summary["first_roi"]=firstROI;
    summary["roi_total"]=int(mem.grid.roiKeys.size());
    summary["sensor_ms"]=senseMs;summary["fusion_ms"]=fuseMs;summary["decision_ms"]=decideMs;
    summary["monitor_ms"]=guardMs;summary["episode_ms"]=ms(clock);
    out["method"]=pi.law;out["stream"]=Json::UInt64(stream);out["summary"]=summary;
    return out;
}
} // namespace bench

namespace snake {
struct Opening {
    Policy later,full;
    JsonV law;
    bool swap;
    Opening(JsonV value,const JsonV &legacy):later(value["r2"],legacy),full(value["h0"],legacy),
        law(value),swap(value["swap"].asBool()){
        JsonV a=full.law;
        a["method"]="R2";
        if(later.name!="R2"||full.name!="H0"||a!=later.law)
            throw std::runtime_error("different policy settings");
    }
    void decide(Bank &b)const{
        if(b.r.tick!=0){later.decide(b);return;}
        full.base(b);
        vector<int> rank(b.actions.size());
        std::iota(rank.begin(),rank.end(),0);
        std::stable_sort(rank.begin(),rank.end(),[&](int x,int y){return b.actions[x].score>b.actions[y].score;});
        for(int k=0;k<int(rank.size());k++){
            auto &u=b.actions[rank[k]];
            if(!std::isfinite(u.score)||u.score<=-inf/2)throw std::runtime_error("not a ranked heading");
            if(k<2){
                JsonV v;
                v["order"]=u.order;v["score"]=u.score;v["ds"]=u.ds;v["u"]=arr(u.requested);
                b.extra["before"].append(v);
            }
        }
        if(rank.size()>=2&&swap)std::swap(rank[0],rank[1]);
        for(int k=0;k<int(rank.size());k++)b.actions[rank[k]].rank=k;
        for(int i:rank){
            auto &u=b.actions[i];
            if(b.initial<0)b.initial=i;
            if(b.connect(u)){
                b.extra["slot"]=u.order;
                b.chosen=i;b.path=u.via;b.path.push_back(u.x);return;
            }
        }
        if(b.error.empty())b.error=rank.empty()?"no_endpoint":"path_budget";
    }
};
}
