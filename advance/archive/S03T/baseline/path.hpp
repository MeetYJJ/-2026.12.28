#pragma once
#include "map.hpp"

namespace nbv {
struct Route {
    vector<Q> nodes; // excludes start
    string result="untried",direct="untried";
    int part=-1,tries=0,checks=0;
    double first=-1,length=0,seconds=0;
    bool ok()const{return result=="direct"||result=="detour";}
    JsonV json()const{
        JsonV o;o["status"]=result;o["direct"]=direct;o["part"]=part;
        o["direct_first"]=first;o["bridges"]=tries;o["tests"]=checks;
        o["length"]=length;o["seconds"]=seconds;
        o["nodes"]=JsonV(Json::arrayValue);
        for(auto &q:nodes)o["nodes"].append(arr(q));
        return o;
    }
};
struct LocalPlanner {
    const Arm &arm;
    const Map &map;
    string rule;
    double step,sigma;
    int bridges;
    LocalPlanner(const Arm &a,const Map &m,const JsonV &p):arm(a),map(m),rule(p["unknown"].asString()),
        step(p["step_mm"].asDouble()),sigma(p["bridge_sigma"].asDouble()),bridges(p["bridges"].asInt()){
        if(step<=0||bridges<0||(rule!="strict"&&rule!="checked"&&rule!="optimistic"))
            throw std::runtime_error("bad path configuration");
    }
    Check check(const Q &q,const State &s)const{
        Check c=arm.check(q,s);map.check(s,rule,c);return c;
    }
    bool line(const Q &a,const Q &b,Route &r,bool record)const{
        int n=arm.subdivisions(b-a,step);
        // Start assumed legal, including when a is a previously verified waypoint.
        for(int i=1;i<=n;i++){
            double t=double(i)/n;
            Q q=a+t*(b-a);State s=arm.fk(q);
            Check c=check(q,s);r.checks++;
            if(!c.ok()){
                if(record){r.direct=c.reason;r.part=c.part;r.first=t;}
                return false;
            }
        }
        if(record)r.direct="ok";
        return true;
    }
    Route plan(const Q &a,const Q &b,double remaining,uint64_t seed)const{
        Route r;
        auto setPath=[&](vector<Q> v){
            Q current=a;
            for(auto &x:v){r.length+=(x-current).norm();r.seconds+=arm.duration(x-current);current=x;}
            r.nodes=v;
        };
        if((b-a).norm()>remaining+1e-10){r.result="motion_budget";return r;}
        if(line(a,b,r,true)){r.result="direct";setPath({b});return r;}
        Rng rng(seed);bool within=false;
        for(int i=0;i<bridges;i++){
            r.tries++;
            double u=.25+.5*rng.uniform();
            Q offset=rng.noise()*sigma*(.5+double(i)/std::max(1,bridges));
            Q mid=a+u*(b-a)+offset;
            if((mid-a).norm()+(b-mid).norm()>remaining+1e-10)continue;
            within=true;
            if(line(a,mid,r,false)&&line(mid,b,r,false)){
                r.result="detour";setPath({mid,b});return r;
            }
        }
        r.result=(!within&&bridges>0)?"detour_budget":"local_fail";
        return r;
    }
};
} // namespace nbv
