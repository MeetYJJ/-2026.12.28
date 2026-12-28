#!/usr/bin/python3
"""Analytic stretch counterexamples and positive/negative visibility controls."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
def evaluate():
    program='audit/reach'
    sources=[program,program+'.cpp','snapshot/poses.cpp','snapshot/inputs.lock',
             'config/arm.json','baseline/config/p0.json','baseline/config/comparison.json','audit/reach.py']
    baseline=sha(encode({k:digest(k) for k in sources}))
    out0=Path('data/extensions')
    directory=Path('analysis/mechanisms')
    trials=[];files=[]
    with Pipe(program) as worker:
        for scene in ('free_690000','straight_690001','sealed_690002'):
            w=family('control',scene)['scenes'][0]
            path0=path('limiting','control',scene,'Straight')
            assert digest(path0)==read(path0.with_suffix('.ok'))['hash']
            plain=read(path0)[0];assert len(plain['steps'])>1
            for gap in (0,1,5,10,15,20,21):
                dest=out0/(scene+'_%02d.json.gz'%gap)
                req=dict(scene=dict(geom=w['geom']),excess=gap,stream=173510)
                actual=worker(req)
                rec=dict(version=baseline,input_hash=sha(encode(req)),request=req,result=actual)
                if not dest.exists():dump(dest,rec)
                assert rec==read(dest)
                h=digest(dest);files.append(dict(file=str(dest),hash=h))
                assert sum(s>1.e-8 for s in actual['sigma'])==4 and actual['axial_row']==0
                assert actual['roi0']==plain['steps'][0]['seen']
                for t,s in sorted(actual['records'].items()):
                    pl=s['plan'];k=pl['chosen'];a=s.get('endpoints',[])
                    assert len(s['attempts'])==pl['trials']==135
                    assert all(e['pos']>=gap-1.e-7 for e in a)
                    item=a[k] if k>=0 else {};v=item.get('result',{})
                    tests=s['attempts'];prediction=s['nominal']
                    if t in ['A','AR']:
                        tol=2 if t=='A' else 20;rot=tol if t=='A' else 15
                        assert all(q['pos']<=tol+1.e-8 and q['rot']<=rot+1.e-8 for q in a)
                        if gap>tol:assert not a
                        if gap<tol:assert a
                    else:
                        assert max(q['norm'] for q in tests)<1.e-10
                        if t=='noNoise':
                            assert len(a)==1 and k==0 and abs(a[k]['pos']-gap)<1.e-7
                            assert plain['steps'][1]['state']['q']==a[k]['end']['q']
                            assert plain['steps'][1]['new']==v['gain']
                    if scene.startswith('sealed'):assert all(q['result']['gain']==0 for q in a)
                    r=dict(scene=scene,extra=gap,depth=gap+22,tag=t,attempts=135,
                           solved=sum(u['solved'] for u in tests),legal=len(a),
                           arrived=sum(q['result']['status']=='arrived' for q in a),
                           useful=sum(q['result']['valid'] for q in a),
                           closest=min((q['pos'] for q in a),default=''),rank_item=k,
                           pos=item.get('pos',''),angle=item.get('rot',''),status=v.get('status',pl['status']),
                           gain=v.get('gain',0),best=max((q['result']['gain'] for q in a),default=0),
                           ref_g=prediction['G'],ref_f=prediction['F'],ref_s=prediction['S'],
                           nominal_dls=max(q['norm'] for q in tests) if t in ('P0','noNoise') else '',
                           file=str(dest),sha=h)
                    trials.append(r)
            print('PASS',scene,plain['steps'][1]['new'],flush=True)
    assert len(trials)==84
    fixed(out0/'index.json',encode(files)+b'\n')
    save_csv(directory/'overreach.csv',trials)
    print('PASS axial analytic controls',len(files),'histories with imposed poses, solver comparisons',len(trials),flush=True)
if __name__=='__main__':
    os.chdir(root);evaluate()

