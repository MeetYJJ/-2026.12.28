// Common, frozen measured histories. The offline evaluator comes after the
// generator and receives no write access to the measured history at all.
#include "../measure.hpp"
#include "policy.hpp"
#include "io.hpp"
#include <Eigen/SVD>
namespace snake {
const int ATTEMPTS=135, LIMIT=65536;
const std::array<double,3> times={15.,40.,80.};
struct Tick {
    int trials=0,legal=0,solved=0,chosen=-1,paths=0;
    double end=0;
    JsonV json()const{
        JsonV x;x["trials"]=trials;x["legal"]=legal;x["chosen"]=chosen;x["path_calls"]=paths;
        x["solved"]=solved;x["finished_ms"]=end;return x;
    }
};
struct Run {
    Bank b;
    vector<Ref> refs;
    vector<Proposal> detail;
    vector<int> states,indices;
    vector<double> feed;
    vector<Terms> scored;
    std::array<Tick,times.size()> anytime{};
    double prepare=0,total=0;
    int solved=0,iters=0;
    string kind;
    double scale=100;
    bool legacy=false;
    Run(const Request &r):b(r){}
    void sample(Time t,int id,double elapsed){
        Tick x{b.attempts,int(b.actions.size()),solved,id,b.nPath,elapsed};
        for(size_t k=0;k<times.size();k++)if(elapsed<=times[k])anytime[k]=x;
        (void)t;
    }
    void finite(const Policy &pi,Time t){
        // Unchanged decision routine for finite libraries, including their
        // endpoint screening, ranking and path search.
        sampling::current.move(sampling::SCORE);pi.decide(b);sampling::current.move(sampling::EXTRA);total=ms(t);solved=b.attempts;
        sample(t,b.chosen,total);
    }
    // The same frontier ranking is constructed at the current carriage.
    // IK alone uses the intended new carriage when solving for the
    // requested world pose. Never credit a solution reached at the old one.
    Proposal ik(Methods &p,int i,double &ds,bool varied){
        int n=std::min(p.p.top,int(p.refs.size()));
        int j=i%n,restart=i/n;
        Q q=b.r.a.q;
        if(varied){
            if(restart%3==1)ds*=.5;
            if(restart%3==2)ds=0;
            restart/=3;
        }
        if(restart)q+=p.ik.sigma*p.rng.noise();
        Arm actual=b.r.m.at(b.r.a.s+ds);
        auto v=p.ik.solve(actual,p.refs[j].pose,q);
        v.ref=j;v.eps=q-b.r.a.q;return v;
    }
    void stochastic(JsonV pars,Time t,bool timed){
        legacy=true;auto &r=b.r;
        bool exact=kind=="A",relax=kind=="AR"||kind=="ARflex";
        pars["method"]=relax?"AR":kind;
        int cap=timed?LIMIT:ATTEMPTS;
        if(!timed){
            detail.reserve(cap);states.reserve(cap);feed.reserve(cap);indices.reserve(cap);
            scored.reserve(cap);
        }
        auto arm=r.m.at(r.a.s);
        Methods p(arm,r.m.cam,r.mem.grid,r.a.q,pars,r.rng);
        sampling::current.move(sampling::REF);p.prepare();scale=p.p.scale;sampling::current.move(sampling::EXTRA);
        prepare=ms(t);
        if(!p.ready()){
            b.error="no_reference";total=ms(t);return;
        }
        int best=-1;
        for(int i=0;i<cap;i++){
            if(timed&&ms(t)>=times.back())break;
            double ds=std::min(r.m.step,r.m.feedCap-r.a.s);
            sampling::current.move(sampling::GENERATE);
            auto x=exact||relax?ik(p,i,ds,kind=="ARflex"):p.generate(i);
            solved+=x.solved;iters+=x.iters;sampling::current.move(sampling::EXTRA);
            int id=-1;
            std::array<int,NREASON> old=b.count;
            if(!x.solved){b.attempts++;b.reject(NO_VALUE);}
            else id=b.direct(x.q,ds,"legacy",x.ref);
            if(id>=0){
                auto &z=b.actions[id];
                sampling::Scope measure(sampling::SCORE);auto v=p.score(x,z.x.st);z.score=pars.get("endF",false).asBool()?v.F:v.S;
                if(!timed)scored.push_back(v);
                if(timed&&(best<0||z.score>b.actions[best].score)&&b.connect(z))best=id;
            }
            if(timed){
                sample(t,best,ms(t));
            }else{
                int why=-1;
                for(int k=0;k<NREASON;k++)if(old[k]!=b.count[k]){why=k;break;}
                if(why<0)throw std::runtime_error("no decision state");
                indices.push_back(id);detail.push_back(x);states.push_back(why);feed.push_back(ds);
            }
        }
        if(!timed){sampling::Scope measure(sampling::SCORE);b.plan();}
        total=ms(t);refs=std::move(p.refs);
    }
    void generate(const JsonV &policy,const JsonV &pars,Time t,bool timed){
        kind=policy["method"].asString();
        if(kind=="R2"||kind=="H0"||kind=="Contour"||kind=="TBSc"||kind=="Q8"||kind=="R4"){
            Policy selector(policy,pars);
            finite(selector,t);
        }else stochastic(pars,t,timed);
    }
};
} // namespace snake


