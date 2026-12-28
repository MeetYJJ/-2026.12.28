#pragma once
#include "model.hpp"
// The planner has no include of this file. Only make-scene, integration,
// offline diagnostics and tests may see this namespace.
namespace bench {
using namespace snake;
struct Object {
    V c,h;
    M r;
    double radius=0; // >0 means a capsule, c,h are then its endpoints
    string tag;
    static Object box(const V &c,const V &h,const M &r=M::Identity(),string tag="panel"){
        if(h.minCoeff()<=0||(r.transpose()*r-M::Identity()).norm()>1e-8||r.determinant()<0)
            throw std::runtime_error("invalid oriented box");
        return {c,h,r,0,tag};
    }
    static Object rod(const V &a,const V &b,double radius,string tag="pipe"){
        if(radius<=0)throw std::runtime_error("invalid radius");
        return {a,b,M::Identity(),radius,tag};
    }
    JsonV json()const{
        JsonV v;
        v["c"]=arr(c);v["h"]=arr(h);v["radius"]=radius;v["tag"]=tag;
        for(int i=0;i<3;i++)v["r"].append(arr(r.col(i)));
        return v;
    }
    static Object parse(const JsonV &v){
        M r;for(int i=0;i<3;i++)r.col(i)=readVec<3>(v["r"][i]);
        V c=readVec<3>(v["c"]),h=readVec<3>(v["h"]);
        double d=v["radius"].asDouble();auto t=v["tag"].asString();
        return d>0?rod(c,h,d,t):box(c,h,r,t);
    }
    double distance(const V &a,const V &b)const{
        if(radius>0)return std::sqrt(segment2(a,b,c,h))-radius;
        return std::sqrt(segmentBox2(r.transpose()*(a-c),r.transpose()*(b-c),h));
    }
    double rayLocal(const V &o,const V &d,double top)const{
        double a=0,b=top;
        for(int j=0;j<3;j++){
            if(std::abs(d[j])<1e-14){if(std::abs(o[j])>h[j])return inf;}
            else{
                double z=1/d[j],u=(-h[j]-o[j])*z,v=(h[j]-o[j])*z;
                a=std::max(a,std::min(u,v)); b=std::min(b,std::max(u,v));
                if(b<a)return inf;
            }
        }
        return a;
    }
    double rayTube(const V &o,const V &d)const{
        V v=h-c,w=o-c;
        double l=v.norm(),r2=radius*radius;
        auto ball=[&](const V &a){
            double b=a.dot(d),cc=a.squaredNorm()-r2,k=b*b-cc;
            return cc<=0?0.:(k>=0&&b<=0?-b-std::sqrt(k):inf);
        };
        double k=std::min(ball(w),ball(o-h));
        if(l<1e-12)return k;
        v/=l;
        double p=d.dot(v),s=w.dot(v),aa=1-p*p,bb=w.dot(d)-p*s,cc=w.squaredNorm()-s*s-r2;
        if(cc<=0&&s>=0&&s<=l)return 0;
        double det=bb*bb-aa*cc;
        if(aa>1e-14&&det>=0){
            double t=(-bb-std::sqrt(det))/aa;
            if(t>=0&&s+t*p>=0&&s+t*p<=l)k=std::min(k,t);
        }
        return k;
    }
    double ray(const V &o,const V &d)const{
        return radius>0?rayTube(o,d):rayLocal(r.transpose()*(o-c),r.transpose()*d,inf);
    }
};
struct World{
    vector<Object> geom;
    JsonV meta;
    void box(const V &c,const V &h,const M &r=M::Identity(),string tag="panel"){geom.push_back(Object::box(c,h,r,tag));}
    void rod(const V &a,const V &b,double r,string tag="pipe"){geom.push_back(Object::rod(a,b,r,tag));}
    JsonV json()const{
        JsonV v=meta;v["geom"]=JsonV(Json::arrayValue);
        for(auto &o:geom)v["geom"].append(o.json());
        return v;
    }
    static World parse(JsonV v){
        World w;
        for(auto &b:v["geom"])w.geom.push_back(Object::parse(b));
        v.removeMember("geom");w.meta=v;return w;
    }
    WitnessPoint gap(const Node &x)const{
        WitnessPoint top;
        for(int section=4;section>=0;section--){
            const Arc &s=x.arc[section];
            for(int j=0;j<int(geom.size());j++){
                auto d=[&](const V &a,const V &b,double,int &id){
                    id=j;return geom[j].distance(a,b);
                };
                arcGap(s,x.st.p[section],x.st.p[section+1],section,x.st.body[section].r,top,d,s.sag());
            }
        }
        return top;
    }

    // Range along each unit ray, not axial depth. Negative = invalid;
    // a missing return does not create a spurious pseudo-wall at far.
    vector<double> sense(const Camera &cam,const State &st)const{
        const V p=st.cam.p;
        vector<double> z(cam.rays.size(),inf);
        for(auto &o:geom){
            if(o.radius>0){
                for(size_t k=0;k<z.size();k++)z[k]=std::min(z[k],o.rayTube(p,st.cam.R*cam.rays[k]));
            }else{
                V a=o.r.transpose()*(p-o.c); M r=o.r.transpose()*st.cam.R;
                for(size_t k=0;k<z.size();k++)z[k]=std::min(z[k],o.rayLocal(a,r*cam.rays[k],z[k]));
            }
        }
        for(double &d:z)if(d>cam.far||d<=cam.near)d=-1.;
        // The lens is tangent to the last capsule. Mask the preceding links.
        for(int j=0;j<4;j++){
            auto &b=st.body[j];
            if(std::max((b.a-p).dot(st.cam.front()),(b.b-p).dot(st.cam.front()))+b.r>0)
                for(size_t i=0;i<z.size();i++)if(z[i]>0&&segment2(p,p+z[i]*(st.cam.R*cam.rays[i]),b.a,b.b)<=b.r*b.r)z[i]=-1;
        }
        return z;
    }
};
} // namespace bench
