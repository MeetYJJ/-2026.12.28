#pragma once
#include "world.hpp"
// Exact circular bore in a slab of thickness 2h, normal parallel to +Y.
// The walls seal the chamber; the extended slab is irrelevant behind those walls.
namespace bench {
struct Bore {
    V center;
    double radius,h;
    double point(const V &p)const{
        V v=p-center;
        return std::hypot(std::max(0.,std::abs(v.y())-h),std::max(0.,radius-side(v).norm()));
    }
    double distance(V a,V b)const{
        // Partition at the two faces and at radii R, rho_min, and
        // (R * det / |direction|^2)^(1/3). On each remaining interval
        // the derivative of squared distance is monotone.
        V dir=b-a; a-=center;
        W u=side(a),d=side(dir);
        double alpha=d.squaredNorm(),beta=u.dot(d),dd=dir.squaredNorm();
        if(dd<1.e-24)return point(b);
        const double tmin=(alpha>1.e-24?-beta/alpha:0.);
        const double det=std::pow(u[0]*d[1]-u[1]*d[0],2);
        double times[14]={0.,1.};int n=2;
        auto add=[&](double t){if(t>0&&t<1)times[n++]=t;};
        if(std::abs(dir.y())>1.e-14){add((h-a.y())/dir.y());add((-h-a.y())/dir.y());}
        if(alpha>1.e-24){
            add(tmin);
            auto cut=[&](double q){
                double d2=q*q-det/alpha;
                if(d2<0)return;
                double delta=std::sqrt(d2/alpha);add(tmin-delta);add(tmin+delta);
            };
            cut(radius);
            cut(std::cbrt(radius*det/dd));
        }
        std::sort(times,times+n);
        double best=inf;
        auto eval=[&](double t){
            double y=std::max(0.,std::abs(a.y()+t*dir.y())-h);
            double r=std::max(0.,radius-(u+t*d).norm());
            best=std::min(best,y*y+r*r);
        };
        for(int j=0;j<n;j++)eval(times[j]);
        for(int j=1;j<n&&best>0;j++){
            double l=times[j-1],r=times[j],mid=(l+r)/2;
            W x=u+mid*d;double y=a.y()+mid*dir.y();
            if(r-l<1.e-15||std::abs(y)<=h||x.squaredNorm()>=radius*radius)continue;
            double face=y>0?h:-h;
            auto der=[&](double t){
                W w=u+t*d;double v=w.norm();
                if(v<1.e-11)return (a.y()+t*dir.y()-face)*dir.y()-
                        radius*std::copysign(std::sqrt(alpha),mid-tmin);
                return (a.y()+t*dir.y()-face)*dir.y()+(v-radius)*(w.dot(d)/v);
            };
            if(der(l)>=0||der(r)<=0)continue;
            for(int it=0;it<50;it++){
                double t=(l+r)/2;
                if(der(t)>0)r=t;else l=t;
            }
            eval((l+r)/2);
        }
        return std::sqrt(best);
    }
    double ray(const V &p,const V &dir)const{
        V a=p-center;
        double enter=0,exit=inf;
        if(std::abs(dir.y())<1.e-14){
            if(std::abs(a.y())>h)return inf;
        }else{
            double q=(-h-a.y())/dir.y(),r=(h-a.y())/dir.y();
            enter=std::max(0.,std::min(q,r));exit=std::max(q,r);
            if(exit<enter)return inf;
        }
        W base=side(a+enter*dir),d=side(dir);
        double r2=radius*radius;
        if(base.squaredNorm()>=r2)return enter;
        double aa=d.squaredNorm();
        if(aa<1.e-25)return inf;
        double b=base.dot(d),c=base.squaredNorm()-r2;
        double root=std::sqrt(b*b-aa*c);
        double u=b>0?-c/(b+root):(root-b)/aa;
        return enter+u<=exit?enter+u:inf;
    }
};
struct Chamber {
    World walls;
    vector<Bore> bores;
    explicit Chamber(const JsonV &j){
        for(int sign:{-1,1}){
            walls.box(V(202*sign,400,0),V(2,400,154),M::Identity(),"side");
            walls.box(V(0,400,152*sign),V(200,400,2),M::Identity(),"topbottom");
        }
        walls.box(V(0,802,0),V(200,2,150),M::Identity(),"back");
        for(auto &x:j["bores"])bores.push_back({readVec<3>(x["center"]),x["diameter"].asDouble()*.5,x["thickness"].asDouble()*.5});
        if(bores.size()!=3)throw std::runtime_error("expected three slabs");
    }
    WitnessPoint gap(const Node &node) const{
        auto v=walls.gap(node);
        for(int k=0;k<int(bores.size());k++){
            auto &z=bores[k];
            for(int i=4;i>=0;i--){
                auto &b=node.st.body[i];
                double low=std::min(b.a.y(),b.b.y()),high=std::max(b.a.y(),b.b.y());
                if(std::max(low-z.center.y(),z.center.y()-high)-z.h-b.r>=v.d+1.e-8)continue;
                double gap=z.distance(b.a,b.b)-b.r;
                if(gap<v.d)v={gap,i,k+int(walls.geom.size())};
            }
        }
        return v;
    }
    vector<double> sense(const Camera &cam,const State &x)const{
        auto p=x.cam.p;
        vector<double> z;
        for(auto &d:cam.rays){
            V v=x.cam.R*d;
            double t=inf;
            for(auto &f:walls.geom)t=std::min(t,f.ray(p,v));
            for(auto &b:bores)t=std::min(t,b.ray(p,v));
            if(t>cam.far||t<=cam.near)t=-1.;
            for(int k=0;k<4&&t>0;k++){
                auto &c=x.body[k];
                if(std::max((c.a-p).dot(x.cam.front()),(c.b-p).dot(x.cam.front()))+c.r>0 &&
                   segment2(p,p+t*v,c.a,c.b)<=c.r*c.r)t=-1.;
            }
            z.push_back(t);
        }
        return z;
    }
};
} // namespace bench

