#!/usr/bin/python3
"""Two-dimensional slices on frozen pose states. No action is fed back."""
from pathlib import Path
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/p) for p in ('snapshot','scripts')]
from driver import *
from metrics import *
import numpy as np
from scipy.stats import spearmanr
grid_exe='audit/grid'
base=Path('data/dense')
dst=Path('analysis/dense')
def sources():
    s=read('snapshot/plan.json')
    entries={r['id']+'_'+r['slot']:r for r in read('data/pose_frames/index.json') if r['mode']=='count'}
    named={r['scene']:r['case'] for r in get_csv('analysis/pose_frames/examples.csv')}
    # No gain information for the eight fixed benchmark slices.
    for f in ['matrix_560000','duct_570000']:
        for k in s['slots']:named[f+'_'+k]='fixed'
    assert len(named)==18
    for label in sorted(named):
        it=entries[label];assert it['hash']==digest(it['file'])
        z=read(it['file']);h=z['history']
        w=read(fpath('poses',it['id']))
        q=inputs(w,s,it['source'],it['slot'],h,stream(s['stream'],it['id'],0),False)
        q['H0']=s['selectors']['H0']
        v=z['output']
        a=v['methods']['H0']
        q['anchors']=[dict(u=k['u'],ds=k['ds']) for k in a.get('options',[])]
        yield dict(scene=label,case=named[label],id=it['id'],tick=v['tick'],slot=it['slot'],sha=it['hash']),q,v
def chosen(v,tag):
    x=v['methods'][tag]
    k=x['plan']['chosen']
    opts=x.get('options',[])
    return dict(method=tag,total=len(opts),legal_paths=sum(t['check']['path'] for t in opts),
       best=max((o['check']['gain'] for o in opts),default=0),
       status=opts[k]['check']['status'] if k>=0 else x['plan']['status'],gain=opts[k]['check']['gain'] if k>=0 else 0)
def check(o,v):
    for key in ['state','seen','prior','stream','nroi','points','tick','sigma']:assert o[key]==v[key],key
    h=v['methods']['H0'];opts=h.get('options',[]);a=o.get('anchors',[])
    assert len(opts)==len(a)
    for z,b in zip(opts,a):
        assert z['end']['q']==b['q'] and z['gap']==b['margin']
        assert abs(z['score']-b['H0'])<1.e-10
        if z['check']['bridges']==0 and z['check']['status']!='known_path':
            assert not b['bridges']
            for key,item in z['check'].items():assert b[key]==item
    if 'grid' in o:
        assert all(t['status'] for t in o['grid'])
        assert all((i['gain']<=o['nroi']-o['seen']) for i in o['grid'] if 'gain' in i)
    return len(a)
def test():
    count=0
    with Pipe(grid_exe) as probe:
        for x,q,v in sources():
            t=probe(dict(q,half=2,only_anchors=(x['case']!='fixed')))
            count+=check(t,v)
            if x['case']=='fixed':assert len(t['grid'])==75
            print('PASS',x['scene'],len(t.get('anchors',[])),flush=True)
    print('PASS reconstructed anchors',count,flush=True)
def freeze():
    deps=['audit/grid_suffix.inc','audit/grid_build.py','audit/grid.cpp',grid_exe,'audit/scan.py','snapshot/inputs.lock',
          'data/pose_frames/index.json','analysis/pose_frames/examples.csv','docs/密集方向截面.md']
    fixed('manifests/grid.lock',''.join(digest(f)+'  '+f+'\n' for f in deps).encode())
def lock():
    p=Path('manifests/grid.lock')
    for line in p.read_text().splitlines():
        h,f=line.split('  ',1);assert digest(f)==h
    checklock()
    return digest(p)
