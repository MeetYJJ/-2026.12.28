#!/usr/bin/python3
from pathlib import Path
folder=Path(__file__).resolve().parent
src=(folder.parent/'snapshot/poses.cpp').read_text()
def once(a,b):
    global src
    assert src.count(a)==1
    src=src.replace(a,b)
once('#include "policy.hpp"','#include "solver.hpp"')
once('        int best=-1;', '''        ConstrainedIK more(b,p,kind);
        if(more.block){total=ms(t);refs=std::move(p.refs);return;}
        int best=-1;''')
once('            auto x=exact||relax?ik(p,i,ds,kind=="ARflex"):p.generate(i);',
     '''            auto x=more.enabled?more.solve(i,ds):(more.compensate?more.shifted(i,ds):
                  (exact||relax?ik(p,i,ds,kind=="ARflex"):p.generate(i)));''')
(folder/'poses.cpp').write_text(src)

