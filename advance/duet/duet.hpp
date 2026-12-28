#pragma once
// Joint proof of obstruction for *the same* twice differentiable graph.
// Never uses a convex combination of measured points as an obstacle.
#include "gate.hpp"
namespace snake {
namespace duet {
using tube::slopeLimit;
using tube::eps;
constexpr double D=28.5;
constexpr double D2=(D-eps)*(D-eps);
struct Support {
    V z=V::Zero();
    W c=W::Zero();
    double t=0,h=0,base=0,solo=0;
    int id=-1;
    JsonV record()const{
        JsonV r;
        r["t"]=t;r["id"]=id;r["sample"]=arr(z);r["one_squared"]=solo;return r;
    }
};
inline double sq(double x){return x*x;}
inline Support make(const V &z,int id,const V &p,const W &v,double a,double t,double H,double C){
    Support r;
    r.z=z;r.t=t;r.id=id;
    V b=z-p-t*up3(v,1.);
    r.c=W(b.x(),b.z());
    r.h=(C*.5*t)*(H-t);
    r.base=b.squaredNorm()+sq(std::sqrt(2.)*a*t+r.h);
    r.solo=sq(b.y())+sq(std::sqrt(sq(std::abs(b.x())+t*a)+sq(std::abs(b.z())+t*a))+r.h);
    return r;
}
struct Joint {
    double B,separate,mixture;
};
// a.t <= b.t. Integrate a convex norm on each of [0,x], [x,y], [y,H]
// using the two nonzero knots. The comparison 'separate' permits unrelated
// deviations at the two depths, holding supports and slope cell fixed.
inline Joint combine(const Support &a,const Support &b,double w,double size,double H,double C){
    const double x=a.t,y=b.t;
    const W l=w*a.c,r=(1.-w)*b.c;
    const W atX=(x/H)*((H-x)*l+(H-y)*r);
    const W atY=((H-y)/H)*(x*l+y*r);
    const W shift=x*l+y*r;
    const double base=w*a.base+(1.-w)*b.base+2*size*(std::abs(shift.x())+std::abs(shift.y()));
    return Joint{base+C*(y*atX.norm()+(H-x)*atY.norm()),
                 base+2*(a.h*l.norm()+b.h*r.norm()),w};
}
struct Proof {
    const Cloud &map;
    V p;
    double H,C;
    bool mixed;
    tube::Tree original;
    int n=0,d=0,projected=0,singles=0,pairs=0,duets=0,novel=0,old=0;
    double bound=0.;
    string why;
    JsonV cells=JsonV(Json::arrayValue);
    Proof(const Cloud &m,const V &v,double h,bool mix):
         map(m),p(v),H(h),C(tube::curvatureEnvelope()),mixed(mix),original(m,v,h,C,-1.5){}
    void store(int code,const W &v,double a,const string &kind,double U,JsonV r){
        if(!(U<D-eps))throw std::runtime_error("duet: nonpositive margin");
        bound=std::max(bound,U);
        r["code"]=code;r["v"]=arr(v);r["a"]=a;r["kind"]=kind;r["U"]=U;
        cells.append(std::move(r));
    }
    // Scan the same line-near measured points for the Solo and Joint trees.
    // Small valid leaves stop immediately, both here and in the old tree.
    bool extended(const W &v,double a,int code){
        const V dir=up3(v,1.);
        const double inv=1./dir.squaredNorm();
        Support opt[12];
        int id=-1;
        for(const auto &z:map.points){
            ++id;
            double dy=z.y()-p.y();
            if(dy<=-D||dy>=H+D)continue;
            const V d=z-p;
            double t=std::clamp(d.dot(dir)*inv,0.,H);
            ++projected;
            if((d-t*dir).squaredNorm()>=D*D)continue;
            double before=-1.;
            for(double s:{t,std::clamp(dy,0.,H),H}){
                if(s==before)continue;
                before=s;++singles;
                const Support r=make(z,id,p,v,a,s,H,C);
                if(r.solo<D2){
                    JsonV mark;mark["first"]=r.record();
                    store(code,v,a,"solo",std::sqrt(r.solo),mark);++novel;return true;
                }
                if(!mixed)continue;
                double angle=std::atan2(r.c.y(),r.c.x());
                int k=std::clamp(int((angle+pi)*(6./pi)),0,11);
                if(opt[k].id<0||r.base<opt[k].base)opt[k]=r;
            }
        }
        if(!mixed)return false;
        for(int j=0;j<12;j++)if(opt[j].id>=0)for(int k=j+1;k<12;k++){
            if(opt[k].id<0||opt[j].id==opt[k].id)continue;
            const bool asc=opt[j].t<=opt[k].t;
            const Support &u=asc?opt[j]:opt[k],&w=asc?opt[k]:opt[j];
            for(int i:{4,3,5,2,6,1,7}){
                ++pairs;
                auto r=combine(u,w,.125*i,a,H,C);
                if(r.B>=D2)continue;
                JsonV mark;
                mark["first"]=u.record();mark["second"]=w.record();
                mark["weight"]=r.mixture;mark["independent_squared"]=r.separate;
                store(code,v,a,"joint",std::sqrt(r.B),mark);++duets;return true;
            }
        }
        return false;
    }
    bool visit(const W &v,double a,int depth,int code){
        if((v.cwiseAbs()-W::Constant(a)).cwiseMax(0.).norm()>slopeLimit+1.e-12)return true;
        if(n>=tube::maxNodes){why="node_limit";return false;}
        ++n;d=std::max(d,depth);
        V u=up3(v,1.);
        int i;
        double gap=map.near2(p,p+H*u,D*D,i);
        if(i>=0&&gap<D*D){
            const V z=map.points[i];
            const double t=std::clamp((z-p).dot(u)/u.squaredNorm(),0.,H);
            if(original.seal(v,a,code,z,t)){
                const auto &q=original.leaves.back();
                JsonV mark=q.record();mark["id"]=i;
                store(code,v,a,"arc",q.bound,mark);++old;return true;
            }
            if(extended(v,a,code))return true;
        }else if(v.norm()<=slopeLimit){why="free_line";return false;}
        if(depth==tube::maxDepth){why="depth_limit";return false;}
        for(int j=0;j<4;j++){
            W shift((j&2)?1.:-1.,(j&1)?1.:-1.);
            if(!visit(v+shift*(.5*a),.5*a,depth+1,4*code+j))return false;
        }
        return true;
    }
    bool prove(JsonV &r,const string &mode){
        const bool ok=visit(W::Zero(),slopeLimit,0,1);
        const string k=mixed?"joint":"solo";
        JsonV a;
        a["reason"]=ok?"covered":why;
        a["nodes"]=n;a["depth"]=d;a["leaves"]=int(cells.size());
        a["old"]=old;a["novel"]=novel;a["duets"]=duets;
        a["projected"]=projected;a["singles"]=singles;a["pairs"]=pairs;
        r[k]=a;
        r["tests"]=r["tests"].asInt()+n;
        if(ok){
            if(cells.empty()||old+novel+duets!=int(cells.size()))throw std::runtime_error("empty cover");
            r["basis"]=k;r["stop"]=mode;
            r["H"]=H;r["C"]=C;r["depth"]=d;r["margin"]=D-bound;r["cells"]=cells;
        }
        return ok;
    }
};
inline JsonV decide(const Cloud &m,const V &p,double H,const string &mode,JsonV ray){
    if(mode!="solo"&&mode!="joint")throw std::runtime_error("invalid proof");
    auto result=tube::evaluate(m,p,H,-1.5,"arc",std::move(ray));
    if(result.isMember("stop")){
        result["basis"]="arc";result["stop"]=mode;return result;
    }
    if(!result.isMember("arc"))return result;
    Proof extra(m,p,H,false);
    if(extra.prove(result,mode)||mode=="solo")return result;
    Proof paired(m,p,H,true);
    paired.prove(result,mode);return result;
}
} // namespace duet
struct Tested:Yield {
    using Yield::Yield;
    void decide(Bank &v)const{
        auto mode=law.get("rule","").asString();
        if(mode!="solo"&&mode!="joint")return Yield::decide(v);
        if(law["tolerance"].asDouble()!=-1.5)throw std::runtime_error("threshold");
        auto start=Clock::now();
        const auto &r=v.r;
        V p=r.a.st.tip.p;
        auto q=duet::decide(r.mem.cloud,p,std::min(80.,r.m.goal-p.y()),mode,Gated::line(v,-1.5));
        q["gate_ms"]=ms(start);
        if(q.isMember("stop")){v.error="stuck";v.extra=std::move(q);return;}
        sense(v);
        v.extra["gate_ms"]=q["gate_ms"];v.extra["tests"]=q["tests"];v.extra["gate"]=std::move(q);
    }
};
}

