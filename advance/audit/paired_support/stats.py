#!/usr/bin/python3
"""Contrasts of visibility at fixed views, with all signs retained."""
from run import *
def fsum(rows,v):return sum(float(r[v]) for r in rows)
def flips(rows,a,b):
    p=sum(int(t[a])<int(t[b]) for t in rows)
    m=sum(int(t[a])>int(t[b]) for t in rows)
    return {a+'_'+b+'_inc':p,a+'_'+b+'_dec':m}
def group(rows,rays,k,w):
    assert all(t['complete']=='1' for t in rows)
    n=len(rows)
    both=dict(tag=k,width=w,n=n,stay=int(fsum(rows,'same')),dist=statistics.mean(float(r['max_shift']) for r in rows))
    for v in ('raw11','raw13','raw31','raw33','all11','all13','all31','all33','common1','common3','y1','y3'):
        both[v]=int(fsum(rows,v))
    for m in ['raw','all']:
        for a in 'eti':
            both[m+'_'+a]=fsum(rows,m+'_'+a)
        assert both[m+'_t']+both[m+'_e']==both[m+'33']-both[m+'11']
        for i,j in [('11','31'),('13','33'),('11','13'),('31','33'),('11','33')]:
            both.update(flips(rows,m+i,m+j))
    both.update(flips(rows,'y1','y3'))
    q=dict(tag=k,width=w,paths=len(rays))
    for v in ('pixels','valid1','valid3','extra','usable','lost','nearer','raw_shift_up','raw_shift_down','exact_shift_up','exact_shift_down','compression1_up','compression3_up'):
        q[v]=int(fsum(rays,v));q[v+'_nonzero']=sum(int(r[v])>0 for r in rays)
    for v in ('raw_shift_max','exact_shift_max','compression1_max','compression3_max'):
        q[v]=max(float(r[v]) for r in rays)
    for v,t in [('raw1','raw3'),('all1','all3'),('raw1','all1'),('raw3','all3'),('all1','common'),('common','all3')]:
        q.update(flips(rays,v,t))
    assert not q['all1_common_inc']+q['common_all3_dec']+q['raw1_all1_dec']+q['raw3_all3_dec']
    assert q['raw1_raw3_inc']-q['raw1_raw3_dec']==2*both['raw_e']
    return both,q
def main():
    verify_lock('support-add')
    d=read(out/'run.json')
    assert d['n']==d['complete']==4800 and all(digest(out/k)==v for k,v in d['files'].items())
    pairs=list(get_csv(out/'pairs.csv.gz'));rays=list(get_csv(out/'exposures.csv.gz'))
    assert len(pairs)==4800 and len(rays)==9600
    summaries=[];shifts=[];examples=[]
    for k in arms+['all']:
        for w in ['68','76','92','all']:
            def sub(r):return (k=='all' or r['tag']==k) and (w=='all' or r['width']==w)
            a=[x for x in pairs if sub(x)]
            b=[x for x in rays if sub(x)]
            result,q=group(a,b,k,w)
            summaries.append(result);shifts.append(q)
            if k=='all' or w=='all':continue
            assert len(a)==320
            orig=[r for r in get_csv('analysis/results/curve_hull_test/cells.csv') if r['tag']==k and float(r['width'])==int(w)]
            for r in orig:
                assert result['y'+r['count']]==int(r['success_n'])
            for pv in ['11','33']:
                others=['33','13','31'] if pv=='11' else ['13','31']
                for u in others:
                    for s,t in ((0,1),(1,0)):
                        hits=[r for r in a if int(r['raw'+pv])==s and int(r['raw'+u])==t]
                        if hits:examples.append(dict(start=pv,end=u,pre=s,post=t,number=len(hits),**hits[0]))
    save_csv(out/'decomposition.csv',summaries);save_csv(out/'sensor.csv',shifts);save_csv(out/'examples.csv',examples)
    print('PASS',stamp(),len(summaries),'groups',len(examples),'first by condition',len(pairs),'pairs')
if __name__=='__main__':main()

