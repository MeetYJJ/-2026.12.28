#!/usr/bin/python3
"""Equal-parameter and complete fixed-grid sensitivity of SEC01. Never selects a new law."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'plane'))
import plan as sec
from base import *
from inference import Paired,checked
import numpy as np
name='curve_section_grid';ref=sec.testset
target=Path('analysis/section_grid')
def options():
    for lock in ['section-grid-plan','plane-held','plane-selected','plane']:verify_lock(lock)
    selected=read('analysis/curve_plane_tune/selected.json')
    orig=sec.select_controls(selected)
    assert cfg(ref)==orig
    g=sec.options()
    assert g==read('plane/spec.json')['tune']
    mapping={};other={}
    for j in range(8):
        q=[]
        for method in ['Plane','Flow']:
            spec=method+'_%02d'%j
            params=g[spec]
            q.append({k:v for k,v in params.items() if k!='method'})
            tags=[k for k,v in orig.items() if v==params]
            assert len(tags)<=1
            if tags:k=tags[0];run=ref
            else:
                k=method+'G'+str(j);run=name;other[k]=params
            mapping[spec]=dict(tag=k,run=run,method=method,setting=j)
        assert q[0]==q[1]
    assert len(other)==10 and len(set(x['tag'] for x in mapping.values()))==16
    assert all(mapping[c+'_%02d'%k]['tag']==c for k,c in [(4,'Flow'),(7,'Plane')])
    return other,mapping
def prepare():
    other,mapping=options()
    spec=experiment(other,vers=sec.release,split=ref,program=sec.binary)
    fixed('config/'+name+'.json',encode(dict(worlds={},batches={name:spec}))+b'\n')
    fixed('audit/section_grid.json',encode(mapping)+b'\n')
    locks('section-grid',['audit/section_grid.py','audit/section_grid.json','config/'+name+'.json',
        'manifests/section-grid-plan.lock','archive/SEC01/code.lock','manifests/plane.lock'])
    print('PASS',stamp(),len(other),'remaining entries',digest('manifests/section-grid.lock'))
def run_batch(j):
    verify_lock('section-grid')
    other,mapping=options()
    assert other==cfg(name) and mapping==read('audit/section_grid.json')
    perform('section_grid','plane',other,j,False,sec.release,sec.binary)
def stats():
    verify_lock('section-grid');other,m=options()
    assert checked(ref)['n']==28800 and checked(name)['n']==24000
    assert other==cfg(name) and m==read('audit/section_grid.json')
    p=Paired([ref,name])
    assert p.N==2400 and len(p.tags)==22 and len(set(p.mom))==400
    seq=sorted(m)
    def column(k):return p.tags.index(k)
    def lookup(s):return column(m[s]['tag'])
    ia=column('R2');ix=np.array(list(map(lookup,seq)))
    for s in seq:assert p.prefix[m[s]['tag']]==m[s]['run']
    cols={}
    for outcome in ('success','risk'):
        a=p.val(outcome)
        assert np.all((a==0)|(a==1));cols[outcome]=a.astype(int)
    y=cols['success'];z=cols['risk']
    assert not np.any(y*z)
    save_csv(target/'all.csv',p.summary(np.ones(2400,dtype=bool)))
    u=math.sqrt(2*math.log(16/.05)/400)
    wide=[];within=[]
    for j in range(8):
        g='Plane_%02d'%j;h='Flow_%02d'%j
        i,k=lookup(g),lookup(h)
        def only(i,k):return int((y[i]*(1-y[k])).sum())
        within.append(dict(setting=j,plane=int(y[i].sum()),flow=int(y[k].sum()),p_only=only(i,k),f_only=only(k,i),
            plane_risk=int(z[i].sum()),flow_risk=int(z[k].sum()),diff=float((y[i]-y[k]).mean()),
            risk_d=float((z[i]-z[k]).mean()),risk_only_p=int((z[i]*(1-z[k])).sum()),risk_only_f=int((z[k]*(1-z[i])).sum())))
    save_csv(target/'within.csv',within)
    for s in seq:
        i=lookup(s);d=float((y[ia]-y[i]).mean())
        wide.append(dict(spec=s,**m[s],success=int(y[i].sum()),risk=int(z[i].sum()),both=int((y[i]*y[ia]).sum()),
                    plus=only(ia,i),minus=only(i,ia),diff=d,risk_d=float((z[ia]-z[i]).mean()),width=u,lower=max(-1.,d-u)))
    save_csv(target/'fixed.csv',wide)
    def grouped():
        for f in p.families:
            for n in sorted(set(p.count[p.types==f])):
                for w in sorted(set(p.width[(p.count==n)&(p.types==f)])):
                    b=(p.count==n)&(p.width==w)&(p.types==f)
                    assert b.sum()==200 and len(set(p.mom[b]))==200
                    yield f,n,w,b
    tab=[];sets=[]
    for mask in ['Plane','Flow','Both']:
        inds=np.array([j for i,j in enumerate(ix) if mask=='Both' or seq[i].startswith(mask)])
        single=y[inds].sum(axis=1)
        top=int(single.max());by_cell=0
        for f,n,w,b in grouped():
            comp=y[inds][:,b].sum(axis=1)
            names=' '.join(p.tags[t] for t in inds[comp==comp.max()])
            lot=int(comp.max());by_cell+=lot
            tab.append(dict(group=mask,family=f,count=int(n),width=int(w),size=int(b.sum()),best=lot,
                best_tags=names,reference=int(y[ia,b].sum()),union=int(y[inds][:,b].max(axis=0).sum()),
                **{s:int(y[lookup(s),b].sum()) for s in seq if lookup(s) in inds}))
        anywin=int(y[inds].max(axis=0).sum())
        assert top<=by_cell<=anywin<=p.N
        sets.append(dict(group=mask,size=p.N,fixed=top,cells=by_cell,union=anywin,reference=int(y[ia].sum()),
              without=int((y[ia]*(1-y[inds].max(axis=0))).sum()),
              opposite=int(((1-y[ia])*y[inds].max(axis=0)).sum())))
    for r in tab:
        for s in seq:r.setdefault(s,'')
    # Keep identical column order for all blocks.
    save_csv(target/'cells.csv',[{k:e[k] for k in tab[0]} for e in tab])
    save_csv(target/'ceilings.csv',sets)
    def examples():
        for j,(split,f,ident,idx,stream,n,w) in enumerate(p.keys):
            yield dict(split=split,family=f,id=ident,idx=idx,stream=stream,count=n,width=w,R2=int(y[ia,j]),R2risk=int(z[ia,j]),
                 success=' '.join(t for t in seq if y[lookup(t),j]),risk=' '.join(t for t in seq if z[lookup(t),j]))
    save_csv(target/'outcomes.csv.gz',examples())
    def mothers():
        for ident in sorted(set(p.mom)):
            b=p.mom==ident;assert b.sum()==6
            for s in seq:
                j=lookup(s)
                yield dict(id=ident,spec=s,n=6,success=int(y[j,b].sum()),risk=int(z[j,b].sum()),
                    delta_success=int((y[ia,b]-y[j,b]).sum()),delta_risk=int((z[ia,b]-z[j,b]).sum()))
    save_csv(target/'mothers.csv.gz',mothers())
    dump(target/'grid.json',dict(inputs={k:checked(k) for k in [ref,name]},bound=u,outputs={f.name:digest(f) for f in target.glob('*.csv*')},
        proof=digest('manifests/section-grid.lock')))
    print('PASS',stamp(),len(wide),'fixed settings, no parameter change',sets)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='run':
        run_batch(int(sys.argv[2]));stats()
    elif sys.argv[1]=='stats':stats()
    else:raise ValueError('prepare, run, stats')

