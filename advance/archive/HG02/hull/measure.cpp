// Retrospective reconstruction of the logged rays. The scene is supplied
// only to the depth renderer. Each observation update and contradiction
// check receives the camera state and its measured ranges.
#include "support.hpp"
#include "world.hpp"
#include "io.hpp"
using namespace bench;
using namespace snake::aperture;
struct Inspector {
    Support map;
    std::vector<std::pair<W,int>> measured;
    int first=-1;
    void receive(const Request &r){
        map.observe(r);
        const Pose &c=r.a.st.cam;
        for(size_t i=0;i<r.mem.z.size();i++){
            double d=r.mem.z[i];
            if(d<=0)continue;
            V p=c.p+d*(c.R*r.m.cam.rays[i]);
            if(p.y()>=front && p.y()<=limit)
                measured.emplace_back(side(p),r.tick);
        }
    }
    void negative(JsonV &out,const W& d)const{
        int start=100,total=0;double closest=inf;
        for(const auto &u:measured){
            double gap=(u.first-d).norm()-radius(d);
            closest=std::min(closest,gap);
            if(gap< -1e-6){start=std::min(start,u.second);total++;}
        }
        out["visible_return"]=int(measured.size());out["conflict"]=total;
        out["first_conflict"]=total?start:-1;
        if(closest<inf)out["closest_gap"]=closest;
    }
};
double miss(double need,double bound){return std::min(45.,std::max(need-bound,0.));}
int main(){
    auto config=jsonFile("config/arm.json");Model m(config);
    return streamio::run([&](const JsonV &j){
        World world=World::parse(j["scene"]);JsonV ret;Inspector inspection;Support &s=inspection.map;
        Memory memory(m,config["sensor"]);Track track{{m.node().st.tip.p}};
        int tick=0;
        for(const auto &f:j["frames"]){
            Node a=m.node(readVec<10>(f["q"]),0.);
            if((a.st.cam.p-readVec<3>(f["eye"])).norm()>1e-8)throw std::runtime_error("camera mismatch");
            if((a.st.cam.front()-readVec<3>(f["axis"])).norm()>1e-8)throw std::runtime_error("camera axis");
            memory.z=world.sense(m.cam,a.st);
            if(f["masked"].asBool())std::fill(memory.z.begin(),memory.z.end(),-1.);
            Request r{m,a,memory,track,W::Zero(),tick,0};
            auto before=s.lower();double predicted=0;
            W c=readVec<2>(f["center"]);
            auto req=s.need(c);
            if(tick>0)predicted=s.value(r,a.st.cam,before,req);
            inspection.receive(r);
            if(s.returns!=f["cross"].asInt())throw std::runtime_error("crossing count");
            auto now=s.lower();
            auto best=s.certify(now);
            if(inspection.first<0&&best.worst>1.e-6)inspection.first=tick;
            JsonV step;step["tick"]=tick;
            if(tick>0){
                double actual=0;
                for(int j=0;j<aperture::count;j++)actual+=miss(req[j],before[j])-miss(req[j],now[j]);
                step["forecast"]=predicted;step["realized"]=actual;
                if(f.isMember("score")&&std::abs(f["score"].asDouble()-predicted)>1.e-6)
                    throw std::runtime_error("forecast");
            }
            step["slack"]=best.worst;step["d"]=arr(best.d);
            if(f.isMember("solution")){
                if((best.d-readVec<2>(f["solution"])).norm()>1e-7||std::abs(best.worst-f["bound"].asDouble())>1.e-6)
                    throw std::runtime_error("final certificate");
                inspection.negative(ret,best.d);
                auto goal=Support::need(best.d);std::array<int,parts> holes{};
                int negative=0;
                for(int l=0;l<aperture::count;l++){
                    if(now[l]<goal[l]+1.e-6)negative++;
                    for(int k=0;k<parts;k++)if(s.measured[k][l]<goal[l]+1.e-6)holes[k]++;
                }
                ret["missing"]=negative;ret["by_depth"]=arr(holes);
                if(j["details"].asBool()){ret["lower"]=arr(now);ret["needed"]=arr(goal);ret["raw"]=s.proof();}
            }
            ret["profile"].append(step);
            if(j["details"].asBool()){
                ret["sections"].append(arr(now));
                ret["depth"].append(arr(memory.z));
            }
            tick++;
        }
        ret["first"]=inspection.first;
        return ret;
    });
}

