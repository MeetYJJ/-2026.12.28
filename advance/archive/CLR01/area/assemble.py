#!/usr/bin/python3
from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parent)
code=Path('../archive/CUR01/curve/overlay/bounds.hpp').read_text()
part=code[code.index('    void run(const JsonV &law)'):code.rindex('};\n}')]
def sub(old,new):
    global part
    assert part.count(old)==1,old
    part=part.replace(old,new)
sub('bool refine=law["method"].asString()=="R3";','int queries=0;')
sub('        bool midpoint=law.get("mid",true).asBool();\n        double threshold=law.get("buffer",.8).asDouble();','')
sub('if(refine&&!f.fine)','if(!f.fine)')
a=part.index('                double g=r.mem.cloud.rawGap')
b=part.index('                if(f.penalty>0)',a)
part=part[:a]+'''                f.penalty=assess(r,p,law,queries);
                p.terms["base_score"]=options[first].score;
                if(!b.extra.isMember("anchor")){
                    b.extra["anchor"]=first;
                    b.extra["score0"]=options[first].score;
                    b.extra["room0"]=p.terms["room"];
                    b.extra["cost0"]=f.penalty;
                    b.extra["step0"]=p.ds;
                }
'''+part[b:]
sub('        if(refine)b.extra["fine"]=fine;','''        b.extra["fine"]=fine;b.extra["checks"]=queries;
        if(b.chosen>=0){
            auto &p=b.actions[b.chosen];
            b.extra["room"]=p.terms["room"];
            b.extra["cost"]=p.terms["cost"];
            b.extra["base_score"]=p.terms["base_score"];
            b.extra["coarse"]=p.clear;
            b.extra["score"]=p.score;
        }''')
sub('q.terms["bound_only"]=!beams[props[i].ray].exact;', 'q.terms["bound_only"]=!beams[props[i].ray].exact||!props[i].fine;')
sub('j["bound_only"]=!beams[props[i].ray].exact;','j["bound_only"]=true;')
Path('solve.hpp').write_text('''#pragma once
#include "driver.hpp"
#include "margin.hpp"
namespace snake {
struct Area:Bounded {
    using Bounded::Bounded;
    static double assess(const Request &r, Candidate &candidate,const JsonV &law,int &calls){
        const string form=law["family"].asString();
        double c=std::min(4.,candidate.clear),price=law["scale"].asDouble();
        MeasuredSpace g{r.mem.cloud};
        if(form=="tip")c=g.tip(candidate.x);
        else if(form!="coarse" && c<4.)c=g.whole(candidate.x);
        calls+=g.calls;
        double cost=reservePenalty(c,form,price);
        candidate.terms["room"]=c;
        candidate.terms["cost"]=cost;
        return cost;
    }
'''+part+'''
};
struct Chosen:Ensemble {
    using Ensemble::Ensemble;
    void decide(Bank &v)const{
        if(name!="Area")return Ensemble::decide(v);
        const string form=law["family"].asString();
        if((form!="tip"&&form!="coarse"&&form!="linear"&&form!="disk")||
           !law.isMember("scale")||law["scale"].asDouble()<0)
            throw std::logic_error("invalid reserve rule");
        if(!law.get("brute",false).asBool())return Area(v).run(law);
        // Complete enumeration: no shared bound pruning or score cache.
        const auto &r=v.r;
        V p=r.a.st.tip.p;
        W g=cap(-side(p)/std::max(50.,r.m.goal+20-p.y()),.88);
        v.sample({cap(g,.86)},12);
        int calls=0;
        for(auto &q:v.actions){
            V u=up3(q.requested,1.);
            double d=r.mem.cloud.gapLine(p,p+u*law["look"].asDouble());
            q.score=law["feed"].asDouble()*(q.ds/r.m.step)+std::min(20.,d)-
              law["beta"].asDouble()*(q.requested-r.prior).squaredNorm()-2*(q.requested-g).squaredNorm();
            q.score-=Area::assess(r,q,law,calls);
        }
        v.plan();
        if(v.chosen>=0){
            auto &q=v.actions[v.chosen];
            v.extra["slot"]=q.order;v.extra["room"]=q.terms["room"];v.extra["cost"]=q.terms["cost"];
            v.extra["score"]=q.score;
        }
    }
};
} // namespace snake
''')
s=Path('../archive/WAC01/workarc/sim.cpp').read_text()
assert s.count('Ensemble p(')==1 and s.count('"driver.hpp"')==1
Path('controller.cpp').write_text(s.replace('Ensemble p(', 'Chosen p(').replace('"driver.hpp"','"solve.hpp"'))

