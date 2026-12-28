#pragma once
#include "../archive/HG02/hull/support.hpp"
namespace snake {
namespace aperture {
// Store a single measured source pixel for both depth and angular endpoints
// of each layer sector. L=6 is the HG01 reference case.
template <int L> struct Sections {
    using Index=std::array<int,count>;
    static constexpr double dx=(limit-front)/L;
    std::array<Row,L> lower;
    std::array<Index,L> src;
    int step=0;
    Sections(){
        for(auto &x:lower)x.fill(empty);
        for(auto &x:src)x.fill(-1);
    }
    void add(const Request &r){
        const Pose &cam=r.a.st.cam;
        if(r.tick!=step++||cam.p.y()>=front)throw std::logic_error("stale section");
        const auto &d=r.mem.z;const auto &pre=lattice();
        const auto &x=pre.midX,&z=pre.midZ;
        std::array<Row,L> best;
        std::array<Index,L> pixel;
        for(auto &v:best)v.fill(empty);
        for(auto &v:pixel)v.fill(-1);
        vector<W> slope(d.size());
        for(int i=0;i<int(d.size());i++){
            if(d[i]<=0)continue;
            V q=cam.R*r.m.cam.rays[i];
            if(q.y()<=1.e-8)continue;
            double to=cam.p.y()+q.y()*d[i];
            int k=std::min(L,int(std::floor((to-1.e-7-front)/dx)))-1;
            if(k<0)continue;
            W v=side(q)/q.y();
            slope[i]=v;
            auto &b=best[k];auto &p=pixel[k];
            for(int j=0;j<count;j++){
                double t=x[j]*v.x()+z[j]*v.y();
                if(t>b[j]){b[j]=t;p[j]=i;}
            }
        }
        W o=side(cam.p);
        for(int l=L-1;l>=0;l--)for(int j=0;j<count;j++){
            if(l+1<L&&best[l+1][j]>best[l][j]){
                best[l][j]=best[l+1][j];pixel[l][j]=pixel[l+1][j];
            }
            int i=pixel[l][j];if(i<0)continue;
            double y=front+dx*l-cam.p.y(),a=Support::bound(o,slope[i],y,y+dx,j);
            if(a>lower[l][j]){lower[l][j]=a;src[l][j]=r.tick*int(d.size())+i;}
        }
    }
    Row row()const{
        Row res=lower[0];
        for(int k=1;k<L;k++)for(int j=0;j<count;j++)res[j]=std::min(res[j],lower[k][j]);
        return res;
    }
    JsonV details()const{
        JsonV rec;
        for(int k=0;k<L;k++)for(int j=0;j<count;j++){
            rec["support"].append(lower[k][j]);rec["source"].append(src[k][j]);
        }
        return rec;
    }
};
// The three straight distal arcs have common transverse position d/.91
// until handoff. This disk is not a certificate after handoff.
inline Offset untilTurn(const Row &h){
    Offset b;b.worst=-1.e9;
    const auto &n=lattice().n;
    for(const auto &d:lattice().grid){
        W t=d/.91;
        double worst=1.e9;
        for(int j=0;j<count;j++){
            worst=std::min(worst,h[j]-std::max(n[j].dot(t),n[j+1].dot(t))-30.02);
            if(worst<=b.worst)break;
        }
        if(worst>b.worst){b.d=d;b.worst=worst;}
    }
    return b;
}
} // aperture
} // snake

