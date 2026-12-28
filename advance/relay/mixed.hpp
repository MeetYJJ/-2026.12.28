#pragma once
#include "../transit/strategy.hpp"
#include "../corridor/gate.hpp"
namespace snake {
// The original scanner and steering controllers still receive the public
// Request. The switch sees past rays and section lower bounds only.
struct Relay:Navigate {
    Yield rear;
    mutable bool center=false;
    mutable int close=0;
    Relay(const JsonV &l,const JsonV &p):Navigate(l,p),
         rear(l["method"].asString()=="Transit"?l["controller"]:l,p){}
    static int countNear(const Request&r){
        int n=0;const auto &camera=r.a.st.cam;
        const auto &z=r.mem.z;
        for(int i=0;i<int(z.size());i++){
            if(!(z[i]>0.))continue;
            V p=camera.p+z[i]*(camera.R*r.m.cam.rays[i]);
            if(p.y()>0.&&p.y()<=36.&&side(p).squaredNorm()<2500.)++n;
        }
        return n;
    }
    void stagger(Bank &v,const W &c)const{
        // Same enumeration, numerical grid and tie order as HG02 Even.
        // Only the direction scheduled for this tick changes.
        static constexpr int perm[8]={0,2,4,6,7,5,3,1};
        int target=perm[v.r.tick];
        W axis=unit2(target*2*pi/8.);
        v.extra["scheduled"]=target;
        for(int j=0;j<24;j++){
            W n=unit2(pi*j/12.);
            W where=c+30.*n;
            int i=v.direct(aperture::motion(where,true),0.,"entry_look");
            if(i<0)continue;
            auto &a=v.actions[i];
            if((side(a.x.st.cam.p)-where).norm()>1.e-7)throw std::runtime_error("RLY01 camera");
            a.score=axis.dot(n);
            a.terms["sector"]=j;a.terms["target"]=arr(where);
        }
        v.extra["peek"]=true;v.plan();
    }
    void decide(Bank &v)const{
        using namespace aperture;
        if(name!="Transit")return rear.decide(v);
        if(!law.isMember("relay"))return Navigate::decide(v);
        if(law["picker"]!="Even"||law["scans"].asInt()!=8||law["ring"].asDouble()!=30.||
           law["phase"].asDouble()!=0.||!law["thin"].asBool()||law["reserve"].asBool())
            throw std::runtime_error("RLY01 unexpected profile");
        const JsonV &sw=law["relay"];
        const auto &r=v.r;
        if(!committed){
            if(r.tick>8||r.a.s!=0.)throw std::logic_error("RLY01 scan");
            thin.add(r);
            Row h=thin.row();
            int added=countNear(r);close+=added;
            double centered=*std::min_element(h.begin(),h.end())-32.62;
            bool release=(r.tick>0&&centered>1.e-6&&!close);
            bool four=sw["four"].asBool();
            center=four?(r.tick==4):(sw["auto"].asBool()&&release);
            Offset cert=Support::certify(h);
            bool ok=cert.worst>1.e-6;
            int num=0;W c=estimated(r.mem,num).d;
            v.extra["found"]=ok;v.extra["surplus"]=cert.worst;
            v.extra["certified_d"]=arr(cert.d);v.extra["predicted"]=arr(c);
            v.extra["layer_points"]=num;v.extra["near_pixels"]=added;v.extra["near_total"]=close;
            v.extra["center_slack"]=centered;v.extra["eligible"]=release;
            if(v.details)v.extra["current_bound"]=arr(h);
            if(!center&&r.tick<8){
                v.extra["phase"]="scan";
                if(sw["stagger"].asBool())return stagger(v,c);
                v.extra["scheduled"]=r.tick;
                return inspect(v,c,h);
            }
            v.extra["phase"]="commit";v.extra["gate_ok"]=ok;
            v.extra["released"]=center;v.extra["forced"]=four;
            if(v.details)v.extra["proof"]=thin.details();
            if(!ok&&!center){
                v.error="stuck";v.extra["stop"]="missing_support";return;
            }
            W d=center?W::Zero():cert.d;
            aligned=motion(d,false);committed=true;
            v.extra["axis"]=arr(d);v.extra["rho"]=radius(d);
        }else if(center||turning||r.a.st.tip.p.y()>=limit+r.m.arm.r){
            turning=true;
            rear.decide(v);
            v.extra["phase"]="steer";v.extra["released"]=center;
            return;
        }else v.extra["phase"]="insert";
        int j=v.direct(aligned,r.a.s==0?2.:22.,"through_aperture");
        if(j>=0)v.actions[j].score=1.;
        v.plan();
    }
};
}

