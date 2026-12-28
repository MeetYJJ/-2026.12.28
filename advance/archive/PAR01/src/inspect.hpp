#pragma once
#include "bounds.hpp"
namespace snake {
// Candidate-dependent observation of the unseen rim of the prospective
// insertion envelope. This selector only sees measured cells, poses and
// kinematics. It never requests a synthetic ray into an actual scene.
inline bool field(const Camera &c,const Pose &v,const V &p){
    V d=v.R.transpose()*(p-v.p);
    return d.y()>0&&d.norm()<=c.far&&
           std::abs(d.x())<=d.y()*c.tx*(1.-1./c.w)&&std::abs(d.z())<=d.y()*c.tz*(1.-1./c.h);
}
inline bool predictedClear(const Memory &mem,const Pose &at,const V &x){
    V d=x-at.p;double norm=d.norm();
    bool visible=norm>1e-9;
    if(visible)mem.grid.g.ray(at.p,d/norm,0,norm,[&](int k,double,double){
        visible=mem.grid.label[k]!=occupied;return visible;
    });
    return visible;
}
inline vector<V> missingRim(const Request &r,const W &u){
    vector<V> pts;
    M basis=look(up3(u,1.));
    auto &map=r.mem.grid;
    for(double y:{66.,80.,96.})for(int j=0;j<16;j++){
        V q=r.a.st.tip.p+y*up3(u,1)+r.m.arm.r*(basis*up3(unit2(j*2*pi/16)));
        int k=map.g.key(q);
        if(q.y()>r.m.goal+r.m.arm.r||k<0||map.label[k]!=unknown)continue;
        bool unseen=true;
        for(auto &p:r.mem.visited)if(field(r.m.cam,p,q)){unseen=false;break;}
        if(unseen)pts.push_back(q);
    }
    return pts;
}
inline int observable(const Request &r,const vector<V> &missing,const Pose &x){
    int n=0;
    for(auto &p:missing)if(field(r.m.cam,x,p)&&predictedClear(r.mem,x,p))n++;
    return n;
}
struct Inspect:Bounded{
    explicit Inspect(Bank &v):Bounded(v){}
    void run(const JsonV &law){
        Bounded::run(law);
        if(b.chosen<0||b.actions[b.chosen].ds<1||r.mem.visited.size()>r.track.path.size())return;
        if(r.a.s+(r.left()-1)*r.m.step+r.m.arm.base.y()+5*r.m.arm.L<r.m.goal)return;
        int k=law.get("needed",4).asInt();
        double weight=law.get("lateral",3.).asDouble();
        int base=b.chosen;
        auto targets=missingRim(r,b.actions[base].requested);
        b.extra["missing"]=int(targets.size());
        if(int(targets.size())<k)return;
        auto ref=b.actions[base].x;
        int direct=observable(r,targets,ref.st.cam);
        b.extra["ordinary"]=direct;
        if(int(targets.size())-direct<k)return;
        vector<int> rank;
        int newStart=b.attempts;
        for(int i=0;i<int(options.size());i++){
            auto &t=options[i];
            if(t.ds>0)continue;
            int id=ensure(i);if(id<0)continue;
            auto &item=b.actions[id];
            int gain=observable(r,targets,item.x.st.cam);
            double dist=(side(item.x.st.tip.p)-side(ref.st.tip.p)).norm();
            double score=gain-weight*dist/r.m.step;
            item.terms["visible_rim"]=gain;item.terms["extra"]=score-direct;
            if(score-direct>=k){rank.push_back(id);item.score=score;}
        }
        b.extra["inspected"]=b.attempts-newStart;b.extra["deferred"]=int(options.size())-b.attempts;
        if(b.details){
            JsonV deferred(Json::arrayValue);
            for(auto &j:b.extra["deferred_list"])if(options.at(j["slot"].asInt()).checked==-2)deferred.append(j);
            b.extra["deferred_list"]=deferred;
        }
        std::stable_sort(rank.begin(),rank.end(),[&](int i,int j){return b.actions[i].score>b.actions[j].score;});
        int n=0;
        for(int id:rank){
            auto &p=b.actions[id];p.rank=n++;
            if(!b.connect(p))continue;
            b.extra["peek"]=true;b.extra["before"]=base;b.extra["old_u"]=arr(b.actions[base].requested);
            b.extra["slot"]=p.order;
            for(auto &z:targets)b.extra["rim"].append(arr(z));
            b.chosen=id;b.path=p.via;b.path.push_back(p.x);p.origin="peek";
            return;
        }
    }
};
} // namespace snake
