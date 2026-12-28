#!/usr/bin/python3
"""Complete accounting for split changes, including lost successes.
Labels for the true port centre are evaluated offline only."""
from series import *
from projection import loc
from inference import rows_file
def episodes(run):
    checked(run)
    return get_csv(rows_file(run))
def relation(key):
    out=[];tags={}
    a='curve_'+key;b=a if key!='dev' else 'curve_look_dev';c=a if key!='dev' else 'curve_sight_dev'
    candidates=['Dual','Sight','Long','SameD','NoCap']
    for run in sorted({a,b,c}):
        for r in episodes(run):
            tag=r['tag']
            if tag not in candidates+['R2']:continue
            layer=tags.setdefault(tag,{})
            i=r['id'],r['idx']
            assert i not in layer
            layer[i]=r
    base=tags['R2'];assert all(set(l)==set(base) for l in tags.values())
    directory=Path('analysis')/b
    table=[]
    for tag in candidates:
        subset=[]
        for i,z in base.items():
            r=tags[tag][i]
            assert z['stream']==r['stream'] and r['set']==z['set']
            row=dict(id=i[0],idx=i[1],family=r['type'],width=r['width'],n=r['n'],tag=tag,base=z['status'],alt=r['status'],
                     plus=int(int(z['success'])<int(r['success'])),minus=int(int(z['success'])>int(r['success'])),
                     risk_difference=int(r['risk'])-int(z['risk']),common=int(z['success'])*int(r['success']),
                     lost_both=(1-int(z['success']))*(1-int(r['success'])),file=r['file'],ref_file=z['file'])
            subset.append(row);out.append(row)
        for g in ['all']+sorted(set(s['family'] for s in subset)):
            s=[t for t in subset if g in ('all',t['family'])]
            assert s
            totals={k:sum(r[k] for r in s) for k in ('common','plus','minus','lost_both','risk_difference')}
            assert sum(totals[k] for k in ('common','plus','minus','lost_both'))==len(s)
            table.append(dict(tag=tag,family=g,n=len(s),**totals))
    save_csv(directory/'vs_R2.csv.gz',out)
    save_csv(directory/'discordance.csv',table)
    save_csv(directory/'recovery.csv',[s for s in out if s['base']!='success' or s['alt']!='success'])
    print('PASS',stamp(),key,'paired outcomes',table[0],flush=True)
def screens(runs):
    for run in runs:
        checked(run)
        cfg,index=check_all(run);rows=[]
        for x in index:
            label=x['tag']
            if not label.startswith('Sight'):continue
            assert x['hash']==digest(x['file'])
            for i,a in enumerate(read(x['file'])):
                for t,step in enumerate(a['steps']):
                    h=step.get('plan',{})
                    if not h or h['status']!='ok':continue
                    rec=h['extra'];s=h['terms']
                    K=len(rec.get('shell') or [])
                    assert s['presumed']<=K
                    assert s['unseen_cost']==cfg['methods'][label]['weight']*(K-s['presumed'])/48
                    rows.append(dict(tag=label,id=x['id'],idx=i,tick=t,size=K,positive=int(K>0),sum_predicted=s['presumed'],
                        visible=int(s['presumed']>0),penalized=int(s['unseen_cost']>0),cost=s['unseen_cost'],revisited=int(rec['projections']>1),
                        projections=rec['projections'],different_anchor=int(rec['anchor']!=rec['slot'])))
        table=[]
        for tag in sorted(set(s['tag'] for s in rows)):
            s=[v for v in rows if v['tag']==tag]
            table.append(dict(tag=tag,choices=len(s),**{k:sum(r[k] for r in s) for k in
                'size positive sum_predicted visible penalized cost revisited projections different_anchor'.split()}))
        p=Path('analysis')/run;save_csv(p/'screens.csv',table);save_csv(p/'screens.csv.gz',rows)
        print('PASS',stamp(),run,len(rows),table[0],flush=True)
if __name__=='__main__':
    os.chdir(root)
    if sys.argv[1]=='screen':screens(sys.argv[2:])
    else:
        for arg in sys.argv[1:]:relation(arg)

