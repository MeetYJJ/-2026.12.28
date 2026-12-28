#!/usr/bin/python3
"""Prepare an instrumented copy with the original common generator and offline evaluator."""
import sys,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import *
os.chdir(root)
def patch(src,dest,pairs):
    z=Path(src).read_text()
    for old,new in pairs:
        assert z.count(old)==1,old
        z=z.replace(old,new)
    atomic(dest,z.encode())
def build():
    d=Path('probe/derived')
    for folder in ['baseline','src']:
        (d/folder).mkdir(exist_ok=True,parents=True)
        for file in Path('archive/F01',folder).glob('*.hpp'):shutil.copyfile(file,d/folder/file.name)
    file=d/'src/bank.hpp'
    patch(file,file,[(fun,fun+' sampling::Scope _cost(sampling::'+cost+');') for fun,cost in [
      ('int direct(const Q &q,double ds,string origin,int ref=-1){','ENDPOINT'),
      ('int add(W u,double ds,string origin="bank"){','ENDPOINT'),
      ('bool connect(Candidate &p){','PATH')]])
    file=d/'baseline/p0.hpp'
    patch(file,file,[
    ('trans*=std::exp(-p.mu*(r-l));','trans*=std::exp(sampling::metres?-(p.mu*1000)*((r-l)*.001):-p.mu*(r-l));'),
    ('u.G*=std::pow(m.g.h,3)/p.volume;','u.G*=sampling::metres?std::pow(.001*m.g.h,3)/(1.e-9*p.volume):std::pow(m.g.h,3)/p.volume;'),
    ('u.P=.5*((current.p-target.p).norm()/p.costmm+angle(current,target)/p.costrad);',
     '''u.P=.5*((current.p-target.p).norm()/p.costmm+angle(current,target)/p.costrad);
        if(sampling::metres)u.P=.5*((.001*(current.p-target.p)).norm()/(.001*p.costmm)+angle(current,target)/p.costrad);'''),
    ('j=current.jac(p.scale);','''j=current.jac(p.scale);
        if(sampling::metres)for(int i=0;i<10;i++)j.col(i).head<3>()=current.axes[i].cross(.001*(current.cam.p-current.p[i/2]))/(.001*p.scale);'''),
    ('x.guide=dls(j,error(current.cam,ref.pose,p.scale),p.lambda);',
      '''Twist e=error(current.cam,ref.pose,p.scale);
        if(sampling::metres)e.head<3>()=.001*(ref.pose.p-current.cam.p)/(.001*p.scale);
        x.guide=dls(j,e,p.lambda);''')])
    f=Path('snapshot/poses.cpp')
    src=f.read_text()
    cut=src[src.index('    vector<std::unique_ptr<Run>> planned;'):src.index('    return out;',src.index('    vector<std::unique_ptr<Run>> planned;'))]
    patch(f,d/'decisions.cpp',[
       ('#include "policy.hpp"','#include "../measure.hpp"\n#include "policy.hpp"'),
       ('pi.decide(b);total=ms(t);','sampling::current.move(sampling::SCORE);pi.decide(b);sampling::current.move(sampling::EXTRA);total=ms(t);'),
       ('p.prepare();scale=p.p.scale;','sampling::current.move(sampling::REF);p.prepare();scale=p.p.scale;sampling::current.move(sampling::EXTRA);'),
       ('auto x=exact||relax?', 'sampling::current.move(sampling::GENERATE);\n            auto x=exact||relax?'),
       ('solved+=x.solved;iters+=x.iters;','solved+=x.solved;iters+=x.iters;sampling::current.move(sampling::EXTRA);'),
       ('auto v=p.score(x,z.x.st);z.score=v.S;','sampling::Scope measure(sampling::SCORE);auto v=p.score(x,z.x.st);z.score=pars.get("endF",false).asBool()?v.F:v.S;'),
       ('if(!timed)b.plan();','if(!timed){sampling::Scope measure(sampling::SCORE);b.plan();}'),
       (cut,Path('probe/probe.inc').read_text())])
if __name__=='__main__':build()

