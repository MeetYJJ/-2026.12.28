#pragma once
#include "policy.hpp"
namespace snake {
// Compute the damped guide for the world target after compensating
// pure base translation. Do not move the actual reference or camera.
template<class P> struct Reweighted: P {
    using P::P;
    double displacement=0,focus=0;
    Proposal generate(int i){
        if(displacement==0||this->refs.empty())return P::generate(i);
        auto &pos=this->refs.at(i%std::min(int(this->refs.size()),this->p.top)).pose.p;
        V saved=pos;pos.y()-=displacement;
        auto x=P::generate(i);
        pos=saved;
        return x;
    }
    Terms score(const Proposal &x,const State &q){
        auto s=P::score(x,q);
        if(focus>0)s.S=focus*s.F;
        return s;
    }
};
struct Goal: Policy {
    using Policy::Policy;
    void decide(Bank &v)const{
        double coeff=par("coefficient",0.);
        bool end=law.get("end",false).asBool(),shift=law.get("anticipate",false).asBool();
        if(!end&&!shift&&coeff==0.){Policy::decide(v);return;}
        auto &a=v.r.a;const auto &m=v.r.m;
        auto base=m.at(a.s);
        if(name=="P0"){
            Reweighted<P0> p(base,m.cam,v.r.mem.grid,a.q,legacy,v.r.rng);
            p.displacement=shift?std::min(m.step,m.feedCap-a.s):0.;
            p.focus=end?1.:0.;
            transfer(p,v);
        }else if(name=="P3F"&&end&&!shift){
            Reweighted<P3> p(base,m.cam,v.r.mem.grid,a.q,legacy,v.r.rng);
            p.focus=1.5;
            transfer(p,v);
        }else if(name=="H0"&&!shift&&(end||coeff>0)){
            Policy::base(v);
            P0 p(base,m.cam,v.r.mem.grid,a.q,legacy,v.r.rng);
            for(auto &u:v.actions){
                auto terms=p.predict.evaluate(a.st.cam,u.x.st.cam);
                if(!(terms.F>=0&&terms.F<=1))throw std::runtime_error("ROI range");
                if(v.details){u.terms["old"]=u.score;u.terms["F"]=terms.F;}
                u.score=end?terms.F:(u.score+coeff*terms.F);
            }
        }else throw std::runtime_error("unknown goal comparison");
        v.plan();
    }
};
} // namespace snake

