#pragma once
#include "decision.hpp"
#include "truth.hpp"

namespace nbv {
struct Simulator {
    const JsonV &task;
    JsonV cfg;
    Arm arm;
    Camera cam;
    Grid grid;
    Map map;
    hidden::Scene scene;
    hidden::Evaluator eval;
    Integrator integrator;
    LocalPlanner local;
    uint64_t seed,sensorSeed;
    Q q;
    double remaining,monitorStep,budget;
    int rounds,attempts;
    bool detail,counter;
    Simulator(const JsonV &job,JsonV settings):task(job),cfg(std::move(settings)),
        arm(cfg["arm"]),cam(cfg["sensor"]),grid(cfg["sensor"]),map(grid,ROI(job["roi"])),
        scene(job["world"]),eval(map,scene),integrator(grid),local(arm,map,cfg["path"]),
        seed(job["seed"].asUInt64()),sensorSeed(job.get("sensor_seed",job["seed"]).asUInt64()),
        q(readVec<10>(job["q"])),remaining(cfg["path"]["budget"].asDouble()),
        monitorStep(cfg["path"]["monitor_mm"].asDouble()),budget(job.get("time_ms",0).asDouble()),
        rounds(job.get("rounds",1).asInt()),attempts(job.get("attempts",40).asInt()),
        detail(job.get("detail",false).asBool()),counter(job.get("counter",true).asBool()){
        if(!task.isMember("seed")||!task["world"].isArray()||rounds<0||attempts<=0||budget<0||remaining<0)
            throw std::runtime_error("bad input");
    }
    hidden::Audit observe(const Q &at,int t,bool commit,JsonV *record=nullptr){
        State s=arm.fk(at);
        auto d=hidden::sense(scene,cam,s,sensorSeed+1000037ULL*t);
        Frame f=integrator.observe(cam,s.cam,d.z),ideal;
        if(cam.noise>0)ideal=integrator.observe(cam,s.cam,d.ideal);
        auto a=eval.assess(f,cam.noise>0?&ideal:nullptr,commit,commit);
        if(commit)map.fuse(f);
        if(record){
            auto &y=*record;y=a.json();y["valid_pixels"]=f.valid;
            y["camera"]=s.cam.json();y["K"]=eval.count;
            if(detail){y["depth"]=arr(d.z);y["added"]=arr(a.added);}
        }
        return a;
    }
    // Post-decision audit. Never feeds winner selection or fallback.
    void hypothetical(const Candidate &c,int t,uint64_t pathSeed,JsonV &record){
        Route r=c.route.result=="untried"?local.plan(q,c.x.q,remaining,pathSeed):c.route;
        auto &cf=record["cf"];cf["route"]=r.json();
        if(!r.ok())return;
        auto hit=scene.monitor(arm,q,r.nodes,monitorStep);
        cf["monitor"]=hit.json();
        if(!hit.ok())return;
        cf["gain"]=int(observe(c.x.q,t,false).added.size());
    }
    template<class Policy>JsonV run(const JsonV &policy){
        JsonV out;
        out["id"]=task.get("id","case");out["method"]=task.get("method","P0");
        out["seed"]=Json::UInt64(seed);out["roi_size"]=int(map.roiKeys.size());
        out["q0"]=arr(q);out["rounds"]=JsonV(Json::arrayValue);
        State s=arm.fk(q);
        out["start_check"]=arm.check(q,s).json();
        out["start_truth"]=scene.check(s).json();
        if(!arm.check(q,s).ok()||!scene.check(s).ok()){
            out["stop"]="invalid_start";return out;
        }
        map.init(s,local.rule);out["public_cells"]=int(map.known.size());
        if(local.rule=="checked"){
            for(int k:map.known)if(scene.occupiedCell(grid.center(k),grid.h*.5))
                throw std::runtime_error("checked-area assumption contradicted by scene");
        }
        observe(q,0,true,&out["initial"]);
        int k0=eval.count;
        if(detail)out["roi_cells"]=arr(map.roiKeys);
        out["stop"]="round_cap";
        double motion=0,seconds=0;
        if(map.roiKeys.empty())out["stop"]="empty_roi";
        for(int t=1;t<=rounds&&!map.roiKeys.empty();t++){
            JsonV z;z["t"]=t;z["q"]=arr(q);z["remaining"]=remaining;
            auto onlineStart=local.check(q,arm.fk(q));
            if(!onlineStart.ok()){
                out["stop"]="map_start_"+onlineStart.reason;out["blocked_at"]=t;break;
            }
            uint64_t drawSeed=seed+t*1000003ULL,pathSeed=seed+t*1000033ULL;
            Time start=Clock::now();
            Policy p(arm,cam,map,q,policy,drawSeed);
            Decision d=decide(p,local,remaining,pathSeed,attempts,budget,start);
            if(detail&&p.front.cells.empty())p.front=map.frontier(); // visualization only
            z["context"]=environmentLog(map,p,detail);
            z["decision"]=d.json();z["candidates"]=JsonV(Json::arrayValue);
            double offline=0;
            for(int i=0;i<int(d.pool.size());i++){
                auto &c=d.pool[i];JsonV y=c.json(p,i);
                if(counter&&t==1&&c.accepted()){
                    Time at=Clock::now();
                    hypothetical(c,t,pathSeed,y);
                    offline+=ms(at);
                }
                z["candidates"].append(y);
            }
            z["counterfactual_ms"]=offline;
            bool stop=false;
            if(d.winner<0){out["stop"]=d.reason;stop=true;}
            else{
                auto &w=d.pool[d.winner];
                auto hit=scene.monitor(arm,q,w.route.nodes,monitorStep);
                z["monitor"]=hit.json();
                Q from=q;int edge=0;
                for(Q to:w.route.nodes){
                    if(!hit.ok()&&edge==hit.edge)to=from+hit.u*(to-from);
                    motion+=(to-from).norm();seconds+=arm.duration(to-from);
                    from=to;
                    if(!hit.ok()&&edge==hit.edge)break;
                    edge++;
                }
                q=from;remaining=std::max(0.,cfg["path"]["budget"].asDouble()-motion);
                z["end_q"]=arr(q);
                if(!hit.ok()){out["stop"]=hit.why;stop=true;}
                else{
                    observe(q,t,true,&z["observation"]);
                    if(counter&&t==1&&z["candidates"][d.winner]["cf"]["gain"]!=z["observation"]["gain"])
                        throw std::runtime_error("counterfactual mismatch");
                    if(remaining<1e-8){out["stop"]="motion_budget";stop=true;}
                }
            }
            z["motion"]=motion;z["sim_s"]=seconds;z["net"]=eval.count-k0;
            out["rounds"].append(z);
            if(stop)break;
        }
        out["gain"]=eval.count-k0;out["motion"]=motion;out["sim_s"]=seconds;
        return out;
    }
};
inline JsonV settingsFor(const JsonV &task,const JsonV &base){
    JsonV cfg=base;
    if(task.isMember("override"))merge(cfg,task["override"]);
    return cfg;
}
} // namespace nbv
