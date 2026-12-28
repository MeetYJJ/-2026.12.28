#!/usr/bin/python3
"""All-point exact checks for disks in STOP01. Keep the original spatial.py frozen."""
from pathlib import Path
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ['stop','scripts']]
import spatial
from spatial import *
from scipy.spatial.distance import cdist
from collections import Counter
class Exhaustive:
    def __init__(self,points):
        self.A=np.ascontiguousarray(points,dtype=np.float64)
        assert np.isfinite(self.A).all() and len(self.A)>0
    def query(self,q):
        step=max(1,524288//len(self.A))
        out=[]
        for i in range(0,len(q),step):
            d=cdist(q[i:i+step],self.A,'sqeuclidean')
            out.append(d.min(axis=1))
        return np.sqrt(np.concatenate(out)),None
def check(name,allrows=True):
    cfg,index=check_all(name)
    exe,release=verify(cfg['version'])
    target=Path('analysis')/name
    data=[x for x in get_csv(target/'prefixes.csv.gz') if x['reason']=='cover']
    entries={(v['id'],v['tag']):v for v in index}
    keys=[Path(__file__),Path('stop/spatial.py'),Path('data')/name/'index.json',target/'prefixes.csv.gz']
    fingerprint=sha(encode([[str(k),digest(k)] for k in keys]+[release]))
    roster=Counter()
    points=0;checks=0;rows=[];outputs=[]
    path=Path('review/disks')/name
    spatial.cKDTree=Exhaustive
    print(stamp(),name,'available',len(data),'all',allrows,flush=True)
    with Pipe(cfg['program'],cwd=exe) as replay:
        for z,x in enumerate(data):
            limited=roster[x['tag']]<10
            if not limited and not allrows:continue
            h=entries[x['id'],x['tag']];i=int(x['idx'])
            assert digest(h['file'])==h['hash']==x['sha']
            tok=sha(encode([fingerprint,x]))
            p=path/(tok[:24]+'.json')
            if p.is_file():
                a=read(p);row=a['row']
                assert a['request']==tok and a['hash']==sha(encode(row))
            else:
                w=family(h['set'],x['id'])['scenes'][i]
                req=task_request(cfg,x['tag'],h['set'],h,i,w)
                o=replay(dict(req,full=True))
                subset(read(h['file'])[i],o)
                pos=o['steps'][-1]['state']['tip']
                d=float(x['delta']);r=float(x['radius'])
                assert r==d*.94+req['policy']['tolerance'] and pos[1]+d<=310
                A=rebuild(o['steps'])
                lev,n,slack=independent(A,pos,d,r)
                assert slack>0. and 0<=lev<=20
                row=dict(run=name,id=x['id'],idx=x['idx'],tag=x['tag'],tick=x['tick'],y=pos[1]+d,radius=r,
                         returns=len(A),levels=lev,visited=n,margin=slack,file=x['file'],sha=x['sha'])
                dump(p,dict(request=tok,hash=sha(encode(row)),row=row))
            points+=row['returns'];roster[x['tag']]+=1;checks+=row['visited']*row['returns']
            row={k:row[k] for k in 'run id idx tag tick y radius returns levels visited margin file sha'.split()}
            rows.append(row)
            if limited:outputs.append(row)
            if z%20==0:print(stamp(),z+1,name,row['id'],row['idx'],row['visited'],row['margin'],flush=True)
    out=target/'recheck.csv'
    if out.exists():
        old=list(get_csv(out));assert len(old)==len(outputs)
        for a,b in zip(old,outputs):
            for k,v in a.items():
                assert str(b[k])==v or k=='margin' and abs(float(v)-float(b[k]))<1.e-9,(k,v,b[k])
        print('compared',name,len(old),'published samples to full search',flush=True)
    else:save_csv(out,outputs)
    if allrows:
        assert len(data)==len(rows)
        save_csv('analysis/stop_transfer_detail/'+name+'.csv',rows)
    print('PASS',stamp(),name,len(rows),'certificates',points,'raw returns',checks,'pairwise ranges',roster,flush=True)
if __name__=='__main__':
    os.chdir(root)
    for name in (sys.argv[1:] or ['stop_free','stop_free_arc','stop_out','stop_out_arc','stop_test','stop_test_arc']):
        check(name,name not in ('stop_test','stop_test_arc'))

