#pragma once
#include "common.hpp"

namespace nbv {
struct Capsule {V a,b; double r;};
inline double ptSegment(const V &p,const V &a,const V &b){
    V d=b-a;
    return (p-a-d*sat((p-a).dot(d)/std::max(d.squaredNorm(),1e-20))).squaredNorm();
}
inline double segment2(const V &a,const V &b,const V &c,const V &d){
    V u=b-a,v=d-c,w=a-c;
    double A=u.squaredNorm(),B=u.dot(v),C=v.squaredNorm(),D=u.dot(w),E=v.dot(w);
    double den=A*C-B*B;
    if(den>1e-12){
        double s=(B*E-C*D)/den,t=(A*E-B*D)/den;
        if(s>=0&&t>=0&&s<=1&&t<=1)return (w+s*u-t*v).squaredNorm();
    }
    return std::min({ptSegment(a,c,d),ptSegment(b,c,d),ptSegment(c,a,b),ptSegment(d,a,b)});
}
inline double pointBox2(const V &p,const V &h){
    return (p.cwiseAbs()-h).cwiseMax(0).squaredNorm();
}
// Squared distance from a segment to a centered box. Split the convex
// piecewise quadratic at slab crossings, minimize on each interval.
inline double segmentBox2(const V &a,const V &b,const V &h){
    const V d=b-a;
    if(d.squaredNorm()<1e-16)return pointBox2(a,h);
    double x[8]={0,1}; int n=2;
    for(int k=0;k<3;k++)if(std::abs(d[k])>1e-12){
        for(int sign:{-1,1}){
            double t=(sign*h[k]-a[k])/d[k];
            if(t>0&&t<1)x[n++]=t;
        }
    }
    std::sort(x,x+n);
    double best=inf;
    for(int m=1;m<n;m++){
        double l=x[m-1],r=x[m],A=0,B=0;
        for(int k=0;k<3;k++){
            double z=a[k]+d[k]*(l+r)*.5;
            if(std::abs(z)>h[k]){
                A+=d[k]*d[k];
                B+=d[k]*(a[k]-std::copysign(h[k],z));
            }
        }
        best=std::min(best,pointBox2(a+d*(A>0?sat(-B/A,l,r):l),h));
    }
    return best;
}
struct State {
    std::array<V,6> p;
    std::array<V,10> axes;
    std::array<M,5> relative;
    Pose tip,cam;
    std::array<Capsule,6> body;
    J jac(double scale,bool wrist=false)const{
        J j;
        for(int i=0;i<10;i++){
            j.col(i).head<3>()=axes[i].cross((wrist?tip.p:cam.p)-p[i/2])/scale;
            j.col(i).tail<3>()=axes[i];
        }
        return j;
    }
};
struct Check {
    string reason="ok";
    int part=-1;
    double bend=inf,rope=inf,self=inf;
    bool ok()const{return reason=="ok";}
    JsonV json() const{
        JsonV j;j["why"]=reason;j["part"]=part;
        j["bend_rad"]=bend;j["rope_mm"]=rope;j["self_mm"]=self;return j;
    }
};
struct Arm {
    double L,r,maxB,guide,h,stroke,cr,v,a;
    V base,hand;
    M mount;
    explicit Arm(const JsonV &b):L(b["length"].asDouble()),r(b["radius"].asDouble()),
        maxB(b["bend_deg"].asDouble()*deg),guide(b["guide_r"].asDouble()),h(b["guide_h"].asDouble()),
        stroke(b["stroke"].asDouble()),cr(b["camera_r"].asDouble()),
        v(b["joint_speed"].asDouble()),a(b["joint_acc"].asDouble()),
        base(readVec<3>(b["base"])),hand(readVec<3>(b["hand"])){
        V t=readVec<3>(b["hand_rpy_deg"])*deg; mount=rz(t.z())*ry(t.y())*rx(t.x());
        if(L<=0||maxB<=0||maxB>=pi/2||stroke<=0||r<=0||cr<=0||h<=0||guide<=0)
            throw std::runtime_error("invalid arm parameters");
    }
    double reach()const{return 5*L+hand.norm();}
    State fk(const Q &q)const{
        State s;
        M rot=M::Identity();
        s.p[0]=base;
        for(int i=0;i<5;i++){
            // Intrinsic Z then X. The two axes intersect at the proximal end.
            s.axes[2*i]=rot.col(2);
            M z=rz(q[2*i]);
            s.axes[2*i+1]=rot*z.col(0);
            s.relative[i]=z*rx(q[2*i+1]);
            rot=rot*s.relative[i];
            s.p[i+1]=s.p[i]+L*rot.col(1);
            s.body[i]={s.p[i],s.p[i+1],r};
        }
        s.tip={s.p[5],rot};
        s.cam={s.tip.p+rot*hand,rot*mount};
        // Lens is on the front surface, camera center is behind the lens.
        V c=s.cam.p-cr*s.cam.front();
        s.body[5]={c,c,cr};
        return s;
    }
    double strokeUsed(const M &R)const{
        double peak=0;
        for(V g:{V(guide,0,0),V(-guide,0,0),V(0,0,guide),V(0,0,-guide)}){
            V d=R*(g+h*V::UnitY())-(g-h*V::UnitY());
            peak=std::max(peak,std::abs(d.norm()-2*h));
        }
        return peak;
    }
    Check check(const Q &q,const State &s)const{
        Check c;
        V last=V::UnitY();
        int ib=0,ir=0,is=0;
        for(int i=0;i<5;i++){
            V d=(s.p[i+1]-s.p[i])/L;
            double bm=maxB-std::acos(sat(d.dot(last),-1,1));
            // The additional raw-axis stop excludes 2*pi aliases.
            bm=std::min(bm,maxB-q.segment<2>(2*i).cwiseAbs().maxCoeff());
            double rm=stroke-strokeUsed(s.relative[i]);
            if(bm<c.bend){ib=i;c.bend=bm;}
            if(rm<c.rope){ir=i;c.rope=rm;}
            last=d;
        }
        for(int i=0;i<6;i++)for(int k=i+2;k<6;k++){
            auto &b1=s.body[i]; auto &b2=s.body[k];
            double sm=std::sqrt(segment2(b1.a,b1.b,b2.a,b2.b))-b1.r-b2.r;
            if(sm<c.self){c.self=sm;is=i*10+k;}
        }
        if(c.bend < -1e-10){c.reason="bend";c.part=ib;}
        else if(c.rope < -1e-10){c.reason="stroke";c.part=ir;}
        else if(c.self<=0){c.reason="self";c.part=is;}
        return c;
    }
    double duration(const Q &d)const{
        double u=d.cwiseAbs().maxCoeff();
        return u<=v*v/a ? 2*std::sqrt(u/a) : u/v+v/a;
    }
    // Lipschitz bound on all body-point displacements along a linear q segment.
    int subdivisions(const Q &d,double step)const{
        double bound=0;
        for(int j=0;j<10;j++)
            bound+=std::abs(d[j])*((5-j/2)*L+std::max(r,hand.norm()+2*cr));
        return std::max(1,int(std::ceil(bound/step)));
    }
};
} // namespace nbv
