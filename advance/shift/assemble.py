#!/usr/bin/python3
"""Derive three local translation files without editing CUR03.
Every substitution requires exactly one matching span."""
from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parent)
def overlay(src,dst,seq):
    initial=Path('../archive/CUR03',src).read_text()
    for old,new in seq:
        assert initial.count(old)==1,(src,old)
        initial=initial.replace(old,new)
    Path(dst).write_text(initial)
overlay('curve/generator.cpp','generator.cpp',[
('for(int j=0;j<5;j++){\n            const double y=57.+52*j+a.u(-7,7);',
'''for(int j=0;j<6;j++){
            const double y=(j<3?45:211)+33*(j%3)+a.u(-5.,5.);'''),
('''        auto q=a.order(5);
        auto cache=p;
        for(int j=0;j<5;j++)p[j]=cache.at(q[j]);''',
'''        first=int(a.u(0.,3.));second=3+int(a.u(0.,3.));'''),
('vector<Port>p;', 'vector<Port>p;int first,second;'),
('World make(int n,double d)const{\n        World w;\n        for(int j:{-1,1})',
 'World make(int n,double d,bool reverse)const{\n        World w;\n        for(int j:{-1,1})'),
('for(int i=0;i<n;i++)p.at(i).add(w,d);',
'''if((n!=2&&n!=6)||(d!=68&&d!=76))throw std::runtime_error("shift design");
        for(int i=0;i<6;i++){
            if(n==2 && i!=first && i!=second)continue;
            p.at(i).add(w,((i<3)!=reverse)?d:94.);
        }
        w.meta["reverse"]=reverse;'''),
('for(auto&width:job["widths"]){','for(auto&width:job["widths"])for(bool reversed:{false,true}){'),
('auto w=e.make(num.asInt(),width.asDouble());','auto w=e.make(num.asInt(),width.asDouble(),reversed);'),
('''if(key=="port")return family<Assembly>(m,v);
        if(key=="coil")return family<Sleeve>(m,v);''',
'if(key=="shift")return family<Assembly>(m,v);')])
overlay('look/dual.hpp','space.hpp',[
('#include "select.hpp"','#include "dual.hpp"\n#include "gate.hpp"'),
('struct TwoScales:', 'struct Adaptive:'),('explicit TwoScales(', 'explicit Adaptive('),('return TwoScales(v).','return Adaptive(v).'),
('int rank=0,iterations=0,fine=0;', 'int rank=0,iterations=0,fine=0,anchor=-1;bool farMode=false;'),
('            if(!f.fine){',
'''            if(anchor<0){
                anchor=first;
                farMode=branch(law,beams[f.ray].bound,a.st.tip.p.y());
                b.extra["anchor"]=first;
                b.extra["space_mm"]=beams[f.ray].bound;
                b.extra["far_mode"]=farMode;
                b.extra["anchor_u"]=arr(p.requested);
            }
            if(!farMode)f.fine=true;
            if(!f.fine){'''),
('struct Horizon:Optical','struct Selector:Horizon'),
('using Optical::Optical;', 'using Horizon::Horizon;'),
('if(name!="Dual")return Optical::decide(v);','if(name!="Space")return Horizon::decide(v);'),
('        for(auto &u:v.actions){','''        Candidate *anchor=nullptr;
        for(auto &u:v.actions){'''),

('-2*(u.requested-goal).squaredNorm()-loss;',
'''-2*(u.requested-goal).squaredNorm();
            if(!anchor||anchor->score<u.score)anchor=&u;'''),
('        v.plan();',
'''        if(anchor){
            double room=anchor->terms["near_capped"].asDouble();
            v.extra["anchor"]=anchor->order;
            v.extra["space_mm"]=room;
            v.extra["far_mode"]=branch(law,room,p.y());
            if(v.extra["far_mode"].asBool()){
                for(auto &u:v.actions)u.score-=u.terms["long_cost"].asDouble();
            }
        }
        v.plan();''')])
overlay('look/sim.cpp','sim.cpp',[('#include "dual.hpp"','#include "space.hpp"'),
    ('Horizon p(', 'Selector p('),('{"Dual",','{"Space","Dual",')])

