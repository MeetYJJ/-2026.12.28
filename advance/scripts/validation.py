#!/usr/bin/python3
"""One chronological decision. Frozen before constructing validation scenes."""
from promote import *
from design import worlds
sequence='H0 R1 R2 R3 R4'.split()
simpler='Straight Axial Deep Q8 Contour TBSc'.split()
def proposed():
    best=choices('tune')[0]
    t=choices('tbs_tune')[0]['TBS']
    alg={m:best[m] for m in ['Deep','Q8','Contour','H0']}
    alg.update(Straight='Straight',Axial='Axial',TBSc=dict(t,method='TBSc'))
    for m in ('R1','R2'):alg[m]=dict(best['H0'],method=m)
    for m in ('R3','R4'):alg[m]=choices(m.lower()+'tune')[0][m]
    assert set(alg)==set(sequence+simpler)
    return alg
def plan():
    return dict(worlds=worlds('val'),batches={'val':experiment(proposed(),vers='S06',split='val')})
def compare(old,new,rows):
    x,y=[rows[k] for k in [old,new]]
    n=int(x['episodes']);assert n==int(y['episodes'])==1536
    def risk(a):return int(a['fail_contact'])+int(a['fail_uncertified'])
    ds=int(y['successes'])-int(x['successes'])
    dr=risk(y)-risk(x)
    tr=float(y['time_mean_decision'])/float(x['time_mean_decision'])
    conditions=[]
    if 100*dr<=n:
        if 100*ds>=3*n:conditions.append('success')
        if 100*ds>=-n and 100*dr<=-n:conditions.append('risk')
        if 100*ds>=-n and dr<=0 and tr<=.75:conditions.append('time')
    return dict(prior=old,alternative=new,n=n,delta_success=ds,delta_risk=dr,
                delta_success_pp=ds*100/n,delta_risk_pp=dr*100/n,time_ratio=tr,
                passes=int(bool(conditions)),reason='+'.join(conditions) or 'below')
def choose():
    cfg,index=check_all('val')
    assert cfg['methods']==proposed()
    h=read('analysis/val/summary.lock.json')
    assert digest('analysis/val/overall.csv')==h['overall'] and digest('data/val/index.json')==h['index']
    rows={r['tag']:r for r in get_csv('analysis/val/overall.csv')}
    assert set(rows)==set(cfg['methods'])
    cur=sequence[0];steps=[];other=[]
    for k in sequence[1:]:
        r=compare(cur,k,rows);steps.append(dict(stage='version',**r))
        if r['passes']:cur=k
    for k in simpler:
        r=compare(cur,k,rows);steps.append(dict(stage='option',**r))
        if r['passes']:other.append(k)
    save_csv('analysis/val/adoption.csv',steps)
    report=dict(selected=cur,parameters=cfg['methods'][cur],other=other,
                index=h['index'],overall=h['overall'],steps=digest('analysis/val/adoption.csv'))
    fixed('analysis/val/final.json',encode(report)+b'\n')
    print(encode(report).decode())
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='plan':fixed('config/val.json',encode(plan())+b'\n')
    elif sys.argv[1]=='choose':choose()
    else:raise ValueError('plan or choose')

