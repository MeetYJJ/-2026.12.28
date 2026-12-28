#!/usr/bin/python3
"""Assemble one entry point into a byte-checked copy of F01's episode loop."""
from pathlib import Path
import subprocess,os
os.chdir(Path(__file__).resolve().parents[1])
subprocess.run(['sha256sum','--quiet','-c','manifests/rejoin-plan.lock'],check=True)
src=Path('archive/F01/src/engine.hpp').read_text()
def swap(before,after):
    global src
    assert src.count(before)==1,before
    src=src.replace(before,after)
swap('template<class Selector> JsonV runEpisode(', '#include "history.inc"\ntemplate<class Selector> JsonV resumeEpisode(')
swap('bool full=false,bool one=false){',
'''const Node &initial,int begin,const History &measured,const History &visited,
                        const History &traced,const History &dir){
    constexpr bool full=false,one=false;''')
swap('Node current=m.node();','Node current=initial;')
swap('Memory mem(m,sensor);mem.grid.init(current.st,"optimistic");',
'''Memory mem(m,sensor);
    // Keep the DDA bound to the new grid. Never copy its internal reference.
    mem.grid=measured.mem.grid;mem.roi=measured.mem.roi;mem.cloud=measured.mem.cloud;
    mem.visited=visited.mem.visited;''')
swap('Track track{{current.st.tip.p}};','Track track=traced.track;')
swap('W prior=W::Zero();','W prior=dir.prior;')
swap('for(int tick=0;tick<m.budget;tick++){','for(int tick=begin;tick<m.budget;tick++){')
# Track ROI as a property of this suffix, starting with the shared exposure.
swap('if(tick==0)nROI=mem.roi;', 'if(tick==begin)nROI=mem.roi;')
Path('rejoin/resume.hpp').write_text(src)
subprocess.run('g++ -std=c++17 -O3 -Wall -Wextra -Wno-class-memaccess -ffp-contract=off -Wpedantic -Iarchive/F01/baseline -I/usr/include/eigen3 -I/usr/include/jsoncpp -DEIGEN_DONT_PARALLELIZE -Iarchive/F01/src rejoin/main.cpp -ljsoncpp -o rejoin/sim'.split(),check=True)
