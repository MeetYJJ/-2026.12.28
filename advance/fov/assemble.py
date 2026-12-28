#!/usr/bin/python3
"""Port the archived ASK01 one-exposure interventions to CUR03.
The PS/PF optional rigid pose controls are not part of this experiment."""
from pathlib import Path
here=Path(__file__).resolve().parent
ask=(here.parent/'archive/ASK01/matched/sim.cpp').read_text()
q=ask[ask.index('struct Condition:'):ask.index('\n}\nint main()')]
q=q.replace('Condition: Policy','Condition: Horizon').replace(':Policy(a,p)',':Horizon(a,p)').replace('Policy::decide','Horizon::decide')
q=q[:q.index('        auto a=r.m.at')] + q[q.index('        Rng rng'): ]
q=q[:q.index('Proposal prop;')] + '\n            ' + q[q.index('if(control=="Align")'):]
q=q.replace('auto &v=b.actions[k]; \n','auto &v=b.actions[k];\n')
assert 'PS' not in q and 'PF' not in q and 'P0' not in q and 'Policy' not in q
q=q.replace('if(name!="R4")','if(name!="R4")')
(here/'intervene.hpp').write_text('#pragma once\n#include "../archive/CUR03/look/dual.hpp"\nnamespace bench {\nusing namespace snake;\n'+q+'\n}\n')
