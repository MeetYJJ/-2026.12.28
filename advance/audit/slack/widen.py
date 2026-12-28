#!/usr/bin/python3
"""Instantiate a tracing copy of the archived tree without editing the release."""
from pathlib import Path
p=Path(__file__).resolve().parent
s=(p.parents[1]/'archive/YLD01/corridor/gate.hpp').read_text()
code=s[s.index('struct Tree {'):s.index('inline JsonV evaluate')]
def once(a,b):
    global code
    assert code.count(a)==1
    code=code.replace(a,b)
once('struct Tree {','''struct Extended {
    // Aggregate initialise the original first 5 fields. Keep every query
    // and cell identical, including the point selected by the old BVH.''')
once('    Tree(','''    W last=W::Zero();
    double width=0;
    int levels=8,budget=255;
    Extended(''')
once('visited>=maxNodes','visited>=budget')
once('reason="node_limit";return false;', 'last=v;width=a;reason="node_limit";return false;')
once('level==maxDepth','level==levels')
once('reason="depth_limit";return false;','last=v;width=a;reason="depth_limit";return false;')
(p/'wide.inc').write_text('namespace snake {namespace tube {\n'+code+'\n}}\n')

