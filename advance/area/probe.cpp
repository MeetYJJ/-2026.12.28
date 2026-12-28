// Standalone measured-clearance test fixture. No world or sensor code.
#include "margin.hpp"
#include "io.hpp"
int main(){
    using namespace snake;
    Model m(jsonFile("config/arm.json"));
    return streamio::run([&](const JsonV &job){
        Node x=m.node(readVec<10>(job["q"]),job["s"].asDouble());
        Cloud c(m);
        for(auto &p:job["points"])c.points.push_back(readVec<3>(p));
        c.build();
        MeasuredSpace e{c},g{c};
        JsonV t;
        t["coarse"]=c.gap(x).d;
        t["tip"]=e.tip(x);t["whole"]=g.whole(x);t["calls"]=g.calls;
        t["score"]=reservePenalty(g.best,"disk",6.);
        for(const auto&s:x.arc){
            JsonV b;
            b["p"]=arr(s.origin);b["u"]=arr(s.u);b["n"]=arr(s.n);
            b["L"]=s.length;b["angle"]=s.theta;
            t["arcs"].append(b);
        }
        return t;
    });
}
