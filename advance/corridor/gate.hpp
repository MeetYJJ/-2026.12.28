#pragma once
#include "driver.hpp"
// Local obstruction of a family of graphs parameterised by their mean
// transverse slope. No scene, hidden distance oracle or future pose here.
namespace snake {
namespace tube {
constexpr double slopeLimit=.94;
constexpr int maxDepth=8,maxNodes=255;
constexpr double eps=1.e-7;
inline double curvatureEnvelope(){
    return (25*pi/180./88.)*std::pow(1+slopeLimit*slopeLimit,1.5);
}
struct Cell {
    int code;
    W v;
    double a;
    V sample;
    double t,bound;
    JsonV record()const{
        JsonV q;
        q["code"]=code;q["v"]=arr(v);q["a"]=a;q["sample"]=arr(sample);
        q["t"]=t;q["U"]=bound;
        return q;
    }
};
struct Tree {
    const Cloud &cloud;
    V p;
    double h,C,cut;
    int visited=0,depth=0;
    string reason;
    vector<Cell> leaves;
    W open=W::Zero();
    Tree(const Cloud &c,const V &start,double H,double factor,double tau):
        cloud(c),p(start),h(H),C(factor),cut(c.r+tau){
        if(h<=0||h>80||C<0||cut!=28.5)throw std::runtime_error("bad local obstruction settings");
    }
    // Seek a sufficient bound for this single measured point. Every
    // objective value is itself a bound; no assumption of convexity is used.
    bool seal(const W &v,double a,int code,const V &z,double project){
        V d=z-p;
        auto bound=[&](double t){
            V b=d-t*up3(v,1.);
            return V(std::abs(b.x())+t*a,b.y(),std::abs(b.z())+t*a).norm()+C*t*(h-t)*.5;
        };
        double champion=project,best=bound(project);
        auto check=[&](double t){
            double u=bound(t);
            if(u<best){best=u;champion=t;}
            return u;
        };
        if(best>=cut-eps){
            check(0);check(h);
            double l=0,r=h;
            for(int k=0;k<10&&best>=cut-eps;k++){
                double a1=(2*l+r)/3,a2=(l+2*r)/3;
                double f1=check(a1),f2=check(a2);
                if(f1<f2)r=a2;else l=a1;
            }
        }
        if(!(best<cut-eps))return false;
        leaves.push_back({code,v,a,z,champion,best});
        return true;
    }
    bool visit(const W &v,double a,int level,int code){
        double d=(v.cwiseAbs()-W::Constant(a)).cwiseMax(0.).norm();
        if(d>slopeLimit+1.e-12)return true;
        if(visited>=maxNodes){reason="node_limit";return false;}
        ++visited;depth=std::max(level,depth);
        V u=up3(v,1.);
        int id;
        double b=cloud.near2(p,p+h*u,cut*cut,id);
        if(id>=0&&b<cut*cut){
            V z=cloud.points[id];
            double t=std::max(0.,std::min(h,(z-p).dot(u)/u.squaredNorm()));
            if(seal(v,a,code,z,t))return true;
        }else if(v.norm()<=slopeLimit){
            reason="free_line";open=v;return false;
        }
        if(level==maxDepth){reason="depth_limit";return false;}
        for(int j=0;j<4;j++){
            W shift((j&2)?1.:-1.,(j&1)?1.:-1.);
            if(!visit(v+shift*(.5*a),.5*a,level+1,4*code+j))return false;
        }
        return true;
    }
    bool prove(){return visit(W::Zero(),slopeLimit,0,1);}
    void report(JsonV &z,const string &stage,bool passed,bool witnesses)const{
        JsonV row;
        row["nodes"]=visited;row["reason"]=passed?"covered":reason;
        if(reason=="free_line")row["open"]=arr(open);
        row["depth"]=depth;row["leaves"]=int(leaves.size());
        z[stage]=row;
        z["tests"]=z.get("tests",0).asInt()+visited;
        if(passed&&witnesses){
            if(leaves.empty())throw std::runtime_error("empty proof");
            z["stop"]=stage;z["H"]=h;z["C"]=C;z["depth"]=depth;
            double gap=cut;
            for(const auto &q:leaves){
                gap=std::min(gap,cut-q.bound);
                z["cells"].append(q.record());
            }
            z["margin"]=gap;
        }
    }
};
inline JsonV evaluate(const Cloud &c,const V &p,double h,double tau,const string &mode,JsonV z){
    if(mode=="ray"||!z.isMember("stop"))return z;
    z.removeMember("stop");
    if(mode=="dense"){
        for(double r:{.235,.47,.705,.94})for(int i=0;i<64;i++){
            W v=unit2(i*(2*pi/64))*r;
            double g=c.gapLine(p,p+h*up3(v,1.));
            z["tests"]=z["tests"].asInt()+1;
            z["max_gap"]=std::max(g,z["max_gap"].asDouble());
            if(g>=tau){z["open"]=arr(v);return z;}
        }
        z["stop"]="dense";
        return z;
    }
    if(mode!="line"&&mode!="arc")throw std::runtime_error("bad direction rule");
    Tree straight(c,p,h,0,tau);
    bool blocked=straight.prove();
    straight.report(z,"line",blocked,mode=="line");
    if(mode=="arc"&&blocked){
        Tree curved(c,p,h,curvatureEnvelope(),tau);
        bool sealed=curved.prove();
        curved.report(z,"arc",sealed,true);
    }
    return z;
}
}
struct Yield:Ensemble {
    using Ensemble::Ensemble;
    void decide(Bank &v)const{
        if(!law.isMember("rule"))return sense(v);
        auto now=Clock::now();
        const auto &r=v.r;const Cloud &cloud=r.mem.cloud;
        V p=r.a.st.tip.p;
        double tau=law["tolerance"].asDouble();
        auto rule=law["rule"].asString();
        JsonV z;
        if(rule=="cover")z=Blocking(cloud).examine(p,r.m.goal,tau);
        else z=tube::evaluate(cloud,p,std::min(80.,r.m.goal-p.y()),tau,rule,Gated::line(v,tau));
        z["gate_ms"]=ms(now);
        if(z.isMember("stop")){v.error="stuck";v.extra=std::move(z);return;}
        sense(v);
        v.extra["gate_ms"]=z["gate_ms"];v.extra["tests"]=z["tests"];
        v.extra["gate"]=std::move(z);
    }
};
}
