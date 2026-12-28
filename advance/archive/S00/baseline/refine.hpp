#pragma once
#include "methods.hpp"

namespace nbv {
// Conservative certificate: for the prescribed camera pose, the proximal
// end of link 5 must lie within the first four link lengths of the base.
// A pose in the IK tolerance ball can move it by at most mm+2|offset|sin(ang/2).
struct ReachIK:Methods {
    using Methods::Methods;
    void prepare(){
        P0::prepare();
        V offset=arm.mount.transpose()*(arm.hand+arm.L*V::UnitY());
        double radius=4*arm.L+ik.mm+2*offset.norm()*std::sin(.5*ik.ang);
        refs.erase(std::remove_if(refs.begin(),refs.end(),[&](const Ref &r){
            return (r.pose.p-r.pose.R*offset-arm.base).norm()>radius+1e-9;
        }),refs.end());
    }
};
// P1. Change just the empty-reference behavior. Otherwise the generated
// proposals and scores are the frozen P0 sequence, including RNG draws.
struct P1:P0 {
    using P0::P0;
    bool ready()const{return true;}
    Proposal generate(int i){
        if(!refs.empty())return guided(i);
        Proposal x;
        (void)rng.uniform();  // matched with noGuide's unused alpha draw
        x.eps=p.perturb*rng.noise();x.q=qc+x.eps;
        return x;
    }
};
// P2. Change the sensor quadrature only during reference proposal.
// Candidate rescoring and all acquired depths retain the nominal grids.
template<class Parent> struct Coarse:Parent {
    using Parent::Parent;
    void prepare(){
        auto &p=this->p;auto &rays=this->predict.rays;
        auto sparse=this->cam.grid(std::max(1,p.nx/2),std::max(1,p.nz/2));
        double factor=double(rays.size())/sparse.size();
        sparse.swap(rays);
        Parent::prepare();
        sparse.swap(rays);
        for(auto &r:this->refs){
            r.t.G*=factor;r.t.F=std::min(1.,r.t.F*factor);
            r.t.S=p.w[0]*r.t.G+p.w[1]*r.t.F-p.w[2]*r.t.P;
        }
        std::stable_sort(this->refs.begin(),this->refs.end(),
            [](const Ref &a,const Ref &b){return a.t.S>b.t.S;});
    }
};
using P2=Coarse<P1>;
// P3. Full quadrature on a shortlist, before choosing reference directions.
// L was selected by top-eight recall on paired development maps only.
template<class Parent> struct Cascade:Coarse<Parent> {
    using Coarse<Parent>::Coarse;
    void prepare(){
        Coarse<Parent>::prepare();
        auto &refs=this->refs;
        if(refs.size()>48)refs.resize(48);
        for(auto &r:refs)r.t=this->predict.evaluate(this->current.cam,r.pose);
        std::stable_sort(refs.begin(),refs.end(),
            [](const Ref &a,const Ref &b){return a.t.S>b.t.S;});
    }
};
using P3=Cascade<P1>;
} // namespace nbv
