// Offline saved-policy re-evaluation. Only the sensor reads the world.
#include "section.hpp"
#include "../archive/JCT01/junction/transfer.hpp"
#include "engine.hpp"
#include "io.hpp"
namespace snake {
using namespace aperture;
struct Detail:Transfer {
    using Transfer::Transfer;
    mutable Sections<6> a;
    mutable Sections<30> b;
    mutable Sections<120> c;
    mutable JsonV solution,dead;
    mutable bool exceeded=false;
    void record(const Row &h,string name)const{
        auto &v=solution[name];
        auto x=Support::certify(h),y=untilTurn(h);
        v["full"]=x.worst;v["short"]=y.worst;
        v["full_d"]=arr(x.d);v["short_d"]=arr(y.d);
    }
    void decide(Bank &z)const{
        const auto &r=z.r;
        bool inspect=!committed;
        if(inspect){a.add(r);b.add(r);c.add(r);}
        Transfer::decide(z);
        if(inspect&&r.tick==8){
            if(map.lower()!=a.row())throw std::runtime_error("reference mismatch");
            record(a.row(),"6");record(b.row(),"30");record(c.row(),"120");
        }
        if(!free || z.chosen<0 || exceeded)return;
        const auto &m=r.m;
        auto future=[&](const Node &x){return std::min(m.feedCap,x.s+(r.left()-1)*std::min(m.step,m.stepCap))-30.-m.goal;};
        const auto &chosen=z.actions.at(z.chosen);
        if(future(chosen.x)>=-1.e-7)return;
        exceeded=true;
        const auto &a=r.a;
        W goal=cap(-side(a.st.tip.p)/std::max(50.,m.goal+20-a.st.tip.p.y()),.88);
        Bank obs(r);
        obs.sample({cap(goal,.86)},12);
        bool found=false;
        int count=0,direct=0,via=0;double score=-1.e9,bestFeed=0.,maxSlack=-1.e6;
        for(auto &p:obs.actions){
            if((p.x.q-chosen.x.q).norm()<1.e-7&&std::abs(p.x.s-chosen.x.s)<1.e-7)found=true;
            double slack=future(p.x);
            if(slack< -1.e-7)continue;
            count++;
            if(!obs.connect(p))continue;
            if(p.via.empty())direct++;else via++;
            double g=r.mem.cloud.gapLine(a.st.tip.p,a.st.tip.p+up3(p.requested,1)*80.);
            double s=12.*(p.ds/m.step)+std::min(20.,g)-2.*(p.requested-r.prior).squaredNorm()-2.*(p.requested-goal).squaredNorm();
            score=std::max(score,s);bestFeed=std::max(bestFeed,p.ds);maxSlack=std::max(maxSlack,slack);
        }
        if(!found||obs.attempts!=135)throw std::runtime_error("candidate mismatch");
        dead["tick"]=r.tick;dead["before"]=a.s;dead["ds"]=chosen.ds;
        dead["slack"]=future(chosen.x);dead["endpoints"]=count;dead["straight"]=direct;
        dead["via"]=via;dead["score"]=chosen.score;dead["alt"]=score;
        dead["maxfeed"]=bestFeed;dead["best"]=maxSlack;
    }
};
}
int main(){
    using namespace bench;
    auto config=jsonFile("config/arm.json");
    auto legacy=jsonFile("baseline/config/p0.json")["policy"];
    legacy["compare"]=jsonFile("baseline/config/comparison.json");
    return streamio::run([&](const JsonV&j){
        auto c=config;if(j.isMember("override"))merge(c,j["override"]);
        Model m(c); Detail p(j["policy"],legacy);
        auto scene=World::parse(j["scene"]);
        auto out=runEpisode(m,c["sensor"],scene,p,j["stream"].asUInt64());
        out["measurement"]=p.solution;out["dead"]=p.dead;
        return out;
    });
}
