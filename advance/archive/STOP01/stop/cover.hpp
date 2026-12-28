#pragma once
// No scene geometry is accepted here. Both backbones share this file.
#include "policy.hpp"
namespace snake {
struct Blocking {
    const Cloud &c;
    long tests=0,leaves=0;
    double R=0,Y=0,cut,margin=inf;
    W u;
    int depth=0;
    explicit Blocking(const Cloud &p):c(p),cut(p.r-1e-6){}
    double d2(const W &center,int &i){
        V p=up3(center,Y);
        tests++;
        return c.near2(p,p,cut*cut,i);
    }
    // At a point of the closed disc with no obstacle sample strictly
    // inside the ball, abandon only this candidate certificate.
    bool coversPoint(const W &center){
        int i;
        return d2(center,i)<cut*cut&&i>=0;
    }
    bool prove(const W &m,double a,int k){
        W v=(m-u).cwiseAbs();
        if((v-W::Constant(a)).cwiseMax(0.).squaredNorm()>(R+1e-9)*(R+1e-9))return true;
        int i;
        if(d2(m,i)<cut*cut&&i>=0){
            V p=c.points[i];
            double dx=std::abs(m.x()-p.x())+a,dz=std::abs(m.y()-p.z())+a,dy=Y-p.y();
            double h=dx*dx+dz*dz+dy*dy;
            if(h<cut*cut){
                depth=std::max(depth,k);leaves++;
                margin=std::min(margin,c.r-std::sqrt(h));
                return true;
            }
        }else if(v.squaredNorm()<=R*R)return false;
        if(k==9)return false;
        for(int i:{-1,1})for(int j:{-1,1})
            if(!prove(m+(.5*a)*W(i,j),.5*a,k+1))return false;
        return true;
    }
    bool plane(const V &p,double d,double slack){
        u=side(p);Y=p.y()+d;R=.94*d+slack;
        if(!coversPoint(u))return false;
        for(double f:{.999999,.55})
            for(int j=0;j<12;j++)if(!coversPoint(u+(f*R)*unit2(j*2*pi/12)))return false;
        leaves=0;depth=0;margin=inf;
        return prove(u,R,0);
    }
    JsonV examine(const V &p,double goal,double slack){
        if(!(slack>=0&&slack<=100.))throw std::runtime_error("stop slack");
        JsonV out;
        for(double d=8;d<=80&&p.y()+d<=goal;d+=4){
            if(!plane(p,d,slack))continue;
            out["stop"]="cover";out["delta"]=d;out["radius"]=R;
            out["leaves"]=int(leaves);out["margin"]=margin;out["depth"]=depth;
            out["y"]=Y;
            break;
        }
        out["tests"]=int(tests);
        return out;
    }
};
struct Gated:Policy {
    using Policy::Policy;
    static JsonV line(Bank &v,double tau){
        auto &r=v.r;auto &m=r.m;auto &p=r.a.st.tip.p;
        W goal=cap(-side(p)/std::max(50.,m.goal+20-p.y()),.88);
        double d=std::min(80.,m.goal-p.y());
        double best=-inf;int trials=0;
        v.enumerate({cap(goal,.86)},12,[&](W u,double ds,const char *){
            if(ds<=0||trials>=53||best>=tau)return;
            best=std::max(best,r.mem.cloud.gapLine(p,p+up3(u,1)*d));
            trials++;
        });
        if(trials==0)throw std::runtime_error("no positive feed");
        JsonV out;
        if(best<tau){out["stop"]="ray";out["max_gap"]=best;}
        out["tests"]=trials;
        return out;
    }
    void decide(Bank &v)const{
        auto &r=v.r;
        if(!law.isMember("rule"))return Policy::decide(v);
        auto sw=Clock::now();
        auto key=law["rule"].asString();
        JsonV z;
        if(key=="cover")z=Blocking(r.mem.cloud).examine(r.a.st.tip.p,r.m.goal,law["tolerance"].asDouble());
        else if(key=="ray")z=line(v,law["tolerance"].asDouble());
        else if(key=="late"){
            double maxfeed=std::min(r.m.feedCap,r.a.s+r.m.step*r.left());
            if(maxfeed+r.m.arm.base.y()+5*r.m.arm.L<r.m.goal)z["stop"]="late";
            z["tests"]=1;
        }else throw std::runtime_error("invalid stop rule");
        z["gate_ms"]=ms(sw);
        if(z.isMember("stop")){v.error="stuck";v.extra=z;return;}
        Policy::decide(v);
        v.extra["gate_ms"]=z["gate_ms"];v.extra["tests"]=z["tests"];
    }
};
} // namespace snake

