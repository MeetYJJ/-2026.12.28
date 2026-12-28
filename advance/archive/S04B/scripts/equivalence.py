#!/usr/bin/python3
"""Check deterministic decision equivalence separately from compute cost."""
from metrics import *
def compare(a,b):
    f=('y','max_y','risk','frames','status','success','feed','max_spool','max_deg','roi_init','roi_after',
       'actions','looks','half','paths','min_lower','min_sample','cam_motion','q_motion','sum_abs_spool')
    for k in f:
        if k in a['summary'] and a['summary'][k]!=b['summary'][k]:raise AssertionError((k,a['summary'][k],b['summary'][k]))
    assert len(a['steps'])==len(b['steps'])
    flights=0;pruned=0;tested=0;delta=0.
    for i,(p,q) in enumerate(zip(a['steps'],b['steps'])):
        for key in 'state execution seen new points observation'.split():
            if p.get(key)!=q.get(key):raise AssertionError((key,i))
        if 'plan' not in p:continue
        u,v=p['plan'],q['plan']
        flights+=1
        for key in ['status','score','ds','rank','origin','bridges','u','ref','map_gap','margin']:
            if u.get(key)!=v.get(key):raise AssertionError((i,key,u.get(key),v.get(key)))
        assert u['extra'].get('slots',u['trials'])==v['extra']['slots']>=v['trials']
        tested+=v['trials'];pruned+=v['extra']['deferred']
        delta=max(delta,abs(u.get('score',0)-v.get('score',0)))
    return dict(decisions=flights,deferred=pruned,evaluated=tested,max_error=delta,H0_ms=a['summary']['decision_ms'],R1_ms=b['summary']['decision_ms'])
def audit(run,first='H0',second='R1'):
    cfg,index=check_all(run);out=[]
    for x in index:
        if x['tag']!=first:continue
        b=read(path(run,x['set'],x['id'],second))
        a=read(x['file'])
        for i,(u,v) in enumerate(zip(a,b)):
            out.append(dict(run=run,id=x['id'],idx=i,**compare(u,v)))
    assert out
    fields=out
    if (first,second)!=('H0','R1'):
        def rename(x):
            t=x.copy();left=t.pop('H0_ms');right=t.pop('R1_ms')
            t[first+'_ms']=left;t[second+'_ms']=right
            return t
        fields=[rename(x) for x in out]
    save_csv(Path('analysis')/run/'equivalence.csv',fields)
    def total(k):return sum(row[k] for row in out)
    print('PASS',run,'paired trajectories',len(out),'decisions',total('decisions'),
          'deferred',total('deferred'),'computed',total('evaluated'),'max score error',max(t['max_error'] for t in out))
    print(first+'_ms',total('H0_ms')/total('decisions'),second+'_ms',total('R1_ms')/total('decisions'),
          'fraction_reduction',1-total('R1_ms')/total('H0_ms'))
def smoke():
    d=read('analysis/tune/selected.json')['H0']
    with Pipe('bin/sim') as sim, Pipe('bin/generate') as gen:
        pairs=0
        for key in ('free','sealed','edge','small','straight','mislead','matrix','duct'):
            fam=gen(dict(type=key,seed=8124,counts=[1,4],widths=[70,94]) if key!='duct' else
                    dict(type=key,seed=9124,counts=[0,10],widths=[86,106]))
            for w in fam['scenes']:
                a=sim(request(w,d));b=sim(request(w,dict(d,method='R1')))
                pairs+=compare(a,b)['decisions']
                c=sim(request(w,dict(d,method='R2')))
                compare(a,c)
            print('PASS',key,len(fam['scenes']))
        print('PASS equal selected actions',pairs)
if __name__=='__main__':
    os.chdir(root)
    if len(sys.argv)>1:audit(*sys.argv[1:])
    else:smoke()
