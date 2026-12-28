#pragma once
#include "model.hpp"
namespace snake {
// Arc of already accepted tip positions. Direction proposals specify a
// transverse position at the next feed. The redundant shape controller is
// shared; no proposal has access to the actual environment.
struct Track {
    vector<V> path;
    W at(double y)const{
        if(y<=path.front().y())return side(path.front());
        if(y>=path.back().y())return side(path.back());
        auto u=std::lower_bound(path.begin(),path.end(),y,[](const V &p,double u){return p.y()<u;});
        auto &l=*(u-1);
        return side(l)+(side(*u)-side(l))*sat((y-l.y())/(u->y()-l.y()));
    }
    void put(const V &x){
        while(!path.empty()&&path.back().y()>=x.y()-1e-6)path.pop_back();
        path.push_back(x);
    }
};
// Build a 5-link insertion shape with 4 intersections of previous
// centerline and spheres and one transverse tip command. Exact inverse of
// the intrinsic Rz(a) Rx(b) link convention, no independent roll.
struct Chain {
    V p;
    M rot;
    Q q;
    double length;
    int j=0;
    Chain(const Model &m,double feed):p(m.arm.base+feed*V::UnitY()),rot(M::Identity()),q(Q::Zero()),length(m.arm.L){}
    bool add(const W &u){
        W d=u-side(p);
        if(d.squaredNorm()>=length*length-1e-10)return false;
        V v=up3(d,std::sqrt(length*length-d.squaredNorm()));
        V a=rot.transpose()*v/length;
        q[2*j]=std::atan2(-a.x(),a.y());
        q[2*j+1]=std::asin(sat(a.z(),-1,1));
        rot=rot*rz(q[2*j])*rx(q[2*j+1]);
        p+=v;j++;
        return true;
    }
    template<class F> bool curve(F position,int n=5){
        while(j<n){
            double l=p.y(),r=l+length,y=r;
            W u;
            // Fixed point first, safe fallback to a bracket.
            for(int i=0;i<7;i++){
                u=position(y);
                double v=p.y()+std::sqrt(std::max(0.,length*length-(u-side(p)).squaredNorm()));
                if(std::abs(y-v)<1e-6){y=v;break;}
                y=v;
            }
            double z=(up3(position(y),y)-p).norm()-length;
            if(std::abs(z)>1e-5){
                if((position(l)-side(p)).norm()>=length)return false;
                for(int i=0;i<27;i++){
                    y=(l+r)*.5;
                    if((up3(position(y),y)-p).squaredNorm()<length*length)l=y;else r=y;
                }
            }
            if(!add(position(y)))return false;
        }
        return true;
    }
};
inline Chain follow(const Model &m,const Track &t,double s){
    Chain c(m,s);
    if(!c.curve([&](double y){return t.at(y);},4))c.j=-1;
    return c;
}
inline Reason forward(const Model &m,const Node &a,const Chain &base,const W &tip,double s,Node &b){
    Chain c=base;
    if(c.j!=4||!c.add(tip)||m.stop(c.q)!=OK)return ANGLE;
    if(edgeTurn(c.q-a.q)>m.turn+1e-9||(c.q-a.q).norm()>m.move+1e-9)return CHANGE;
    b=m.node(c.q,s);
    if(b.st.tip.p.y()<=a.st.tip.p.y()+1e-6&&s>a.s+.01)return REAR;
    return m.edge(a,b);
}
} // namespace snake
