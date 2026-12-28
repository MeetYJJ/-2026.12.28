#!/usr/bin/python3
"""Derive one opt-in deadline test from the frozen common local planner.
There is no duplicated path search or access to geometry in the new check."""
from pathlib import Path
here=Path(__file__).resolve().parent
upstream=here.parent/'archive/JCT01/junction/edition'
out=here/'edition'
out.mkdir(exist_ok=True)
needle='    bool connect(Candidate &p){'
wrapper='''    bool useDeadline=false;
    int expired=0,initialLate=-1;
    double firstSlack=inf;
    // Record the first rejected feasible command. When it is rejected,
    // the queue continues with the original scoring and random stream.
    bool connect(Candidate &p){
        if(!geometric(p))return false;
        if(!useDeadline)return true;
        int turns=r.left()-1;
        if(turns<0)throw std::logic_error("zero actions left");
        const auto &m=r.m;
        double carriage=std::min(m.feedCap,p.x.s+turns*m.stepCap);
        double y=turns==0?p.x.st.tip.p.y():m.arm.base.y()+carriage+5.*m.arm.L;
        double slack=y-m.goal;
        if(slack>=-1.e-7)return true;
        if(!expired++){initialLate=p.order;firstSlack=slack;}
        p.terms["expired"]=slack;
        return false;
    }
    bool geometric(Candidate &p){'''
for f in sorted(upstream.glob('*.hpp')):
    t=f.read_text()
    if f.name=='bank.hpp':
        assert t.count(needle)==1
        t=t.replace(needle,wrapper)
    out.joinpath(f.name).write_text(t)
assert len(list(upstream.glob('*.hpp')))==len(list(out.glob('*.hpp')))>10

