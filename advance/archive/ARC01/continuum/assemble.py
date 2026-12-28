#!/usr/bin/python3
"""A reproducible overlay. The selected rules, costs and action bank are imported from F01."""
from pathlib import Path
import shutil
here=Path(__file__).resolve().parent
src=here.parent/'archive/F01/src'
out=here/'build';out.mkdir(exist_ok=True)
def replace(s,a,b,v):
    left=s.index(a);right=s.index(b,left+len(a))
    return s[:left]+v+s[right:]
def change(s,a,v):
    assert s.count(a)==1,a
    return s.replace(a,v)
def part(k):return (here/(k+'.inc')).read_text()
for f in 'bank.hpp lazy.hpp inspect.hpp io.hpp engine.hpp tentacle.hpp bounds.hpp perception.hpp'.split():
    shutil.copy2(src/f,out/f)
s=(src/'model.hpp').read_text()
s=replace(s,'inline double maxBend','struct Model;',part('arc'))
s=change(s,'struct Node {','struct Node {\n    std::array<Arc,5> arc;')
s=change(s,'if(detail){for(auto &x:st.p)', '''if(detail){
            for(auto &s:arc)for(int k=0;k<12;k++)v["arc"].append(arr(s.at(k/12.)));
            v["arc"].append(arr(st.p[5]));
            for(auto &x:st.p)''')
s=change(s,'v["line"].append(arr(x));v["cable"]','v["line"].append(arr(x));\n            v["cable"]')
s=change(s,'int budget,bridges;', 'int budget,bridges;bool smoothed=false;')
s=change(s,'spacing=t["cloud_spacing"]','smoothed=t.get("smooth_follow",false).asBool();spacing=t["cloud_spacing"]')
s=replace(s,'    // Four antagonistic','    Node interp',part('backbone'))
s=replace(s,'        // Kept explicit','// Distance oracle',part('checks'))
s=change(s,'a.uncertain=false; a.link=v.link;', 'a.uncertain=v.unresolved; a.link=v.link;')
(out/'model.hpp').write_text(s)
s=(src/'shape.hpp').read_text()
s=replace(s,'// Build a 5-link','inline Reason forward',part('chain'))
(out/'shape.hpp').write_text(s)
s=(src/'observed.hpp').read_text()
s=replace(s,'    WitnessPoint gap','    template<class F> void box',part('samples'))
(out/'observed.hpp').write_text(s)
s=(src/'world.hpp').read_text()
s=replace(s,'    WitnessPoint gap','    // Range along',part('world'))
(out/'world.hpp').write_text(s)
s=(src/'policy.hpp').read_text()
for name in ['refine.hpp','work_lp.hpp','variants.hpp']:s=change(s,'#include "'+name+'"\n','')
s=replace(s,'    template<class P> void transfer','    void base','')
s=replace(s,'        if(name=="Coverage"','        Rng noise','')
s=replace(s,'    void propose','        if(name=="R4")','    void decide(Bank &v)const{\n')
s=change(s,'        propose(v);v.plan();','        base(v);v.plan();')
s=change(s,'if(name=="R2"||name=="R3")','if(name=="R2")')
(out/'policy.hpp').write_text(s)
s=(src/'sim.cpp').read_text()
s=change(s,'        return runEpisode','''        const std::set<string> allowed={"H0","R1","R2","R4","TBSc","TBS","Straight","Axial","Contour","Q8","Deep","Random"};
        if(!allowed.count(p.name))throw std::runtime_error("selector not validated with continuous backbone");
        return runEpisode''')
(out/'pcc.cpp').write_text(s)

