#!/usr/bin/python3
"""NUL01 descriptive diagnostics. Compare the endpoint, not executed path length."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
A=Path('analysis/curve_null')
OUT=Path('analysis/null_proof')
SLOTS=('entry','first','middle','limit')
def rows():
    assert all(digest(p)==h for p,h in read(A/'report.json')['files'].items())
    tab={(x['id'],x['slot'],x['tag']):x for x in get_csv(A/'count.csv.gz')}
    assert len(tab)==768*24
    tags=['P0','Row','Null','RowEq','NullEq']
    for i,s,t in sorted(tab):
        if t not in tags:continue
        a=tab[i,s,t];b=tab[i,s,'noNoise']
        assert all(a[k]==b[k] for k in ('file','hash','seen','n_reference','attempts','tick'))
        arrival=bool(int(a['arrived']) and int(b['arrived']))
        assert (a['status']=='arrived' and b['status']=='arrived')==arrival
        du=int(a['gain'])-int(b['gain'])
        dq=float(a['q_norm'])-float(b['q_norm']) if arrival else None
        dy=float(a['dy'])-float(b['dy']) if arrival else None
        only=int(a['useful']) and not int(b['useful'])
        lose=int(b['useful']) and not int(a['useful'])
        rec={k:a[k] for k in ['id','slot','tag','idx','provider','file','hash','seen','tick','n_reference']}
        rec.update(inc=int(du>0),dec=int(du<0),new_obs=int(only),lose_obs=int(lose),
             had_none=int(only and not int(b['had_useful'])),
             lost_all=int(lose and not int(a['had_useful'])),
             arrived_both=int(arrival),dq=dq,dy=dy,du=du,
             extra=int(arrival and dq>1.e-10),futile=int(arrival and dq>1.e-10 and du<=0),
             dominated=int(arrival and dq>1.e-10 and du<=0 and dy<=1.e-8),
             overtook=int(arrival and dq>1.e-10 and du>0),
             frugal=int(arrival and dq<-1.e-10 and du>0))
        for k in ['status','gain','q_norm','selected_trial','sel_ref','dy','had_useful','risk','score']:
            rec[k],rec['other_'+k]=a[k],b[k]
        yield rec
def summary(table):
    for s in ('all',*SLOTS):
        for t in ('P0','Row','Null','RowEq','NullEq'):
            a=[x for x in table if x['tag']==t and (s=='all' or x['slot']==s)]
            cols='inc dec new_obs lose_obs had_none lost_all arrived_both extra futile dominated overtook frugal'.split()
            r={k:sum(x[k] for x in a) for k in cols}
            assert r['dominated']<=r['futile'] and r['extra']==r['futile']+r['overtook']<=r['arrived_both']
            assert len(a)==(768 if s=='all' else 192)
            yield dict(slot=s,tag=t,n=len(a),**r,delta=sum(q['du'] for q in a)/len(a))
def audit():
    tab=list(rows());assert len(tab)==5*768
    vals=list(summary(tab))
    top=vals[0]
    assert top['new_obs']-top['lose_obs']==482-354
    own=[x for x in get_csv(A/'effects.csv') if x['ref']=='P0' and x['other']=='noNoise' and x['budget']=='135']
    assert len(own)==1 and abs(float(own[0]['gain_d'])-top['delta'])<1.e-10
    assert (top['inc'],top['dec'])==(int(own[0]['gain_more']),int(own[0]['gain_less']))
    OUT.mkdir(parents=True,exist_ok=True)
    save_csv(OUT/'noise_endpoints.csv.gz',tab)
    save_csv(OUT/'noise_endpoints_summary.csv',vals)
    print('PASS',stamp(),len(tab),'noNoise pairs',len(vals),'slices')
if __name__=='__main__':os.chdir(root);audit()

