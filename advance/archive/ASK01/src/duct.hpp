#pragma once
// Included after the offline construction utilities. No code here may be
// imported by a decision policy.
namespace bench {
struct Rib {
    V p;
    double angle,radius,depth;
    void put(World &w,double width)const{
        W normal=unit2(angle);
        V mid=p+up3((.5*width-depth+radius)*normal);
        V arm=up3(width*.67*W(-normal.y(),normal.x()));
        w.rod(mid-arm,mid+arm,radius,"rib");
    }
};
inline void runWall(World &w,const V &a,const V &b,double width){
    // Each face follows the corresponding transverse slope. Section
    // dimensions are defined in world x,z planes. Overlap closes the seams.
    double length=b.y()-a.y();
    V c=.5*(a+b);W slope=side(b-a)/length;
    for(int i=0;i<2;i++){
        double k=slope[i],factor=std::hypot(k,1.);
        M r=i==0?rz(-std::atan(k)):rx(std::atan(k));
        V off=(width*.5+3*factor)*(i==0?V::UnitX():V::UnitZ());
        V h(i==0?3:128,.5*length*factor+5,i==0?128:3);
        for(double d:{-1.,1.})w.box(c+d*off,h,r,"duct");
    }
}
struct Duct {
    vector<Node> traj;
    vector<Rib> ribs;
    vector<V> centers;
    vector<int> order;
    JsonV stats;
    World build(int count,double width)const{
        World w;
        for(int i=1;i<int(centers.size());i++)runWall(w,centers[i-1],centers[i],width);
        for(int k=0;k<count;k++)ribs.at(order.at(k)).put(w,width);
        w.box(centers.back()+V(0,3,0),V(190,3,190),M::Identity(),"end");
        w.meta["n"]=count;w.meta["width"]=width;
        return w;
    }
    void make(const Model &m,Source &s){
        for(int tries=1;tries<=2000;tries++){
            Route r(s);
            if(!trace(m,r,traj))continue;
            centers.clear();ribs.clear();order.clear();
            double start=s.u(12,31);
            for(int i=0;i<7;i++){
                double y=start+(290-start)*i/6;
                centers.push_back(up3(midTrack(traj,y),y));
            }
            centers.push_back(up3(side(centers.back())+r(365)-r(290),365));
            centers.push_back(up3(side(centers.back()),s.u(425,474)));
            for(int i=0;i<10;i++){
                double y=50+24*i+s.u(-4,4);
                double theta=int(s.u(0,4))*(pi/2)+s.u(-.14,.14);
                ribs.push_back({up3(midTrack(traj,y),y),theta,s.u(5,9),s.u(6,9)});
                order.push_back(i);
            }
            for(int j=9;j>0;j--)std::swap(order[j],order[int(s.u(0,j+1))]);
            auto d=verify(m,build(10,86),traj,.4);
            if(!d.ok)continue;
            stats=d.json();stats["attempts"]=tries;stats["order"]=arr(order);
            for(auto &p:centers)stats["centers"].append(arr(p));
            return;
        }
        throw std::runtime_error("duct certificate exhausted");
    }
};
inline JsonV makeDuct(const Model &m,const JsonV &job,Source &s){
    Duct f;f.make(m,s);
    JsonV out;out["witness"]=trajectory(f.traj);out["cert"]=f.stats;
    for(auto &n:job["counts"])for(auto &width:job["widths"]){
        double w=width.asDouble();
        if(n.asInt()<0||n.asInt()>10||w<86||w>130)throw std::runtime_error("duct design range");
        World b=f.build(n.asInt(),w);
        // Verify all widths explicitly since a finite wall or round rib
        // moves with the width, rather than being a literal subset.
        auto d=verify(m,b,f.traj,.4);
        if(!d.ok)throw std::runtime_error("missing widened duct witness");
        b.meta["cert"]=d.json();
        out["scenes"].append(b.json());
    }
    out["type"]="duct";out["seed"]=job["seed"];
    return out;
}
} // namespace bench
