#pragma once
#include "choice.hpp"
// No access to the simulator or the first-hit geometry. The predictor accepts
// a point on a surface ONLY as evidence against an asserted free convex set.
namespace snake {
struct Censor:GateVision {
    using GateVision::GateVision;
    struct Point {V p;int tick,pixel;};
    mutable vector<Point> hits;
    void remember(const Request &r)const{
        const auto &c=r.a.st.cam;
        for(int i=0;i<int(r.mem.z.size());i++){
            double d=r.mem.z[i];
            if(d<=0.)continue;
            V p=c.p+d*(c.R*r.m.cam.rays[i]);
            if(p.y()>=aperture::front&&p.y()<=aperture::limit)hits.push_back({p,r.tick,i});
        }
    }
    double gap(const W& p,int k)const{
        const auto &n=aperture::lattice().n;
        double g=1.e9;
        for(int j=0;j<aperture::count;j++){
            g=std::min(g,map.measured[k][j]-std::max(n[j].dot(p),n[j+1].dot(p)));
            if(g<=1.e-6)break;
        }
        return g;
    }
    bool conflicts(JsonV &r,const W& d)const{
        int surface=0,disk=0;
        for(const auto &h:hits){
            W p=side(h.p);
            if((p-d).norm()-aperture::radius(d)<-1.e-6)disk++;
            for(int k=0;k<aperture::parts;k++){
                double a=aperture::front+aperture::delta*k;
                if(h.p.y()<a||h.p.y()>a+aperture::delta)continue;
                double g=gap(p,k);
                if(g>1.e-6){
                    if(!surface){
                        r["witness"]=arr(h.p);r["frame"]=h.tick;r["pixel"]=h.pixel;
                        r["slab"]=k;r["margin"]=g;
                    }
                    surface++;break;
                }
            }
        }
        r["hits"]=int(hits.size());r["surface"]=surface;r["disk"]=disk;
        if(disk>surface)throw std::runtime_error("surface contradiction bound");
        return surface>0;
    }
    void decide(Bank &v)const{
        bool active=law.get("consistency",false).asBool()&&!committed;
        if(active)remember(v.r);
        GateVision::decide(v);
        if(!active||!v.extra.get("gate_ok",false).asBool())return;
        W d(v.extra["certified_d"][0].asDouble(),v.extra["certified_d"][1].asDouble());
        JsonV test;
        bool contradiction=conflicts(test,d);
        test["former"]=v.chosen;
        test["stopped"]=contradiction&&v.chosen>=0;
        v.extra["consistency"]=test;
        if(contradiction&&v.chosen>=0){
            v.chosen=-1;v.error="stuck";v.extra["stop"]="convexity_contradiction";
            v.path.clear();
        }
    }
};
} // namespace snake

