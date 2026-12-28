#!/usr/bin/python3
"""Extend only the offline contact witness search. Assert the exact patch."""
from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parents[2])
out=Path('audit/accurate')
s=Path('audit/arc_guard.cpp').read_text()
def patch(text,a,b):
    assert text.count(a)==1,(a,text.count(a))
    return text.replace(a,b)
s=patch(s,'    double witness(const Section &q)const{',(out/'method.inc').read_text()+'    double witness(const Section &q)const{')
s=patch(s,'    int edges=0,','    J refinement;\n    int edges=0,')
s=patch(s,'hit=geometry.at(r["obj"].asInt()).witness(v.sec.at(r["link"].asInt()));',
   '''refinement=geometry.at(r["obj"].asInt()).refine(v.sec.at(r["link"].asInt()));
                            hit=refinement["contact_high"].asDouble();''')
s=patch(s,'        J v;\n        v["steps"]','        J v=refinement;\n        v["steps"]')
(out/'guard.cpp').write_text(s)
s=Path('audit/prove_arcs.py').read_text()
s=patch(s,"parents[1]/'scripts'","parents[2]/'scripts'")
for a,b in [('audit/arc_guard.cpp','audit/accurate/guard.cpp'),('audit/prove_arcs.py','audit/accurate/runner.py'),
            ('audit/arc_guard','audit/accurate/guard'),('data/arc_guard','data/arc_refined'),('analysis/arc_guard','analysis/arc_refined')]:
    s=patch(s,"'"+a+"'","'"+b+"'")
s=patch(s,"    save_csv(folder/'episodes.csv.gz',output)",
 '''    names=sorted(set().union(*(v.keys() for v in output)))
    save_csv(folder/'episodes.csv.gz',({k:v.get(k,'') for k in names} for v in output))
    flagged=[v for v in output if v.get('old_missed')]
    events=[v for v in output if v.get('contact')]
    for v in events:
        assert v['contact_high']-v['contact_low']<1.e-9
    save_csv(folder/'witnesses.csv',events)
    save_csv(folder/'missed.csv',flagged)
    print('WITNESSES',name,len(events),'previous misses',len(flagged),'high > 0',sum(v['contact_high']>0 for v in events),flush=True)''')
s=patch(s,"save_csv(folder/'exceptions.csv',[r for r in output if r['unproved']])",
 """save_csv(folder/'exceptions.csv',({k:v.get(k,'') for k in names} for v in output if v['unproved']))""")
(out/'runner.py').write_text(s)

