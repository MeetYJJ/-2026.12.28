#pragma once
#include "model.hpp"
#include "map.hpp"
namespace snake {
// Incremental insertion of measured endpoints, kept at their physical
// coordinates (not snapped to grid centers). One representative per cell.
// Rebuild a balanced BVH once per frame. Tie breaking is reproducible.
struct Cloud {
    struct Leaf {
        V lo,hi;
        int a,b,left=-1,right=-1;
    };
    vector<Leaf> tree;
    vector<V> points;
    vector<int> index;
    std::unordered_map<int64_t,int> voxels;
    double h,r;
    explicit Cloud(const Model &m):h(m.spacing),r(m.arm.r){}
    static int64_t pack(const I &v){
        return ((int64_t(v.z())*1048576)+v.y())*1048576+v.x();
    }
    void add(const V &p){
        int64_t code=pack((p/h).array().floor().cast<int>());
        if(voxels.emplace(code,points.size()).second)points.push_back(p);
    }
    int divide(int a,int b){
        V lo=points[index[a]],hi=lo;
        for(int k=a+1;k<b;k++){
            auto &x=points[index[k]];
            lo=lo.cwiseMin(x);hi=hi.cwiseMax(x);
        }
        int id=tree.size();
        tree.push_back({lo,hi,a,b});
        if(b-a>13){
            int j=0,mid=(a+b)/2;
            (hi-lo).maxCoeff(&j);
            std::nth_element(index.begin()+a,index.begin()+mid,index.begin()+b,[&](int p,int q){
                if(points[p][j]==points[q][j])return p<q;
                return points[p][j]<points[q][j];
            });
            int l=divide(a,mid),rgt=divide(mid,b);
            tree[id].left=l;tree[id].right=rgt;
        }
        return id;
    }
    void build(){
        index.resize(points.size());std::iota(index.begin(),index.end(),0);
        tree.clear();tree.reserve(points.size()/4+16);
        if(!index.empty())divide(0,index.size());
    }
    void fuse(const Camera &cam,const Pose &p,const vector<double> &z){
        if(z.size()!=cam.rays.size())throw std::runtime_error("range shape");
        for(size_t i=0;i<z.size();i++)if(z[i]>0)add(p.p+z[i]*(p.R*cam.rays[i]));
        build();
    }
    static double lower(const Leaf &t,const V &lo,const V &hi){
        return (lo-t.hi).cwiseMax(t.lo-hi).cwiseMax(0.).squaredNorm();
    }
    struct Search {
        const Cloud &c;
        V a,d,lo,hi;
        double inv,best;
        int at=-1;
        void walk(int u){
            auto &t=c.tree[u];
            if(t.left>=0){
                int l=t.left,r=t.right;
                double x=lower(c.tree[l],lo,hi),y=lower(c.tree[r],lo,hi);
                if(x>y){std::swap(x,y);std::swap(l,r);}
                if(x<best)walk(l);
                if(y<best)walk(r);
            }else{
                for(int j=t.a;j<t.b;j++){
                    int i=c.index[j];V v=c.points[i]-a;
                    double u=sat(v.dot(d)*inv);
                    double z=(v-u*d).squaredNorm();
                    if(z<best){best=z;at=i;}
                }
            }
        }
    };
    double near2(const V &a,const V &b,double bound,int &id)const{
        id=-1;if(tree.empty())return bound;
        Search s{*this,a,b-a,a.cwiseMin(b),a.cwiseMax(b),1/std::max(1e-16,(b-a).squaredNorm()),bound};
        if(lower(tree[0],s.lo,s.hi)<bound)s.walk(0);
        id=s.at;return s.best;
    }
    double gapLine(const V &a,const V &b,double maxD=85.)const{
        int v;
        return std::sqrt(near2(a,b,(r+maxD)*(r+maxD),v))-r;
    }
    double closest(const V &p,V &q,double maxD=800.)const{
        int v;double d=std::sqrt(near2(p,p,maxD*maxD,v));
        q=v==-1?p:points[v];return d;
    }
    WitnessPoint gap(const Node &x)const{
        WitnessPoint p;
        // A clipped distance is conservative for motion certification.
        double best=140*140;
        for(int j=4;j>=0;j--){
            int k;auto &b=x.st.body[j];
            double d=near2(b.a,b.b,best,k);
            if(k>=0){best=d;p.link=j;p.obj=k;}
        }
        p.d=std::sqrt(best)-r;return p;
    }
    template<class F> void box(const V &lo,const V &hi,F f,int id=0)const{
        if(tree.empty())return;
        auto &t=tree[id];
        if((t.hi.array()<lo.array()).any()||(t.lo.array()>hi.array()).any())return;
        if(t.left>=0){box(lo,hi,f,t.left);box(lo,hi,f,t.right);}
        else for(int k=t.a;k<t.b;k++){
            auto &p=points[index[k]];
            if((p.array()>=lo.array()).all()&&(p.array()<=hi.array()).all())f(p);
        }
    }
};
// State accessible to all policies. No reference to world, certificate,
// monitor or hidden seed. A miss has range -1 and contributes no voxels.
struct Memory {
    Map grid;
    Integrator dda;
    Cloud cloud;
    vector<double> z;
    vector<Pose> visited;
    int roi=0;
    Memory(const Model &m,const JsonV &sensor):grid(Grid(sensor),m.roi),dda(grid.g),cloud(m){}
    Frame update(const Model &m,const Node &x,vector<double> depth){
        z=std::move(depth);
        auto f=dda.observe(m.cam,x.st.cam,z);
        for(int k:f.hit)if(!grid.label[k]&&grid.isROI[k])roi++;
        for(int k:f.cleared)if(!grid.label[k]&&grid.isROI[k])roi++;
        grid.fuse(f);cloud.fuse(m.cam,x.st.cam,z);visited.push_back(x.st.cam);
        return f;
    }
};
} // namespace snake
