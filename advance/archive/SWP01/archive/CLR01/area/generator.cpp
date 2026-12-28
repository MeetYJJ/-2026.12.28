// CLR01 transfer. Reuse the certified kinematic field; never call a policy.
#define main cur01_main
#include "../archive/CUR01/curve/generator.cpp"
#undef main
namespace bench {
template<bool Pins>struct Cut {
    struct Gate {
        V center;
        M rot; // local x = gap, y = normal, z = long
        double thickness,longSize;
    };
    std::array<Gate,6> row;
    vector<int> take;
    double width,depth;
    Cut(Draw &dr,const Guide &g){
        width=dr.u(144.,163.);
        depth=dr.u(430.,465.);
        double phi=dr.u(0.,2*pi);
        double spin=dr.sign()*dr.u(.58,1.84);
        for(int i=0;i<6;i++){
            double y=44.+45.*i+dr.u(-5.,5.);
            W slope=(g.at(y+16.)-g.at(y-16.))/32.;
            V normal=up3(slope,1.).normalized();
            V x=up3(unit2(phi+spin*i+dr.u(-.13,.13)));
            x=(x-normal*x.dot(normal)).normalized();
            M r;r.col(0)=x;r.col(1)=normal;r.col(2)=x.cross(normal);
            double shift=dr.u(-1.2,1.2);
            V offset=up3(g.at(y),y)+x*shift;
            const double h=Pins?dr.u(4.,8.):dr.u(3.,7.);
            const double z=Pins?dr.u(77.,114.):dr.u(55.,74.);
            row[i]={offset,r,h,z};
        }
        take=dr.order(6);
    }
    World make(int n,double gap)const{
        World w;
        for(double k:{-1.,1.}){
            w.box(V(k*(width+3),.5*depth,0),V(3.,.5*depth,width+6.),M::Identity(),"wall");
            w.box(V(0,.5*depth,k*(width+3)),V(width,.5*depth,3.),M::Identity(),"wall");
        }
        w.box(V(0,depth+3,0),V(width+6.,3.,width+6.),M::Identity(),"end");
        for(int j=0;j<n;j++){
            int i=take.at(j);
            const Gate &p=row[i];auto &c=p.center;auto &r=p.rot;
            for(double s:{-1.,1.}){
                if(Pins){
                    V h=c+s*(gap*.5+p.thickness)*r.col(0);
                    V ext=p.longSize*r.col(2);
                    w.rod(h-ext,h+ext,p.thickness,"rail");
                }else{
                    w.box(c+s*(165.+gap*.25)*r.col(0),V(165.-gap*.25,.5*p.thickness,330.),r,"slot");
                    w.box(c+s*(165.+p.longSize*.5)*r.col(2),V(330.,.5*p.thickness,165.-p.longSize*.5),r,"slot");
                }
            }
            JsonV v;v["index"]=i;v["center"]=arr(c);
            v["x"]=arr(r.col(0));v["normal"]=arr(r.col(1));v["along"]=arr(r.col(2));
            v["gap"]=gap;v["length"]=p.longSize*2;
            v[Pins?"radius":"thickness"]=p.thickness;
            w.meta["gates"].append(v);
        }
        return w;
    }
};
}
int main(){
    using namespace bench;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV&v){
        auto k=v["type"].asString();
        if(k=="slot")return family<Cut<false>>(m,v);
        if(k=="rail")return family<Cut<true>>(m,v);
        throw std::runtime_error("unregistered geometry");
    });
}

