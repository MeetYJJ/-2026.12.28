#!/usr/bin/python3
"""Unit checks, identical raw actions, shadow optics and independent support audit."""
from proof import *
from compare import *
def strip_time(x):
    if isinstance(x,list):return [strip_time(t) for t in x]
    if isinstance(x,dict):return {k:strip_time(t) for k,t in x.items() if not k.endswith('_ms')}
    return x
def logic():
    values={k:dict(episodes=960,success=500,risk=20) for k in profiles()}
    y=select_automatic(values)
    assert y['choice']=='Serial' and not y['qualified']
    values['Relay']['success']+=28
    assert select_automatic(values)['choice']=='Serial'
    values['Relay']['success']+=1
    assert select_automatic(values)['choice']=='Relay' and select_automatic(values)['qualified']
    values['Relay']['risk']+=10
    assert select_automatic(values)['choice']=='Serial'
    values['Relay'].update(success=491,risk=10)
    assert select_automatic(values)['choice']=='Relay' and not select_automatic(values)['qualified']
    values['Relay']['success']-=1
    assert select_automatic(values)['choice']=='Serial'
    print('PASS',stamp(),'predefined thresholds and joint selection',flush=True)
def main():
    logic()
    a=profiles('Relay');r=original(a)
    stats=collections.Counter()
    evidence=[]
    with Pipe(PROGRAM) as execute,Pipe('relay/inspect') as optic,Pipe('transit/steer') as older,Pipe('corridor/choose') as gated:
        def run_one(t,w,i=0,seed=5317,once=False,full=False,old=False):
            u=task_request(r,t,'curve_relay_sample',dict(id='case_'+str(seed)),i,w)
            assert 'geom' in u['scene'] and len(u['scene'])==1
            u.update(full=full,one=once)
            trial=(gated if t=='Dense' else older)(u) if old else execute(u)
            if not once:validate(trial)
            stats['runs']+=1
            return trial
        pure=dict(geom=[dict(c=[0,456,0],h=[900,4,900],r=[[1,0,0],[0,1,0],[0,0,1]],tag='wall',radius=0)])
        closed=dict(geom=[dict(pure['geom'][0],c=[0,11,0],h=[100,2,100])])
        # Empty square guide with finite-depth returns on the four walls.
        for s in (-1,1):
            pure['geom'].extend([dict(pure['geom'][0],c=[s*164,225,0],h=[4,230,165]),
                                 dict(pure['geom'][0],c=[0,225,s*164],h=[165,230,4])])
        for w in [pure,closed]:
            control={k:run_one(k,w) for k in TAGS}
            for t,expected in [('Relay',4),('Serial',7)]:
                x=scope(control[t]);assert x['commit']==(expected if w is pure else 8)
                assert x['released']==int(w is pure)
                if w is closed:assert x['status']=='stuck' and x['positive']==0
                else:assert x['steer']==expected+1 and x['success']==1
                inspect_trial(optic,w,control[t],w is pure,True)
            for l,b in pairs(control,None):compare(control[l],control[b],l,b)
        print('PASS',stamp(),'open and solid; geometric and pixel proofs',flush=True)
        # Known alternate outcomes occur beyond this image and are withheld.
        for i,path0 in enumerate(sorted(Path('data/relay_sample').glob('*.json.gz'))):
            g=read(path0);f=g['type']
            if f.startswith('pair'):
                q=g['scenes']
                for j in range(4):
                    t=['Serial','Relay','D1','Order'][j]
                    u,v=(run_one(t,w,seed=g['seed'],once=True) for w in (q[j],q[j+4]))
                    x,y=u['steps'][0],v['steps'][0]
                    assert image(x)==image(y)
                    assert strip_time(x['plan'])==strip_time(y['plan'])
                    assert x['execution'][-1]['command']==y['execution'][-1]['command']
                    stats['hidden_swaps']+=1
            if i%3:continue
            for j in ([0,4] if f.startswith('pair') else [0,7]):
                w=g['scenes'][j];m={}
                for t in a:
                    m[t]=run_one(t,w,j,g['seed'])
                    if t in ['D1','Dual','R2','Contour','VisualWork','TBSc','Dense']:
                        v=run_one(t,w,j,g['seed'],old=True)
                        assert strip_time(v)==strip_time(m[t]),(f,t)
                        stats['old_matches']+=1
                for t in ['Serial','Relay']:
                    u=scope(m[t])
                    result=inspect_trial(optic,w,m[t],bool(u['released']),True)
                    stats['releases']+=result['release'];stats['pixels']+=result['pixels']
                    evidence.append(dict(family=f,idx=j,method=t,commit=u['commit'],steer=u['steer'],**result))
                for l,b in pairs(m,'Relay'):
                    compare(m[l],m[b],l,b);stats['prefixes']+=1
                print(stamp(),f,j,'old versions and prefixes checked',flush=True)
        assert stats['hidden_swaps']==36 and stats['old_matches']==70 and stats['prefixes']==80
        save_csv('analysis/relay/controls.csv',evidence)
        print('PASS',stamp(),dict(stats),'raw and alignment tests',flush=True)
if __name__=='__main__':main()

