#pragma once
#include "arm.hpp"
#include <map>

namespace nbv {
constexpr int unknown=0, freecell=1, occupied=2;
struct Grid {
    V lo,hi;
    double h;
    I n,stride;
    int size;
    explicit Grid(const JsonV &j):lo(readVec<3>(j["lo"])),hi(readVec<3>(j["hi"])),h(j["voxel"].asDouble()){
        if(h<1||(hi-lo).minCoeff()<=0)throw std::runtime_error("bad grid");
        n=((hi-lo)/h).array().ceil().cast<int>();
        hi=lo+n.cast<double>()*h;
        stride=I(1,n[0],n[0]*n[1]);size=n.prod();
    }
    bool inside(const I &c)const{return (c.array()>=0).all()&&(c.array()<n.array()).all();}
    I cell(const V &p)const{return ((p-lo)/h).array().floor().cast<int>();}
    int index(const I &c) const{return c.dot(stride);}
    int key(const V &p) const{I c=cell(p);return inside(c)?index(c):-1;}
    I unpack(int k)const{return I(k%n[0],(k/n[0])%n[1],k/stride[2]);}
    V center(int k)const{return lo+h*(unpack(k).cast<double>()+V::Constant(.5));}

    // Grid traversal over [near,range); ties advance every tied axis.
    template<class Visit> void ray(const V &p,const V &d,double near,double range,Visit visit)const{
        double t=near;
        for(int i=0;i<3;i++){
            if(std::abs(d[i])<1e-14){if(p[i]<lo[i]||p[i]>=hi[i])return;continue;}
            double l=(lo[i]-p[i])/d[i],r=(hi[i]-p[i])/d[i]; if(l>r)std::swap(l,r);
            t=std::max(t,l);range=std::min(range,r);
        }
        if(t+1e-9>=range)return;
        I c=cell(p+(t+1e-9)*d), step;
        if(!inside(c))return;
        V next,delta;
        for(int i=0;i<3;i++){
            step[i]=(d[i]>0)?1:-1;
            if(std::abs(d[i])<1e-14){delta[i]=next[i]=inf;continue;}
            next[i]=(lo[i]+(c[i]+(step[i]>0))*h-p[i])/d[i];
            delta[i]=std::abs(h/d[i]);
        }
        int k=index(c);
        while(t<range-1e-9){
            double z=std::min({next[0],next[1],next[2],range});
            if(z>t+1e-10&&!visit(k,t,z))return;
            if(z>=range-1e-9)return;
            for(int i=0;i<3;i++)if(next[i]<=z+1e-10){
                c[i]+=step[i];if(c[i]<0||c[i]>=n[i])return;
                k+=stride[i]*step[i];next[i]+=delta[i];
            }
            t=z;
        }
    }
};
struct Cluster {
    V c=V::Zero();
    int n=0,component=0;
};
struct Frontiers {
    vector<int> cells;
    vector<int> components;
    vector<Cluster> patches;
};
struct Frame {
    vector<int> cleared,hit;
    int valid=0;
};
struct Map {
    Grid g;
    ROI roi;
    vector<uint8_t> label,isROI;
    vector<int> known,roiKeys;
    int obsY;
    explicit Map(const Grid &grid,ROI r):g(grid),roi(r),label(g.size),isROI(g.size),obsY(g.n[1]){
        for(int k=0;k<g.size;k++)if(roi.contains(g.center(k))){isROI[k]=1;roiKeys.push_back(k);}
    }
    void mark(int k,int l){
        if(!label[k])known.push_back(k);
        if(l==occupied)obsY=std::min(obsY,g.unpack(k)[1]);
        label[k]=std::max(l,int(label[k])); // Conservative hit precedence.
    }
    void fuse(const Frame &f){
        for(int k:f.cleared)mark(k,freecell);
        for(int k:f.hit)mark(k,occupied);
    }
    // Visit every cell intersecting a capsule. For optimistic collision tests
    // bypass free and unknown cells before computing segment distance.
    template<class Filter,class Visit>
    bool cells(const Capsule &b,Filter filter,Visit on,int minY=0)const{
        V h=V::Constant(g.h*.5),r=V::Constant(b.r+1e-9);
        I low=g.cell(b.a.cwiseMin(b.b)-r).cwiseMax(0);
        I high=g.cell(b.a.cwiseMax(b.b)+r).cwiseMin(g.n-I::Ones());
        low[1]=std::max(minY,low[1]);
        for(int z=low[2];z<=high[2];z++)for(int y=low[1];y<=high[1];y++){
            int k=g.index(I(low[0],y,z));
            for(int x=low[0];x<=high[0];x++,k++)if(filter(k)){
                V p=g.lo+V(x+.5,y+.5,z+.5)*g.h;
                if(segmentBox2(b.a-p,b.b-p,h)<=b.r*b.r+1e-9&&on(k))return true;
            }
        }
        return false;
    }
    void init(const State &s,const string &rule){
        // Public swept volume at the single initial pose; no scene queries.
        for(auto &b:s.body)cells(b,[](int){return true;},[&](int k){mark(k,freecell);return false;});
        if(rule=="checked"){
            // Synthetic pre-inspection condition for pressure-free local scenes only.
            ROI box(V(-76,-32,-76),V(76,288,76));
            for(int k=0;k<g.size;k++)if(box.contains(g.center(k)))mark(k,freecell);
        }
    }
    void check(const State &s,const string &rule,Check &c)const{
        if(!c.ok())return;
        bool strict=rule!="optimistic";
        for(int i=0;i<6;i++){
            const auto &b=s.body[i];
            if((b.a.cwiseMin(b.b).array()-b.r<g.lo.array()).any()||
               (b.a.cwiseMax(b.b).array()+b.r>=g.hi.array()).any()){
                c.reason="bounds";c.part=i;return;
            }
            if(!strict&&std::max(b.a.y(),b.b.y())+b.r<g.lo.y()+obsY*g.h)continue;
            int why=0;
            if(cells(b,[&](int k){return label[k]==occupied||(strict&&label[k]==unknown);},
                [&](int k){why=label[k];return true;},strict?0:obsY)){
                c.reason=(why==unknown?"unknown":"mapped");c.part=i;return;
            }
        }
    }
    Frontiers frontier()const{
        Frontiers f;
        vector<uint8_t> flag(g.size);
        for(int k:known)if(label[k]==freecell){
            I c=g.unpack(k);
            for(int i=0;i<3;i++){
                int d=g.stride[i];
                if((c[i]>0&&!label[k-d])||(c[i]+1<g.n[i]&&!label[k+d])){
                    flag[k]=1;f.cells.push_back(k);break;
                }
            }
        }
        // 6-neighbor connected components, then spatial patches to prevent
        // the centroid of a large hollow boundary falling in the interior.
        for(int k:f.cells)if(flag[k]){
            vector<int> q{k};flag[k]=0;
            std::map<std::array<int,3>,Cluster> patches;
            for(size_t it=0;it<q.size();it++){
                int u=q[it];I c=g.unpack(u);
                V p=g.center(u);I bin=((p-g.lo)/80.).cast<int>();
                auto &a=patches[{bin[0],bin[1],bin[2]}];a.c+=p;a.n++;
                for(int i=0;i<3;i++)for(int s:{-1,1}){
                    int v=u+s*g.stride[i];
                    if(c[i]+s>=0&&c[i]+s<g.n[i]&&flag[v]){flag[v]=0;q.push_back(v);}
                }
            }
            f.components.push_back(q.size());
            for(auto &entry:patches){
                auto &a=entry.second;
                if(a.n>=4){a.c/=a.n;a.component=int(f.components.size())-1;f.patches.push_back(a);}
            }
        }
        return f;
    }
};
// Depth back-projection has no access to the generating solids.
struct Integrator {
    const Grid &g;
    vector<uint8_t> temp;
    explicit Integrator(const Grid &grid):g(grid),temp(grid.size){}
    Frame observe(const Camera &cam,const Pose &pose,const vector<double> &depth){
        if(cam.rays.size()!=depth.size())throw std::runtime_error("bad frame size");
        Frame f;
        for(size_t i=0;i<depth.size();i++){
            double z=depth[i]; if(!std::isfinite(z)||z<cam.near||z>cam.far)continue;
            V d=pose.R*cam.rays[i];
            f.valid++;
            int end=g.key(pose.p+d*(z+1e-7));
            if(end>=0&&temp[end]!=occupied){f.hit.push_back(end);temp[end]=occupied;}
            g.ray(pose.p,d,cam.near,z,[&](int k,double,double){
                if(temp[k]==unknown){f.cleared.push_back(k);temp[k]=freecell;}
                return true;
            });
        }
        f.cleared.erase(std::remove_if(f.cleared.begin(),f.cleared.end(),
            [&](int k){return temp[k]==occupied;}),f.cleared.end());
        for(int k:f.hit)temp[k]=0;
        for(int k:f.cleared)temp[k]=0;
        return f;
    }
};
} // namespace nbv
