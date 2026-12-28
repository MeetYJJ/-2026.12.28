#!/usr/bin/python3
"""Read NUL01 raw option outcomes directly; exact grouped sign tests on integer gains.
Also keep paired ranking and relaxed-reference histories, not just selected totals."""
import sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
from itertools import product
from fractions import Fraction
SOURCE=Path('analysis/curve_null');OUT=Path('analysis/null_proof')
KEY='P0'.split()
PRIMARY=[('P0','noGuide'),('P0','noFK'),('P0','ARflex'),('RowEq','NullEq')]
def exact(y):
    # Polynomial coefficients count sign assignments. Use base 2^(n+1)
    # so that adding coefficients cannot carry to a different degree.
    y=[int(x) for x in y]
    threshold=abs(sum(y));total=sum(map(abs,y))
    if not threshold:return Fraction(1)
    d=(total-threshold)//2
    n=len(y);b=n+1;mask=(1<<((d+1)*b))-1
    h=1
    for u in sorted(map(abs,y)):
        if u<=d:h=(h+(h<<(b*u)))&mask
    # Sum the coefficients for the inclusive lower tail, then double by symmetry.
    return Fraction(2*(h%((1<<b)-1)),1<<n)
def test():
    cases=[[0,0],[-3,3,8],[5,0,7,-2,-5,34,2,11],list(range(-3,9)),[-6,-1,8,1,8]]
    for a in cases:
        n=len(a)
        q=sum(abs(sum(s*h for s,h in zip(t,a)))>=abs(sum(a)) for t in product((-1,1),repeat=n))
        assert exact(a)==Fraction(q,2**n)
def selected(w):
    ix=w['plan']['chosen']
    return {} if ix<0 else w['options'][ix]
def match(x,y):
    return not x and not y or (bool(x) and bool(y) and x['end']==y['end'])
def raw(entry):
    h=digest(entry['file']);assert h==entry['hash']
    key=sha(encode([entry,digest(__file__)]));p=Path('review/null_proof',entry['id']+'_'+entry['slot']+'.json.gz')
    if p.exists():
        q=read(p)
        assert q['key']==key and q['sha']==sha(encode(q['rows']))
        return q['rows']
    v=read(entry['file']);count=v['count'];m=count['methods']
    assert count['nroi']==12500 and len(m)==24
    p0=m['P0'];sk=m['noFK']
    x,y=p0.get('options',[]),sk.get('options',[])
    assert len(x)==len(y) and all(a['order']==b['order'] and match(a,b) for a,b in zip(x,y))
    ntrial=sum(len(t.get('options',[])) for t in m.values());assert ntrial==entry['options']
    def record(s):
        c=s.get('check',{})
        return int(c.get('gain',0)),int(c.get('valid',0)),int(c.get('risk',0))
    z={t:record(selected(w)) for t,w in m.items()}
    timed={}
    for t,w in v['timed']['methods'].items():
        timed[t]={}
        for r in w['timed']:
            assert r['chosen']<0 or 0<=r['finished_ms']<=r['budget']+1e-7
            timed[t][str(r['budget'])]=record(r)
    # Compare the same selected endpoint, the originally highest candidate,
    # and the reference id separately. Failures have zero utility.
    a=selected(p0);b=selected(sk)
    leading=p0['plan']['first'];old=sk['plan']['first']
    order=lambda q:int(q.get('order',-1))
    ref=lambda q:int(q.get('ref',-1))
    assert not a or order(a)>=0
    noise=m['noNoise']
    trials=p0.get('trials',[])
    relaxed=[q for q in trials if q['accepted']>=0 and q['err_mm']<=20.+1e-8 and q['err_full']<=15.+1.e-8]
    gain_relax=sum(x[q['accepted']]['check']['gain']>0 for q in relaxed)
    result=dict(id=entry['id'],slot=entry['slot'],sha=h,file=entry['file'],idx=v['fields']['idx'],tag=v['fields']['provider'],
                candidates=len(x),paths_differ=sum(a['check']!=b['check'] for a,b in zip(x,y)),rank=int(leading!=old),
                both=int(bool(a) and bool(b)),new_order=order(a),old_order=order(b),
                changed=int(not match(a,b)),ref_changed=int(ref(a)!=ref(b)),
                old_gain=z['noFK'][0],gain=z['P0'][0],plus=int(z['P0'][0]>z['noFK'][0]),minus=int(z['P0'][0]<z['noFK'][0]),
                new_risk=z['P0'][2],old_risk=z['noFK'][2],
                useful_relax=gain_relax,near=len(relaxed),near_chosen=int(any(q['accepted']==p0['plan']['chosen'] for q in relaxed)),
                act_relax=int(z['P0'][0]>0 and any(q['accepted']==p0['plan']['chosen'] for q in relaxed)),
                fallback=int(leading!=p0['plan']['chosen'] and p0['plan']['chosen']>=0),
                noise_changed=int(not match(a,selected(noise))),
                h0_r2=int(match(selected(m['H0']),selected(m['R2']))))
    rows=dict(result=result,count=z,timed=timed)
    dump(p,dict(key=key,rows=rows,sha=sha(encode(rows))))
    return rows
