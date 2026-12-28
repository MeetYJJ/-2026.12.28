#include "world.hpp"
#include "observed.hpp"
#include "io.hpp"
namespace bench {
// Postmortem only. Neither the contact sample nor the line-of-sight
// classifier is part of the action interface.
inline Node poseOf(const Model &m,const JsonV &v){return m.node(readVec<10>(v["q"]),v["feed"].asDouble());}
inline V patch(const Object &o,const Capsule &link){
    V d=link.b-link.a;
    auto dist=[&](double t){V k=link.a+t*d;return o.distance(k,k);};
    double l=0,r=1;
    for(int i=0;i<95;i++){
        double u=(2*l+r)/3,v=(l+2*r)/3;
        if(dist(u)<dist(v))r=v;else l=u;
    }
    V p=link.a+.5*(l+r)*d;
    if(o.radius>0){
        V dir=o.h-o.c;
        V c=o.c+dir*sat((p-o.c).dot(dir)/std::max(1e-13,dir.squaredNorm()));
        return c+o.radius*(p-c).normalized();
    }
    V u=o.r.transpose()*(p-o.c);
    return o.c+o.r*u.cwiseMax(-o.h).cwiseMin(o.h);
}
inline JsonV impact(const JsonV &task,Model &m){
    auto world=World::parse(task["scene"]);
    auto &v=task["steps"];
    auto &mvs=v[v.size()-1]["execution"];
    auto &hit=mvs[mvs.size()-1];
    int k=hit["obj"].asInt(),l=hit["link"].asInt();
    auto &o=world.geom.at(k);
    Node stop=poseOf(m,hit["stop"]);
    auto &line=stop.st.body.at(l);
    V point=patch(o,line);
    double clearance=std::sqrt(ptSegment(point,line.a,line.b))-m.arm.r;
    if(std::abs(clearance-world.gap(stop).d)>.002||clearance>.002)throw std::runtime_error("impact not localized");
    JsonV out;
    out["point"]=arr(point);out["obj"]=k;out["tag"]=o.tag;out["link"]=l;out["residual"]=clearance;
    int inFrame=0,seen=0,first=-1,last=-1,valid=0;
    double raw=inf,nearestPixel=inf,gap=inf;
    Cloud known(m);
    for(int i=0;i<int(v.size());i++){
        Node x=poseOf(m,v[i]["state"]);
        auto &cam=x.st.cam;auto depth=world.sense(m.cam,x.st);
        V delta=point-cam.p;
        double dist=delta.norm();
        V ray=delta/dist,d=cam.R.transpose()*ray;
        bool possible=d.y()>0&&std::abs(d.x())<=d.y()*m.cam.tx&&std::abs(d.z())<=d.y()*m.cam.tz&&dist<m.cam.far;
        if(possible){
            inFrame++;
            double t=inf;
            for(auto &obj:world.geom)t=std::min(t,obj.ray(cam.p,ray));
            for(int j=0;j<4;j++){
                auto &b=x.st.body[j];
                if(segment2(cam.p,point,b.a,b.b)<b.r*b.r)t=0;
            }
            if(t>=dist-1e-4){
                seen++;if(first<0)first=i;last=i;
                double u=(1+d.x()/d.y()/m.cam.tx)*m.cam.w/2-.5;
                double v=(1-d.z()/d.y()/m.cam.tz)*m.cam.h/2-.5;
                nearestPixel=std::min(nearestPixel,std::hypot(u-std::round(u),v-std::round(v)));
            }
        }
        for(size_t j=0;j<depth.size();j++)if(depth[j]>0){
            V p=cam.p+depth[j]*(cam.R*m.cam.rays[j]);
            known.add(p);valid++;
            raw=std::min(raw,(p-point).squaredNorm());
            gap=std::min(gap,ptSegment(p,line.a,line.b));
        }
    }
    known.build();int id;
    out["frames"]=int(v.size());out["in_frame"]=inFrame;out["line_of_sight"]=seen;out["first_los"]=first;out["last_los"]=last;
    out["class"]=seen?"visible_between_samples":(inFrame?"occluded":"outside");
    out["nearest_pixel"]=nearestPixel;out["returns"]=valid;
    out["raw_patch_mm"]=std::sqrt(raw);out["retained_patch_mm"]=std::sqrt(known.near2(point,point,inf,id));
    out["raw_gap_mm"]=std::sqrt(gap)-m.arm.r;
    out["mapped_link_gap_mm"]=std::sqrt(known.near2(line.a,line.b,inf,id))-m.arm.r;
    out["mapped_body_gap_mm"]=known.gap(stop).d;
    return out;
}
}
int main(){
    using namespace bench;
    JsonV cfg=jsonFile("config/arm.json");
    return streamio::run([&](const JsonV &q){
        JsonV c=cfg;if(q.isMember("override"))merge(c,q["override"]);
        Model m(c);return impact(q,m);
    });
}
