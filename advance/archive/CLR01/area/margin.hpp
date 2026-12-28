#pragma once
#include "observed.hpp"
namespace snake {
// Lower bound on the clearance to stored returns. Restrict to [−inf,4].
// The centerline differs from its chord by <= L*theta/8 on a full arc
// and by this quantity times the square of the parameter interval length.
struct MeasuredSpace {
    const Cloud &cloud;
    double best=4.;
    int calls=0,link=-1,point=-1;
    void arc(const Arc &s,const V &a,const V &b,int j,double t,double length,double sag){
        ++calls;
        int k=-1;
        double bound=best+cloud.r+sag;
        if(bound<=0)return;
        double d=std::sqrt(cloud.near2(a,b,bound*bound,k));
        double lb=d-cloud.r-sag;
        if(k<0||lb>=best)return;
        if(sag<=.01){best=lb;point=k;link=j;return;}
        V mid=s.at(t+length*.5);
        arc(s,a,mid,j,t,.5*length,.25*sag);
        arc(s,mid,b,j,t+.5*length,.5*length,.25*sag);
    }
    double whole(const Node &x){
        for(int j=4;j>=0;j--)arc(x.arc[j],x.st.p[j],x.st.p[j+1],j,0.,1.,x.arc[j].sag());
        return best;
    }
    double tip(const Node &x){
        const V &p=x.st.tip.p;
        ++calls;
        double b=best+cloud.r;
        best=std::sqrt(cloud.near2(p,p,b*b,point))-cloud.r;
        return best;
    }
};
inline double reservePenalty(double c,const string &form,double price){
    double a=sat(c/4.);
    return price*(1.-(form=="linear"?a:a*a));
}
} // namespace snake

