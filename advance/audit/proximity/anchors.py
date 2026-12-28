#!/usr/bin/python3
"""Keep pre-path ranking discrepancies separate from measurements of executed poses."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from inference import *
def audit(run):
    checked(run)
    base=Path('analysis/proximity')/run
    rows=list(get_csv(base/'starts.csv.gz'))
    log=[];cases0=[]
    for x in rows:
        if not int(x['changed']):continue
        if x['anchor']=='1' and x['total_success']=='0' and x['total_risk']=='0' and x['sign']!='-1':continue
        t=int(x['tick']);sign=x['sign']
        info=dict(id=x['id'],idx=x['idx'],anchor=x['anchor'],sign=sign,step=t,change=x['total_success'],risk=x['total_risk'])
        for j,k in enumerate(['R2','Area']):
            file=path(run,run,x['id'],k)
            assert read(file.with_suffix('.ok'))['hash']==digest(file)
            r=read(file)[int(x['idx'])]
            p=r['steps'][t]['plan'];e=p['extra']
            last=r['steps'][-1]
            item=dict(**info,method=k,source=str(file),sha=digest(file),selected=e.get('slot',''),
                  anchor_slot=e.get('anchor',''),rank=p.get('rank',''),blocked=int(p.get('straight_failed',False)),
                  paths=p['n_path'],reject=p['reasons'].get('known_path',0),score=p.get('score',''),
                  end=r['summary']['status'],frames=len(r['steps']),end_y=r['summary']['y'])
            for reason in ('known_end','bend','joint_step','guide','cable','spool','duplicate'):
                item[reason]=last.get('plan',{}).get('reasons',{}).get(reason,0)
            log.append(item)
            if k=='R2':before=item
        if x['anchor']=='0':
            ctr=before['selected']==item['anchor_slot']
            cases0.append(dict(**info,slot=before['selected'],expected=item['anchor_slot'],same=int(ctr),
                     path_rank=before['rank'],paths=before['paths'],failed=before['blocked'],reject=before['reject'],
                     r2_end=before['end'],area_end=item['end']))
    save_csv(base/'mismatches.csv',cases0);save_csv(base/'casebook.csv',log)
    print('PASS',stamp(),run,len(log)//2,'paired records;',len(cases0),'mismatches;',sum(bool(int(x['reject'])) for x in cases0),'known-path rejections',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for r in sys.argv[1:]:audit(r)
