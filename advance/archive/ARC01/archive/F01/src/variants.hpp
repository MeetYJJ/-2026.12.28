#pragma once
#include "bank.hpp"
namespace snake {
// Isolate the effect of shaft following. The alternative controller uses
// all ten axes and iterates a damped, minimum-norm transverse Jacobian.
inline int distribute(Bank &b,W u,double ds,const char *src){
    auto &m=b.r.m;auto &a=b.r.a;
    W target=side(a.st.tip.p)+u*(ds==0?m.step:ds);
    Q q=a.q;
    auto invalid=[&](Reason r){b.attempts++;return b.reject(r);};
    for(int j=0;j<=10;j++){
        auto st=m.arm.fk(q);
        W error=target-side(st.tip.p);
        if(error.norm()<.03){
            if(ds>.01&&st.tip.p.y()+a.s+ds<=a.st.tip.p.y()+1e-6)return invalid(REAR);
            int i=b.direct(q,ds,src);
            if(i>=0)b.actions[i].requested=u;
            return i;
        }
        if(j==10)break;
        Eigen::Matrix<double,2,10> H;
        for(int k=0;k<10;k++)H.col(k)=side(st.axes[k].cross(st.tip.p-st.p[k/2]));
        Eigen::Matrix2d A=H*H.transpose()+4.*Eigen::Matrix2d::Identity();
        Q step=H.transpose()*A.ldlt().solve(error);
        q+=step*(.23/std::max(.23,step.norm()));
        for(int k=0;k<10;k+=2){
            double z=q.segment<2>(k).norm();
            if(z>m.arm.maxB)q.segment<2>(k)*=m.arm.maxB/z;
        }
    }
    return invalid(NO_VALUE);
}
// Exhaustive reference scoring for controlled removals. Radius below is
// only a scoring coefficient; all hard checks always use the same model.
inline void diagnostic(Bank &b,const JsonV &p){
    auto &r=b.r;auto &m=r.m;auto &a=r.a;auto &mem=r.mem;
    const V start=a.st.tip.p;
    W goal=cap(-side(start)/std::max(50.,m.goal+20-start.y()),.88);
    const double horizon=p.get("look",80).asDouble(),feed=p.get("feed",12).asDouble();
    const double smooth=p.get("beta",2).asDouble(),axis=p.get("axis",2).asDouble();
    const double rad=p.get("score_radius",m.arm.r).asDouble(),capGap=p.get("clip",20).asDouble();
    const double weight=p.get("weight",1.).asDouble();
    Cloud now(m);const Cloud *samples=&mem.cloud;
    if(p.get("single",false).asBool()){
        now.fuse(m.cam,a.st.cam,mem.z);samples=&now;
    }
    vector<W> headings;vector<double> dist;
    b.enumerate({cap(goal,.86)},p.get("angles",12).asInt(),[&](W u,double ds,const char *src){
        if(p.get("positive",false).asBool()&&ds<=0)return;
        if(p.get("only_full",false).asBool()&&ds<std::min(m.step,m.feedCap-a.s)-1e-6)return;
        int i=p.get("distribute",false).asBool()?distribute(b,u,ds,src):b.add(u,ds,src);
        if(i<0)return;
        auto &v=b.actions[i];int id=0;
        while(id<int(headings.size())&&headings[id]!=u)id++;
        if(id==int(headings.size())){
            V end=start+up3(u,1)*horizon;
            int found;
            double q=std::sqrt(samples->near2(start,end,1e8,found));
            headings.push_back(u);dist.push_back(q);
        }
        // Center the constant term identically for comparisons in finite
        // precision. min(clip,d-rad) + rad-R = min(clip+rad,d) - R.
        const double fit=std::min(capGap+rad,dist[id])-m.arm.r;
        v.score=feed*(v.ds/m.step)+weight*fit-smooth*(u-r.prior).squaredNorm()-axis*(u-goal).squaredNorm();
        if(b.details){
            v.terms["distance"]=dist[id];v.terms["raw_fit"]=std::min(capGap,dist[id]-rad);
            v.terms["centered"]=fit;v.terms["progress"]=feed*v.ds/m.step;
        }
    });
    b.extra["points_scored"]=int(samples->points.size());
    b.extra["cut_mm"]=capGap+rad;
    b.plan();
}
} // namespace snake

