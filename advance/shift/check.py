#!/usr/bin/python3
"""Geometry and decision tests, only on the reserved program check group."""
from pathlib import Path
import sys,numpy as np,collections
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('curve','audit')]
from base import *
from equivalence import compare
from check_fit import untime
from depth import rays
def laws():
    m=methods()
    s=read('analysis/curve_look_tune/selected.json')['Dual']
    assert s['long_mm']==128 and s['loss']==.5 and s['cap_mm']==20
    m.pop('Deep')
    m['Dual']=s;m['SameD']=dict(m['R2'],look=128)
    for tag,k,h in [('Space8','room',8),('Inverse8','inverse',8),('Early','early',8),('Late','late',8),
                    ('Space4','room',4),('Space16','room',16)]:
        m[tag]=dict(s,method='Space',branch=k,threshold=h)
    assert len(m)==13 and all(v['options']==s['options'] for v in m.values())
    return m
def design_shift(start,size):
    return [dict(type='shift',start=start,size=size,counts=[2,6],widths=[68,76])]
def inspect(g):
    assert g['cert']['ok'] and len(g['scenes'])==8
    assert g['cert']['attempts']==g['cert']['geometry']+g['cert']['mechanical']+1
    seen=set()
    path=g['witness']
    assert path[-1]['tip'][1]>=310 and max(t['max_deg'] for t in path)<=25.000001
    allposes=set()
    def fingerprint(p):
        return sha(encode({k:v for k,v in p.items() if k!='diameter'}))
    for i,w in enumerate(g['scenes']):
        n=[2,6][i//4];d=[68,76][i//2%2];rev=i%2==1
        assert w['n']==n and w['width']==d and w['reverse']==rev
        assert w['support']['ok'] and w['support']['lower']>=.2-1.e-9
        assert len(w['ports'])==n
        assert sum(b['tag']=='port' for b in w['geom'])==sum(p['facets'] for p in w['ports'])
        assert all(p['diameter']==(d if ((j<n/2)!=rev) else 94) for j,p in enumerate(w['ports']))
        positions=set(fingerprint(u) for u in w['ports'])
        if i in (0,4):
            assert allposes<=positions;allposes=positions
        assert allposes==positions
        if n==6:
            assert all(abs(p['c'][1]-z)<=5 for p,z in zip(w['ports'],[45,78,111,211,244,277]))
        else:assert w['ports'][0]['c'][1]<140<w['ports'][1]['c'][1]
        seen.add(sha(encode(w['geom'])))
    assert len(seen)==8
    return seen
def geometry():
    labels=set();attempts=bad=0
    with Pipe('shift/generator') as build,Pipe('audit/entry') as axial:
        for job in expand({'design':design_shift(951000,8)}):
            v=build(job);assert build(job)==v
            labels.update(inspect(v))
            attempts+=v['cert']['attempts']
            bad+=sum(s['gap']<=0 for s in axial(dict(worlds=[dict(geom=w['geom']) for w in v['scenes']])))
            dump('data/shift_smoke/shift_'+str(job['seed'])+'.json.gz',v)
    assert len(labels)==64
    print('PASS',stamp(),'repeated generations',len(labels),'witnesses',attempts,'draws',bad,'axial blocks',flush=True)
def check():
    m=laws()
    same=old=brute=switched=projected=0
    err=0.;counts=collections.Counter()
    with Pipe('shift/sim') as S,Pipe('archive/CUR03/look/sim') as ref:
        for i in range(8):
            v=read('data/shift_smoke/shift_'+str(951000+i)+'.json.gz')
            inspect(v)
            w=v['scenes'][(5*i)%8]
            def trial(tag,runner=S,detail=False,one=False,**kw):
                law=dict(m[tag],**kw)
                args=law.pop('options')
                out=runner(request(w,law,91253,full=detail,one=one,**args))
                validate(out)
                return out
            for tag in ('R2','Dual','Q8','TBSc','R4','Contour'):
                a=trial(tag);b=trial(tag,ref)
                assert untime(a)==untime(b);old+=1
                if tag in ('R2','Dual'):
                    c=trial('Space8',branch='off' if tag=='R2' else 'on')
                    same+=compare(a,c)['decisions']
            for tag in ('Space8','Inverse8','Early','Late','Space4','Space16'):
                x=trial(tag);y=trial(tag,brute=True)
                brute+=compare(y,x)['decisions']
                prev=None
                if tag=='Space8':detail=trial(tag,detail=True);ledger={}
                for h,(l,r) in enumerate(zip(x['steps'],y['steps'])):
                    if tag=='Space8':
                        frame=detail['steps'][h];origin,D=rays(frame);radius=np.array(frame['range'])
                        for pt in origin+radius[radius>0,None]*D[radius>0]:
                            ledger.setdefault(tuple(np.floor(pt/2.6).astype(int)),pt)
                    if 'plan' not in l:continue
                    p=l['plan']['extra'];q=r['plan']['extra']
                    for key in ('anchor','far_mode','space_mm'):assert p.get(key)==q.get(key),(i,tag,h,p,q)
                    if 'anchor' not in q:continue
                    g=p['space_mm'];depth=l['state']['tip'][1]
                    expected=(g>m[tag]['threshold'] if tag.startswith('Space') else
                             (g<=8 if tag=='Inverse8' else (depth<140 if tag=='Early' else depth>=140)))
                    assert p['far_mode']==expected
                    if not expected:assert p['long_rays']==0
                    counts[expected]+=1
                    if tag!='Space8':continue
                    if prev is not None and prev!=expected:switched+=1
                    prev=expected
                    X=np.array(list(ledger.values()))-np.array(l['state']['tip'])
                    assert len(X)==l['points']
                    v=p['anchor_u'];dir0=np.array([v[0],1.,v[1]])
                    t=np.clip((X@dir0)/(dir0@dir0),0.,80.)
                    g2=min(20.,np.linalg.norm(X-t[:,None]*dir0,axis=1).min()-30.)
                    err=max(err,abs(g-g2));projected+=1
            print(stamp(),i,old,same,brute,projected,err,flush=True)
        assert len(counts)==2 and switched>0 and err<1.e-7
        w=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
        t=trial('Space8',detail=True,one=True)['steps'][0]
        w['geom'].append(dict(c=[11,300,0],h=[20,6,12],r=np.eye(3).tolist(),radius=0,tag='invisible'))
        other=trial('Space8',detail=True,one=True)['steps'][0]
        assert t['seen']==other['seen']==0 and t['range']==other['range'] and t['plan']==other['plan']
    print('PASS',stamp(),old,'old',same,'fixed modes',brute,'exhaustive',switched,'switches',
          projected,'independent projections',err,'and hidden-object check',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for cmd in sys.argv[1:]:{'geometry':geometry,'check':check}[cmd]()

