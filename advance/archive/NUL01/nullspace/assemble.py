#!/usr/bin/python3
"""Keep the locked snapshot evaluator. Adapt motion, inverse and timing only."""
from pathlib import Path
base=Path(__file__).resolve().parent
source=(base.parent/'snapshot/poses.cpp').read_text()
def change(a,b,n=1):
    global source
    assert source.count(a)==n,(a,n)
    source=source.replace(a,b)
def span(a,b,new):
    start=source.index(a)
    change(source[start:source.index(b,start)],new)
change('#include "policy.hpp"','#include "policy.hpp"\n#include "mechanism.hpp"')
change('Time t','ClockRead t',5)
change('ms(t)','cpu(t)',6)
change('Clock::now()','now()')
change('    Run(const Request &r):b(r){}','''    Decompose parts;
    std::unique_ptr<Constraints> limits;
    Run(const Request &r):b(r){}''')
change('        Arm actual=b.r.m.at(b.r.a.s+ds);\n        auto v=p.ik.solve(actual,p.refs[j].pose,q);',
       '''        auto v=limits->solve(p.ik,p.refs[j].pose,q,ds,kind=="ARaxis");''')
change('||kind=="ARflex";','||kind=="ARflex"||kind=="ARaxis";')
change('        p.prepare();scale=p.p.scale;','''        p.current=r.a.st;
        p.j=lens(r.a,p.p.scale);
        if(relax||exact)limits.reset(new Constraints(r));
        bool row=kind=="Row"||kind=="RowEq",nullpart=kind=="Null"||kind=="NullEq";
        if(row||nullpart)parts.build(p.j);
        bool compensate=kind=="Feed"||kind=="FeedEnd",endonly=kind=="EndF"||kind=="FeedEnd";
        p.prepare();scale=p.p.scale;''')
change('            auto x=exact||relax?ik(p,i,ds,kind=="ARflex"):p.generate(i);','''            Proposal x;
            if(exact||relax)x=ik(p,i,ds,kind=="ARflex");
            else{
                if(compensate){
                    auto &pos=p.refs.at(i%std::min(int(p.refs.size()),p.p.top)).pose.p;
                    V saved=pos;pos.y()-=ds;
                    x=p.generate(i);pos=saved;
                }else x=p.generate(i);
                if(row||nullpart)parts.split(x,row,kind=="RowEq"||kind=="NullEq",r.a.q);
            }''')
change('                auto v=p.score(x,z.x.st);z.score=v.S;','''                auto v=p.score(x,z.x.st);if(endonly)v.S=v.F;z.score=v.S;''')
change('        const Bank &b=run.b;','        const Bank &b=run.b;')
change('out["kind"]=run.kind;', 'out["rank"]=run.parts.rank;out["zero"]=run.parts.zero;out["kind"]=run.kind;')
change('auto &a=r.a;J jac=a.st.jac(run.scale);','auto &a=r.a;J jac=lens(a,run.scale);')
change('auto st=r.m.at(a.s+step).fk(p.q);','auto st=r.m.node(p.q,a.s+step).st;')
span('                V offset=','            }\n            out["trials"]','''                if(run.kind=="P0"||run.kind=="Row"||run.kind=="Null"||run.kind=="RowEq"||run.kind=="NullEq"){
                    Node g=r.m.node(a.q+p.alpha*p.guide,a.s+step);
                    s["delta_mm"]=(st.cam.p-g.st.cam.p).norm();
                    s["delta_deg"]=rotlog(st.cam.R*g.st.cam.R.transpose()).norm()/deg;
                    s["linear_delta"]=(jac*p.eps).norm();
                    s["local_delta"]=(lens(g,run.scale)*p.eps).norm();
                    double body=0;
                    for(int j=1;j<=5;j++)
                        body=std::max(body,(st.p[j]-g.st.p[j]).norm());
                    s["delta_body"]=body;
                }
''')
change('Eigen::JacobiSVD<J> svd(x.st.jac(100));','Eigen::JacobiSVD<J> svd(lens(x,100));')
change('    out["sigma"]=arr(svd.singularValues());','''    J jac=lens(x,100);
    out["sigma"]=arr(svd.singularValues());
    double err=0;
    for(int j=0;j<10;j++){
        Q dq=Q::Zero();dq[j]=2.e-6;
        Pose a=model.node(x.q-dq,x.s).st.cam,b=model.node(x.q+dq,x.s).st.cam;
        Twist diff=error(a,b,100)/4.e-6;
        err=std::max(err,(diff-jac.col(j)).norm());
        out["columns"].append(arr(jac.col(j)));
    }
    if(err>1.e-7)throw std::runtime_error("analytic derivative");
    out["central_error"]=err;''')
change('            j["check"]=execute(p,i==b.chosen);','''            j["end"]=p.x.json(true);
            j["check"]=execute(p,i==b.chosen);''')
change('auto c=jsonFile("config/arm.json");Model m(c);','auto c=jsonFile("config/arm.json");')
change('return snapshot(m,c["sensor"],p,j);','''auto d=c;merge(d,j["override"]);Model m(d);
        if(!m.fit.on)throw std::runtime_error("common fit disabled");
        return snapshot(m,d["sensor"],p,j);''')
assert not any(w in source for w in ['.jac(','.fk(','Clock::now()','ms(t)'])
(base/'single.cpp').write_text(source)

