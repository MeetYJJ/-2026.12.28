#pragma once
#include "scenes.hpp"
// Unseen geometry families for external validation. These are not visible
// to candidate generation and not used to select any algorithm.
namespace bench {
inline void collar(World &b,V c,double diameter,double thick,M pose,int sides,string tag){
    for(int i=0;i<sides;i++){
        M r=pose*ry(i*2*pi/sides);
        b.box(c+(.5*diameter+160)*r.col(0),V(160,.5*thick,300),r,tag);
    }
    JsonV j;j["c"]=arr(c);j["axis"]=arr(pose.col(1));j["t"]=thick;j["D"]=diameter;j["sides"]=sides;
    b.meta["collars"].append(j);
}
inline void split(World &b,V c,M r,double width,double small,double sep,double t){
    // Hole 1 is centered on the admissible passage. Hole 2 is a separate
    // narrow false opening towards the nominal task axis.
    double radius=width*.5,y=small*.5,back=-radius-sep;
    auto block=[&](double a,double z,double u,double v){
        b.box(c+r*V((a+z)*.5,0,(u+v)*.5),V((z-a)*.5,t*.5,(v-u)*.5),r,"fork");
    };
    block(radius,330,-330,330);block(back,-radius,-330,330);
    block(-330,back-small,-330,330);
    block(-radius,radius,radius,330);block(-radius,radius,-330,-radius);
    block(back-small,back,y,330);block(back-small,back,-330,-y);
    b.meta["correct_center"]=arr(c);b.meta["false_center"]=arr(c+(back-y)*r.col(0));
    b.meta["false_width"]=small;
}
inline JsonV packExternal(World b,const JsonV &job,const vector<Node> &v,Cert d,int tries){
    JsonV out;
    if(!v.empty()){
        if(!d.ok)throw std::runtime_error("uncertified positive-control path");
        out["witness"]=trajectory(v);out["cert"]=d.json();out["cert"]["attempts"]=tries;
    }
    out["type"]=job["type"];out["seed"]=job["seed"];out["scenes"].append(b.json());return out;
}
inline JsonV foreign(const Model &m,const JsonV &job){
    int seed=job["seed"].asInt();string type=job["type"].asString();
    Source r(seed);
    for(int tries=1;tries<=2000;tries++){
        World b;vector<Node> v;
        if(type=="lattice"){
            // Unconstrained obstructions. Keep dead ends; initial position
            // is clear by construction (y of each obstacle > 0).
            double half=r.u(90,140);
            cabin(b,half,half,0,r.u(435,486));
            int count=3+(seed%4)*3;
            for(int k=0;k<count;k++){
                double t=r.u(0,2*pi),y=r.u(48,270);
                V c=up3(r.u(-.65,.65)*half*unit2(t),y);
                V line=up3(r.u(35,112)*unit2(t+pi/2),r.u(-26,26));
                double radius=r.u(3,14);
                if(k%3==0){
                    V p=c+up3(unit2(t+pi/2)*r.u(-30,30));
                    b.box(p,V(radius,r.u(5,21),r.u(18,53)),ry(-t)*rz(r.u(-.38,.38))*rx(r.u(-.28,.28)),"post");
                }else b.rod(c-line,c+line,radius);
            }
            b.meta["n"]=count;b.meta["width"]=half*2;
            if(b.gap(m.node()).d<=0)throw std::runtime_error("blocked entry");
            return packExternal(b,job,v,{},tries);
        }else if(type=="helix"){
            double scale=r.u(25,45),phase=r.u(0,2*pi),turn=r.u(.0063,.012)*r.sign();
            double drift=r.u(-.05,.05),spin=r.u(-.13,.13);
            auto curve=[&](double y)->W{
                double u=std::max(0.,y+30);
                return scale*(unit2(phase+turn*u)-unit2(phase))+drift*u*unit2(phase+1.4);
            };
            v.push_back(m.node());bool fail=false;
            for(double s=m.step;s<=m.feedCap;s+=m.step){
                Chain k(m,s);if(!k.curve(curve)){fail=true;break;}
                auto x=m.node(k.q,s);
                if(m.edge(v.back(),x)!=OK){fail=true;break;}
                v.push_back(x);
                if(x.st.tip.p.y()>=m.goal)break;
            }
            if(fail||v.back().st.tip.p.y()<m.goal)continue;
            // 12 finite-depth sleeves with rotating cross sections, continuous
            // channel rather than a row of zero-thickness cuts.
            double w=r.u(80,106);
            for(int j=0;j<12;j++){
                double y=34+32*j;
                Gate{up3(curve(y),y),phase+j*spin,32.04,1.}.put(b,w,"sleeve",180);
            }
            b.box(up3(curve(400),405),V(190,4,190),M::Identity(),"end");
            b.meta["n"]=12;b.meta["width"]=w;
        }else if(type=="iris"||type=="fork"){
            Route route(r);if(!trace(m,route,v))continue;
            cabin(b,r.u(120,150),r.u(120,150),0,r.u(430,480));
            if(type=="iris"){
                int n=3+(seed%3);double w=r.u(73,94);
                for(int j=0;j<n;j++){
                    double y=74+186.*j/(n-1)+r.u(-7,7);
                    V c=up3(midTrack(v,y)+r.u(.15,2.2)*unit2(r.u(0,2*pi)),y);
                    M rot=rx(r.u(-.23,.23))*rz(r.u(-.23,.23))*ry(r.u(0,2*pi));
                    collar(b,c,w+r.u(0,4),r.u(3,7),rot,8+2*(j%3),"iris");
                    if(j+1<n){
                        double t=r.u(0,2*pi); double h=y+20;
                        V p=up3(midTrack(v,h)+r.u(41,61)*unit2(t),h),u=up3(86*unit2(t+pi/2),r.u(-10,10));
                        b.rod(p-u,p+u,r.u(4,8),"brace");
                    }
                }
                b.meta["n"]=n;b.meta["width"]=w;
            }else{
                double y=r.u(140,211);W p=midTrack(v,y);
                if(p.norm()<38||p.norm()>76)continue;
                double t=std::atan2(-p.y(),p.x());
                double width=r.u(72,88),small=r.u(21,47);
                split(b,up3(p,y),ry(t),width,small,r.u(2,8),r.u(2,9));
                double y2=r.u(242,273);
                Gate{up3(midTrack(v,y2),y2),r.u(-pi,pi),5,r.u(1,1.3)}.put(b,r.u(73,100));
                b.meta["n"]=2;b.meta["width"]=width;
            }
        }else if(type=="diameter"){
            double w=job["width"].asDouble();
            cabin(b);
            collar(b,V(0,153,0),w,4,M::Identity(),48,"rim");
            b.meta["n"]=1;b.meta["width"]=w;
            return packExternal(b,job,v,{},tries);
        }else throw std::runtime_error("unknown external family");
        auto cert=verify(m,b,v,.35);if(!cert.ok)continue;
        return packExternal(b,job,v,cert,tries);
    }
    throw std::runtime_error("external allocation failed");
}
} // namespace bench
