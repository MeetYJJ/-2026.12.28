// Fresh transfer: all frames closed off laterally. No sensor or policy in generation.
#define main cur01_main
#include "../archive/CUR01/curve/generator.cpp"
#undef main

namespace bench {
template<bool Rod> struct SilFrame {
    struct Gate {V c;M r;double half,height;};
    std::array<Gate,8> row;
    vector<int> take;
    double width,end;
    SilFrame(Draw &d,const Guide &g){
        width=d.u(135,159);end=d.u(433,463);
        double phase=d.u(0.,2*pi),spin=d.sign()*d.u(.25,1.22),start=d.u(37.,68.);
        for(int k=0;k<8;k++){
            double y=k==0?start:start+(282.-start)*k/7.+d.u(-3.,3.);
            M r=ry(phase+spin*k+.45*std::sin(.83*k)+d.u(-.14,.14));
            V delta=r.col(0)*d.u(-1.2,1.2);
            V center=up3(g.at(y),y)+delta+r.col(2)*d.u(-6.,6.);
            row[k]={center,r,Rod?d.u(4.,8.):d.u(1.5,4.),d.u(52.,86.)};
        }
        take.push_back(0);
        for(auto j:d.order(7))take.push_back(j+1);
    }
    World make(int n,double gap)const{
        World w;
        for(double k:{-1.,1.}){
            w.box(V(k*(width+3),.5*end,0),V(3.,.5*end,width+6.),M::Identity(),"wall");
            w.box(V(0,.5*end,k*(width+3)),V(width,.5*end,3.),M::Identity(),"wall");
        }
        w.box(V(0,end+3,0),V(width+6.,3.,width+6.),M::Identity(),"end");
        for(int i=0;i<n;i++){
            int index=take.at(i);
            auto &g=row.at(index);
            const V x=g.r.col(0),z=g.r.col(2);
            // Rod centres are set off a half gap by one radius. The baffles
            // meet their axes. No corridor is left beyond either cylinder.
            const double h=.5*gap+(Rod?g.half:0.);
            const double b=Rod?.5*g.half:g.half;
            for(double k:{-1.,1.}){
                if(Rod){
                    V p=g.c+k*h*x;
                    w.rod(p-z*g.height,p+z*g.height,g.half,"rib");
                }
                w.box(g.c+k*x*((400.+h)*.5),V((400.-h)*.5,b,400.),g.r,"screen");
                w.box(g.c+k*z*((400.+g.height)*.5),V(400.,b,.5*(400.-g.height)),g.r,"cap");
            }
            JsonV v;
            v["index"]=index;v["center"]=arr(g.c);v["x"]=arr(x);v["normal"]=arr(V(0.,1.,0.));v["along"]=arr(z);
            v["gap"]=gap;v["length"]=2.*g.height;v["thickness"]=2.*b;
            if(Rod)v["radius"]=g.half;
            w.meta["gates"].append(v);
        }
        return w;
    }
};
}
int main(){
    using namespace bench;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV &r){
        auto k=r["type"].asString();
        if(k=="frame")return family<SilFrame<false>>(m,r);
        if(k=="barred")return family<SilFrame<true>>(m,r);
        throw std::runtime_error("unregistered geometry");
    });
}

