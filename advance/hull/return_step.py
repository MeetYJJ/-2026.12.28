#!/usr/bin/python3
"""Offline test of the alignment command after an entrance probe.
The final two sections reset. Their distal drive lines have zero accumulated
length for the opposed proximal arcs, independently of the selected offset."""
from worlds import *
from collections import defaultdict,Counter

def spool(q):
    v=[]
    for j in range(5):
        a=sum(q[2*i] for i in range(j+1));b=sum(q[2*i+1] for i in range(j+1))
        for k in range(4):
            f=pi/2*k+(j-2)*pi/20
            v.append(20*(cos(f)*a-sin(f)*b))
    return v

def analyze(name):
    arm=read('config/arm.json')['arm']
    assert arm['guide_r']==20. and arm['stagger_rad']==pi/20 and arm['spool_move_mm']==7
    cfg,records=check_all(name)
    result=[]
    for e in records:
        label=e['tag'];method=cfg['methods'][label]
        if method['method']!='Aperture':continue
        assert digest(e['file'])==e['hash']
        batch=read(e['file'])
        for j,x in enumerate(batch):
            w=family(e['set'],e['id'])['scenes'][j]
            final=[v for v in x['steps'] if v.get('plan',{}).get('extra') and 'gate_ok' in v['plan']['extra']]
            if not final:continue
            assert len(final)==1
            v=final[0];p=v['plan'];u=p['extra'];q=v['state']['q']
            a=spool(q)
            assert abs(v['state']['peak_mm']-max(map(abs,a)))<1e-7
            radius=hypot(v['state']['cam']['p'][0],v['state']['cam']['p'][2])
            angle=hypot(q[6],q[7])
            assert q[:6]==[0.]*6 and q[6:8]==q[8:]
            if angle>1.e-8:assert abs(radius-(88*(1-cos(2*angle))/angle+30*sin(2*angle)))<1.e-7
            b=spool(alignment(u['certified_d']))
            assert max(map(abs,b[4:]))<1.e-7
            needed=[abs(i-k) for i,k in zip(a,b)]
            peak=max(needed)
            would=int(peak>7.+1e-10)
            if would:assert radius>40.77379862041016
            issued='axis' in u
            if issued and u['gate_ok']:
                assert u['certified_d']==u['axis']
                assert bool(p['reasons']['spool_step'])==bool(would)
            if p['chosen']>=0:
                last=v['execution'][-1]['command']
                assert max(abs(a-b) for a,b in zip(last['q'],alignment(u['axis'])))<1.e-7
            z=x['summary']
            result.append(dict(id=e['id'],idx=j,kind=w['kind'],tag=label,positive=int(u['gate_ok']),
                     issued=int(issued),refused=int(p['chosen']<0 and issued),status=z['status'],success=z['success'],
                     risk=int(z['status'] in ('contact','uncertified')),alpha=angle,lens=radius,slack=u['surplus'],
                     cord=1+needed.index(peak),peak=peak,breach=would,blocked_step=int(p['reasons']['spool_step']),
                     blocked_alignment=int(u['gate_ok'] and issued and p['reasons']['spool_step']>0),
                     file=e['file'],source=e['hash']))
    dest=Path('analysis')/name
    summary=[]
    groups=defaultdict(list)
    for r in result:groups[r['tag'],r['kind']].append(r)
    for (t,k),grp in sorted(groups.items()):
        c=[r for r in grp if r['positive'] and r['issued']]
        summary.append(dict(tag=t,kind=k,n=len(grp),positive_issued=len(c),stopped=sum(r['refused'] for r in c),
                violated=sum(r['blocked_alignment'] for r in c),max_step=max((r['peak'] for r in c),default='')))
    save_csv(dest/'return_step.csv.gz',result);save_csv(dest/'return_total.csv',summary)
    dump(dest/'return_audit.json',dict(episodes=len(result),input={k:digest(k) for k in
        ['hull/return_step.py','hull/worlds.py','config/arm.json','data/'+name+'/index.json']},
        output={f:digest(dest/f) for f in ('return_step.csv.gz','return_total.csv')}))
    print('PASS',stamp(),name,len(result),'decisions',sum(r['blocked_alignment'] for r in result),'included certified resets exceeding limit',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for key in sys.argv[1:]:analyze(key)

