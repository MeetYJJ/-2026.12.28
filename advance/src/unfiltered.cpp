// Obstructions in straight inspection ducts. The sampler does not construct,
// fit or require any exceptional route. Keep blocked and impassable worlds.
#include "scenes.hpp"
#include "io.hpp"
namespace bench {
struct Intrusion {
    int side;
    double y,slope,depth,r,offset,span;
    bool pipe;
    void put(World &w,double width)const{
        M rot=ry(side*pi/2.);
        if(pipe){
            V c=rot*V(.5*width-depth+r,y,offset*width);
            V d=rot*V(0,slope,span*width);
            w.rod(c-d,c+d,r,"cross");
        }else{
            V c=rot*V((width-depth)*.5,y,offset*width);
            w.box(c,V(depth*.5,r,span*width),rot*rx(std::atan2(-slope,span*width)),"lug");
        }
    }
};
struct Barrier {
    // Point-to-solid distance is 1-Lipschitz. Cover the entire central
    // square by cells. A margin at least the cell radius proves blockage
    // for every possible center of the 60 mm sphere, even with no shaft.
    const World &w;
    double R;
    int queries=0;
    bool covered(V p,double h,int depth){
        queries++;
        double gap=inf;
        for(auto &o:w.geom)gap=std::min(gap,o.distance(p,p));
        if(gap+std::sqrt(2.)*h<R-1e-7)return true;
        if(gap>=R||depth>=8)return false;
        for(int a:{-1,1})for(int b:{-1,1})
            if(!covered(p+.5*h*V(a,0,b),h*.5,depth+1))return false;
        return true;
    }
    JsonV certify(double width,const vector<double> &y){
        double hit=-1;int visited=0;
        for(double x:y){
            visited++;
            if(covered(V(0,x,0),width*.5-R,0)){hit=x;break;}
        }
        JsonV proof;
        proof["blocked"]=hit>0;proof["cut"]=hit;proof["calls"]=queries;proof["planes"]=visited;
        return proof;
    }
};
JsonV generatePlain(const Model &m,const JsonV &job){
    int seed=job["seed"].asInt();Source s(seed);JsonV f;
    if(job["type"].asString()!="plain")throw std::runtime_error("unknown type");
    f["seed"]=seed;f["type"]="plain";
    vector<Intrusion> items;
    for(int i=0;i<9;i++){
        items.push_back({int(s.u(0,4)),45.+29*i+s.u(-4,4),s.u(-8,8),s.u(12,39),s.u(4,10),
                         s.u(-.16,.16),s.u(.28,.71),s.u(0,1)<.55});
    }
    for(int i=8;i>0;i--)std::swap(items[i],items.at(int(s.u(0,i+1))));
    for(int n:{1,3,6,9})for(double width:{88.,104.,128.,154.}){
        World w;
        cabin(w,width/2,width/2,0,450);
        Gate{V(0,5,0),0,4,1}.put(w,width,"flange",600);
        vector<double> checks;
        for(int k=0;k<n;k++){items.at(k).put(w,width);checks.push_back(items[k].y);}
        for(int k=0;k<n;k++)for(int j=0;j<k;j++)
            if(std::abs(items[k].y-items[j].y)<55)checks.push_back((items[k].y+items[j].y)*.5);
        w.meta["width"]=width;w.meta["n"]=n;
        auto p=Barrier{w,m.arm.r}.certify(width,checks);
        w.meta["barrier"]=p;
        if(w.gap(m.node()).d<=0)throw std::runtime_error("entry");
        f["scenes"].append(w.json());
    }
    return f;
}
} // namespace bench
int main(){
    using namespace bench;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV &job){
        if(job.isMember("probe")){
            World w=World::parse(job["probe"]);double width=job["width"].asDouble();
            return Barrier{w,m.arm.r}.certify(width,{job["y"].asDouble()});
        }
        return generatePlain(m,job);
    });
}

