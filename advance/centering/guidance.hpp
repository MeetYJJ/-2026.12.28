#pragma once
// NAV01. No hidden geometry or offline access. See docs/相机居中与推进的直接对照.md.
#include "policy.hpp"
namespace snake {
struct Guidance:Policy {
    using Policy::Policy;
    static W pointer(const Image &im,const V &guide){
        const auto &c=im.x.st.cam;
        const V t=c.R.transpose()*(guide-c.p);
        W b((im.w-1)*.5,(im.h-1)*.5);
        if(t.y()>1.e-10){
            b.x()=std::clamp(b.x()+.5*im.w*t.x()/t.y()/im.cam.tx,0.,double(im.w-1));
            b.y()=std::clamp(b.y()-.5*im.h*t.z()/t.y()/im.cam.tz,0.,double(im.h-1));
        }
        return b;
    }
    static Aim blob(const Image &im,W mark,double eta,string &mode){
        Aim b; mode="absent";
        if(im.sorted.empty())return b;
        auto w=im.w,h=im.h;
        const double deepest=im.sorted.back(),threshold=eta*deepest;
        vector<uint8_t> used(im.d.size(),0);
        vector<int> q;
        vector<double> values;
        q.reserve(w*h);values.reserve(w*h);
        double best=inf;size_t area=0;
        auto push=[&](int j){
            if(!used[j]&&im.d[j]>=threshold){q.push_back(j);used[j]=1;}
        };
        for(int k=0;k<w*h;k++){
            if(used[k]||im.d[k]<threshold)continue;
            q.clear();push(k);
            W u=W::Zero();
            for(size_t j=0;j<q.size();j++){
                const int l=q[j],x=l%w,y=l/w;
                u+=W(x,y);
                if(x>0)push(l-1);
                if(x<w-1)push(l+1);
                if(y>0)push(l-w);
                if(y<h-1)push(l+w);
            }
            if(q.size()<6)continue;
            u/=double(q.size());
            double dist=(u-mark).squaredNorm();
            if(dist>best||(dist==best&&q.size()<=area))continue;
            area=q.size();best=dist;
            values.clear();
            for(int j:q)values.push_back(im.d[j]);
            std::sort(values.begin(),values.end());
            b.depth=.5*(values[area/2]+values[(area-1)/2]);b.pixel=u;mode="centroid";
        }
        if(!area){
            for(int i=0;i<w*h;i++)if(im.d[i]==deepest){
                W u(i%w,i/w);
                double dist=(u-mark).squaredNorm();
                if(dist<best){best=dist;b.pixel=u;}
            }
            area=1;b.depth=deepest;mode="peak";
        }
        b.area=double(area)/(w*h);b.level=eta;
        V ray(im.cam.tx*((2*b.pixel.x()+1)/w-1),1.,im.cam.tz*(1-(2*b.pixel.y()+1)/h));
        b.target=im.x.st.cam.p+b.depth*(im.x.st.cam.R*ray);
        b.velocity=slope((b.target-im.x.st.tip.p).normalized());b.valid=true;
        return b;
    }
    static double angle(const Node &a,const V &goal){
        V d=goal-a.st.cam.p;
        double length=d.norm();
        if(length<1.e-9)return pi;
        return std::acos(std::clamp(d.dot(a.st.cam.front())/length,-1.,1.));
    }
    void decide(Bank &v)const{
        if(name!="Switch"&&name!="Servo"&&name!="QServo"&&name!="Blob"){
            Policy::decide(v);return;
        }
        auto &r=v.r;auto &m=r.m;auto &a=r.a;
        const Image im(m.cam,a,r.mem.z);
        V center(0,m.goal+30,0);
        W mark=pointer(im,center);
        string mode="quantile";
        Aim t=name=="QServo"?im.component(par("quantile",.4)):blob(im,mark,par("eta",.5),mode);
        if(!t.valid){
            mode="absent";t.target=center;
            V ray=center-a.st.tip.p;
            t.velocity=slope(ray.normalized());
        }
        const double ec=angle(a,t.target);
        const double smooth=par("smooth",0);
        W target=cap((1.-smooth)*t.velocity+smooth*r.prior,.86);
        bool pause=ec>par("tau",.09)&&std::min(m.feedCap,a.s+(r.left()-1)*m.step)-30.>=m.goal;
        v.extra["mode"]=mode;v.extra["aim"]=t.json();v.extra["pointer"]=arr(mark);
        v.extra["angle"]=ec;v.extra["target"]=arr(target);
        if(name=="Switch")v.extra["pause"]=pause;
        v.sample({target},12);
        for(auto &p:v.actions){
            double angleEnd=angle(p.x,t.target),feed=p.ds/m.step;
            if(name=="Blob")p.score=.44*feed-(p.requested-target).squaredNorm();
            else if(name=="Switch"){
                const int prefer=p.ds==0?((pause&&angleEnd<ec)?2:0):1;
                p.score=12.*prefer+.05*feed-angleEnd*angleEnd;
            }else p.score=par("kappa",.05)*feed-angleEnd*angleEnd;
            if(v.details)p.terms["angle_end"]=angleEnd;
        }
        v.plan();
    }
};
}

