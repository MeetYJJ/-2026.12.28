// Replay only a common measured history. No predicted or unexecuted pose
// is ever passed to the sensor. Cross occupancy with representative identity.
#include "dual.hpp"
#include "engine.hpp"
#include "io.hpp"
namespace pointstudy {
using namespace bench;
void require(bool x,const char *m){if(!x)throw std::runtime_error(m);}
struct Pick {
    JsonV j;
    W u=W::Zero();
    double ds=0;
};
Pick select(Memory &mem, const Cloud &c,const JsonV &law,const Request &req,const JsonV &legacy){
    mem.steering=c;
    Bank bank(req);
    Horizon policy(law,legacy);
    policy.decide(bank);
    Pick out;
    out.j["plan"]=bank.report();
    out.j["path"]=JsonV(Json::arrayValue);
    if(bank.chosen>=0){
        auto &e=bank.actions[bank.chosen];
        out.u=e.requested;out.ds=e.ds;
        for(auto &p:bank.path)out.j["path"].append(p.json());
    }
    return out;
}
// A separate scalar reference to check the minimum over every kept point.
// Do not use the production BVH, witnesses or score pruning here.
double gap(const Cloud &c,const V &start,const V &d){
    double best=(85.+c.r)*(85.+c.r);
    for(const auto &p:c.points){
        V t=p-start;
        double z=std::max(0.,std::min(1.,t.dot(d)/d.squaredNorm()));
        best=std::min(best,(t-z*d).squaredNorm());
    }
    return std::sqrt(best)-c.r;
}
double value(const Cloud &c,const Request &r,const Pick &act,bool two){
    const V &p=r.a.st.tip.p;
    const W &u=act.u;
    V line=up3(u,1);
    W goal=cap(-side(p)/std::max(50.,r.m.goal+20-p.y()),.88);
    double score=12.*(act.ds/r.m.step)+std::min(20.,gap(c,p,line*80.))
                 -2.*(u-r.prior).squaredNorm()-2.*(u-goal).squaredNorm();
    if(two)score-=.5*std::min(20.,std::max(0.,-gap(c,p,line*128.)));
    return score;
}
JsonV intervene(const JsonV &j, const JsonV &config,const JsonV &legacy){
    auto cfg=config;
    merge(cfg,j["override"]);Model m(cfg);
    auto w=World::parse(j["scene"]);
    Memory mem(m,cfg["sensor"]);Node cur=m.node();
    mem.grid.init(cur.st,"optimistic");
    Track track{{cur.st.tip.p}};
    W prior=W::Zero();JsonV res;
    auto &h=j["prefix"];int tick=int(h.size())-1;
    require(tick>=14&&tick<m.budget,"bad intervention time");
    mem.views=j["views"].asBool();mem.insert=j["insert"].asBool();
    for(int k=0;k<=tick;k++){
        auto &row=h[k];Q q;
        for(int n=0;n<10;n++)q[n]=row["q"][n].asDouble();
        double s=row["feed"].asDouble();
        bool forward=(s-cur.s)>1.e-6;
        cur=m.node(q,s);
        if(forward){
            auto &prev=track.path.back();double dy=cur.st.tip.p.y()-prev.y();
            if(dy>1.)prior=cap((side(cur.st.tip.p)-side(prev))/dy,.95);
            track.put(cur.st.tip.p);
        }
        auto f=mem.update(m,cur,w.sense(m.cam,cur.st));
        require(fov(mem.grid,f)==row["observation"],"changed sensor summary");
        require(mem.roi==row["seen"].asInt(),"changed ROI");
        require(int(mem.cloud.points.size())==row["all"].asInt(),"changed full points");
        require(int(mem.steering.points.size())==row["kept"].asInt(),"changed retained points");
    }
    const Cloud &F=mem.cloud;Cloud O(m),R(m),M(mem.steering);
    int changed=0;double move=0.;
    for(const V &p:F.points){
        auto it=M.voxels.find(Cloud::pack((p/m.spacing).array().floor().cast<int>()));
        if(it==M.voxels.end())R.add(p);
        else{
            auto &x=M.points[it->second];double d=(x-p).norm();
            move=std::max(move,d);changed+=d>1.e-10;
            R.add(x);O.add(p);
        }
    }
    R.build();O.build();
    require(move<=std::sqrt(3.)*2.6+1.e-9&&O.points.size()==M.points.size()&&R.points.size()==F.points.size(),"voxel subset");
    res["full"]=int(F.points.size());res["kept"]=int(M.points.size());
    res["moved"]=changed;res["max_mm"]=move;
    auto &law=j["controller"];bool two=law["method"].asString()=="Dual";
    require(two||law["method"].asString()=="R2","bad controller");
    Request rq{m,cur,mem,track,prior,tick,j["stream"].asUInt64()+uint64_t(tick)*1000033ULL};
    const Cloud *c[]={&F,&O,&R,&M};
    double err=0.,change=0.;int checked=0;
    for(int i=0;i<4;i++){
        auto a=select(mem,*c[i],law,rq,legacy);
        if(!a.j["path"].empty()){
            double v[4];
            for(int b=0;b<4;b++){
                v[b]=value(*c[b],rq,a,two);
                a.j["score"].append(v[b]);
            }
            err=std::max(err,std::abs(v[i]-a.j["plan"]["score"].asDouble()));
            change=std::max({change,std::abs(v[0]-v[2]),std::abs(v[1]-v[3])});
            require(v[0]<=v[1]+1.e-8&&v[2]<=v[3]+1.e-8,"violated deletion order");
            checked++;
        }
        res["runs"].append(a.j);
    }
    require(err<1.e-8&&change<=(two?1.5:1.)*move+1.e-8,"inconsistent line score or geometric bound");
    res["max_error"]=err;res["max_score"]=change;res["selected"]=checked;
    return res;
}
}
int main(){
    using namespace pointstudy;
    auto c=jsonFile("config/arm.json");auto p=jsonFile("baseline/config/p0.json")["policy"];
    p["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV &a){return intervene(a,c,p);});
}

