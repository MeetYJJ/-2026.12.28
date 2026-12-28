#pragma once
// Simulator and evaluator only. Neither this header nor Scene is needed
// to compile the policy, candidate ranking or local planner.
#include "map.hpp"

namespace nbv::hidden {
struct Solid {
    V c,h;
    M rot;
    double hole=0;
    V hc=V::Zero();
    explicit Solid(const JsonV &b):c(readVec<3>(b["c"])),h(readVec<3>(b["h"])),
        rot(ry(b.get("turn",0).asDouble()*deg)),hole(b.get("hole",0).asDouble()){
        if(h.minCoeff()<=0)throw std::runtime_error("invalid solid");
        if(hole){
            hc=readVec<3>(b["hole_c"])-c;
            if(hole<0||b.get("turn",0).asDouble()!=0||std::abs(hc.x())+hole>=h.x()||
                std::abs(hc.z())+hole>=h.z())throw std::runtime_error("invalid bore");
        }
    }
    // Box interval minus a through-bore parallel to Y.
    double ray(const V &origin,const V &dir)const{
        V o=rot.transpose()*(origin-c),d=rot.transpose()*dir;
        double l=0,r=inf;
        for(int k=0;k<3;k++){
            if(std::abs(d[k])<1e-12){if(std::abs(o[k])>h[k])return inf;continue;}
            double u=(-h[k]-o[k])/d[k],v=(h[k]-o[k])/d[k];
            if(u>v)std::swap(u,v);
            l=std::max(l,u);r=std::min(r,v);
            if(l>r)return inf;
        }
        if(hole<=0)return l;
        V p=o+l*d-hc;
        double C=p.x()*p.x()+p.z()*p.z()-hole*hole;
        if(C>=0)return l;
        double A=d.x()*d.x()+d.z()*d.z(),B=p.x()*d.x()+p.z()*d.z();
        if(A<1e-18)return inf;
        double exit=l+(-B+std::sqrt(B*B-A*C))/A;
        return exit<=r ? exit : inf;
    }
    bool voxel(const V &x,double w)const{
        // SAT for a Y-rotated box and an axis-aligned cube.
        V d=x-c;
        double s=std::abs(rot(0,0)),t=std::abs(rot(0,2));
        if(std::abs(d.y())>h.y()+w||std::abs(d.x())>w+s*h.x()+t*h.z()||
            std::abs(d.z())>w+t*h.x()+s*h.z())return false;
        V p=rot.transpose()*d;
        if(std::abs(p.x())>h.x()+(s+t)*w||std::abs(p.z())>h.z()+(s+t)*w)return false;
        if(hole<=0)return true;
        return std::hypot(std::abs(p.x()-hc.x())+w,std::abs(p.z()-hc.z())+w)>=hole;
    }
    double pointDistance(const V &p)const{
        double d=pointBox2(p,h);
        if(hole>0){
            double z=std::max(0.,hole-std::hypot(p.x()-hc.x(),p.z()-hc.z()));
            d+=z*z;
        }
        return std::sqrt(d);
    }
    bool intersects(const Capsule &b)const{
        V a=rot.transpose()*(b.a-c),z=rot.transpose()*(b.b-c);
        if((a.cwiseMin(z).array()>h.array()+b.r).any()||
           (a.cwiseMax(z).array()<-h.array()-b.r).any())return false;
        if(segmentBox2(a,z,h)>b.r*b.r)return false;
        if(hole<=0)return true;
        // Distance to a closed set is 1-Lipschitz. Exceptionally close
        // tangencies are resolved conservatively within 1e-5 mm.
        auto test=[&](auto &&self,const V &x,const V &y,double radius)->bool{
            V m=.5*(x+y);
            double d=pointDistance(m)-b.r;
            if(d>radius)return false;
            if(d<=0||radius<1e-5)return true;
            return self(self,x,m,radius*.5)||self(self,m,y,radius*.5);
        };
        return test(test,a,z,.5*(z-a).norm());
    }
};
struct Hit {
    int solid=-1,part=-1,edge=-1;
    double u=-1;
    string why="ok";
    bool ok()const{return why=="ok";}
    JsonV json()const{
        JsonV x;x["solid"]=solid;x["part"]=part;x["edge"]=edge;x["u"]=u;x["why"]=why;return x;
    }
};
struct Scene {
    vector<Solid> items;
    explicit Scene(const JsonV &boxes){for(auto &b:boxes)items.emplace_back(b);}
    Hit check(const State &s)const{
        for(size_t j=0;j<items.size();j++)for(int i=0;i<6;i++)
            if(items[j].intersects(s.body[i]))return {int(j),i,-1,-1,"collision"};
        return {};
    }
    double range(const V &o,const V &d)const{
        double hit=inf;for(auto &x:items)hit=std::min(hit,x.ray(o,d));
        return hit;
    }
    bool occupiedCell(const V &p,double half)const{
        for(auto &x:items)if(x.voxel(p,half))return true;
        return false;
    }
    Hit monitor(const Arm &a,Q start,const vector<Q> &path,double step)const{
        if(step<=0)throw std::runtime_error("bad monitoring resolution");
        for(size_t j=0;j<path.size();j++){
            Q d=path[j]-start;
            int n=a.subdivisions(d,step);
            for(int i=1;i<=n;i++){
                double u=double(i)/n;
                Q q=start+u*d;
                State s=a.fk(q);
                auto c=a.check(q,s);Hit h=check(s);
                if(!c.ok()&&h.ok()){h.why="mechanical_"+c.reason;h.part=c.part;}
                if(!h.ok()){h.u=u;h.edge=j;return h;}
            }
            start=path[j];
        }
        return {};
    }
};
struct Depth {
    vector<double> z,ideal;
};
inline Depth sense(const Scene &scene,const Camera &cam,const State &s,uint64_t seed){
    Rng rng(seed);Depth out;
    vector<int> shadow;
    // Exclude the mounting sphere touching the lens. Mask the arm itself.
    for(int i=0;i<5;i++){
        auto &b=s.body[i];
        if(std::max((b.a-s.cam.p).dot(s.cam.front()),(b.b-s.cam.p).dot(s.cam.front()))+b.r>0)
            shadow.push_back(i);
    }
    for(auto &v:cam.rays){
        V d=s.cam.R*v;
        double z=scene.range(s.cam.p,d);
        if(z>cam.far||z<cam.near||(cam.drop>0&&rng.uniform()<cam.drop))z=0;
        for(int i:shadow)if(z>0){
            auto &b=s.body[i];
            if(segment2(s.cam.p,s.cam.p+z*d,b.a,b.b)<=b.r*b.r)z=0;
        }
        out.ideal.push_back(z);
        if(cam.noise>0&&z>0)z+=cam.noise*rng.gaussian();
        out.z.push_back((z>=cam.near&&z<=cam.far)?z:0);
    }
    return out;
}
struct Audit {
    int labels=0,wrong=0,unsupported=0;
    vector<int> added;
    JsonV json()const{
        JsonV j;j["labels"]=labels;j["wrong"]=wrong;j["unsupported"]=unsupported;
        j["gain"]=int(added.size());return j;
    }
};
// K contains unique, correctly classified ROI cells supported by a true
// unoccluded ray. Never consulted by online logic.
struct Evaluator {
    const Map &m;
    const Scene &scene;
    vector<uint8_t> seen,truth,support;
    int count=0;
    Evaluator(const Map &map,const Scene &world):m(map),scene(world),seen(m.g.size),
        truth(m.g.size),support(m.g.size){}
    Audit assess(const Frame &f,const Frame *clean=nullptr,bool commit=false,bool checkAll=true){
        Audit a;
        if(clean){
            for(int k:clean->cleared)support[k]=freecell;
            for(int k:clean->hit)support[k]=occupied;
        }
        auto test=[&](int k,int kind){
            if(!checkAll&&!m.isROI[k])return;
            a.labels++;
            if(!truth[k])truth[k]=scene.occupiedCell(m.g.center(k),m.g.h*.5)?occupied:freecell;
            if(truth[k]!=kind){a.wrong++;return;}
            if(clean&&support[k]!=kind){a.unsupported++;return;}
            if(m.isROI[k]&&!seen[k]){
                a.added.push_back(k);if(commit){seen[k]=1;count++;}
            }
        };
        for(int k:f.cleared)test(k,freecell);
        for(int k:f.hit)test(k,occupied);
        if(clean){
            for(int k:clean->cleared)support[k]=0;
            for(int k:clean->hit)support[k]=0;
        }
        return a;
    }
};
} // namespace nbv::hidden
