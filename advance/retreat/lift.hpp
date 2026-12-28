#pragma once
#include "../hull/new/choice.hpp"
namespace snake {
// Only these paired proximal arcs distinguish Lift from its matched Flat.
// They cancel both transverse displacement and end rotation for each exposure.
struct BackView:GateVision {
    using GateVision::GateVision;
    mutable int reports=0;
    static double sinc(double t){return t==0.?1.:std::sin(t)/t;}
    void exposure(Bank &v,bool lift)const{
        const auto &r=v.r;
        const double shape[]={.17,.33,.42,.42,.42,.355,.19,.035};
        int j=r.tick;
        if(j<0||j>7)throw std::logic_error("scan index");
        double a=lift?shape[j]:0.;
        double b=(j==0||j==7)?.23:par("tilt",.29);
        double phi=par("phase",0.)*pi/180.+pi*.25*j;
        W n=unit2(phi);
        Q q=Q::Zero();q[0]=a;q[2]=-a;q[4]=-a;q[6]=a;
        q[8]=-b*n.x();q[9]=b*n.y();
        int slot=v.direct(q,0.,"entry_look");
        double h=352.*(1.-sinc(a));
        double y=-h-88.*(1.-sinc(b))-30.*(1.-std::cos(b));
        double d=88.*(1.-std::cos(b))/b+30.*std::sin(b);
        if(slot>=0){
            auto &u=v.actions[slot];
            const auto &cam=u.x.st.cam;
            if((cam.p-up3(d*n,y)).norm()>1e-8 ||
               (cam.front()-up3(std::sin(b)*n,std::cos(b))).norm()>1e-9)
                throw std::logic_error("analytical camera");
            u.terms["sector"]=j*3;u.terms["offset"]=d;u.terms["shortening"]=h;
            u.terms["alpha"]=a;u.terms["beta"]=b;
            u.score=1.;
        }
        v.extra["peek"]=true;v.plan();
    }
    void decide(Bank &v)const{
        using namespace aperture;
        if(name!="Retreat")return GateVision::decide(v);
        const auto &r=v.r;
        v.extra["stage"]="feed";
        if(!committed){
            int k=law["scans"].asInt();
            if(k!=8&&k!=0)throw std::logic_error("scan length");
            string picker=law["picker"].asString();
            int raw=0;
            const auto &cam=r.a.st.cam;
            for(size_t i=0;i<r.mem.z.size();i++)if(r.mem.z[i]>0.){
                V p=cam.p+r.mem.z[i]*(cam.R*r.m.cam.rays[i]);
                if(p.y()>front-1.e-6&&p.y()<limit+1.e-6&&side(p).squaredNorm()<2500.)raw++;
            }
            reports+=raw;
            v.extra["near_frame"]=raw;v.extra["near_total"]=reports;
            int num=0;auto estimate=estimated(r.mem,num);
            W c=estimate.d;
            if(!law.get("center",true).asBool())c.setZero();
            v.extra["layer_points"]=num;v.extra["predicted"]=arr(c);
            if(r.tick<k){
                v.extra["stage"]="scan";
                if(picker=="Flat"||picker=="Lift")return exposure(v,picker=="Lift");
                // Even and Rim evaluate angles or fields only. Neither uses a
                // convexity assumption or unmeasured support to select an axis.
                if(picker!="Even"&&picker!="Rim")throw std::logic_error("picker");
                return GateVision::inspect(v,c,map.lower());
            }
            W d=estimate.d;
            aligned=motion(d,false);committed=true;
            v.extra["stage"]="align";v.extra["axis"]=arr(d);
            v.extra["enclosure"]=radius(d);v.extra["observed_slack"]=estimate.worst;
        }
        double ds=r.a.s==0.?2.:std::min(22.,341.-r.a.s);
        if(ds<=0.)throw std::logic_error("terminal");
        int i=v.direct(aligned,ds,"through_aperture");
        if(i>=0)v.actions[i].score=1.;
        v.plan();
    }
};
} // namespace snake

