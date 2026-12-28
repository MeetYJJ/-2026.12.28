// Same camera pose with opposite mid-shaft excursions, all units mm, rad.
// This test only illustrates feasibility, it does not choose a policy.
#include "observed.hpp"
#include "world.hpp"
#include "p0.hpp"
using namespace bench;
using namespace snake;
int main(){
    const auto cfg=jsonFile("config/arm.json");
    auto p=jsonFile("baseline/config/p0.json")["policy"];
    Model m(cfg);Memory mem(m,cfg["sensor"]);
    World world;
    world.box({34,80,0},{2.5,5,6},M::Identity(),"post");
    world.box({0,432,0},{180,3,180},M::Identity(),"end");
    Node start=m.node();
    mem.grid.init(start.st,"optimistic");
    JsonV out;out["scene"]=world.json();
    double minGap=1e6;
    for(int j=0;j<=12;j++){
        auto next=m.node(Q::Zero(),22*j);
        auto check=sweep(m,world,start,next);
        if(m.edge(start,next)!=OK||!check.pass)return 1;
        minGap=std::min(minGap,check.lower);
        out["history"].append(next.json(true));
        mem.update(m,next,world.sense(m.cam,next.st));start=next;
    }
    out["history_gap"]=minGap;
    out["points"]=int(mem.cloud.points.size());out["start"]=start.json(true);
    auto base=m.at(start.s);
    P0 original(base,m.cam,mem.grid,start.q,p,33452);
    Q q=Q::Zero();q[4]=.11;q[6]=-.22;q[8]=.11;
    auto left=m.node(q,start.s+22),right=m.node(-q,start.s+22);
    std::array<Node,2> goals={left,right};int pass=0;
    out["d_pos"]=(left.st.cam.p-right.st.cam.p).norm();
    out["d_rot"]=(left.st.cam.R-right.st.cam.R).norm();
    out["d_shape"]=(left.st.p[3]-right.st.p[3]).norm();
    double score=0;
    for(auto &z:goals){
        if(m.edge(start,z)!=OK)return 2;
        JsonV row=z.json(true);
        auto real=sweep(m,world,start,z);
        auto measured=sweep(m,mem.cloud,start,z,.8,.03,false);
        Proposal a;a.q=z.q;
        auto terms=original.score(a,z.st);
        row["terms"]=terms.json();
        row["map_gap"]=mem.cloud.gap(z).d;
        row["truth_gap"]=world.gap(z).d;
        row["map_pass"]=measured.pass;
        row["actual_pass"]=real.pass;
        row["certificate"]=real.lower;
        if(!real.pass){row["safe_t"]=real.last;row["until_t"]=real.first;}
        if(real.uncertain||real.pass!=measured.pass)return 3;
        if(real.pass)pass++;
        if(&z==&goals.front())score=terms.S;
        else out["d_score"]=std::abs(score-terms.S);
        out["ends"].append(row);
    }
    std::cout<<out<<"\n";
    if(pass!=1||out["d_pos"].asDouble()>1.e-10||out["d_rot"].asDouble()>1.e-10||
       out["d_score"].asDouble()>1.e-8)return 4;
}