// Only this offline evaluator sees the hidden world.
#include "world.hpp"
namespace bench {
struct Evaluate {
    const World &w;
    const Request &r;
    Integrator dda;
    Bank offline;
    Evaluate(const World &world,const Request &req):w(world),r(req),dda(req.mem.grid.g),offline(r){}
    JsonV execute(const snake::Candidate &p,bool used){
        JsonV j;
        j["path"]=false;j["risk"]=0;j["valid"]=0;j["new"]=0;j["gain"]=0;
        j["visible"]=0;j["depth"]=0;j["dy"]=0;j["bridges"]=0;
        if(p.why==OBS_PATH){j["status"]="known_path";return j;}
        auto q=p;
        if(!used){
            offline.rand=Rng(r.rng);
            q.via.clear();q.bridges=0;
            if(!offline.connect(q)){j["status"]="known_path";return j;}
        }
        j["path"]=true;j["bridges"]=q.bridges;
        Node last=r.a;
        auto segment=[&](const Node &k){
            auto a=sweep(r.m,w,last,k);
            if(!a.pass){
                j["status"]=a.uncertain?"uncertified":"contact";
                j["risk"]=1;j["obj"]=a.obj;j["link"]=a.link;return false;
            }
            last=k;return true;
        };
        for(auto &k:q.via)if(!segment(k))return j;
        if(!segment(q.x))return j;
        auto f=dda.observe(r.m.cam,last.st.cam,w.sense(r.m.cam,last.st));
        const auto &g=r.mem.grid;
        int visible=0,newall=0,newROI=0;
        for(auto list:{&f.cleared,&f.hit})for(int k:*list){
            visible+=g.isROI[k];
            if(g.label[k]==unknown){newall++;newROI+=g.isROI[k];}
        }
        j["visible"]=visible;
        j["new"]=newall;j["gain"]=newROI;j["valid"]=int(newROI>0);
        j["dy"]=last.st.tip.p.y()-r.a.st.tip.p.y();
        j["status"]="arrived";j["depth"]=f.valid;
        return j;
    }
    JsonV record(const Run &run,bool timed){
        const Bank &b=run.b;
        JsonV out;
        out["ms"]=run.total;out["prepare"]=run.prepare;
        out["kind"]=run.kind;out["attempts"]=b.attempts;out["valid"]=int(b.actions.size());
        out["solved"]=run.solved;out["iterations"]=run.iters;
        if(timed){
            out["cap"]=b.attempts==LIMIT;
            for(size_t k=0;k<times.size();k++){
                auto &z=run.anytime[k];
                auto j=z.json();j["budget"]=times[k];
                if(z.chosen>=0){
                    auto &v=b.actions.at(z.chosen);
                    j["q"]=arr(v.x.q);j["ds"]=v.ds;j["score"]=v.score;
                    j["check"]=execute(v,true);
                }
                out["timed"].append(j);
            }
            return out;
        }
        out["plan"]=b.report();
        auto &a=r.a;J jac=a.st.jac(run.scale);
        for(size_t k=0;k<run.refs.size()&&k<8;k++)out["references"].append(run.refs[k].json());
        for(int k=0;k<int(run.detail.size());k++){
            auto &p=run.detail[k];int i=run.indices[k];double step=run.feed[k];
            JsonV s;
            s["trial"]=k;s["accepted"]=i;s["why"]=label(Reason(run.states[k]));
            s["ds"]=step;s["ref"]=p.ref;s["success"]=p.solved;s["iters"]=p.iters;
            s["a"]=p.alpha;s["q"]=arr(p.q);
            s["eps"]=arr(p.eps);s["guide"]=arr(p.guide);
            if(p.ref>=0){
                Pose ref=run.refs.at(p.ref).pose;
                auto st=r.m.at(a.s+step).fk(p.q);
                s["err_mm"]=(st.cam.p-ref.p).norm();
                s["err_full"]=angle(st.cam,ref)/deg;
                s["err_axis"]=axisAngle(st.cam,ref)/deg;
                s["ref_score"]=run.refs[p.ref].t.S;
                Pose base=a.st.cam;base.p.y()+=step;
                s["linear_error"]=(error(base,st.cam,run.scale)-jac*(p.q-a.q)).norm();
                s["old_error"]=(a.st.cam.p-ref.p).norm();
                V offset=r.m.arm.mount.transpose()*(r.m.arm.hand+r.m.arm.L*V::UnitY());
                V vec=ref.p-ref.R*offset-r.m.arm.base-(a.s+step)*V::UnitY();
                s["stretch"]=vec.norm()-4*r.m.arm.L;
            }
            out["trials"].append(std::move(s));
        }
        for(int i=0;i<int(b.actions.size());i++){
            const auto &p=b.actions[i];auto j=p.json();
            if(run.legacy)j["values"]=run.scored[i].json();
            j["check"]=execute(p,i==b.chosen);
            out["options"].append(std::move(j));
        }
        return out;
    }
};
JsonV snapshot(const Model &model,const JsonV &sensor,const JsonV &pars,const JsonV &input){
    World w=World::parse(input["scene"]);
    bool limit=input.get("limit",false).asBool();
    bool timed=input["timed"].asBool();
    Memory mem(model,sensor);
    Track track;
    W prior=W::Zero();int tick=-1;Node x=model.node();
    for(auto &t:input["history"]){
        bool feed=t["feed"].asDouble()>x.s+1e-6;
        x=model.node(readVec<10>(t["q"]),t["feed"].asDouble());
        if(w.gap(x).d<=0||model.check(x)!=OK)throw std::runtime_error("invalid frozen state");
        tick++;
        if(tick==0){
            mem.grid.init(x.st,"optimistic");
            if(limit)for(int k=0;k<5;k++)track.path.push_back(x.st.p[k]);
            track.path.push_back(x.st.tip.p);
        }else if(feed){
            const V &p=track.path.back();double y=x.st.tip.p.y()-p.y();
            if(y>1.)prior=cap((side(x.st.tip.p)-side(p))/y,.95);
            track.put(x.st.tip.p);
        }
        mem.update(model,x,w.sense(model.cam,x.st));
        if(t.isMember("seen")&&t["seen"].asInt()!=mem.roi)throw std::runtime_error("prefix drift");
    }
    if(tick<0)throw std::runtime_error("no frames");
    Request rq{model,x,mem,track,prior,tick,input["stream"].asUInt64()+uint64_t(tick)*1000033ULL};
    Eigen::JacobiSVD<J> svd(x.st.jac(100));
    JsonV out;
    out["tick"]=tick;out["seen"]=mem.roi;out["nroi"]=int(mem.grid.roiKeys.size());
    out["state"]=x.json();out["points"]=int(mem.cloud.points.size());
    out["sigma"]=arr(svd.singularValues());
    out["prior"]=arr(prior);out["stream"]=Json::UInt64(rq.rng);
    // Freezing ends here. A generator never receives the evaluator or a world.
    if(timed)throw std::runtime_error("only fixed number of attempts in profile");
    vector<std::unique_ptr<Run>> planned;
    vector<sampling::Record> records;
    vector<string> labels;
    for(auto &p:input["methods"]){
        JsonV setup=pars;
        if(p.isMember("custom"))for(auto &key:p["custom"].getMemberNames())setup[key]=p["custom"][key];
        sampling::metres=p.get("metres",false).asBool();labels.push_back(p["tag"].asString());
        sampling::current.reset(sampling::INIT);
        Time t=Clock::now();auto v=std::make_unique<Run>(rq);
        v->generate(p,setup,t,false);sampling::current.move(sampling::EXTRA);
        records.push_back(sampling::current);planned.emplace_back(std::move(v));
    }
    Evaluate eval(w,rq);
    for(int j=0;j<int(planned.size());j++){
        auto &v=planned[j];auto &b=v->b;
        JsonV q;q["attempts"]=b.attempts;q["valid"]=int(b.actions.size());q["solved"]=v->solved;
        q["iterations"]=v->iters;q["plan"]=b.report();
        q["refs"]=int(v->refs.size());q["ms"]=v->total;q["prepare"]=v->prepare;
        if(b.chosen>=0){
            auto &p=b.actions.at(b.chosen);
            q["end"]=p.x.json();q["order"]=p.order;q["score"]=p.score;
            if(v->legacy)q["terms"]=v->scored.at(b.chosen).json();
            sampling::current.reset(sampling::OFFLINE);
            q["check"]=eval.execute(p,true);
            sampling::current.move(sampling::INIT);
            records[j].counts[sampling::OFFLINE]=sampling::current.counts[sampling::OFFLINE];
        }
        q["stages"]=records[j].report();
        if(labels[j]=="P0"||labels[j]=="Metre"){
            for(auto &d:v->detail){
                q["guides"].append(arr(d.guide));q["proposals"].append(arr(d.q));
            }
            for(auto &k:v->scored)q["scores"].append(k.S);
            q["codes"]=JsonV(Json::arrayValue);
            for(int k:v->states)q["codes"].append(k);
        }
        out["methods"][labels.at(j)]=std::move(q);
    }

    return out;
}
} // namespace bench
int main(){
    using namespace bench;
    auto c=jsonFile("config/arm.json");Model m(c);
    auto p=jsonFile("baseline/config/p0.json")["policy"];
    p["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV &j){return snapshot(m,c["sensor"],p,j);});
}

