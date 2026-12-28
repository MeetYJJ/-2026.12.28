#pragma once
// SEC01. Navigation mechanism only, adapted from Girerd et al., RA-L 2020,
// doi:10.1109/LRA.2019.2963821, Eq.11-18. See docs/截面点云导航的同输入复核.md.
#include "policy.hpp"
namespace snake {
struct Slice {
    W mean=W::Zero(),filtered=W::Zero(),target=W::Zero();
    V forward=V::Zero();
    int n=0;
    double eta=1.,theta=0.;
    JsonV json()const{
        JsonV j;
        j["count"]=n;j["force"]=arr(mean);j["filtered"]=arr(filtered);
        j["forward"]=arr(forward);j["requested"]=arr(target);
        j["eta"]=eta;j["theta"]=theta;
        return j;
    }
};
struct SectionPolicy:Policy {
    mutable W previous=W::Zero();
    mutable int last=-1;
    using Policy::Policy;
    Slice section(const vector<V> &measured,const V &o,const M &R,int step)const{
        if(step!=last+1)throw std::runtime_error("wrong chronological order");
        last=step;
        Slice a;
        const double D=par("D",30.),B=par("B",5.),b=par("b",10.);
        const double delta=par("delta",.95),gain=par("a",10.),k=par("K",44.);
        if(!(D>0&&B>0&&b>0&&delta>=0&&delta<1&&gain>0&&k>0))
            throw std::runtime_error("invalid plane parameters");
        for(auto &point:measured){
            const V d=R.transpose()*(point-o);
            if(std::abs(d.y()-D)>=B)continue;
            const W x=side(d);const double rr=x.squaredNorm();
            if(rr<=b*b)continue;
            a.mean+=x/(rr*std::sqrt(rr));a.n++;
        }
        if(a.n)a.mean/=a.n;
        if(law.get("off",false).asBool())a.mean.setZero();
        previous=delta*previous+(1.-delta)*a.mean;
        a.filtered=previous;
        double length=previous.norm();
        a.eta=1.5-1./(1.+std::exp(-gain*length));
        a.theta=std::min(.86,k*(1.-a.eta));
        a.forward=std::cos(a.theta)*R.col(1);
        if(length>0.)a.forward-=std::sin(a.theta)*(R*up3(previous/length,0.));
        a.target=cap(slope(a.forward),.86);
        return a;
    }
    void decide(Bank &v)const{
        if(name!="Plane"&&name!="Flow"){Policy::decide(v);return;}
        auto &r=v.r;auto &c=r.a.st.cam;
        Slice z=section(r.mem.cloud.points,c.p,c.R,r.tick);
        v.extra["section"]=z.json();
        v.sample({z.target},12);
        for(auto &p:v.actions){
            const auto &u=p.x.st.cam;
            auto f=((u.p-c.p)/r.m.step-z.eta*c.front()).squaredNorm();
            auto g=(u.front()-z.forward).squaredNorm();
            if(name=="Plane")p.score=-f-g;
            else p.score=.44*p.ds/r.m.step-(p.requested-z.target).squaredNorm();
            if(v.details){
                p.terms["translation_error"]=f;
                p.terms["rotation_error"]=g;
            }
        }
        v.plan();
    }
};
}
