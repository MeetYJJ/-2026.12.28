#pragma once
#include "policy.hpp"
// HG01. Every witness is one measured ray crossing an entire slab.
// Only a prospective query is allowed to consider not-yet-observed rays.
namespace snake {
namespace aperture {
constexpr int count=144, parts=6;
constexpr double front=6., delta=5., limit=front+delta*parts, empty=-1e6;
using Row=std::array<double,count>;
using Mat=std::array<Row,parts>;
inline double radius(const W& d){return 30.02+.11*d.norm();}
inline W normal(int j){return unit2(2*pi*j/count);}
struct Offset {
    W d=W::Zero();
    double worst=empty;
};
struct Samples {
    std::array<W,count+1> n;
    Row midX,midZ;
    vector<W> grid;
    Samples(){
        for(int j=0;j<=count;j++){
            n[j]=normal(j%count);
            if(j){
                W a=n[j-1]+n[j];
                midX[j-1]=a.x();midZ[j-1]=a.y();
            }
        }
        for(int i=0;i<=28;i++)for(int j=0;j<(i?72:1);j++)grid.push_back(.5*i*unit2(2*pi*j/72));
    }
};
inline const Samples& lattice(){
    static Samples s;
    return s;
}
struct Support {
    Mat measured;
    std::array<std::array<int,count>,parts> witness;
    int returns=0,updated=0;
    Support(){for(auto &v:measured)v.fill(empty);for(auto &w:witness)w.fill(-1);}
    static double bound(const W& o,const W& g,double d1,double d2,int j){
        const auto &n=lattice().n;
        W x=o+d1*g,y=o+d2*g;
        return std::min({x.dot(n[j]),x.dot(n[j+1]),y.dot(n[j]),y.dot(n[j+1])});
    }
    // Retain the source with greatest central slope, then evaluate all
    // four endpoint products for that actual source. This can only lower
    // the exhaustive bound. No interpolation or missing-depth fill.
    void observe(const Request &r){
        const auto &x=r.a.st.cam;const auto &z=r.mem.z;
        if(x.p.y()>=front||r.tick!=updated++)throw std::runtime_error("slab chronology");
        const auto &samples=lattice();const auto &mx=samples.midX,&mz=samples.midZ;
        Mat win;
        for(auto &row:win)row.fill(empty);
        std::array<std::array<int,count>,parts> loc;
        for(auto &row:loc)row.fill(-1);
        vector<W> slopes(z.size());
        for(int i=0;i<int(z.size());i++){
            if(z[i]<=0)continue;
            V q=x.R*r.m.cam.rays[i];
            double at=x.p.y()+z[i]*q.y();
            if(q.y()<1.e-8||at<=front+delta+1e-7)continue;
            int k=std::min(parts,int(std::floor((at-1.e-7-front)/delta)))-1;
            if(k<0)continue;
            W w=side(q)/q.y();
            slopes[i]=w;returns++;
            auto &d=win[k];auto &src=loc[k];
            for(int j=0;j<count;j++){
                double slope=mx[j]*w.x()+mz[j]*w.y();
                if(slope>d[j]){src[j]=i;d[j]=slope;}
            }
        }
        W o=side(x.p);
        for(int k=parts-1;k>=0;k--)for(int j=0;j<count;j++){
            if(k+1<parts&&win[k+1][j]>win[k][j]){
                win[k][j]=win[k+1][j];loc[k][j]=loc[k+1][j];
            }
            int i=loc[k][j];if(i<0)continue;
            double y=front+k*delta-x.p.y(),h=bound(o,slopes[i],y,y+delta,j);
            if(h>measured[k][j]){
                measured[k][j]=h;witness[k][j]=r.tick*int(z.size())+i;
            }
        }
    }
    Row lower()const{
        Row res=measured[0];
        for(int k=1;k<parts;k++)for(int j=0;j<count;j++)
            res[j]=std::min(res[j],measured[k][j]);
        return res;
    }
    static Row need(const W& d){
        Row a;const auto &n=lattice().n;
        double h=radius(d);
        for(int j=0;j<count;j++)a[j]=std::max(n[j].dot(d),n[j+1].dot(d))+h;
        return a;
    }
    static Offset certify(const Row &h){
        const auto &n=lattice().n;
        Offset b;b.worst=-1e9;
        for(auto &p:lattice().grid){
            double worst=1e9,rad=radius(p);
            for(int j=0;j<count;j++){
                double g=h[j]-std::max(n[j].dot(p),n[j+1].dot(p))-rad;
                if(g<worst)worst=g;
                if(worst<=b.worst)break;
            }
            if(worst>b.worst){b.worst=worst;b.d=p;}
        }
        return b;
    }
    // Collapsing the visible part of the aperture to an outer support
    // at pixel corners is optimistic. Never write this into measured.
    double value(const Request &r,const Pose &x,const Row &h,const Row &a)const{
        const Camera &c=r.m.cam;
        const auto &n=lattice().n;
        std::array<W,4> slope;
        int u=0;
        for(int i:{0,c.w-1,c.w*(c.h-1),c.w*c.h-1}){
            V v=x.R*c.rays[i];
            if(v.y()<=1.e-8)return -1e8;
            slope[u++]=side(v)/v.y();
        }
        double score=0.;
        W o=side(x.p);
        for(int j=0;j<count;j++){
            if(h[j]>=a[j])continue;
            W mid=n[j]+n[j+1];
            int k=0;
            for(int i=1;i<4;i++)if(mid.dot(slope[i])>mid.dot(slope[k]))k=i;
            double clear=1e9;
            for(int s=0;s<parts;s++){
                double y=front+s*delta-x.p.y();
                double optimistic=bound(o,slope[k],y,y+delta,j);
                clear=std::min(clear,std::max(measured[s][j],optimistic));
            }
            score+=std::min(45.,a[j]-h[j])-std::min(45.,std::max(0.,a[j]-clear));
        }
        return score;
    }
    JsonV proof()const{
        JsonV out;
        for(int k=0;k<parts;k++)for(int j=0;j<count;j++){
            out["support"].append(measured[k][j]);out["source"].append(witness[k][j]);
        }
        return out;
    }
};
inline Offset estimated(const Memory &m,int &num){
    vector<W> points;
    for(const V &p:m.cloud.points)if(p.y()>front-1.e-6&&p.y()<limit+1.e-6&&side(p).squaredNorm()<50*50)
        points.push_back(side(p));
    num=int(points.size());
    Offset estimate;
    for(const W &p:lattice().grid){
        double dist2=2500,rad=radius(p)+1.3;
        for(auto &q:points){
            dist2=std::min(dist2,(q-p).squaredNorm());
            if(estimate.worst+rad>=0.&&dist2<=(estimate.worst+rad)*(estimate.worst+rad))break;
        }
        double g=std::sqrt(dist2)-rad;
        if(g>estimate.worst){estimate.worst=g;estimate.d=p;}
        if(g>=0.)return estimate;
    }
    return estimate;
}
// The last two sections turn the same way to place the optical center.
// For a fixed insertion, the first two turn in opposite directions.
inline Q motion(const W &d,bool probe){
    Q q=Q::Zero();
    double mag=d.norm();
    if(mag<1.e-10)return q;
    if((!probe&&mag>14.0001)||(probe&&mag>51.))throw std::runtime_error("radius limit");
    double lo=0.,hi=probe?.26:.176;
    double goal=probe?mag:mag/.91;
    auto f=[&](double u){
        return probe?88.*(1.-std::cos(2*u))/u+30.*std::sin(2*u):176.*(1.-std::cos(u))/u;
    };
    if(f(hi)<goal)throw std::runtime_error("lateral reach");
    for(int i=0;i<50;i++){
        double a=.5*(lo+hi);
        if(f(a)<goal)lo=a;else hi=a;
    }
    int i=probe?6:0;
    W ang=.5*(lo+hi)*W(-d.x(),d.y())/mag;
    q.segment<2>(i)=ang;
    q.segment<2>(i+2)=(probe?1.:-1.)*ang;
    return q;
}
} // namespace aperture
} // namespace snake

