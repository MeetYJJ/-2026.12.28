#!/usr/bin/python3
"""Mechanism study on new paired worlds. No selection and no feedback into F01."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('curve','scripts','audit')]
from base import *
from grouped_comparisons import infer_grouped
from paired_build import without_time
import check_guard as rigid
release='ROI01'
exe='goal/rigid'
def plan():
    h=cfg('confirm')
    methods={'P0':dict(method='P0',draws=72),'P135':dict(method='P0',draws=135)}
    for suffix,origin in [('',methods['P0']),('135',methods['P135'])]:
        methods.update({'EndF'+suffix:dict(origin,end=True),
                        'BothF'+suffix:dict(origin,legacy=dict(w=[0,1.5,0,0])),
                        'NoG'+suffix:dict(origin,legacy=dict(w=[0,1.5,.12,.08]))})
    methods.update(Feed=dict(methods['P135'],anticipate=True),FeedEnd=dict(methods['P135'],anticipate=True,end=True),
                   P3F=h['P3F'],P3End=dict(h['P3F'],end=True),Coverage='Coverage',
                   H0=h['H0'],R2=h['R2'],OnlyF=dict(h['H0'],end=True))
    methods.update({'Mix'+str(k):dict(h['H0'],coefficient=k) for k in [1,10,100]})
    assert len(methods)==19
    return dict(worlds=dict(goal=dict(version='S01',design=original_design.design(970000,971000,64))),
                batches=dict(goal=experiment(methods,vers=release,split='goal',program=exe)))
def validate_scores(a,b,law,tag):
    def items(z):
        q=z['steps'][0]
        return q['plan'].get('candidates',[])
    v,w=items(a),items(b)
    assert len(v)==len(w)
    for x,y in zip(v,w):
        assert (x['end'],x['order'],x['ds'],x['ref'])==(y['end'],y['order'],y['ds'],y['ref']),tag
        f=y['terms']['F']
        if tag.startswith('Mix'):z=x['score']+law['coefficient']*f
        elif tag=='P3End':z=1.5*f+law['feed']*x['ds']/22.
        else:z=f
        assert abs(y['score']-z)<1.e-12,(tag,x,y)
        if tag.startswith('EndF') or tag=='P3End':assert x['terms']['F']==f
    return len(v)
def smoke():
    verify_lock('goal-plan')
    methods=plan()['batches']['goal']['methods']
    wall=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
    twin=copy.deepcopy(wall)
    twin['geom'].append(dict(c=[11,277,-18],h=[30,9,52],r=[[1,0,0],[0,1,0],[0,0,1]],tag='hidden',radius=0))
    def one(sim,w,law):return sim(request(w,law,28421,one=True,full=True))
    count=pairs=0
    with Pipe(exe) as pi,Pipe('archive/F01/bin/sim') as f:
        for k,m in methods.items():
            a,b=[one(pi,w,m)['steps'][0] for w in (wall,twin)]
            assert a['seen']==b['seen']==0 and without_time(a)==without_time(b)
        print('PASS',stamp(),'hidden intervention',len(methods),flush=True)
        for family in ['matrix_210000','duct_220000']:
            for pos in [0,6,12,15]:
                w=read(fpath('dev',family))['scenes'][pos]
                r={k:one(pi,w,m) for k,m in methods.items()}
                for k,m in methods.items():
                    validate(r[k])
                    if type(m)==dict and (m.get('end') or m.get('anticipate') or 'coefficient' in m):continue
                    assert without_time(r[k])==without_time(one(f,w,m)),(k,family,pos)
                    count+=1
                for k,j in [('P0','EndF'),('P135','EndF135'),('Feed','FeedEnd'),('P3F','P3End'),('H0','OnlyF')]+[('H0','Mix'+str(n)) for n in (1,10,100)]:
                    pairs+=validate_scores(r[k],r[j],methods[j],j)
                def proposals(tag):return r[tag]['steps'][0]['plan'].get('candidates',[])
                assert [x['end'] for x in proposals('P135') if x['order']<72]==[x['end'] for x in proposals('P0')]
                def refs(tag):return r[tag]['steps'][0]['plan']['extra']['pool']
                assert refs('Feed')==refs('P135')
                assert refs('P0')==refs('EndF')
        print('PASS',stamp(),count,'frozen controls,',pairs,'paired scores, 72-draw prefix and same reference sets',flush=True)

def freeze_all():
    for k in ('goal-plan','final-inputs','probe'):verify_lock(k)
    for k in ('S01','F01'):verify(k)
    assert 'paired scores' in Path('logs/goal-test.txt').read_text().splitlines()[-1]
    fixed('config/goal.json',encode(plan())+b'\n')
    files=['goal/'+p for p in ('main.cpp','evaluate.hpp','rigid','Makefile','plan.py')]
    files+=['scripts/'+p+'.py' for p in 'metrics batch common freeze inference design grouped_comparisons paired_build equivalence'.split()]
    files+='baseline/config/p0.json baseline/config/comparison.json config/arm.json config/confirm.json config/goal.json audit/check_guard.py audit/guard audit/confirmation.py docs/评分与进给闭环复核.md manifests/goal-plan.lock manifests/final-inputs.lock'.split()
    snapshot(release,files)
    locks('goal',files+['archive/'+release+'/code.lock'])
def make():
    verify_lock('goal')
    specs=read('config/goal.json')
    assert specs==plan()
    scenes('goal',specs['worlds']['goal'])
    integrity('goal')
    locks('scenes-goal',['data/scenes/goal/'+f+'.json' for f in ['spec','worlds']])
def raw_rows():
    cfg0,idx=check_all('goal')
    for name,entry in cases(cfg0):
        row={tag:read(path('goal',name,entry['id'],tag)) for tag in cfg0['methods']}
        for i in range(entry['n']):
            r={k:e[i] for k,e in row.items()}
            for e in r.values():validate(e)
            assert len(set(e['summary']['roi_init'] for e in r.values()))==1
            for k,e in r.items():
                ref=('P3F' if k.startswith('P3') else ('H0' if k in ('OnlyF','R2','H0','Coverage') or k.startswith('Mix') else ('P135' if k.endswith('135') or k.startswith('Feed') else 'P0')))
                p=e['steps'];q=r[ref]['steps'];t=p[0];s=e['summary'];st=s['status']
                def first(rows):
                    return (rows[0].get('execution') or [{}])[-1].get('command')
                a1=p[1]['new'] if len(p)>1 else 0
                total=s['roi_after']-s['roi_init']
                changed=int(first(p)!=first(q))
                yield dict(family=entry['id'].split('_')[0],id=entry['id'],idx=i,tag=k,ref=ref,changed=changed,
                  initial=s['roi_init'],first=a1,next=total-a1,added=total,success=s['success'],risk=int(st in ('contact','uncertified')),
                  early_contact=int(st=='contact' and len(p)==1),actions=s['actions'],state=st,at=s['y'])
def guard(run_name,labels):
    r,_=check_all(run_name)
    assert run_name=='goal' and not r.get('options') and (r['version'],r['program'])==(release,exe)
    assert not any(type(t)==dict and t.get('options') for t in r['methods'].values())
    assert digest(Path('archive')/release/'config/arm.json')==digest('config/arm.json')
    return r,sorted(r['methods'])
def stats(workers):
    verify_lock('goal');verify_lock('scenes-goal')
    process('goal',workers)
    audit('goal','H0','R2')
    refs=['P0','P135','P3F','H0','Coverage','R2']
    infer_grouped('goal',['goal'],refs,[],((64,64),16),['manifests/goal.lock','manifests/scenes-goal.lock'])
    z=list(raw_rows())
    assert len(z)==19*2048
    out=Path('analysis/goal')
    save_csv(out/'entry.csv.gz',z)
    rows=[]
    for key in plan()['batches']['goal']['methods']:
        a=[x for x in z if x['tag']==key]
        assert len(a)==2048
        rows.append(dict(tag=key,ref=a[0]['ref'],n=len(a),**{k:sum(x[k] for x in a)/len(a)
              for k in 'initial changed first next added success risk early_contact actions at'.split()}))
    save_csv(out/'decomposition.csv',rows)
    rigid.selected=guard
    rigid.validate_run('goal','all')
    print('PASS',stamp(),'goal trials',len(z),flush=True)
if __name__=='__main__':
    os.chdir(root)
    t=sys.argv[1];n=int(sys.argv[2]) if len(sys.argv)>2 else 1
    if t=='run':
        verify_lock('goal');verify_lock('scenes-goal')
        run('goal',read('config/goal.json')['batches']['goal'],n)
    elif t=='stats':stats(n)
    else:{'freeze':freeze_all,'make':make,'smoke':smoke}[t]()

