#pragma once
#include "world.hpp"
#include "shape.hpp"
namespace bench {
struct Source {
    Rng rand;
    explicit Source(uint64_t seed):rand(seed){}
    double u(double a,double b){return a+(b-a)*rand.uniform();}
    double sign(){return rand.uniform()<.5?-1:1;}
};
struct Gate {
    V c;
    double twist,thick,ratio;
    M tilt=M::Identity();
    void put(World &b,double width,string tag="gate",double ext=320)const{
        M r=tilt*ry(twist);
        double x=width*.5,z=x*ratio,t=thick*.5;
        auto wall=[&](V p,V h){b.box(c+r*p,h,r,tag);};
        for(int k:{-1,1}){
            wall(V(k*(ext+x)*.5,0,0),V((ext-x)*.5,t,ext));
            wall(V(0,0,k*(ext+z)*.5),V(x,t,(ext-z)*.5));
        }
        JsonV a;a["c"]=arr(c);a["width"]=width;a["height"]=2*z;a["thickness"]=thick;
        a["transverse"]=arr(r.col(0));a["normal"]=arr(r.col(1));b.meta["openings"].append(a);
    }
};
inline void cabin(World &b,double x=140,double z=140,double start=0,double y=465){
    double h=(y-start)/2,v=(y+start)/2;
    for(int e:{-1,1}){
        b.box(V((x+3)*e,v,0),V(3,h,z+6),M::Identity(),"wall");
        b.box(V(0,v,(z+3)*e),V(x,h,3),M::Identity(),"wall");
    }
    b.box(V(0,y+3,0),V(x+6,3,z+6),M::Identity(),"end");
    b.meta["wall_half"]=arr(W(x,z));b.meta["back"]=y;
}
struct Route {
    W v[3];
    double k[2],h[2];
    explicit Route(Source &s){
        double t=s.u(0,2*pi),e=s.sign(),a=t+e*s.u(.72,2.85),b=a+s.sign()*s.u(.85,2.95);
        v[0]=unit2(t)*s.u(.24,.50); v[1]=unit2(a)*s.u(.15,.39);v[2]=unit2(b)*s.u(.10,.40);
        k[0]=s.u(70,133); k[1]=s.u(192,266); h[0]=s.u(19,43); h[1]=s.u(20,39);
    }
    W operator()(double y)const{
        double u=std::max(0.,y+30);
        W p=u*v[0];
        for(int i=0;i<2;i++){
            auto ramp=[&](double x){return h[i]*std::log1p(std::exp((x-k[i])/h[i]));};
            p+=(v[i+1]-v[i])*(ramp(u)-ramp(0));
        }
        return p;
    }
};
// Feasibility witness generated independently from the policy. The
// simulator reads ONLY world geometry, never this list, for test runs.
inline bool trace(const Model &m,const Route &r,vector<Node> &traj){
    traj.clear();traj.push_back(m.node());
    for(double s=m.step;s<=m.feedCap;s+=m.step){
        Chain k(m,s); if(!k.curve(r))return false;
        Node x=m.node(k.q,s);
        if(m.edge(traj.back(),x)!=OK)return false;
        traj.push_back(x);
        if(x.st.tip.p.y()>=m.goal)return true;
    }
    return false;
}
inline W midTrack(const vector<Node> &traj,double y){
    W lo=W::Constant(inf),hi=-lo;
    for(auto &x:traj)for(int j=0;j<5;j++){
        auto &a=x.st.p[j],&b=x.st.p[j+1];
        if(a.y()<=y&&b.y()>=y){
            W c=side(a+(b-a)*((y-a.y())/(b.y()-a.y())));
            lo=lo.cwiseMin(c);hi=hi.cwiseMax(c);
        }
    }
    if(lo.x()==inf)throw std::runtime_error("station outside track");
    return .5*(lo+hi);
}
struct Cert {
    bool ok=true;
    double low=inf,sample=inf;
    int tests=0;
    JsonV json()const{JsonV v;v["ok"]=ok;v["lower"]=low;v["min_sample"]=sample;v["evaluations"]=tests;return v;}
};
inline Cert verify(const Model &m,const World &w,const vector<Node> &path,double margin){
    Cert d;
    if(path.empty()||path.back().st.tip.p.y()<m.goal||m.check(path.front())!=OK||path.front().s!=0||path.front().q.norm()>0){
        d.ok=false;return d;
    }
    for(size_t i=1;i<path.size();i++){
        if(m.edge(path[i-1],path[i])!=OK){d.ok=false;break;}
        auto v=sweep(m,w,path[i-1],path[i],margin,5e-3,false);
        d.low=std::min(d.low,v.lower+margin);d.sample=std::min(d.sample,v.min_sample+margin);d.tests+=v.eval;
        if(!v.pass){d.ok=false;break;}
    }
    return d;
}
struct Family {
    vector<Node> traj;
    vector<Gate> g;
    double wx,wz,back;
    vector<int> order;
    int tries=0;
    JsonV stats;
    // A full six-layer certificate at the narrowest width implies
    // feasibility for any strictly nested subset / enlargement.
    World frames(int n,double w)const{
        World b;
        cabin(b,wx,wz,0,back);
        for(int i=0;i<n;i++)g.at(order.at(i)).put(b,w);
        return b;
    }
    bool make(const Model &m,Source &r){
        for(tries=1;tries<=2000;tries++){
            Route route(r);
            if(!trace(m,route,traj))continue;
            wx=r.u(124,155);wz=r.u(124,155);back=r.u(435,485);
            g.clear(); order={0,5,2,3,1,4};
            // Random nested sets keep the station distribution balanced.
            for(int j=5;j>0;j--)std::swap(order[j],order[int(r.u(0,j+1))]);
            bool outside=false;
            for(int i=0;i<6;i++){
                double y=64+39.6*i+r.u(-6.5,6.5);
                auto a=midTrack(traj,y);
                if(peak(a)>72)outside=true;
                V c=up3(a+r.u(0.,1.15)*unit2(r.u(0,2*pi)),y);
                g.push_back({c,r.u(0,2*pi),r.u(2.5,6.5),r.u(1,1.46)});
            }
            if(outside)continue;
            auto d=verify(m,frames(6,70),traj,.4);
            if(!d.ok)continue;
            stats=d.json();
            for(int i=0;i<3;i++)stats["velocity"].append(arr(route.v[i]));
            stats["order"]=arr(order);stats["attempts"]=tries;
            return true;
        }
        return false;
    }
};
inline JsonV trajectory(const vector<Node> &p){
    JsonV v;
    for(auto &x:p){JsonV r;r["feed"]=x.s;r["q"]=arr(x.q);v.append(r);}
    return v;
}
inline vector<Node> parseTrack(const Model &m,const JsonV &v){
    vector<Node> w;for(auto &x:v)w.push_back(m.node(readVec<10>(x["q"]),x["feed"].asDouble()));return w;
}
inline JsonV controls(const Model &m,const string &name){
    World b;cabin(b);
    if(name=="free"){}
    else if(name=="sealed")b.box(V(0,123,0),V(160,3,160),M::Identity(),"plug");
    else if(name=="edge")Gate{V(0,148,0),0,4,1}.put(b,60);
    else if(name=="small")Gate{V(0,120,0),0,4,1}.put(b,58);
    else if(name=="straight")for(int j=0;j<6;j++)Gate{V(0,60+40*j,0),j*.57,5,1.}.put(b,70);
    else if(name=="mislead"){
        // Two passages: a narrow dead-end sightline in the middle and
        // a larger opening to the side.
        b.box(V(-90,111,0),V(77,3,200));
        b.box(V(17,111,0),V(6,3,200));
        b.box(V(148,111,0),V(43,3,200));
        for(int e:{-1,1})b.box(V(0,111,e*100),V(13,3,87));
        Gate{V(53,230,0),0,4,1}.put(b,91);
    }else throw std::runtime_error("bad control");
    if(b.gap(m.node()).d<=0)throw std::runtime_error("initial collision");
    return b.json();
}
} // namespace bench
#include "duct.hpp"
namespace bench {
inline JsonV create(const Model &m,const JsonV &job){
    int seed=job["seed"].asInt();string type=job["type"].asString();
    Source r(seed);
    if(type=="duct")return makeDuct(m,job,r);
    JsonV out;
    if(type=="matrix"){
        Family f;
        if(!f.make(m,r))throw std::runtime_error("could not construct a certified family");
        out["witness"]=trajectory(f.traj);out["cert"]=f.stats;
        for(auto &n:job["counts"])for(auto &w:job["widths"]){
            if(n.asInt()>6||n.asInt()<0||w.asDouble()<70)throw std::runtime_error("extrapolated uncertified matrix");
            auto b=f.frames(n.asInt(),w.asDouble());
            b.meta["n"]=n;b.meta["width"]=w;
            out["scenes"].append(b.json());
        }
    }else{
        out["scenes"].append(controls(m,type));
    }
    out["type"]=type;out["seed"]=seed;return out;
}
} // namespace bench
