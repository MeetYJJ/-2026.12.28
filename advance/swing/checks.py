#!/usr/bin/python3
"""SWP01. No selection or response read from any held-out set."""
from record import *
def strip(o):
    if isinstance(o,dict):return {k:strip(v) for k,v in o.items() if not k.endswith('_ms')}
    if isinstance(o,list):return [strip(v) for v in o]
    return o
def rules():
    def choice(**values):
        v={g:dict(episodes=1344,risk=20,success=600+values.get(g,0)) for g in GATES+BASIC}
        return choose(v,look='Vertical')
    a=choice(Fan=40,Slide=40,Relay=100)
    assert a['choice']=='Serial' and len(a['changes'])==2
    assert choice(Fan=41,Bend=82,BendR=123)['choice']=='BendR'
    assert choice(Fan=41,Bend=81,FanR=100)['choice']=='FanR'
    assert choice(Fan=40,Slide=41,SlideR=81)['choice']=='Slide'
    assert choice(Fan=1,Slide=1)['primary']==BASIC+['SIL']+['S'+t for t in CHASE]
    trial=a['validation']
    trial['Fan'].update(success=587,risk=6)
    assert choose(trial,'Pair')['choice']=='Fan'
    trial['Fan']['success']-=1
    assert choose(trial,'Adjust')['choice']=='Serial'
    for ref in GATES:
        assert len(fleet(ref,False,'Vertical'))==22 and len(primary_keys(ref)) in (7,8)
    print('PASS',stamp(),'upgrade, fallback, streak and validation',flush=True)
def smoke():
    rules()
    stats=collections.Counter()
    logs=[];cert=[];seq=['Vertical','Pair','Adjust']
    with Pipe(PROGRAM) as sim,Pipe('relay/steer') as old,Pipe('sil/controller') as view,Pipe('swing/verify') as judge,Pipe('relay/inspect') as ray:
        def test(w,t,params,i,one=False,repeat=False):
            job=task_request(dict(methods=params),t,'curve_swing_sample',dict(id='test_5317'),i,w)
            job['one']=one
            assert set(job['scene'])=={'geom'}
            o=sim(job)
            stats['closed' if not one else 'single']+=1
            if not one:validate(o)
            if repeat:
                alt=view if t=='SIL' else old
                v=alt(job)
                if not one:validate(v)
                assert strip(v)==strip(o),(t,i,'archive')
                stats['archive']+=1
            return o
        wall=dict(c=[0,456,0],h=[900,4,900],r=[[1,0,0],[0,1,0],[0,0,1]],tag='wall',radius=0)
        arena=dict(geom=[wall]);closed=dict(geom=[dict(wall,c=[0,11,0],h=[100,2,100])])
        for s in (-1,1):
            arena['geom']+=[dict(wall,c=[s*164,225,0],h=[4,230,165]),dict(wall,c=[0,225,s*164],h=[165,230,4])]
        cases=[("arena",0,arena),("closed",0,closed)]
        tests=sorted(Path('data/swing_sample').glob('*.json.gz'))
        assert len(tests)==22
        for j,file in enumerate(tests):
            g=read(file);f=g['type'];a=g['scenes']
            n=len(a)
            v=j%2
            chosen=(0 if not v else n//2-1,n//2 if not v else n-1)
            if n==2 or f.startswith(('pair','double')):
                # Same stream and public Request with only the invisible
                # geometry changed. Ask for a full first decision.
                for t in GATES+['SIL','Open','Revoke','D1','Dual']:
                    p=fleet('BendR',False,seq[j%3])
                    x,y=[test(a[i],t,p,j,True)['steps'][0] for i in chosen]
                    assert image(x)==image(y) and strip(x['plan'])==strip(y['plan'])
                    stats['hidden']+=1
            cases.extend((file.name.split('.')[0],i,a[i]) for i in chosen)
        print(stamp(),'hidden interventions',stats['hidden'],flush=True)
        for j,(name,i,w) in enumerate(cases):
            ref=GATES[j%8];p=fleet(ref,False,seq[j%3])
            episodes={};x={}
            for t in p:
                repeat=t in ['Serial','Relay','D1','SIL'] or (j%4==0 and t in ['Dual','R2','R4','VisualWork','TBSc','Contour'])
                o=test(w,t,p,j,False,repeat);episodes[t]=o
                x[t],deny=describe(o)
                stats['tests']+=x[t]['tests'];stats['blocks']+=x[t]['denied'];stats['limits']+=x[t]['limits']
                if name=='closed' and t in GATES:assert x[t]['status']=='stuck'
                if name=='arena' and t in GATES:assert x[t]['success'] and x[t]['near']==0
                logs.append(dict(id=name,idx=i,ref=ref,tag=t,**x[t]))
            checks=pairwise(episodes,x,ref);stats['pairs']+=len(checks)
            rows=proofs(judge,w,episodes,x,ray if j%4==0 else None)
            for z in rows:
                for column in ['edges','valid','paths','support','rays']:stats[column]+=z[column]
                cert.append(dict(id=name,idx=i,**z))
            print(stamp(),j+1,'of',len(cases),name,i,stats['archive'],'archive',stats['tests'],'checks',stats['blocks'],'rejections',flush=True)
    assert stats['closed']==46*22 and stats['hidden']==14*13
    assert stats['blocks']>0 and stats['valid']>500 and stats['rays']>20000
    save_csv('analysis/swing_debug/trials.csv',logs)
    save_csv('analysis/swing_debug/support.csv',cert)
    print('PASS',stamp(),dict(stats),'pilot identities, envelope, prefixes and hidden interventions',flush=True)
if __name__=='__main__':smoke()