def execute():
    version=lock();base.mkdir(parents=True,exist_ok=True)
    guard=(base/'guard.lck').open('w')
    fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    jobs=[];n=0
    with Pipe(grid_exe) as probe:
        for x,q,v in sources():
            h=dict(q,half=20);tag=sha(encode([version,h,x]))
            file=base/'parts'/(x['scene']+'.json.gz');ok=file.with_suffix('.ok')
            if not ok.exists():
                out=probe(h)
                check(out,v)
                dump(file,dict(input=tag,metadata=x,vector=out))
                fixed(ok,encode(dict(scene=x['scene'],file=str(file),hash=digest(file),key=tag))+b'\n')
            t=read(ok);assert t['key']==tag and t['hash']==digest(file)
            result=read(file);assert result['input']==tag
            data=result['vector'];check(data,v);jobs.append(t)
            assert len(data['grid'])==3*41**2
            n+=len(data['grid'])
            print(stamp(),x['scene'],n,flush=True)
    fixed(base/'index.json',encode(jobs)+b'\n')
    print('PASS',len(jobs),n,flush=True)
def summarize():
    lock()
    src={r['scene']:r for r in read(base/'index.json')}
    rows=[];samples=[];score=[];selected=[];feedback=[]
    for x,q,v in sources():
        idx=src[x['scene']];assert digest(idx['file'])==idx['hash']
        result=read(idx['file'])['vector'];check(result,v)
        s={k:x[k] for k in ['scene','case','slot','tick']}
        items=result['grid']
        for p,z in enumerate(items):
            t={k:z.get(k,'') for k in ['ix','iz','ds','status','H0','S','G','F','P','Q','ray','margin','path','risk','dy','visible','gain','new']}
            samples.append(dict(s,file=idx['file'],hash=idx['hash'],index=p,**t))
        for period,res in [(4,11),(2,21),(1,41)]:
            chosen_grid=[z for z in items if z['ix']%period==0 and z['iz']%period==0]
            assert len(chosen_grid)==3*res*res
            legal=[z for z in chosen_grid if 'S' in z]
            path=[z for z in legal if z['path']]
            arrivals=[z for z in path if z['status']=='arrived']
            best=max(arrivals,key=lambda z:z['gain'],default={})
            b=dict(s,side=res,total=len(chosen_grid),legal=len(legal),paths=len(path),arrived=len(arrivals),
                valid=sum(z['gain']>0 for z in arrivals),best=best.get('gain',0),
                best_x=best.get('ix',''),best_z=best.get('iz',''),best_ds=best.get('ds',''),
                best_s=best.get('S',''),best_H0=best.get('H0',''),roi0=result['seen'],den=result['nroi'])
            for target in ['S','F','G','H0']:
                top=max(path,key=lambda z:z[target],default={})
                b[target+'_gain']=top.get('gain',0);b[target+'_status']=top.get('status','none')
                def rho(group):
                    a=[v[target] for v in group];y=[v['gain'] for v in group]
                    if len(set(a))<2 or len(set(y))<2:return ''
                    return float(spearmanr(a,y)[0])
                score.append(dict(s,side=res,method=target,max_score=top.get(target,''),max_gain=top.get('gain',0),
                                  status=top.get('status','none'),rho_path=rho(path),rho_arrived=rho(arrivals)))
            rows.append(b)
        group=rows[-3:]
        assert group[0]['best']<=group[1]['best']<=group[2]['best']
        for k in ['P0','noF','noFK','A','ARflex','B','R2','H0','Contour','TBSc']:
            selected.append(dict(s,dense=group[-1]['best'],**chosen(v,k)))
        modes=collections.Counter(z['status'] for z in items)
        feedback.extend(dict(s,status=key,n=value) for key,value in sorted(modes.items()))
    save_csv(dst/'grid.csv.gz',samples)
    save_csv(dst/'cases.csv',rows);save_csv(dst/'scores.csv',score)
    save_csv(dst/'choices.csv',selected);save_csv(dst/'outcomes.csv',feedback)
    print('PASS dense directions',len(samples),'outcomes',len(rows),'nested grids',flush=True)
if __name__=='__main__':
    os.chdir(root)
    {'smoke':test,'freeze':freeze,'run':execute,'stats':summarize}[sys.argv[1]]()

