#pragma once
#include "decision.hpp"

namespace nbv {
// Project each independent joint onto its combined-bend and rope-feasible
// interval on the ray from neutral. Used only by the iterative IK baselines.
inline Q project(const Arm &arm,Q q){
    for(int i=0;i<5;i++){
        auto x=q.segment<2>(2*i);
        auto valid=[&](double f){
            if(x.cwiseAbs().maxCoeff()*f>arm.maxB)return false;
            M r=rz(x[0]*f)*rx(x[1]*f);
            return r(1,1)>=std::cos(arm.maxB)&&arm.strokeUsed(r)<=arm.stroke;
        };
        if(valid(1))continue;
        double lo=0,hi=1;
        for(int k=0;k<18;k++){
            double mid=(lo+hi)*.5;
            if(valid(mid))lo=mid;else hi=mid;
        }
        x*=lo;
    }
    return q;
}
struct IK {
    double mm,ang,sigma,damping,trust;
    int iterations;
    IK(const JsonV &c,bool relaxed):mm(c[relaxed?"relax_mm":"exact_mm"].asDouble()),
        ang(c[relaxed?"relax_deg":"exact_deg"].asDouble()*deg),sigma(c["ik_start"].asDouble()),
        damping(c["ik_damp"].asDouble()),trust(c["ik_trust"].asDouble()),iterations(c["ik_iterations"].asInt()){}
    Proposal solve(const Arm &a,const Pose &goal,Q start)const{
        Proposal x;x.q=project(a,start);x.solved=false;
        double mu=damping;
        // Scaling gives equal weight to one full tolerance of translation
        // and one full tolerance of rotation. Use the full SO(3) residual.
        double scale=mm/ang;
        State s=a.fk(x.q);
        Twist e=error(s.cam,goal,scale);
        auto success=[&](){return e.head<3>().norm()<=ang&&e.tail<3>().norm()<=ang;};
        if(success()){x.solved=true;return x;}
        for(int k=0;k<iterations;k++){
            x.iters++;
            J jac=s.jac(scale);
            Q dq=dls(jac,e,mu);
            if(dq.norm()>trust)dq*=trust/dq.norm();
            bool improved=false;
            for(double f:{1.,.5,.25,.125}){
                Q z=project(a,x.q+f*dq);State next=a.fk(z);
                Twist g=error(next.cam,goal,scale);
                if(g.squaredNorm()<e.squaredNorm()-1e-11){
                    x.q=z;s=next;e=g;mu=std::max(.006,mu*.65);improved=true;break;
                }
            }
            if(success()){x.solved=true;break;}
            if(!improved){mu*=3.;if(mu>2.5)break;}
        }
        return x;
    }
};
struct Methods: P0 {
    string name;
    JsonV opts;
    IK ik;
    Rng direction;
    Methods(const Arm &a,const Camera &c,const Map &m,const Q &q,const JsonV &pol,uint64_t seed):
        P0(a,c,m,q,pol,seed),name(pol["method"].asString()),opts(pol["compare"]),
        ik(opts,name=="AR"),direction(seed+2027){
        if(name=="noF")p.w[1]=0;
        if(name=="noQ")p.w[3]=0;
    }
    bool needsPool()const{return name!="B"&&name!="C"&&name!="noGuide";}
    bool ready()const{return !needsPool()||!refs.empty();}
    void prepare(){if(needsPool())P0::prepare();}
    Proposal inverse(int i){
        int n=std::min(p.top,int(refs.size()));
        int ri=i%n;
        const Pose &goal=refs[ri].pose;
        // At least two starts per ranked reference when the budget permits.
        // Keep the first warm start near qc. Later starts explore redundancy.
        Q initial=qc;
        if(i>=n)initial+=ik.sigma*rng.noise();
        Proposal x=ik.solve(arm,goal,initial);
        x.ref=ri;x.eps=initial-qc;
        return x;
    }
    Q aimDirection()const{
        // Point at the public target center. Account for translation of the
        // optical center as well as direction: derivative of unit bearing.
        V v=map.roi.center()-current.cam.p;
        double r=std::max(1e-8,v.norm());V b=v/r,f=current.cam.front();
        Eigen::Matrix<double,3,10> H;
        for(int k=0;k<10;k++){
            V dx=j.col(k).head<3>()*p.scale;
            H.col(k)=j.col(k).tail<3>().cross(f)+(dx-b*b.dot(dx))/r;
        }
        M A=H*H.transpose()+M::Identity()*p.lambda*p.lambda;
        return H.transpose()*A.ldlt().solve(b-f);
    }
    Proposal simple(int i){
        Proposal x;
        double u=.55+.45*rng.uniform();
        if(name=="C"){
            x.guide=aimDirection();
            double limit=opts["aim_step"].asDouble();
            x.alpha=std::min(alphaMax(x.guide),limit/std::max(x.guide.norm(),1e-10))*(i?u:1.);
            if(i)x.eps=p.perturb*rng.noise();
        }else if(name=="B"){
            x.guide=direction.noise().normalized()*opts["random_step"].asDouble();
            x.alpha=alphaMax(x.guide)*u;x.eps=p.perturb*rng.noise();
        }else if(name=="noGuide")x.eps=p.perturb*rng.noise();
        else throw std::runtime_error("unknown simple method "+name);
        x.q=qc+x.alpha*x.guide+x.eps;return x;
    }
    Proposal generate(int i){
        if(!needsPool())return simple(i);
        if(name=="A"||name=="AR")return inverse(i);
        Proposal x=guided(i);
        if(name=="noNoise"){x.eps.setZero();x.q=qc+x.alpha*x.guide;}
        if(name=="randomDir"){
            x.guide=direction.noise().normalized()*x.guide.norm();
            x.q=qc+x.alpha*x.guide+x.eps;
        }
        return x;
    }
    Terms score(const Proposal &x,const State &s){
        if(name=="noFK"){
            Terms t=refs[x.ref].t;t.Qcost=jointCost(x.q);t.S-=p.w[3]*t.Qcost;return t;
        }
        return rescore(x,s);
    }
};
} // namespace nbv
