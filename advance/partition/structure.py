#!/usr/bin/python3
"""Build the audit simulator by redirecting a single sensor call.
All mechanical, planning and sensor functions come from frozen F01."""
from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'curve'))
from base import fixed,verify_lock,verify,root
def render():
    os.chdir(root)
    verify_lock('partition-plan');verify_lock('opening');verify('F01')
    engine=Path('src/engine.hpp').read_text()
    for token,new in [('const World &world,const Selector &pi','const World &world,const World &optical,const Selector &pi'),
                      ('world.sense(m.cam,current.st)','optical.sense(m.cam,current.st)')]:
        assert engine.count(token)==1
        engine=engine.replace(token,new)
    assert engine.count('optical')==2
    first=Path('opening/first.cpp').read_text()
    adapter=first[first.index('namespace snake'):first.index('int main(){')]
    fixed('partition/audit.hpp',(engine+'\n'+adapter).encode())
if __name__=='__main__':render()

