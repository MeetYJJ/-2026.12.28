#!/usr/bin/python3
"""RET01. One declared posture change. Development, validation, locked independent comparison."""
from world import *
import redo
import numpy as np
from inference import Paired,permutations,holm,B,P,BOOT,SIGN
from preflight import match
from collections import defaultdict
REGISTER='retreat-plan'
def freeze_trial():
    for k in (REGISTER,'curve-final','hull-blind'):verify_lock(k)
    evidence=Path('logs/retreat-check.txt').read_text()
    assert 'RET01 all 40 open runs and 40 mask controls' in evidence
    assert 'RET01 80 checked trajectories' in evidence
    fixed('retreat/params.json',encode(plan())+b'\n')
    files=redo.collect_files()+['retreat/'+q for q in ('world.py params.json plan.py preflight.py lift.hpp sim.cpp Makefile trial').split()]
    files+=['hull/new/choice.hpp','hull/new/spacing.hpp','manifests/retreat-plan.lock','manifests/curve-final.lock',
        'docs/利用连续体缩短轴向投影扩大入口视野.md','scripts/paired_build.py','audit/prove_arcs.py',
        'analysis/retreat_pilot/probes.csv','analysis/retreat_pilot/outcomes.csv']
    snapshot(VERSION,files);locks('retreat',files+['archive/'+VERSION+'/code.lock'])
    print('PASS',stamp(),VERSION,digest('manifests/retreat.lock'),flush=True)

def batch(key,methods,j):
    verify_lock('retreat')
    name=BASE+key
    if not Path('manifests/scenes-'+name+'.lock').exists():
        assert key in ('val','dev')
        worlds_for(key)
    for t,v in methods.items():assert t and 'method' in v
    perform('retreat_'+key,'retreat_'+key,methods,j,release=VERSION,exe=EXE)
    assert checked(name)['n']==STAGES[key][1]*len(methods)*11
    return name

