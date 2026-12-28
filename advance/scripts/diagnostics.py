#!/usr/bin/python3
"""Secondary computations. Explicit checkpoints keyed by all raw index digests.
Never include a masked depth when explaining a failure. The original frozen
impact evaluator is used only on unmasked policies in these calls.
"""
from inference import *
import factor,prefix_stats,compute_budget,rim_probe,impact,equivalence
from contextlib import redirect_stdout
def point(name,task,f,paths):
    folder=Path('analysis/secondary')/name
    key=folder/(task+'.json')
    runs=['confirm','comparison'] if name=='main' else [name]
    # Ignore the evaluator ineligibility of motion branches when summarizing
    # actual contacts. Directory names and field names identify the input batch.
    files={str(k):digest(k) for k in paths}
    ident=dict(inputs={run:digest('data/'+run+'/index.json') for run in runs},
               code=files)
    if key.exists():
        r=read(key)
        if r['source']==ident and all(Path(k).exists() and digest(k)==v for k,v in r['outputs'].items()):
            print(stamp(),'verified',name,task,flush=True);return
    print(stamp(),'start',name,task,flush=True)
    out=f()
    if not isinstance(out,list):raise ValueError(task)
    assert all(Path(p).is_file() for p in out)
    dump(key,dict(source=ident,outputs={str(k):digest(k) for k in out}))
    print(stamp(),'complete',name,task,flush=True)
def checks(name):
    paths=['scripts/diagnostics.py','scripts/metrics.py','scripts/common.py','scripts/batch.py']
    def unit(key,f,*files):
        return point(name,key,f,paths+list(files))
    d=Path('analysis')/name;f=Path('analysis/results')/name
    scheme=['confirm','main','stress','foreign','barrier','removal']
    if name in scheme:
        def factorial():
            factor.controlled(name)
            keep=['extra_effects'] if name!='removal' else []
            if name!='foreign':keep+=['grid_pairs','factor','levels']
            return [f/(x+'.csv') for x in keep]
        unit('factors',factorial,'scripts/inference.py','scripts/factor.py')
    if name=='main':return
    cfg,index=check_all(name)
    if name in ('confirm','removal','limiting'):
        def validate_scores():
            pairs=(['H0','R1'] if name!='removal' else ['Diag','Ray50'])
            out=[]
            for x in pairs:
                equivalence.audit(name,x,'R2')
                dest=d/('equal_'+x+'_R2.csv')
                os.replace(d/'equivalence.csv',dest);out.append(dest)
            return out
        unit('orders',validate_scores,'scripts/equivalence.py')
    if {'R2','Masked','R4'}<=set(cfg['methods']):
        def probe():
            rim_probe.summarize(name)
            return [d/'rim_probe.csv']
        unit('rim',probe,'scripts/rim_probe.py','bin/rim_probe')
    if name not in ('variation',):
        def extra():
            prefix_stats.additional(name)
            return [d/x for x in ['frames.csv','first_summary.csv','first_event.csv.gz','decision_times.csv','failure_modes.csv','modes_summary.csv']]
        unit('profiles',extra,'scripts/prefix_stats.py','scripts/failures.py')
    if name in ('limiting','confirm','comparison','stress','foreign','barrier'):
        def budgets():
            compute_budget.run(name)
            return [d/x for x in ['time_budget.csv.gz','time_summary.csv']]
        unit('budget',budgets,'scripts/compute_budget.py')
        def contacts():
            # Remove masked frame at read time, including when it coincides
            # with a contact. The final command is still attached to the last
            # row since impact.cpp reads its execution separately.
            impact_all(name)
            return [d/'impact.csv',d/'impact_summary.csv']
        unit('contacts',contacts,'bin/impact','src/impact.cpp')
def impact_all(name):
    d=Path('analysis')/name;events=get_csv(d/'events.csv.gz')
    data=[];t0=time.monotonic()
    cfg=read('data/'+name+'/run.json')
    assert not cfg.get('options')
    assert all(not isinstance(x,dict) or not x.get('options') for x in cfg['methods'].values())
    prev_file=None;previous=None
    with Pipe('bin/impact') as probe:
        for e in events:
            if e['status']!='contact':continue
            if e['file']!=prev_file:
                assert digest(e['file'])==e['file_sha']
                prev_file=e['file'];previous=read(prev_file)
            k=int(e['idx']);o=previous[k]
            w=family(e['set'],e['id'])['scenes'][k]
            seen=[dict(state=t['state']) for t in o['steps'] if not t.get('masked')]
            masked=len(o['steps'])-len(seen)
            assert not masked or e['tag']=='Masked'
            seen[-1]['execution']=o['steps'][-1]['execution']
            q=probe(dict(scene={'geom':w['geom']},steps=seen))
            p=q.pop('point')
            q.update({j:e[j] for j in ['run','set','type','id','idx','n','width','risk','file','file_sha']})
            q['hit_item']=q['tag'];q['tag']=e['tag'];q['masked']=masked
            q['x'],q['y'],q['z']=p
            data.append(q)
            if time.monotonic()-t0>=60:print(stamp(),len(data),'contacts',flush=True);t0=time.monotonic()
    save_csv(d/'impact.csv',data)
    size=collections.Counter(x['tag'] for x in data)
    summaries=[]
    for x in get_csv(d/'overall.csv'):
        k=x['tag'];n=size[k]
        assert n==int(x['fail_contact'])
        group=[z for z in data if z['tag']==k]
        keys=['outside','occluded','visible_between_samples']
        counts=collections.Counter(z['class'] for z in group)
        assert sum(counts[j] for j in keys)==n
        r=dict(tag=k,n=n,**{j:counts[j] for j in keys})
        r['hits_link5']=sum(q['link']==4 for q in group)
        r['raw_less_margin']=sum(q['raw_gap_mm']<.8 for q in group)
        r['map_less_margin']=sum(q['mapped_link_gap_mm']<.8 for q in group)
        r['masked']=sum(q['masked'] for q in group)
        for g in ['raw_patch_mm','retained_patch_mm','raw_gap_mm','mapped_body_gap_mm','residual']:
            r[g+'_median']=statistics.median(q[g] for q in group) if n else ''
            r[g+'_max']=max((q[g] for q in group),default='')
        summaries.append(r)
    save_csv(d/'impact_summary.csv',summaries)
    print('PASS',name,'real contacts',len(data),'max residual',max((abs(t['residual']) for t in data),default=0),flush=True)
if __name__=='__main__':
    os.chdir(root)
    for arg in sys.argv[1:]:checks(arg)

