#pragma once
#include "observed.hpp"
namespace snake {
struct Aim {
    W velocity=W::Zero(),pixel=W::Zero();
    V target=V::Zero();
    double depth=0,area=0,touch=0,level=0;
    bool valid=false;
    JsonV json()const{
        JsonV v;
        v["u"]=arr(velocity);v["pixel"]=arr(pixel);v["target"]=arr(target);
        v["level"]=level;v["z"]=depth;v["area"]=area;v["touch"]=touch;v["valid"]=valid;
        return v;
    }
};
inline W slope(const V &u){return cap(side(u)/std::max(.15,u.y()),.94);}
struct Image {
    const Camera &cam;
    const Node &x;
    int w,h;
    vector<double> d,sorted;
    Image(const Camera &c,const Node &node,const vector<double> &z):cam(c),x(node),w(c.w),h(c.h),d(z.size()){
        for(size_t i=0;i<z.size();i++){
            d[i]=z[i]*cam.rays[i].y();
            if(d[i]>0)sorted.push_back(d[i]);
        }
        std::sort(sorted.begin(),sorted.end());
    }
    double quantile(double u)const{
        if(sorted.empty())return 0;
        double f=sat(u)*(sorted.size()-1);size_t i=size_t(f);
        return sorted[i]+(sorted[std::min(i+1,sorted.size()-1)]-sorted[i])*(f-i);
    }
    // Largest 4-connected component of the axial-depth superlevel set.
    // Centroid integrates area (not the bounding rectangle).
    Aim component(double level)const{
        Aim a;
        if(sorted.empty())return a;
        double t=quantile(level);
        vector<uint8_t> used(d.size());
        vector<int> queue;queue.reserve(d.size());size_t best=0;
        for(int k=0;k<w*h;k++){
            if(used[k]||d[k]+1e-9<t)continue;
            queue.clear();queue.push_back(k);used[k]=1;
            double u=0,v=0;int edge=0,perim=0;
            auto push=[&](int j){
                if(j<0){edge++;perim++;return;}
                if(d[j]+1e-9<t){perim++;return;}
                if(!used[j]){queue.push_back(j);used[j]=1;}
            };
            for(size_t j=0;j<queue.size();j++){
                int q=queue[j],i=q%w,l=q/w;
                u+=i;v+=l;
                push(i>0?q-1:-1);push(i+1<w?q+1:-1);push(l>0?q-w:-1);push(l+1<h?q+w:-1);
            }
            if(queue.size()<=best)continue;
            best=queue.size();
            a.pixel=W(u/best,v/best);a.area=double(best)/d.size();a.touch=double(edge)/std::max(perim,1);
        }
        if(!best)return a;
        a.depth=t;a.level=level;
        V ray(cam.tx*((2*a.pixel.x()+1)/w-1),1,cam.tz*(1-(2*a.pixel.y()+1)/h));
        a.target=x.st.cam.p+t*(x.st.cam.R*ray);
        a.velocity=slope((a.target-x.st.tip.p).normalized());a.valid=true;
        return a;
    }
    // Adaptation of nearest reliable contour navigation. Reliability is
    // specified here because the abstract gives no implementation constants.
    Aim nearest(double edgeTolerance,double area=.025)const{
        Aim fallback;double loss=inf,prior=-1;
        for(int j=1;j<=39;j++){
            double u=j*.025,t=quantile(u);
            if(std::abs(t-prior)<1e-8)continue;
            prior=t;
            Aim a=component(u);if(!a.valid||a.area<area)continue;
            if(a.touch<=edgeTolerance)return a;
            double e=a.touch+.08*u;
            if(e<loss){fallback=a;loss=e;}
        }
        if(!fallback.valid)return component(.75);
        return fallback;
    }
};
// Artificial potential field -> maximum first-order work. Uses the
// simplified published forces and linear objective on feasible bank
// increments. No privileged target. A visual target or the public task
// axis replaces the teleoperator's handle.
struct Work {
    Q gradient=Q::Zero();
    double slide=0;
    V goal;
    int active=0;
    Work(const Node &cur,const Cloud &cloud,const V &target,const M &view,double rho,double ratio,
         double d1=2.,double d2=800.):goal(target){
        auto force=[&](const V &p,const V &aim,int links){
            const V delta=aim-p;double d=delta.norm();V f=V::Zero();
            if(d<=d1)f=delta;
            else if(d<=d2)f=delta/d;
            V obs;double r=cloud.closest(p,obs,rho+.001);
            if(r>1e-9&&r<=rho){
                f+=ratio*std::pow(1/r-1/rho,2)*((p-obs)/r);
                active++;
            }
            slide+=f.y();
            for(int j=0;j<links*2;j++)gradient[j]+=f.dot(cur.st.axes[j].cross(p-cur.st.p[j/2]));
        };
        for(int i=1;i<6;i++)force(cur.st.p[i],goal,i);
        for(int j=0;j<2;j++)force(cur.st.tip.p+cur.st.tip.R.col(j),goal+view.col(j),5);
    }
    double operator()(const Node &a,const Node &b)const{
        return gradient.dot(b.q-a.q)+slide*(b.s-a.s);
    }
};
} // namespace snake
