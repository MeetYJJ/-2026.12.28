#!/usr/bin/python3
"""Generate only the adapters. The optimizer and the field are lifted verbatim."""
from pathlib import Path
here=Path(__file__).resolve().parent
src=here.parent/'archive/F01/src'
def replace(s,key,new):
    assert s.count(key)==1,key
    return s.replace(key,new)
def change(s,first,last,content):
    start=s.index(first)
    end=s.index(last,start)
    return s[:start]+content+s[end:]
def emit(name,s):
    p=here/name
    if not p.exists() or p.read_text()!=s:p.write_text(s)
b=(src/'perception.hpp').read_text()
s=b[b.index('struct Work {'):b.index('} // namespace snake')]
s=replace(s,'cur.st.axes[j].cross(p-cur.st.p[j/2])','column(cur,j).at(cur,j,p)').replace('Work','PccWork')
a=(src/'work_lp.hpp').read_text()
a=replace(a,'#include "bank.hpp"','#include "differential.hpp"')
a=replace(a,'struct LinearWork {',s+'\nstruct LinearWork {')
a=replace(a,'a.st.axes[k].cross(p-a.st.p[k/2])','column(a,k).at(a,k,p)')
a=change(a,'        V v=a.st.relative[j]', '    }\n    return g;', '''        g[2*j]=m.in[i].x();
        g[2*j+1]=-m.in[i].z();
''')
a=replace(a,'const Work &w','const PccWork &w')
a=replace(a,'    Work work(','    PccWork work(')
a=replace(a,'int i){\n    D11 g=D11::Zero();','int i){\n    (void)a;D11 g=D11::Zero();')
emit('arcwork.hpp',a)
s=(src/'policy.hpp').read_text()
b=s[s.index('    void base('):s.index('        Rng noise')]
b=change(b,'        if(name=="TBS")','        if(name=="Work"', '')
b=replace(b,'    void base(','    void total(')
b=replace(b,'Work apf','PccWork apf')
b+='        throw std::runtime_error("expected a point work method");\n    }\n'
p=s[s.index('    template<class P> void transfer'):s.index('    void prior(')]
p=replace(p,'State target=old.arm.fk(x.q);','State target=m.node(x.q,a.s).st;')
emit('field.inc',p+b)

