#!/usr/bin/python3
"""Reproduce the indistinguishable start test and a constructive escape.
The 12 controls are special-purpose interventions and never selected as policies."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from replays import *
t0=850421
home=Path('data/twins')
def wall(q):
    def box(c,h,k):return dict(c=c,h=h,tag=k,r=np.eye(3).tolist(),radius=0)
    return dict(geom=[box([0,432,0],[170,3,170],'end'),box([261*q,4,0],[239,2,500],'entry')])
def group(n):
    p=read('data/'+n+'/run.json')
    assert not p.get('options')
    d={}
    for k,s in p['methods'].items():
        if isinstance(s,str):d[k]=dict(method=s)
        else:d[k]=s
        assert 'options' not in d[k]
    return d
def items():
    locked=group('confirm')
    for k,v in group('comparison').items():
        assert k not in locked;locked[k]=v
    for k,raw in sorted(locked.items()):yield k,raw,False
    for shape in ['tilt','follow']:
        for active,mask in [(False,False),(True,True),(True,False)]:
            for side in [1,-1]:
                k=shape+('_mask' if mask else '_peek' if active else '_fixed')+('_pos' if side>0 else '_neg')
                yield k,dict(method=k,active=active,follow=shape=='follow',mask_peek=mask,side=side),True
def actions(obs):
    a=obs['steps'][0]
    return {k:a[k] for k in ('observation','seen','points','plan')},[e['command'] for e in a.get('execution') or []]
def check():
    cells=[];pairs=[]
    with Pipe('audit/twins') as ops,Pipe('bin/sim') as frozen,Pipe('audit/guard') as audit:
        for key,settings,probe in items():
            res=[]
            for case,q in [('right',1),('left',-1)]:
                scene=wall(q)
                full=probe or key in ('R2','P0','R4','Contour','TBSc')
                inp=request(scene,settings,t0,full=full)
                save=home/key/(case+'.json.gz')
                sim=ops if probe else frozen
                out=sim(inp)
                if save.exists():
                    data=read(save)
                    assert data['input']==inp;subset(data['episode'],out);subset(out,data['episode'])
                else:dump(save,dict(input=inp,episode=out))
                s=out['summary'];r=out['steps'];res.append(out)
                guards=audit(dict(geom=inp['scene']['geom'],items=[dict(summary=s,steps=[
                      dict(state=a['state'],execution=a.get('execution',[])) for a in r])]))[0]
                assert guards['contact']==int(s['status']=='contact') and guards['unproved']==0
                a=actions(out)[1];last=(a or [{}])[-1]
                if full:
                    near0=sum(0<d<30 for d in r[0]['range'])
                    assert near0==0
                    near1=sum(0<d<30 for d in r[1]['range']) if len(r)>1 else ''
                    for f in r:validate_state(f['state'],False)
                else:near1=''
                cells.append(dict(key=key,probe=int(probe),case=case,frames=s['frames'],actions=s['actions'],
                    looks=s['looks'],status=s['status'],success=s['success'],risk=guards['contact'],y=s['y'],
                    cert=guards['lower_mm'],max_deg=guards['max_deg'],peak_mm=guards['wire'],
                    first_x=last.get('tip',[''])[0],first_y=last.get('tip',['',''])[1],first_ds=last.get('feed',''),
                    near=near1,file=str(save),sha=digest(save)))
            x,y=res
            assert actions(x)==actions(y),key
            if full:
                a,b=x['steps'][0]['range'],y['steps'][0]['range']
                assert len(a)==3072 and a==b
            pairs.append(dict(method=key,probe=int(probe),first_equal=1,right=x['summary']['status'],left=y['summary']['status'],
                         near_right=cells[-2]['near'],near_left=cells[-1]['near'],hash_first=sha(encode(actions(x)))))
            print(key,pairs[-1]['right'],pairs[-1]['left'],pairs[-1]['near_right'],pairs[-1]['near_left'],flush=True)
        assert len(pairs)==45
    assert all(r['first_y']=='' or float(r['first_y'])< -10 or r['risk'] for r in cells if not r['probe'] and r['key']=='R2')
    save_csv('analysis/mechanisms/twins.csv',cells)
    save_csv('analysis/mechanisms/twin_pairs.csv',pairs)
    print('PASS',len(pairs),'identical initial commands,',len(cells),'verified trajectories')
if __name__=='__main__':os.chdir(root);check()

