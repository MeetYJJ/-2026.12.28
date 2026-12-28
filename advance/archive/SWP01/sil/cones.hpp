#pragma once
#include "model.hpp"
#include <array>
#include <tuple>

// Integral over the ellipse parameter, not physical arclength. The selector
// predicts potential field-of-view coverage only, never hidden occlusion.
namespace snake { namespace silhouette {
constexpr int n=16;
constexpr double bend=.08;
constexpr double tie=1.e-11;
inline Q posture(int i){
    W a=unit2(2.*pi*i/n);
    Q q=Q::Zero();q[6]=q[8]=-bend*a.x();q[7]=q[9]=bend*a.y();
    return q;
}
struct Cone {
    Pose lens;
    std::array<V,4> normals;
    Cone(const Camera &c,Pose p):lens(p){
        normals[0]=c.tx*p.R.col(1)-p.R.col(0);
        normals[1]=c.tx*p.R.col(1)+p.R.col(0);
        normals[2]=c.tz*p.R.col(1)-p.R.col(2);
        normals[3]=c.tz*p.R.col(1)+p.R.col(2);
    }
    bool has(const V &point)const{
        V r=point-lens.p;
        for(const V &z:normals)if(z.dot(r)<0.)return false;
        return true;
    }
    void split(const V &p,const V &a,const V &b,vector<double> &roots)const{
        for(const V &z:normals){
            double x=a.dot(z),y=b.dot(z),c=(lens.p-p).dot(z);
            double r=std::hypot(x,y);
            if(std::abs(c)>=r)continue;
            double alpha=std::atan2(y,x),h=std::acos(std::clamp(c/r,-1.,1.));
            for(double t:{alpha-h,alpha+h})roots.push_back(t<0?t+2*pi:t);
        }
    }
};
struct Union {
    double initial=0.;
    std::array<std::array<double,n>,n> gain{};
    int pieces=0;
    Union(const Model &m,const W &u){
        if(u.norm()>1.01||m.cam.near!=0.)throw std::logic_error("invalid cone prediction");
        std::vector<Cone> views;views.reserve(n+1);
        for(int i=0;i<n;i++)views.emplace_back(m.cam,m.node(posture(i)).st.cam);
        views.emplace_back(m.cam,m.node().st.cam);
        Eigen::Matrix2d d=Eigen::Matrix2d::Identity()+(u*u.transpose())/(1.+std::sqrt(1.+u.squaredNorm()));
        V a=up3(d.col(0))*m.arm.r,b=up3(d.col(1))*m.arm.r;
        vector<double> roots;roots.reserve(150);
        for(double y:{22.,33.,44.,55.,66.}){
            const V p=up3(u*(y+30.),y);
            roots={0.,2*pi};
            for(const auto &v:views){
                if((p-v.lens.p).norm()+a.norm()+b.norm()>=m.cam.far)
                    throw std::logic_error("range boundary");
                v.split(p,a,b,roots);
            }
            std::sort(roots.begin(),roots.end());
            for(size_t k=1;k<roots.size();k++){
                double width=roots[k]-roots[k-1];
                if(width<=0.)continue;
                ++pieces;
                double mid=roots[k-1]+width*.5;
                V point=p+std::cos(mid)*a+std::sin(mid)*b;
                double weight=width/(2*pi*5.);
                if(views[n].has(point)){initial+=weight;continue;}
                std::array<bool,n> yes;
                for(int i=0;i<n;i++)yes[i]=views[i].has(point);
                for(int i=0;i<n;i++)for(int j=i;j<n;j++)if(yes[i]||yes[j])gain[i][j]+=weight;
            }
        }
        for(int i=0;i<n;i++)for(int j=0;j<i;j++)gain[i][j]=gain[j][i];
    }
    int one()const{
        int best=0;
        for(int i=1;i<n;i++)if(gain[i][i]>gain[best][best]+tie)best=i;
        return best;
    }
    std::pair<int,int> best(int first=-1)const{
        int a=-1,b=-1;
        double top=-1.,single=-1.;
        for(int i=0;i<n;i++)for(int j=0;j<n;j++){
            if(i==j||(first>=0&&first!=i))continue;
            double pair=gain[i][j];
            // Ordered enumeration resolves ties lexicographically. For a
            // constrained pair the first view has already been executed.
            if(pair>top+tie||(std::abs(pair-top)<=tie&&gain[i][i]>single+tie)){
                top=pair;single=gain[i][i];a=i;b=j;
            }
        }
        if(a<0)throw std::logic_error("no pair");
        return {a,b};
    }
};
}}

