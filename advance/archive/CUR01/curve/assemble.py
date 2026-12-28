#!/usr/bin/python3
"""Import the fixed ARC01 implementation with an optional shared local fitter."""
from pathlib import Path
import shutil
here=Path(__file__).resolve().parent
src=here.parent/'archive/ARC01/continuum/build'
out=here/'overlay';out.mkdir(exist_ok=True)
def repl(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
for p in src.glob('*.hpp'):shutil.copy2(p,out/p.name)
for f in ('linear.hpp','fit.hpp'):shutil.copy2(here/f,out/f)
s=(src/'model.hpp').read_text()
s=repl(s,'struct Model;','''}
#include "linear.hpp"
namespace snake {
struct Model;''')
s=repl(s,'    bool smoothed=false;', '    bool smoothed=false; FitWeights fit;') if '    bool smoothed=false;' in s else repl(s,'bool smoothed=false;', 'bool smoothed=false; FitWeights fit;')
s=repl(s,'        smoothed=t.get','        fit.init(t,arm.L);\n        smoothed=t.get')
(out/'model.hpp').write_text(s)
s=(src/'bank.hpp').read_text()
s=repl(s,'#include "shape.hpp"','#include "fit.hpp"')
s=repl(s,'        auto pos=shape.find(ds);','''        if(r.m.fit.on){
            W h=side(r.a.st.tip.p)+u*(ds==0?r.m.step:ds);
            Node x;
            auto why=fitCommand(r.m,r.a,r.track,h,s,x);
            return why==OK?store(x,u,origin):reject(why);
        }
        auto pos=shape.find(ds);''')
(out/'bank.hpp').write_text(s)
s=(src/'lazy.hpp').read_text()
a=s.index('        // H0 suppresses')
b=s.index('        double scale=',a)
s=s[:a]+'''        // For fixed first four arcs retain ARC01. For the joint
        // fit a position change is bounded by L*sqrt(55)*||dq||.
        // Add 3e-6 mm for two inverse residuals and roundoff.
        double tol2=r.m.arm.L*r.m.arm.L*2.5e-6+1e-9;
        if(r.m.fit.on){
            double d=r.m.arm.L*std::sqrt(55.*2.5e-6)+3.e-6;
            tol2=d*d;
        }
'''+s[b:]
s=repl(s,'squaredNorm()<r.m.arm.L*r.m.arm.L*2.5e-6+1e-9','squaredNorm()<tol2')
(out/'lazy.hpp').write_text(s)
shutil.copy2(src/'pcc.cpp',out/'select.cpp')

