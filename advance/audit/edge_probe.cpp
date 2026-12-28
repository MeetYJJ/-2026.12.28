// Same switch, same camera, full and truncated histories.
// The fixed command is an adversarial diagnostic, never an algorithm result.
#include "bank.hpp"
#include "world.hpp"
#include <stdexcept>
using namespace bench;
using namespace snake;
JsonV probe(const Model &m,const World &scene,const Memory &history,
            const Node &a,const Node &b,int tick,int stream,bool detail=false){
    Track track;
    Request req{m,a,history,track,W::Zero(),tick,uint64_t(stream)};
    Bank p(req,true);
    auto idx=p.direct(b.q,b.s-a.s,"endpoint");
    if(idx>=0)p.actions[idx].score=1;
    p.plan();
    JsonV r;
    r["stream"]=stream;r["status"]=p.error;r["index"]=idx;
    r["direct"]=idx>=0&&p.actions[idx].bridges==0;
    r["trials"]=idx>=0?p.actions[idx].bridges:0;
    if(detail){
        r["G0"]=p.hadGap;r["margin"]=p.margin;r["G1"]=history.cloud.gap(b).d;
        r["Gmid"]=history.cloud.gap(m.interp(a,b,.5)).d;
        r["map_size"]=int(history.cloud.points.size());
    }
    if(p.chosen>=0){
        auto old=a;double mn=1e4;
        r["status"]="arrived";
        for(const auto &y:p.path){
            if(m.edge(old,y)!=OK)throw std::runtime_error("drive");
            if(!sweep(m,history.cloud,old,y,p.margin,.03,false).pass)throw std::runtime_error("planner");
            if(detail)r["path"].append(y.json(true));
            auto u=sweep(m,scene,old,y);
            mn=std::min(mn,u.lower);
            if(!u.pass){
                r["status"]=u.uncertain?"uncertified":"contact";
                r["t"]=u.first;r["prev"]=u.last;r["link"]=u.link;break;
            }
            old=y;
        }
        if(r["status"]=="arrived")r["lower_mm"]=mn;
    }
    return r;
}
int main(int argc,char **argv){
    auto cfg=jsonFile("config/arm.json");int ratio=argc>1?atoi(argv[1]):1;
    int count=argc>2?atoi(argv[2]):128;
    if(ratio<1||ratio>4||count<1||count>1000)return 2;
    cfg["sensor"]["width"]=64*ratio;cfg["sensor"]["height"]=48*ratio;
    Model m(cfg);
    World w;
    w.box({0,168,59.30},{.80,2,30},M::Identity(),"fin");
    w.box({0,432,0},{170,3,170},M::Identity(),"end");
    Memory mem(m,cfg["sensor"]),once(m,cfg["sensor"]);
    auto a=m.node();
    Q q=Q::Zero();q[8]=-.125;
    mem.grid.init(a.st,"optimistic");
    JsonV doc;doc["source"]=w.json();doc["n"]=count;doc["ratio"]=ratio;
    for(int j=0;j<=9;j++){
        auto x=j==0?a:m.node(q,22*j);
        auto u=sweep(m,w,a,x);
        if(m.edge(a,x)!=OK||!u.pass)throw std::runtime_error("prefix");
        auto dep=w.sense(m.cam,x.st);
        mem.update(m,x,dep);
        JsonV row=x.json(true);row["known"]=int(mem.cloud.points.size());
        row["gap"]=w.gap(x).d;row["lower"]=u.lower;
        int hits=0;
        for(size_t k=0;k<dep.size();k++){
            if(dep[k]<=0)continue;
            double d=w.geom[0].ray(x.st.cam.p,x.st.cam.R*m.cam.rays[k]);
            if(std::abs(d-dep[k])<1e-8)hits++;
        }
        row["hits"]=hits;doc["history"].append(row);a=x;
        if(j==9){once.grid.init(a.st,"optimistic");once.update(m,a,dep);}
    }
    auto b=m.node(-q,a.s);
    doc["goal"]=b.json(true);
    doc["gap"]=w.gap(b).d;
    doc["endpoint_slew"]=peak(a.l-b.l);doc["drive"]=label(m.edge(a,b));
    if(m.edge(a,b)!=OK||w.gap(b).d<=0||w.gap(m.interp(a,b,.5)).d>=0)return 3;
    for(double tol:{.2,.02,.002,.0002,.00002,.000002}){
        auto h=sweep(m,w,a,b,0,tol);JsonV r;r["tol"]=tol;r["previous"]=h.last;r["hit"]=h.first;
        r["eval"]=h.eval;r["uncertain"]=h.uncertain;r["link"]=h.link;
        r["hit_gap"]=w.gap(m.interp(a,b,h.first)).d;
        r["previous_gap"]=w.gap(m.interp(a,b,h.last)).d;
        if(h.uncertain||h.pass||h.last>=h.first||r["hit_gap"].asDouble()>0||r["previous_gap"].asDouble()<=0)return 4;
        doc["sweep"].append(r);
    }
    for(int j=0;j<=1000;j++){
        double t=j/1000.;auto x=m.interp(a,b,t);
        JsonV r;r["t"]=t;r["real"]=w.gap(x).d;r["map"]=mem.cloud.gap(x).d;
        r["single"]=once.cloud.gap(x).d;
        r["spool"]=peak(x.l);r["slew"]=peak(x.l-a.l);
        doc["linear"].append(r);
    }
    for(int mode=0;mode<2;mode++){
        auto &map=mode?once:mem;
        string name=mode?"single":"full";
        std::map<string,int> counts;
        for(int j=0;j<count;j++){
            auto r=probe(m,w,map,a,b,9,j);
            string status=r["status"].asString();
            if(!counts[status]++)doc[name]["examples"][status]=probe(m,w,map,a,b,9,j,true);
            doc[name]["trials"].append(r);
        }
        for(auto &x:counts)doc[name]["counts"][x.first]=x.second;
    }
    Json::StreamWriterBuilder bld;bld["indentation"]="";
    std::cout<<Json::writeString(bld,doc)<<"\n";
}

