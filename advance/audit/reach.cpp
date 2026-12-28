// Single-reference boundary probe. All legacy solver formulas come from
// the frozen implementation. Only the nominal camera target is imposed.
#define main saved_snapshot_entry
#include "../snapshot/poses.cpp"
#undef main
namespace bench {
JsonV imposed(const Model &m,const JsonV &sensor,const JsonV &p,const JsonV &input){
    World w=World::parse(input["scene"]);
    Memory mem(m,sensor);
    auto x=m.node();mem.grid.init(x.st,"optimistic");
    mem.update(m,x,w.sense(m.cam,x.st));
    Track tr{{x.st.tip.p}};
    Request r{m,x,mem,tr,W::Zero(),0,input["stream"].asUInt64()};
    const double d=m.step;
    Pose goal{x.st.cam.p+(d+input["excess"].asDouble())*V::UnitY(),x.st.cam.R};
    Arm arm=m.at(x.s);
    JsonV ans;ans["camera"]=goal.json();ans["roi0"]=mem.roi;ans["start"]=x.json();
    J h=x.st.jac(100.);
    Eigen::JacobiSVD<J> svd(h);ans["sigma"]=arr(svd.singularValues());
    ans["axial_row"]=h.row(1).norm();
    for(string name:{"A","AR","noNoise","P0"}){
        JsonV par=p;par["method"]=name;
        Methods chooser(arm,m.cam,mem.grid,x.q,par,r.rng);
        auto predicted=chooser.predict.evaluate(x.st.cam,goal);
        chooser.refs.push_back({goal,predicted,-1});
        JsonV part;part["nominal"]=predicted.json();
        Run z(r);z.kind=name;
        for(int i=0;i<ATTEMPTS;i++){
            double feed=d;
            Proposal q=(name=="A"||name=="AR")?z.ik(chooser,i,feed,false):chooser.generate(i);
            JsonV trial;trial["q"]=arr(q.q);trial["solved"]=q.solved;
            trial["norm"]=q.guide.norm();trial["iter"]=q.iters;trial["eps"]=q.eps.norm();
            if(q.solved){
                int k=z.b.direct(q.q,d,"boundary",0);trial["option"]=k;
                if(k>=0){
                    auto &c=z.b.actions[k];auto score=chooser.score(q,c.x.st);c.score=score.S;c.terms=score.json();
                }
            }else{z.b.attempts++;z.b.reject(NO_VALUE);}
            part["attempts"].append(trial);
        }
        z.b.plan();
        part["plan"]=z.b.report();
        Evaluate eval(w,r);
        for(int k=0;k<int(z.b.actions.size());k++){
            auto &c=z.b.actions[k];auto item=c.json();
            item["pos"]=(c.x.st.cam.p-goal.p).norm();
            item["rot"]=angle(c.x.st.cam,goal)/deg;
            item["result"]=eval.execute(c,k==z.b.chosen);
            part["endpoints"].append(item);
        }
        ans["records"][name]=part;
    }
    return ans;
}
}
int main(){
    using namespace bench;
    auto conf=jsonFile("config/arm.json"),p=jsonFile("baseline/config/p0.json")["policy"];
    p["compare"]=jsonFile("baseline/config/comparison.json");Model m(conf);
    return streamio::run([&](const JsonV &j){return imposed(m,conf["sensor"],p,j);});
}

