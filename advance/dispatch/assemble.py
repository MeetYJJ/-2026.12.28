#!/usr/bin/python3
"""A separate instrumented controller. Do not edit the TRN01 snapshot."""
from pathlib import Path
p=Path(__file__).resolve().parent
pre=p.parent/'archive/TRN01/transit/strategy.hpp'
s=pre.read_text()
def change(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
change('#include "section.hpp"','#include "envelope.hpp"')
change('mutable bool turning=false;', 'mutable bool turning=false;\n    mutable aperture::Dispatch schedule;')
change('if(r.tick<k){', '''int cap=law["max_scans"].asInt();
            if(cap<6||cap>k)throw std::logic_error("scan cap");
            if(!schedule.decide(law,v,cert,cap)){''')
change('W d=ok?cert.d:pilot.d;', '''W d=ok?cert.d:pilot.d;
            if(law["stop_when"].asString()=="cache"){
                if(schedule.first<0)throw std::logic_error("invalid cache");
                d=schedule.saved.d;
            }''')
(p/'strategy.hpp').write_text(s)