def sums(name):
    dest=Path('analysis')/name
    p=Paired([name]);idx=np.array([x[3] for x in p.keys])
    core=idx<9
    assert np.array_equal(p.count[core],np.array([1,3,7])[idx[core]//3])
    assert np.array_equal(p.width[core],np.array([66,72,82])[idx[core]%3])
    rows=[]
    for section,mask in [('rods',core),('open',idx==9),('closed',idx==10)]:
        for t,x,y in zip(p.tags,p.val('success')[:,mask],p.val('risk')[:,mask]):
            rows.append(dict(tag=t,section=section,n=len(x),success=int(x.sum()),risk=int(y.sum()),
                          criterion=int(x.sum()-2*y.sum())))
    save_csv(dest/'choices.csv',rows)
    save_csv(dest/'gate.csv',(r for k,mask in [('rods',core),('open',idx==9),('closed',idx==10)]
                        for r in p.summary(mask,section=k)))
    return {r['tag']:r for r in rows if r['section']=='rods'}

def develop(j):
    grid=plan()
    assert grid==read('retreat/params.json')
    name=batch('dev',grid,j)
    rows=sums(name);picked={};options={}
    for arm in ARMS:
        choices=[v for k,v in rows.items() if k.startswith(arm+'_')]
        assert len(choices)==8
        v=min(choices,key=lambda x:(-x['criterion'],x['risk'],x['tag']))
        picked[arm]=v
        options[arm]=grid[v['tag']]
    suffix=picked['Lift']['tag'].split('_')[-1]
    control=grid['Flat_'+suffix]
    label='Flat'
    if options['Flat']!=control:
        label='AlignedFlat';options[label]=control
    assert {**options['Lift'],'picker':'Flat'}==options[label]
    path=Path('analysis',name)
    fixed(path/'selected.json',encode(dict(picks=picked,methods=options,matched=label))+b'\n')
    locks('retreat-dev',['manifests/retreat.lock','config/'+name+'.json','manifests/scenes-'+name+'.lock']+
            [path/q for q in ['selected.json','choices.csv','summary.lock.json','gate.csv']])
    print('PASS',stamp(),'development',picked,label,flush=True)

def verify_poses(name,tag,extra=False):
    cfg,items=check_all(name)
    files={(e['id'],e['tag']):e for e in items}
    rows=[];ticks=[];probes=0
    expected=0
    for ident in sorted(set(e['id'] for e in items)):
        def load(t):
            e=files[ident,t];assert digest(e['file'])==e['hash']
            return read(e['file'])
        u=load('Lift');v=load(tag)
        w=family(files[ident,tag]['set'],ident)['scenes']
        masked=load('Masked') if extra else None
        if extra:
            ref=load(read('analysis/'+BASE+'val/selection.json')['ref'])
        for i,(x,y) in enumerate(zip(u,v)):
            pre=dict(id=ident,idx=i,kind=w[i]['kind'],n=w[i]['n'],width=w[i]['width'])
            z=match(x,y,False)
            full=int(len(z)==9)
            assert len(z)==min(9,len(x['steps']),len(y['steps']))
            masks='';controls=''
            if extra:
                m=masked[i]['steps'][:9]
                a=ref[i]['steps'][:9]
                masks=int(sum(q.get('masked',False) for q in m))
                controls=int([k['state'] for k in m]==[k['state'] for k in a])
                assert masks==len(m)-1 and all(q['plan']['extra']['near_frame']==0 for q in m[1:])
            expected+=8;probes+=len(z)-1
            ticks.extend({**pre,**step} for step in z)
            def readout(o,s):
                r=o['summary']
                f=[u['plan']['extra'] for u in o['steps'][:9]]
                pr=f[-1]
                q=pr.get('axis',['',''])
                return {s+k:v for k,v in dict(status=r['status'],success=r['success'],
                      risk=int(r['status'] in ('contact','uncertified')),raw=pr['near_total'],
                      frames=sum(a['near_frame']>0 for a in f),cloud=pr['layer_points'],
                      x=q[0],z=q[1],slack=pr.get('observed_slack','')).items()}
            rows.append(dict(**pre,**readout(x,'lift_'),**readout(y,'flat_'),prefix=full,matched=len(z),
                      masked=masks,same=controls,err=max(d['err'] for d in z)))
    out=Path('analysis')/name
    save_csv(out/'optics.csv.gz',ticks);save_csv(out/'pose_pairs.csv.gz',rows)
    print('PASS',stamp(),name,'same lateral and angular commands',probes,'of',expected,
          'max residual',max(q['err'] for q in rows),'full histories',sum(q['prefix'] for q in rows),flush=True)

def val(j):
    verify_lock('retreat-dev')
    dev=read('analysis/'+BASE+'dev/selected.json')
    methods=dev['methods']
    name=batch('val',methods,j)
    rows=sums(name)
    verify_poses(name,dev['matched'])
    a,b=rows['Lift'],rows['Flat']
    assert a['n']==b['n']==48*9
    ds,dr=a['success']-b['success'],a['risk']-b['risk'];n=a['n']
    use=(100*ds>=3*n and 100*dr<=n) or (100*ds>=-n and 100*dr<=-n)
    ref='Lift' if use else 'Flat'
    full=dict(methods,Masked=dict(methods[ref],mask_peek=True),NoLook=dict(methods[ref],scans=0))
    standard=bases()
    for k in EXTERNAL:full[k]=standard[k]
    pr=[['Lift',dev['matched']]]+[[ref,t] for t in ['Arc','Track','Field','TBSc']]
    result=dict(n=n,ds=ds,dr=dr,ref=ref,methods=full,primary=pr,matched=dev['matched'],paired=a,base=b)
    out=Path('analysis')/name
    fixed(out/'selection.json',encode(result)+b'\n')
    locks('retreat-choice',['manifests/retreat-dev.lock','config/'+name+'.json','manifests/scenes-'+name+'.lock']+
          [out/q for q in ['selection.json','choices.csv','gate.csv','summary.lock.json','optics.csv.gz','pose_pairs.csv.gz']])
    print('PASS',stamp(),'validation selection',ref,ds,dr,n,digest('manifests/retreat-choice.lock'),flush=True)
def selected():
    for k in ['retreat','retreat-dev','retreat-choice']:verify_lock(k)
    return read('analysis/'+BASE+'val/selection.json')
def prepare():
    x=selected()
    name=worlds_for('test')
    settings=experiment(x['methods'],vers=VERSION,split=name,program=EXE)
    filename='config/'+name+'.json'
    fixed(filename,encode(dict(worlds={},batches={name:settings}))+b'\n')
    locks('retreat-held',['manifests/retreat-choice.lock',filename,'manifests/scenes-'+name+'.lock'])
    print('PASS',stamp(),'sealed',name,digest('manifests/retreat-held.lock'),flush=True)
def test(j):
    x=selected();verify_lock('retreat-held')
    name=batch('test',x['methods'],j)
    sums(name)
    verify_poses(name,x['matched'],True)
    stats(name,x)


def stats(name,x):
    out=Path('analysis/results')/name
    p=Paired([name]);idx=np.array([v[3] for v in p.keys]);core=idx<9
    sizes,ids,blocks=p.cluster(core)
    assert sizes==(320,) and blocks.shape==(320,9)
    ref=x['ref']
    pairs=list(map(tuple,x['primary']))
    assert len(set(pairs))==5 and all(a!=b for a,b in pairs)
    refs=sorted(set([a for a,b in pairs]))
    inputs=['manifests/retreat-held.lock','config/'+name+'.json','data/'+name+'/index.json']+[
          Path('analysis',name,k) for k in ['summary.lock.json','optics.csv.gz','pose_pairs.csv.gz','gate.csv','choices.csv']]
    save_csv(out/'paired.csv.gz',(r for a in refs for r in p.traces(a)))
    save_csv(out/'all.csv',p.summary(core))
    save_csv(out/'cells.csv',(r for k in range(9) for r in p.summary(idx==k,
          family='retreat',count=[1,3,7][k//3],width=[66,72,82][k%3])))
    save_csv(out/'margins.csv',(r for typ,val in [('count',p.count),('width',p.width)]
            for level in sorted(set(val[core])) for r in p.summary((val==level)&core,factor=typ,value=level)))
    complement=np.array([family(s,i)['scenes'][k]['initial']['objects']>0 for s,f,i,k,*_ in p.keys])
    save_csv(out/'axis.csv',(r for part,z in [('blocked',complement),('clear',~complement)] if (z&core).any()
                         for r in p.summary(z&core,section=part)))
    contrast=[]
    for a in refs:contrast.extend(p.effects(a,core,family='retreat'))
    for key,pref in [('success',''),('risk','risk_')]:
        z=p.val(key)[:,blocks].sum(axis=2).T
        raw={}
        for a in refs:
            raw[a]=permutations(z[:,[p.tags.index(a)]]-z)
        def value(t):return float(raw[t[0]][p.tags.index(t[1])])
        adjust=holm({t:value(t) for t in pairs})
        for row in contrast:
            t=row['ref'],row['other']
            row[pref+'p_sign']=value(t)
            row[pref+'p_holm']=adjust.get(t,'')
            if not pref:
                row['confirmatory']=int(t in adjust)
                if t in adjust:
                    row['passes']=int((row['success_plus']-row['success_minus'])*100>=3*row['episodes'] and
                           row['success_lo']>0 and adjust[t]<.05 and row['risk_upper95']<=.01+1.e-12)
    assert sum(r['confirmatory'] for r in contrast)==5
    save_csv(out/'effects.csv',contrast)
    save_csv(out/'primary.csv',(r for r in contrast if r['confirmatory']))
    dump(out/'trace.json',dict(batches={name:checked(name)},methods=p.tags,ref=ref,primary=x['primary'],
         n=int(core.sum()),mask='idx < 9',groups=len(ids),B=B,P=P,boot=BOOT,sign=SIGN,
         inputs={str(file):digest(file) for file in inputs}))
    print('PASS',stamp(),len(contrast),'contrasts, 5 prespecified pairs. Detailed data available.',flush=True)
if __name__=='__main__':
    os.chdir(root)
    k=sys.argv[1]
    if k=='freeze':freeze_trial()
    elif k=='prepare':prepare()
    else:{'dev':develop,'val':val,'test':test}[k](int(sys.argv[2]))

