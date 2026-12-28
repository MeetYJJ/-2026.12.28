// Independent test geometry. No access to any planning or camera algorithms.
#include "world.hpp"
#include "io.hpp"
namespace bench {
struct Draw {
    Rng r;
    explicit Draw(uint64_t s):r(s){}
    double u(double a,double b){return a+(b-a)*r.uniform();}
    double sign(){return r.uniform()<.5?-1.:1.;}
    vector<int> order(int n){
        vector<int> v(n);std::iota(v.begin(),v.end(),0);
        for(int j=n-1;j>0;j--)std::swap(v[j],v.at(int(u(0,j+1))));
        return v;
    }
};
struct Field {
    std::array<W,3> v;
    std::array<double,3> start,len;
    explicit Field(Draw &a){
        double t=a.u(0.,2*pi),h=t+a.sign()*a.u(.7,2.7),k=h+a.sign()*a.u(.9,2.9);
        v={unit2(t)*a.u(.22,.40),unit2(h)*a.u(.12,.34),unit2(k)*a.u(.14,.28)};
        start={0.,a.u(110.,159.),a.u(240.,295.)};
        len={a.u(70.,126.),a.u(129.,183.),a.u(137.,180.)};
    }
    W eval(double station)const{
        W prev=W::Zero(),out=prev;
        for(int j=0;j<3;j++){
            double t=sat((station-start[j])/len[j]);
            out+=t*t*(3.-2.*t)*(v[j]-prev);prev=v[j];
        }
        return out;
    }
    bool build(const Model&m,vector<Node>&series)const{
        series.clear();series.push_back(m.node());
        for(double s=m.step;s<=m.feedCap;s+=m.step){
            Q q;
            for(int i=0;i<5;i++){
                double l=s+(i-5)*m.arm.L;
                W d=eval(l+m.arm.L)-eval(l);
                q[2*i]=-d.x();q[2*i+1]=d.y();
            }
            auto p=m.node(q,s);
            if(m.edge(series.back(),p)!=OK)return false;
            series.push_back(p);if(p.st.tip.p.y()>=m.goal)return true;
        }
        return false;
    }
    JsonV json()const{
        JsonV z;
        for(int i=0;i<3;i++){
            z["offset"].append(start[i]);z["span"].append(len[i]);z["v"].append(arr(v[i]));
        }
        return z;
    }
};
struct Guide {
    const vector<Node>&s;
    W at(double y)const{
        W lo=W::Constant(inf),hi=-lo;
        for(const auto&x:s)for(const auto&c:x.arc){
            if(c.origin.y()>y||c.at(1).y()<y)continue;
            double u=0,v=1;
            for(int k=0;k<38;k++){
                double d=.5*(u+v);
                if(c.at(d).y()<y)u=d;else v=d;
            }
            W p=side(c.at(.5*(u+v)));lo=lo.cwiseMin(p);hi=hi.cwiseMax(p);
        }
        if(lo.x()==inf)throw std::runtime_error("axial station invalid");
        return .5*(lo+hi);
    }
};
struct Port {
    V c;M rot;double thickness;int n;
    void add(World&w,double d)const{
        const double cutoff=.5*d;
        for(int i=0;i<n;i++){
            M a=rot*ry(2*pi*i/n);
            w.box(c+.5*(320.+cutoff)*a.col(0),V(.5*(320.-cutoff),thickness*.5,318.),a,"port");
        }
        JsonV row;row["c"]=arr(c);row["normal"]=arr(rot.col(1));row["transverse"]=arr(rot.col(0));
        row["facets"]=n;row["diameter"]=d;row["thickness"]=thickness;
        w.meta["ports"].append(row);
    }
};
struct Assembly {
    double side,back;
    vector<Port>p;int first,second;
    Assembly(Draw&a,const Guide&h){
        side=a.u(142,165);back=a.u(430,475);
        for(int j=0;j<6;j++){
            const double y=(j<3?45:211)+33*(j%3)+a.u(-5.,5.);
            W u=(h.at(y+18.)-h.at(y-18.))/36.;
            M frame=rz(-std::atan(u.x())+a.u(-.11,.11))*rx(std::atan(u.y())+a.u(-.11,.11));
            W position=h.at(y)+a.u(.5,2.25)*unit2(a.u(0,2*pi));
            p.push_back({up3(position,y),frame*ry(a.u(0.,2*pi)),a.u(3.5,8.),8+int(a.u(0.,5.))});
        }
        first=int(a.u(0.,3.));second=3+int(a.u(0.,3.));
    }
    World make(int n,double d,bool reverse)const{
        World w;
        for(int j:{-1,1}){
            w.box(V((side+3)*j,back/2.,0),V(3,back/2.,side+6),M::Identity(),"wall");
            w.box(V(0,back/2.,(side+3)*j),V(side,back/2.,3),M::Identity(),"wall");
        }
        w.box(V(0,back+3.,0),V(side+6,3,side+6),M::Identity(),"end");
        if((n!=2&&n!=6)||(d!=68&&d!=76))throw std::runtime_error("shift design");
        for(int i=0;i<6;i++){
            if(n==2 && i!=first && i!=second)continue;
            p.at(i).add(w,((i<3)!=reverse)?d:94.);
        }
        w.meta["reverse"]=reverse;
        return w;
    }
};
struct Pin {
    V c;double phi,radius,depth;
    void add(World&w,double d)const{
        W n=unit2(phi);
        V a=c+up3((.5*d-depth+radius)*n),b=up3(.8*d*W(-n.y(),n.x()));
        w.rod(a-b,a+b,radius,"pin");
    }
};
struct Sleeve {
    vector<V> spine;vector<Pin> pins;M orient;
    Sleeve(Draw&a,const Guide&g){
        const double y0=a.u(18.,32.);
        for(int i=0;i<7;i++){
            double y=y0+i*(288.-y0)/6.;
            spine.push_back(up3(g.at(y),y));
        }
        spine.push_back(up3(g.at(288.)+1.6*(g.at(288.)-g.at(252.)),359));
        spine.push_back(up3(side(spine.back()),a.u(432.,462.)));
        const double offset=a.u(0.,2*pi);
        orient=ry(offset);
        for(int i=0;i<8;i++){
            double y=50.+31.*i+a.u(-5.,5.);
            double theta=-offset+(.5*pi*int(a.u(0.,4.)))+a.u(-.17,.17);
            pins.push_back({up3(g.at(y),y),theta,a.u(4.,9.),a.u(5.5,9.)});
        }
        auto idx=a.order(8);auto p=pins;
        for(int i=0;i<8;i++)pins[i]=p[idx[i]];
    }
    World make(int n,double d)const{
        World w;
        for(size_t i=1;i<spine.size();i++){
            V a=spine[i-1],b=spine[i],c=.5*(a+b);
            double length=b.y()-a.y();
            W slope=side(orient.transpose()*(b-a))/length;
            for(int j=0;j<2;j++){
                double k=slope[j],f=std::hypot(k,1.);
                M r=orient*(j==0?rz(-std::atan(k)):rx(std::atan(k)));
                V off=(d*.5+3*f)*orient.col(j==0?0:2);
                V h(j==0?3:145,.5*length*f+4,j==0?145:3);
                for(double e:{-1.,1.})w.box(c+e*off,h,r,"sleeve");
            }
        }
        for(int i=0;i<n;i++)pins.at(i).add(w,d);
        w.box(spine.back()+V(0,3,0),V(200,3,200),M::Identity(),"end");
        for(auto&v:spine)w.meta["spine"].append(arr(v));
        w.meta["axis"]=arr(orient.col(0));
        return w;
    }
};
JsonV certificate(const Model&m,const World&w,const vector<Node>&s){
    JsonV c;
    c["ok"]=false;
    double lower=inf,upper=inf;int eval=0;
    if(w.gap(s.front()).d<=0)return c;
    for(size_t j=1;j<s.size();j++){
        auto x=sweep(m,w,s[j-1],s[j],.2,.002,false);
        if(!x.pass)return c;
        lower=std::min(lower,x.lower+.2);upper=std::min(upper,x.min_sample+.2);eval+=x.eval;
    }
    c["ok"]=true;c["lower"]=lower;c["sample"]=upper;c["eval"]=eval;
    return c;
}
template<class Geometry>
JsonV family(const Model&m,const JsonV&job){
    Draw rand(job["seed"].asUInt64());
    int mech=0,geo=0;
    for(int it=1;it<=1200;it++){
        Field f(rand);vector<Node>s;
        if(!f.build(m,s)){mech++;continue;}
        Guide g{s};Geometry e(rand,g);
        JsonV o=job;
        bool valid=true;
        for(auto&num:job["counts"])for(auto&width:job["widths"])for(bool reversed:{false,true}){
            if(!valid)continue;
            auto w=e.make(num.asInt(),width.asDouble(),reversed);
            auto c=certificate(m,w,s);
            if(!c["ok"].asBool()){valid=false;break;}
            auto v=w.json();v["n"]=num;v["width"]=width;v["support"]=c;
            o["scenes"].append(v);
        }
        if(!valid){geo++;continue;}
        o["cert"]["ok"]=true;o["cert"]["attempts"]=it;o["cert"]["mechanical"]=mech;o["cert"]["geometry"]=geo;
        o["field"]=f.json();for(const auto&x:s)o["witness"].append(x.json());
        return o;
    }
    throw std::runtime_error("generator exhausted");
}
}
int main(){
    using namespace bench;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV&v){
        auto key=v["type"].asString();
        if(key=="shift")return family<Assembly>(m,v);
        throw std::runtime_error("bad class");
    });
}

