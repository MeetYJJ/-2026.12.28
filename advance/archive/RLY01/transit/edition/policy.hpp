#pragma once
#include "bank.hpp"
#include "lazy.hpp"
#include "bounds.hpp"
#include "inspect.hpp"
#include "tentacle.hpp"
namespace snake {
struct Policy {
    JsonV law,legacy;
    mutable Weights stencils;
    string name;
    Policy(JsonV config,const JsonV &p):law(config),legacy(p),name(config["method"].asString()){
        if(law.isMember("legacy"))merge(legacy,law["legacy"]);
    }
    double par(const string &k,double d)const{return law.get(k,d).asDouble();}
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
    void decide(Bank &v)const{
        if(name=="R4"){Inspect(v).run(law);return;}
        if(name=="TBSc"){FastTentacle(v).run(law,stencils);return;}
        if(name=="R2"){Bounded(v).run(law);return;}
        if(name=="R1"){Ordered(v).run(law);return;}
        base(v);v.plan();
    }
};
} // namespace snake
