// SWP01. No access to a controller or any outcome.
#define main cur01_main
#include "../archive/CUR01/curve/generator.cpp"
#undef main
#include "../archive/RLY01/relay/geometry.inc"
#include "cut.inc"
namespace bench {
JsonV twin(const Model &m,const JsonV &job,bool bars){
    Draw d(job["seed"].asUInt64());
    int mech=0,geom=0;
    for(int attempt=1;attempt<=300;attempt++){
        Survey a(d,bars);
        vector<Node> path;
        if(!a.plan(m,path)){++mech;continue;}
        a.place(d,Guide{path});
        Slit first=a.gate,second=a.gate;
        first.c.y()=d.u(6.2,9.)+.5*first.h;
        second.h=d.u(4.,7.);
        const auto theta=d.u(0.,2*pi),shift=d.u(0.,1.5),y=d.u(21.,27.);
        second.c=up3(a.m+unit2(theta)*shift,y+.5*second.h);
        const auto sign=d.sign(),angle=d.u(.3,1.46);
        second.r=first.r*ry(sign*angle);
        JsonV group=job;bool pass=true;
        for(int count:{1,2})for(int near:{66,80})for(int n:{2,5})for(int gap:{70,82}){
            if(!pass)continue;
            auto w=a.scene(0,n,gap);
            second.add(w,near,false,true);
            w.meta["visible"]=w.meta["aperture"];
            if(count==2)first.add(w,near,false,true);
            auto q=certificate(m,w,path);
            if(!q["ok"].asBool()){pass=false;continue;}
            auto z=w.json();
            z["n"]=n;z["width"]=gap;z["entrance"]=near;z["doors"]=count;
            z["kind"]=count==2?"double":"single";z["support"]=q;z["path"]=0;
            group["scenes"].append(z);
        }
        if(!pass){++geom;continue;}
        JsonV track;for(const auto &x:path)track.append(x.json());
        group["witnesses"].append(track);
        group["initial"]=arr(a.m);group["direction"]=arr(a.v);
        group["start"]=a.b;group["span"]=a.len;
        auto &q=group["cert"];q["attempts"]=attempt;q["mechanical"]=mech;q["geometry"]=geom;q["ok"]=true;
        return group;
    }
    throw std::runtime_error("SWP01 rejection limit");
}
}
int main(){
    using namespace bench;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV&v){
        const auto k=v["type"].asString();
        if(k=="pairport")return group(m,v);
        if(k=="pairslot"||k=="pairrod"||k=="slotpin"||k=="rodpin")
            return ten(m,v,k=="pairrod"||k=="rodpin");
        if(k=="port")return family<Assembly>(m,v);
        if(k=="coil")return family<Sleeve>(m,v);
        if(k=="slot")return family<Cut<false>>(m,v);
        if(k=="rail")return family<Cut<true>>(m,v);
        if(k=="doubleSlot"||k=="doubleRod")return twin(m,v,k=="doubleRod");
        throw std::runtime_error("SWP01 unknown family");
    });
}

