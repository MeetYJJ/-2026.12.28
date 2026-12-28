// XFR01. A single hidden feasible survey is used for all ten worlds.
// This executable links no controller or trajectory optimiser.
#define main generator_cur01
#include "../archive/CUR01/curve/generator.cpp"
#undef main
namespace bench {
struct Slit {
    V c;
    M r;
    double h,half;
    void add(World &w,double gap,bool bars,bool near=false) const{
        for(double sign:{-1.,1.}){
            if(bars){
                V a=c+sign*(gap*.5+h)*r.col(0);
                V u=half*r.col(2);
                w.rod(a-u,a+u,h,"rail");
            }else{
                string tag=near?"entry":"slot";
                w.box(c+sign*(165.+gap*.25)*r.col(0),V(165.-gap*.25,h*.5,330.),r,tag);
                w.box(c+sign*(165.+half*.5)*r.col(2),V(330.,h*.5,165.-half*.5),r,tag);
            }
        }
        JsonV ref;ref["center"]=arr(c);ref["x"]=arr(r.col(0));ref["axis"]=arr(r.col(1));
        ref["z"]=arr(r.col(2));ref["width"]=gap;ref["long"]=2*half;
        ref[bars?"radius":"thickness"]=h;
        if(near)w.meta["aperture"]=ref;else w.meta["distal"].append(ref);
    }
};
struct Survey {
    W m,v;
    double b,len,edge,depth;
    bool bars;
    Slit gate,far[5];
    explicit Survey(Draw &d,bool bars_):bars(bars_){
        edge=d.u(139.,163.);depth=d.u(438.,480.);
        auto a=d.u(0.,2*pi);m=d.u(8.,12.)*unit2(a);
        auto y=d.u(6.1,8.9),h=d.u(2.,4.);
        gate={up3(m,y+.5*h),ry(d.u(0,2*pi)),h,d.u(45.,62.)};
        a=d.u(0.,2*pi);v=d.u(.21,.29)*unit2(a);
        b=d.u(50.,78.);len=d.u(204.,244.);
    }
    W slope(double y)const{
        double t=std::sin(pi*sat((y-b)/len));
        return t*t*v;
    }
    bool plan(const Model &model,vector<Node> &path)const{
        path={model.node()};
        double lo=1.e-6,hi=.176;
        for(int k=0;k<60;k++){
            double a=.5*(lo+hi);
            if(352.*std::pow(std::sin(.5*a),2)/a<m.norm()/.91)lo=a;else hi=a;
        }
        Q q=Q::Zero();
        q.segment<2>(0)=.5*(lo+hi)*W(-m.x(),m.y())/m.norm();
        q.segment<2>(2)=-q.segment<2>(0);
        for(double s=2.;s<355.;s+=22.){
            for(int j=2;j<5;j++){
                double y=s-470.+j*88.;
                W a=slope(y+88.)-slope(y);
                q[2*j]=-a.x();q[2*j+1]=a.y();
            }
            auto p=model.node(q,s);
            if(model.edge(path.back(),p)!=OK)return false;
            path.push_back(p);
            if(p.st.tip.p.y()>=model.goal)return true;
        }
        return false;
    }
    void place(Draw &d,const Guide &g){
        double phi=d.u(0.,2*pi),sgn=d.sign(),twist=sgn*d.u(.58,1.84);
        for(int j=0;j<5;j++){
            double y=118.+41.*j+d.u(-4.,4.);
            W u=(g.at(y+16.)-g.at(y-16.))/32.;
            V x=up3(unit2(phi+twist*j+d.u(-.13,.13)));
            V n=up3(u,1.).normalized();
            x=(x-x.dot(n)*n).normalized();
            M r;r.col(0)=x;r.col(1)=n;r.col(2)=x.cross(n);
            V h=V(x.x(),0.,x.z()).normalized();
            V c=up3(g.at(y),y)+h*d.u(-1.3,1.3);
            far[j]={c,r,bars?d.u(4.,8.):d.u(3.,7.),bars?d.u(77.,114.):d.u(55.,74.)};
        }
    }
    World scene(int entry,int n,int gap)const{
        World w;
        for(double k:{-1.,1.}){
            w.box(V(k*(edge+3),.5*depth,0),V(3.,.5*depth,edge+6.),M::Identity(),"wall");
            w.box(V(0,.5*depth,k*(edge+3)),V(edge,.5*depth,3.),M::Identity(),"wall");
        }
        w.box(V(0,depth+3,0),V(edge+6.,3.,edge+6.),M::Identity(),"end");
        if(entry>0)gate.add(w,entry,false,true);
        if(entry<0){
            V c=up3(m-33.75*m.normalized(),gate.c.y());
            V h=V(0,.5*gate.h-.75,0);
            w.rod(c-h,c+h,.75,"pin");
        }
        constexpr int order[]={1,4,0,2,3};
        for(int j=0;j<n;j++)far[order[j]].add(w,gap,bars);
        return w;
    }
};
JsonV ten(const Model &m,const JsonV &job,bool bars){
    Draw rng(job["seed"].asUInt64());
    int mech=0,geom=0;
    for(int attempt=1;attempt<=300;attempt++){
        Survey a(rng,bars);
        vector<Node> path;
        if(!a.plan(m,path)){++mech;continue;}
        a.place(rng,Guide{path});
        JsonV group=job;bool pass=true;
        auto add=[&](int entry,int n,int width,string kind){
            if(!pass)return;
            auto w=a.scene(entry,n,width);
            auto q=certificate(m,w,path);
            if(!q["ok"].asBool()){pass=false;return;}
            JsonV z=w.json();z["n"]=n;z["width"]=width;z["entrance"]=entry;
            z["kind"]=kind;z["support"]=q;z["path"]=0;
            group["scenes"].append(z);
        };
        for(int h:{66,78})for(int n:{2,5})for(int d:{70,82})add(h,n,d,"joint");
        add(0,2,70,"far");add(-1,2,70,"pin");
        if(!pass){++geom;continue;}
        JsonV track;
        for(auto &x:path)track.append(x.json());
        group["witnesses"].append(track);
        group["initial"]=arr(a.m);group["direction"]=arr(a.v);
        group["start"]=a.b;group["span"]=a.len;
        auto &q=group["cert"];q["attempts"]=attempt;q["mechanical"]=mech;q["geometry"]=geom;q["ok"]=true;
        return group;
    }
    throw std::runtime_error("XFR01 rejection limit");
}
}
int main(){
    using namespace bench;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV&v){
        string t=v["type"].asString();
        if(t!="blindrod"&&t!="blindslot")throw std::runtime_error("unknown class");
        return ten(m,v,t=="blindrod");
    });
}

