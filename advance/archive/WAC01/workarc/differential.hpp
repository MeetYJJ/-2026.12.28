#pragma once
#include "bank.hpp"
namespace snake {
// Angular derivative in world coordinates and displacement of the distal
// point of this segment, *not* rotation around its proximal point.
struct ArcColumn {
    V omega,tip;
    V at(const Node &a,int k,const V &x)const{
        return tip+omega.cross(x-a.st.p[1+k/2]);
    }
};
inline ArcColumn column(const Node &x,int k){
    int i=k/2;
    const auto &arc=x.arc[i];
    double q=x.q[k],t=arc.theta,u=t*t;
    double A1,B1,B,C;
    // A=sin(t)/t, B=(1-cos(t))/t^2, C=(t-sin(t))/t^3
    // A1=(dA/dt)/t and B1=(dB/dt)/t. Evaluate the analytic limits.
    if(u<.001){
        B=.5+u*(-1./24+u*(1./720-u/40320));
        C=1./6+u*(-1./120+u*(1./5040-u/362880));
        A1=-1./3+u*(1./30+u*(-1./840+u/45360));
        B1=-1./12+u*(1./180+u*(-1./6720+u/453600));
    }else{
        double A=std::sin(t)/t;
        B=2*std::pow(std::sin(.5*t),2)/u;
        C=(1-A)/u;A1=(std::cos(t)-A)/u;B1=(A-2*B)/u;
    }
    const V &d=x.st.axes[k]; // material z or x axis at entry
    V w=x.st.axes[2*i]*x.q[2*i]+x.st.axes[2*i+1]*x.q[2*i+1];
    V n=w.cross(arc.u),c=w.cross(d);
    return {d+B*c+C*w.cross(c),arc.length*(q*(A1*arc.u+B1*n)+B*d.cross(arc.u))};
}
inline J lens(const Node &a,double scale){
    J j;
    for(int k=0;k<10;k++){
        auto v=column(a,k);
        j.col(k).head<3>()=v.at(a,k,a.st.cam.p)/scale;
        j.col(k).tail<3>()=v.omega;
    }
    return j;
}
} // namespace snake

