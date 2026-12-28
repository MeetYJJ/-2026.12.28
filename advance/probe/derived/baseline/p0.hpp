#pragma once
#include "path.hpp"

namespace nbv {
struct Terms {
    double G=0,F=0,P=0,Qcost=0,S=0;
    JsonV json()const{
        JsonV j;j["G"]=G;j["F"]=F;j["P"]=P;j["Q"]=Qcost;j["S"]=S;return j;
    }
};
struct Ref {
    Pose pose;Terms t;
    int patch=-1;
    JsonV json()const{
        JsonV j=pose.json();j["terms"]=t.json();j["patch"]=patch;return j;
    }
};
struct Proposal {
    Q q=Q::Zero(),guide=Q::Zero(),eps=Q::Zero();
    int ref=-1,iters=0;
    double alpha=0;
    bool solved=true;
};
struct Settings {
    Eigen::Vector4d w;
    double volume,costmm,costrad,scale,lambda,perturb,step,az,height,radial,range,slack,qd,vd,ad,mu;
    int top,clusters,nx,nz;
    explicit Settings(const JsonV &x):w(readVec<4>(x["w"])),volume(x["gain_volume"].asDouble()),
        costmm(x["cost_mm"].asDouble()),costrad(x["cost_rad"].asDouble()),scale(x["scale_mm"].asDouble()),
        lambda(x["lambda"].asDouble()),perturb(x["perturb"].asDouble()),step(x["step"].asDouble()),
        az(x["azimuth_deg"].asDouble()*deg),height(x["height_mm"].asDouble()),radial(x["radial_mm"].asDouble()),
        range(x["ref_range"].asDouble()),slack(x["reach_slack"].asDouble()),qd(x["q_distance"].asDouble()),
        vd(x["view_mm"].asDouble()),ad(x["view_deg"].asDouble()*deg),
        mu(-std::log1p(-x["hazard_per_8mm"].asDouble())/8),
        top(x["top"].asInt()),clusters(x["clusters"].asInt()),nx(x["pred_width"].asInt()),nz(x["pred_height"].asInt()){
        if(volume<=0||scale<=0||lambda<=0||top<1||nx<1||nz<1||!std::isfinite(mu)||mu<0)
            throw std::runtime_error("bad policy settings");
    }
};
// Equation (1), only using the public map and ROI. A cell traversed by many
// rays is counted once with the largest incident transmittance.
struct Predict {
    const Map &m;
    const Camera &cam;
    const Settings &p;
    vector<V> rays;
    vector<float> weight;
    vector<int> touched;
    Predict(const Map &map,const Camera &sensor,const Settings &pars):
        m(map),cam(sensor),p(pars),rays(cam.grid(p.nx,p.nz)),weight(map.g.size,0){}
    Terms evaluate(const Pose &current,const Pose &target){
        Terms u;
        for(auto &v:rays){
            V d=target.R*v;
            double trans=1;
            m.g.ray(target.p,d,0,cam.far,[&](int k,double l,double r){
                if(m.label[k]==occupied)return false;
                if(m.label[k]==unknown){
                    if(r>cam.near&&trans>weight[k]){
                        if(!weight[k])touched.push_back(k);
                        weight[k]=trans;
                    }
                    trans*=std::exp(sampling::metres?-(p.mu*1000)*((r-l)*.001):-p.mu*(r-l));
                }
                return trans>1e-5;
            });
        }
        for(int k:touched){
            u.G+=weight[k];
            if(m.isROI[k])u.F+=weight[k];
            weight[k]=0;
        }
        touched.clear();
        u.G*=sampling::metres?std::pow(.001*m.g.h,3)/(1.e-9*p.volume):std::pow(m.g.h,3)/p.volume;
        u.F/=std::max<size_t>(1,m.roiKeys.size());
        u.P=.5*((current.p-target.p).norm()/p.costmm+angle(current,target)/p.costrad);
        if(sampling::metres)u.P=.5*((.001*(current.p-target.p)).norm()/(.001*p.costmm)+angle(current,target)/p.costrad);
        u.S=p.w[0]*u.G+p.w[1]*u.F-p.w[2]*u.P;
        return u;
    }
};
struct P0 {
    const Arm &arm;
    const Camera &cam;
    const Map &map;
    Q qc;
    State current;
    Settings p;
    Rng rng;
    Predict predict;
    Frontiers front;
    vector<Ref> refs;
    J j;
    P0(const Arm &a,const Camera &c,const Map &m,const Q &q,const JsonV &pol,uint64_t seed):
        arm(a),cam(c),map(m),qc(q),current(a.fk(q)),p(pol),rng(seed),predict(map,c,p){
        j=current.jac(p.scale);
        if(sampling::metres)for(int i=0;i<10;i++)j.col(i).head<3>()=current.axes[i].cross(.001*(current.cam.p-current.p[i/2]))/(.001*p.scale);
    }
    void prepare(){
        front=map.frontier();
        V anchor=current.cam.p;
        auto merit=[&](const Cluster &f){
            return std::log1p(f.n)-.011*(f.c-map.roi.center()).norm()-.002*(f.c-anchor).norm();
        };
        std::stable_sort(front.patches.begin(),front.patches.end(),
            [&](const Cluster &a,const Cluster &b){return merit(a)>merit(b);});
        int taken=0;
        for(size_t i=0;i<front.patches.size()&&taken<p.clusters;i++){
            const V &center=front.patches[i].c;
            V v=center-anchor;
            if(v.norm()<30||v.norm()>cam.far+p.range||v.y()<-10)continue;
            double horiz=std::hypot(v.x(),v.y());
            if(horiz<15)continue;
            double theta=std::atan2(v.x(),v.y());
            size_t before=refs.size();
            for(int ir:{-1,0,1})for(int ia:{-1,0,1})for(int iz:{-1,0,1}){
                double radius=horiz+ir*p.radial,t=theta+ia*p.az;
                if(radius<=5)continue;
                V x=center-V(radius*std::sin(t),radius*std::cos(t),v.z()-iz*p.height);
                V aim=center-x;
                if(aim.norm()<cam.near||aim.norm()>cam.far||(x-arm.base).norm()>arm.reach()+p.slack||
                    (x-anchor).norm()>p.range)continue;
                int k=map.g.key(x);if(k<0||map.label[k]==occupied)continue;
                Pose pose{x,look(aim)};
                refs.push_back({pose,predict.evaluate(current.cam,pose),int(i)});
            }
            taken+=refs.size()!=before;
        }
        std::stable_sort(refs.begin(),refs.end(),[](const Ref &a,const Ref &b){return a.t.S>b.t.S;});
    }
    // Equation (2). One damped inverse at qc, with no iterative correction.
    double alphaMax(const Q &d)const{
        double a=std::min(1.,p.step/std::max(1e-12,d.norm()));
        for(int i=0;i<5;i++){
            auto x=qc.segment<2>(2*i),y=d.segment<2>(2*i);
            double l=y.squaredNorm(),b=x.dot(y),c=x.squaredNorm()-arm.maxB*arm.maxB;
            if(l>1e-16)a=std::min(a,(-b+std::sqrt(std::max(0.,b*b-l*c)))/l);
        }
        return std::max(0.,a);
    }
    Proposal guided(int i){
        Proposal x;
        if(refs.empty()){x.solved=false;return x;}
        x.ref=i%std::min(p.top,int(refs.size()));
        auto &ref=refs[x.ref];
        Twist e=error(current.cam,ref.pose,p.scale);
        if(sampling::metres)e.head<3>()=.001*(ref.pose.p-current.cam.p)/(.001*p.scale);
        x.guide=dls(j,e,p.lambda);
        x.alpha=alphaMax(x.guide)*(.55+.45*rng.uniform());
        x.eps=p.perturb*rng.noise();
        x.q=qc+x.alpha*x.guide+x.eps;
        return x;
    }
    double jointCost(const Q &q)const{
        double motion=0,margin=0;
        for(int i=0;i<5;i++){
            auto x=q.segment<2>(2*i);
            motion+=(x-qc.segment<2>(2*i)).norm()/arm.maxB;
            double left=std::max(.05,1.-x.norm()/arm.maxB);
            margin+=.05*(1./left-1.);
        }
        return .1*(motion+margin);
    }
    // Equation (3) evaluated after the common endpoint tests.
    Terms rescore(const Proposal &x,const State &s){
        Terms t=predict.evaluate(current.cam,s.cam);
        t.Qcost=jointCost(x.q);
        t.S-=p.w[3]*t.Qcost;
        return t;
    }
    Proposal generate(int i){return guided(i);}
    Terms score(const Proposal &x,const State &s){return rescore(x,s);}
    bool ready()const{return !refs.empty();}
};
} // namespace nbv
