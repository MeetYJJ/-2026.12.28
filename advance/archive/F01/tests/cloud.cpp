#include "perception.hpp"
#include "world.hpp"
using namespace bench;
int main(){
    auto cfg=jsonFile("config/arm.json");Model m(cfg);
    Cloud c(m);Rng ran(73232);
    for(int i=0;i<5000;i++)c.add(V(260*ran.uniform(),80*ran.uniform(),280*ran.uniform()));
    c.build();
    double diff=0;
    for(int j=0;j<600;j++){
        V a(400*ran.uniform(),140*ran.uniform(),330*ran.uniform());
        V b=a+V(ran.gaussian(),ran.gaussian(),ran.gaussian())*35;
        double d=inf;int id;
        for(auto &p:c.points)d=std::min(d,ptSegment(p,a,b));
        double ours=c.near2(a,b,inf,id);
        diff=std::max(diff,std::abs(ours-d));
        if(id<0||std::abs(ptSegment(c.points[id],a,b)-d)>1e-7)return 1;
        V l=a.cwiseMin(b),h=a.cwiseMax(b);
        int n=0;c.box(l,h,[&](const V &){n++;});
        for(auto &p:c.points)n-=int((p.array()>=l.array()).all()&&(p.array()<=h.array()).all());
        if(n!=0)return 2;
    }
    if(diff>1e-7)return 3;
    std::cout<<"PASS spatial index, 600 segments and range queries, max squared-distance error "<<diff<<std::endl;
    Node x=m.node();Memory mem(m,cfg["sensor"]);World w;
    auto f=mem.update(m,x,w.sense(m.cam,x.st));
    if(f.valid!=0||!mem.grid.known.empty()||!mem.cloud.points.empty()||mem.roi!=0)return 4;
    w.box(V(0,103,0),V(300,3,300));auto z=w.sense(m.cam,x.st);
    mem.update(m,x,z);
    if(mem.roi>0)return 5;
    for(auto &v:mem.cloud.points)if(std::abs(v.y()-100)>1e-9)return 6;
    std::cout<<"PASS miss, sealed ROI, endpoint units"<<std::endl;
    for(int j=0;j<m.cam.h;j++)for(int i=0;i<m.cam.w;i++){
        int k=j*m.cam.w+i;
        if(i>=31&&i<=57&&j>=12&&j<=33)z[k]=230/m.cam.rays[k].y();
    }
    Image im(m.cam,x,z);auto aim=im.component(.90);
    if((aim.pixel-W(44,22.5)).norm()>1e-8||aim.velocity.x()<=0||aim.velocity.y()<=0||aim.touch!=0)return 7;
    std::cout<<"PASS component centroid "<<aim.pixel.transpose()<<" slope "<<aim.velocity.transpose()<<std::endl;
    for(double d:{20.,40.,72.}){
        Cloud cloud(m);cloud.add(x.st.tip.p+V(d,0,0));cloud.build();
        Work field(x,cloud,V(0,330,0),M::Identity(),70.,10000.);
        Q q=Q::Zero();q[8]=.001;Node right=m.node(-q,15),left=m.node(q,15);
        if(d<68&&field(x,left)<=field(x,right))return 8;
        if(d>71&&field.active!=0)return 9;
    }
    std::cout<<"PASS first order repulsive work and cutoff"<<std::endl;
    Cloud raw(m);raw.retain=true;vector<V> data;
    for(int k=0;k<800;k++){
        V cluster(140*ran.uniform(),250*ran.uniform(),150*ran.uniform());
        for(int j=0;j<12;j++){
            V point=cluster+V(ran.uniform(),ran.uniform(),ran.uniform())*1.8;
            data.push_back(point);raw.add(point);
        }
    }
    raw.build();diff=0;
    for(int k=0;k<500;k++){
        V a(230*ran.uniform()-45,300*ran.uniform(),240*ran.uniform()-45);
        V b=a+V(25*ran.gaussian(),60,24*ran.gaussian());
        double cap=-4+6*ran.uniform(),g=cap;
        for(auto &p:data)g=std::min(g,std::sqrt(ptSegment(p,a,b))-m.arm.r);
        diff=std::max(diff,std::abs(raw.rawLine(a,b,cap)-g));
    }
    std::cout<<"raw refinement: "<<raw.points.size()<<" representatives, "<<raw.other.size()<<" deferred raw, max error "<<diff<<std::endl;
    if(diff>1e-7||raw.other.size()+raw.points.size()!=data.size()||raw.other.size()<4000)return 10;
    std::cout<<"PASS full raw distance, 500 queries vs exhaustive search"<<std::endl;
    return 0;
}
