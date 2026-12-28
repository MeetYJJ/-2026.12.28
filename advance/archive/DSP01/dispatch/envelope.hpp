#pragma once
#include "../archive/TRN01/transit/section.hpp"
namespace snake {
namespace aperture {
struct Outer {
    double gap=1.e100;
    int points=0,index=-1;
    Outer(const Cloud &m) {
        vector<W> v;
        for(const V &p:m.points)if(p.y()>front+1.e-6&&p.y()<limit-1.e-6)v.push_back(side(p));
        points=int(v.size());if(!points)return;
        // Exact upper bound on extra disk margin across the same finite
        // lattice. Every observed 3D return in the slab excludes its own
        // transverse point at that depth, irrespective of voxel occupancy.
        gap=-1.e100;
        int id=-1;
        for(const W &d:lattice().grid){
            id++;
            const double r=radius(d),cut=r+gap,cut2=cut*cut;
            double q=1.e100;
            for(const W &p:v){
                q=std::min(q,(d-p).squaredNorm());
                if(cut>=0.&&q<=cut2)break;
            }
            double h=std::sqrt(q)-r;
            if(h>gap){gap=h;index=id;}
        }
    }
};
struct Dispatch {
    int first=-1;
    Offset saved;
    double lower=-2e6,upper=1.e100;
    bool decide(const JsonV &rule,Bank &b,const Offset &key,int k) {
        int t=b.r.tick;
        auto &m=b.extra["dispatch"];
        if(t>k)throw std::logic_error("dispatch time");
        if(key.worst+1e-9<lower)throw std::logic_error("decreasing support");
        lower=key.worst;
        bool positive=key.worst>1.e-6;
        if(first<0&&positive&&t>=6){first=t;saved=key;}
        m["first"]=first;
        if(first<0||t<6)return t==k;
        string law=rule["stop_when"].asString();
        if(law=="first")return true;
        if(law=="bound"){
            double ratio=rule["fraction"].asDouble();
            Outer z(b.r.mem.cloud);
            if(z.gap>upper+1.e-8)throw std::logic_error("increasing outer bound");
            upper=z.gap;
            m["size"]=z.points;m["grid"]=z.index;
            if(z.points){
                m["upper"]=z.gap;
                // The lower <= upper premise is specific to the assumed
                // convex opening. Record any contradiction on other inputs.
                if(z.gap+1e-6<lower)m["conflict"]=true;
                if(lower>=ratio*z.gap)return true;
            }
        }
        if(law=="late"&&t>=7)return true;
        if(law=="plus"&&t>first)return true;
        return t==k;
    }
};
} // aperture
} // snake
