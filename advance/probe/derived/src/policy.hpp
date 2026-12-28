#pragma once
#include "bank.hpp"
#include "refine.hpp"
#include "work_lp.hpp"
#include "lazy.hpp"
#include "bounds.hpp"
#include "inspect.hpp"
#include "tentacle.hpp"
#include "variants.hpp"
namespace snake {
struct Policy {
    JsonV law,legacy;
    mutable Weights stencils;
    string name;
    Policy(JsonV config,const JsonV &p):law(config),legacy(p),name(config["method"].asString()){
        if(law.isMember("legacy"))merge(legacy,law["legacy"]);
    }
    double par(const string &k,double d)const{return law.get(k,d).asDouble();}
    template<class P> void transfer(P &old,Bank &v)const{
        auto &a=v.r.a;auto &m=v.r.m;
        old.prepare();
        v.extra["frontier"]=int(old.front.cells.size());
        v.extra["refs"]=int(old.refs.size());
        if(v.details)for(auto &ref:old.refs)v.extra["pool"].append(ref.json());
        if(!old.ready()){v.error="no_reference";return;}
        int n=int(par("draws",72));
        double ds=std::min(m.step,m.feedCap-a.s);
        for(int i=0;i<n;i++){
            Proposal x=old.generate(i);
            if(!x.solved){v.attempts++;v.reject(NO_VALUE);continue;}
            if(name=="P3F"||name=="P0F"){
                State target=old.arm.fk(x.q);
                double maxRate=par("rate",.78),mix=par("optical",0);
                W u=cap(side(target.tip.p-a.st.tip.p)/m.step,maxRate);
                u=cap((1-mix)*u+mix*slope(target.cam.front()),maxRate);
                for(double step:{ds,ds*.5}){
                    int j=v.add(u,step,"projected");
                    if(j<0)continue;
                    auto &p=v.actions[j];Proposal move=x;move.q=p.x.q;
                    auto t=old.score(move,p.x.st);p.ref=x.ref;
                    p.score=t.S+par("feed",1.)*p.ds/m.step;
                    if(v.details)p.terms=t.json();
                }
                continue;
            }
            // The original generator is unchanged. At execution pair its
            // configuration with a carriage feed; recompute actual pose
            // and the three gains in the world coordinate system.
            int k=v.direct(x.q,ds,"legacy",x.ref);
            if(k>=0){
                auto &p=v.actions[k];
                auto t=old.score(x,p.x.st);
                p.score=t.S;if(v.details)p.terms=t.json();
            }
        }
    }
    void prior(Bank &v)const{
        auto &m=v.r.m;auto &a=v.r.a; Arm base=m.at(a.s);
        if(name=="P3"||name=="P3F"){
            P3 p(base,m.cam,v.r.mem.grid,a.q,legacy,v.r.rng);transfer(p,v);
        }else if(name=="P0"||name=="P0F"){
            P0 p(base,m.cam,v.r.mem.grid,a.q,legacy,v.r.rng);transfer(p,v);
        }else{
            JsonV pol=legacy;pol["method"]=name;
            Methods p(base,m.cam,v.r.mem.grid,a.q,pol,v.r.rng);transfer(p,v);
        }
    }
    void base(Bank &v)const{
        auto &r=v.r;auto &m=r.m;auto &a=r.a;
        auto &mem=r.mem;
        W goal=cap(-side(a.st.tip.p)/std::max(50.,m.goal+20-a.st.tip.p.y()),.88);
        W target=goal;
        Image im(m.cam,a,mem.z);
        Aim aim;
        if(name=="Deep")aim=im.component(par("quantile",.95));
        if(name=="Q8")aim=im.component(par("quantile",.4));
        if(name=="Contour"||name=="VisualWork")aim=im.nearest(par("edge",.06),par("area",.025));
        if(aim.valid){
            double smooth=par("smooth",.12);
            target=(1-smooth)*par("gain",1)*aim.velocity+smooth*r.prior;
        }
        if(name=="Straight")target.setZero();
        target=cap(target,.86);
        if(v.details||aim.valid)v.extra["aim"]=aim.json();
        v.extra["target"]=arr(target);
        v.sample({target},int(par("angles",12)));
        if(name=="TBS"){Tentacle t(r,law);t.score(v,law);return;}
        if(name=="Coverage"||name=="Push"){
            Arm base=m.at(a.s);P0 old(base,m.cam,mem.grid,a.q,legacy,r.rng);
            for(auto &p:v.actions){
                Proposal x;x.q=p.x.q;auto t=old.score(x,p.x.st);p.score=t.S;
                if(name=="Push")p.score+=100.*p.ds/m.step;
                if(v.details)p.terms=t.json();
            }
            return;
        }
        if(name=="Work"||name=="VisualWork"){
            V goalPoint=V(0,m.goal+30,0);
            V f=V::UnitY();
            if(name=="VisualWork"&&aim.valid){
                f=up3(target,1).normalized();
                goalPoint=a.st.tip.p+up3(target,1)*par("range",72);
            }
            Work apf(a,mem.cloud,goalPoint,look(f),par("rho",67),par("ratio",8000));
            v.extra["active"]=apf.active;
            for(auto &p:v.actions)p.score=apf(a,p.x);
            return;
        }
        Rng noise(r.rng);
        for(auto &p:v.actions){
            double feed=p.ds/m.step;
            W u=p.requested;
            if(name=="Random")p.score=2*feed+noise.uniform();
            else if(name=="H0"){
                // Initial directional hypothesis: straight free tube from
                // the current tip in the chosen heading. Clipped at a finite
                // visual horizon. It has no access to hidden geometry.
                V end=a.st.tip.p+up3(u,1)*par("look",96.);
                double margin=mem.cloud.gapLine(a.st.tip.p,end);
                double fit=std::min(20.,margin);
                p.score=par("feed",10)*feed+fit-par("beta",4)*(u-r.prior).squaredNorm()-2*(u-goal).squaredNorm();
                if(v.details)p.terms["ray_mm"]=margin;
            }else if(name=="Axial"||name=="Straight"||name=="Contour"||name=="Q8"||name=="Deep")
                p.score=par("feed",.44)*feed-(u-target).squaredNorm();
            else throw std::runtime_error("no method named "+name);
        }
    }
    void propose(Bank &v)const{
        if(name=="LP"){continuousWork(v,law);return;}
        if(name=="P0"||name=="P3"||name=="P0F"||name=="P3F"||name=="A"||name=="AR"||name=="B"||name=="C"
            ||name=="noNoise"||name=="noGuide"||name=="noFK"||name=="noF"||name=="noQ"||name=="randomDir")prior(v);
        else base(v);
    }
    void decide(Bank &v)const{
        if(name=="Diagnostic"){diagnostic(v,law);return;}
        if(name=="R4"){Inspect(v).run(law);return;}
        if(name=="TBSc"){FastTentacle(v).run(law,stencils);return;}
        if(name=="R2"||name=="R3"){Bounded(v).run(law);return;}
        if(name=="R1"){Ordered(v).run(law);return;}
        propose(v);v.plan();
    }
};
} // namespace snake
