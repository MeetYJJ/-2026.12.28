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
    struct Residual {V p;int next;};
    bool retain=false;
    vector<Residual> other;
    vector<int> head;
    std::unordered_map<int64_t,int> voxels;
    double h,r;
    explicit Cloud(const Model &m):h(m.spacing),r(m.arm.r){}
    static int64_t pack(const I &v){
        return ((int64_t(v.z())*1048576)+v.y())*1048576+v.x();
    }
    void add(const V &p){
        int64_t code=pack((p/h).array().floor().cast<int>());
        auto t=voxels.emplace(code,points.size());
        if(t.second){
            points.push_back(p);if(retain)head.push_back(-1);
        }else if(retain){
            int i=t.first->second;
            other.push_back({p,head[i]});head[i]=int(other.size())-1;
        }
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
    // All samples not represented by the map point remain within the
    // same voxel's space diagonal. Refine only cells whose representative
    // may be close enough. This score is separate from map feasibility.
    double rawLine(const V &a,const V &b,double limit)const{
        if(!retain)throw std::runtime_error("finest history not enabled");
        if(tree.empty())return limit;
        V d=b-a,lo=a.cwiseMin(b),hi=a.cwiseMax(b);
        const double inv=1/std::max(1e-16,d.squaredNorm());
        double best=(r+limit)*(r+limit),cut=std::pow(r+limit+std::sqrt(3.)*h,2);
        auto dist=[&](const V &p){V v=p-a;return (v-sat(v.dot(d)*inv)*d).squaredNorm();};
        auto rec=[&](auto &&self,int k)->void{
            auto &t=tree[k];
            if(lower(t,lo,hi)>=cut)return;
            if(t.left>=0){self(self,t.left);self(self,t.right);return;}
            for(int j=t.a;j<t.b;j++){
                int id=index[j];double z=dist(points[id]);if(z>=cut)continue;
                best=std::min(best,z);
                for(int i=head[id];i>=0;i=other[i].next)best=std::min(best,dist(other[i].p));
            }
        };
        rec(rec,0);return std::sqrt(best)-r;
    }
    double rawGap(const Node &x,double limit)const{
        double g=limit;
        for(int j=4;j>=0;j--)g=std::min(g,rawLine(x.st.p[j],x.st.p[j+1],g));
        return g;
    }
    double closest(const V &p,V &q,double maxD=800.)const{
        int v;double d=std::sqrt(near2(p,p,maxD*maxD,v));
        q=v==-1?p:points[v];return d;
    }
    WitnessPoint gap(const Node &x)const{
        WitnessPoint top;top.d=110;
        auto d=[&](const V &a,const V &b,double limit,int &id){
            return std::sqrt(near2(a,b,limit*limit,id));
        };
        for(int j=4;j>=0;j--){
            auto &s=x.arc[j];
            arcGap(s,x.st.p[j],x.st.p[j+1],j,r,top,d,s.sag());
        }
        return top;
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
    Cloud steering;
    bool views=true,insert=true;
    bool keep(int j)const{return j==0||j>=14||(j<=8?views:insert);}
    vector<double> z;
    vector<Pose> visited;
    int roi=0;
    Memory(const Model &m,const JsonV &sensor):grid(Grid(sensor),m.roi),dda(grid.g),cloud(m),steering(m){}
    Frame update(const Model &m,const Node &x,vector<double> depth){
        z=std::move(depth);
        auto f=dda.observe(m.cam,x.st.cam,z);
        for(int k:f.hit)if(!grid.label[k]&&grid.isROI[k])roi++;
        for(int k:f.cleared)if(!grid.label[k]&&grid.isROI[k])roi++;
        grid.fuse(f);cloud.fuse(m.cam,x.st.cam,z);if(keep(int(visited.size())))steering.fuse(m.cam,x.st.cam,z);
        visited.push_back(x.st.cam);
        return f;
    }
};
} // namespace snake