def summary(rows):
    st=read(SOURCE/'report.json');assert st['states']==768
    assert all(digest(k)==v for k,v in st['files'].items())
    for kind,n in [('count',18432),('timed',55296)]:
        label='count.csv.gz' if kind=='count' else 'timed.csv.gz'
        seen=set()
        for r in get_csv(SOURCE/label):
            ix=r['id'],r['slot']
            a=rows[ix][kind][r['tag']]
            if kind=='timed':a=a[r['budget']]
            assert list(a)==[int(r[k]) for k in ('gain','useful','risk')]
            seen.add((ix,r['tag'],r.get('budget')))
        assert len(seen)==n
    z=[r['result'] for r in rows.values()]
    save_csv(OUT/'reordered.csv',z)
    cols='candidates paths_differ rank both changed ref_changed plus minus old_risk new_risk near useful_relax near_chosen act_relax fallback noise_changed h0_r2'.split()
    def agg():
        for k in ('all','entry','first','middle','limit'):
            b=[r for r in z if k=='all' or r['slot']==k]
            assert len(b)==(768 if k=='all' else 192)
            yield dict(slot=k,n=len(b),**{c:sum(r[c] for r in b) for c in cols})
    save_csv(OUT/'totals.csv',agg())
    clusters=sorted({k[0] for k in rows})
    scores=list(get_csv(SOURCE/'effects.csv'))
    x={}
    for t in {t for pair in PRIMARY for t in pair}:
        x[t]=np.array([sum(rows[i,j]['count'][t][0] for j in ('entry','first','middle','limit')) for i in clusters])
    delta=np.column_stack([x[a]-x[b] for a,b in PRIMARY]);assert delta.shape==(192,4)
    w=np.random.default_rng(517223+135)
    bands=[]
    for j in range(20):
        mat=np.hstack([w.multinomial(96,np.ones(96)/96,1000) for _ in range(2)])
        bands.append(mat@np.vstack([delta[96:],delta[:96]])/768.)
    lo,hi=np.percentile(np.vstack(bands),[2.5,97.5],axis=0)
    vals=[exact(v) for v in delta.T]
    mul=[None]*4;cur=Fraction()
    for j,k in enumerate(sorted(range(4),key=vals.__getitem__)):
        cur=max(cur,vals[k]*(4-j));mul[k]=min(cur,Fraction(1))
    result=[]
    for j,(a,b) in enumerate(PRIMARY):
        r,=[k for k in scores if k['ref']==a and k['other']==b and k['primary']=='1']
        for k,v in [('gain_d',delta[:,j].sum()/768.),('gain_lo',lo[j]),('gain_hi',hi[j])]:
            assert abs(v-float(r[k]))<1.e-7,(k,v,r[k])
        result.append(dict(ref=a,other=b,gain=r['gain_d'],lo=lo[j],hi=hi[j],p=r['p'],holm=r['p_holm'],
            exact=float(vals[j]),holm_exact=float(mul[j]),num=vals[j].numerator,den=vals[j].denominator))
    save_csv(OUT/'exact.csv',result)
    print('PASS',stamp(),'768 raw states, 18432 counted and 55296 timed outcomes, integer signs and grouped gain intervals',flush=True)
if __name__=='__main__':
    os.chdir(root);test()
    table=read('data/curve_null/table.json')
    d={}
    for i,e in enumerate(table):
        d[e['id'],e['slot']]=raw(e)
        if i%32==31:print(stamp(),i+1,'of',len(table),'states checked',flush=True)
    assert len(d)==768
    if '--sample' not in sys.argv:summary(d)

