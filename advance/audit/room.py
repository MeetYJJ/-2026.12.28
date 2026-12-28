#!/usr/bin/python3
"""Prospective transfer of the already frozen SHF01 condition. No refitting."""
from pathlib import Path
import sys,itertools
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('curve','shift','scripts')]
from base import *
from inference import checked
from grouped_comparisons import infer_grouped
from summarize import gates
NAME='curve_room'
source='manifests/room-plan.lock'
TAGS='Space8 Inverse8 R2 Dual TBSc'.split()
CMP=[('Space8',k) for k in ('Dual','R2','TBSc')]
def inputs():
    verify_lock('room-plan');verify_lock('shift')
    a=read('config/shift.json')['batches']['shift']
    v={k:a['methods'][k] for k in TAGS}
    b=read('analysis/curve_val/selection.json')['methods']
    assert all(v[k]==b[k] for k in ['Dual','R2','TBSc'])
    assert a['version']=='SHF01' and a['program']=='shift/sim' and a['stream']==63123
    assert v['Space8']==dict(v['Dual'],method='Space',branch='room',threshold=8)
    assert v['Inverse8']==dict(v['Space8'],branch='inverse')
    return dict(worlds={NAME:dict(version='CUR01',generator='curve/generator',design=design(630000,200))},
                batches={NAME:dict(a,set=NAME,methods=v)})
def freeze_set():
    cfg='config/'+NAME+'.json'
    fixed(cfg,encode(inputs())+b'\n')
    files=[cfg,source,'audit/room.py','archive/SHF01/code.lock','archive/CUR01/code.lock','manifests/shift.lock']
    files+='scripts/grouped_comparisons.py scripts/inference.py audit/confirmation.py scripts/metrics.py scripts/batch.py curve/base.py curve/check_geometry.py shift/summarize.py analysis/curve_val/selection.json'.split()
    locks('room',files)
    print(stamp(),'PASS frozen',digest('manifests/room.lock'),flush=True)
def prepare():
    verify_lock('room')
    a=inputs()
    assert a==read('config/'+NAME+'.json')
    scenes(NAME,a['worlds'][NAME]);integrity(NAME);check(NAME)
    locks('scenes-'+NAME,['data/scenes/'+NAME+'/'+t+'.json' for t in ['worlds','spec']])
    locks('room-held',['manifests/room.lock','manifests/scenes-'+NAME+'.lock','analysis/curve_geometry/'+NAME+'.csv'])
    print('PASS',stamp(),'held',digest('manifests/room-held.lock'),flush=True)
def execute(j):
    for k in ['room','room-held','scenes-'+NAME]:verify_lock(k)
    a=inputs();assert a==read('config/'+NAME+'.json')
    if not Path('analysis',NAME,'summary.lock.json').is_file():
        run(NAME,a['batches'][NAME],j)
        process(NAME,j)
    assert checked(NAME)['n']==12000
    cfg,index=check_all(NAME)
    assert all(cfg[k]==v for k,v in a['batches'][NAME].items())
    assert all(digest(v['file'])==v['hash'] for v in index)
    infer_grouped(NAME,[NAME],['Space8','Dual'],CMP,((200,200),6),['manifests/room-held.lock'])
def compare(name):
    verify_lock('room');verify_lock('room-held');checked(name)
    cfg,idx=check_all(name)
    lookup={(t['id'],t['tag']):t for t in idx}
    turns=[];rows=[];prefix=[]
    def commands(f):
        return [e['command'] for e in f.get('execution') or []]
    last=time.monotonic()
    for z,(k,s) in enumerate(cases(cfg),1):
        ident=s['id'];group=family(k,ident)
        files=[lookup[ident,v] for v in TAGS]
        assert all(digest(v['file'])==v['hash'] for v in files)
        histories={v['tag']:read(v['file']) for v in files}
        for j,w in enumerate(group['scenes']):
            key=dict(id=ident,family=group['type'],idx=j,n=w['n'],width=w['width'])
            x={t:v[j] for t,v in histories.items()}
            for name0 in ['Space8','Inverse8']:
                u=gates(x[name0],cfg['methods'][name0])
                assert u and u[0]['tick']==0
                turns.extend([dict(**key,tag=name0,**e) for e in u])
                rows.append(dict(**key,tag=name0,success=x[name0]['summary']['success'],eligible=len(u),initial=u[0]['far'],
                         changed=sum(t['changed'] for t in u),switch=int(any(t['changed'] for t in u)),
                         far=sum(t['far'] for t in u),different=sum(t['different'] for t in u)))
            for tag in ['Inverse8','R2','Dual','TBSc']:
                a=x['Space8']['steps'];b=x[tag]['steps']
                count=0;diverge=-1
                for i,(u,v) in enumerate(zip(a,b)):
                    assert all(u[f]==v[f] for f in ['state','observation','seen','points','new'])
                    left=u.get('plan',{}).get('extra',{})
                    right=v.get('plan',{}).get('extra',{})
                    same=commands(u)==commands(v)
                    if 'far_mode' in left:
                        count+=1
                        if tag=='Inverse8':
                            assert left['anchor']==right['anchor'] and left['space_mm']==right['space_mm']
                            assert left['far_mode']!=right['far_mode']
                        if (tag=='R2' and not left['far_mode']) or (tag=='Dual' and left['far_mode']):assert same
                    if not same:
                        diverge=i;break
                if diverge<0:
                    assert len(a)==len(b)
                    assert x['Space8']['summary']['status']==x[tag]['summary']['status']
                prefix.append(dict(**key,other=tag,compared=count,first=diverge,identical=int(diverge<0)))
        if time.monotonic()-last>50:
            print(stamp(),z,len(rows),len(turns),'gate checks',flush=True);last=time.monotonic()
    assert len(rows)==4800 and len(prefix)==9600
    p=Path('analysis',NAME)
    save_csv(p/'decisions.csv.gz',turns);save_csv(p/'rules.csv.gz',rows);save_csv(p/'prefix.csv.gz',prefix)
    total=[]
    for tag in TAGS[:2]:
        for fam in ['all','port','coil']:
            for kind in ['all','sparse','dense']:
                a=[r for r in rows if r['tag']==tag and fam in ('all',r['family']) and kind in ('all','sparse' if r['n']==2 else 'dense')]
                total.append(dict(tag=tag,family=fam,kind=kind,n=len(a),**{k:sum(u[k] for u in a)
                   for k in ('success','eligible','initial','changed','switch','far','different')}))
    save_csv(p/'totals.csv',total)
    print('PASS',stamp(),len(rows),'rules',len(turns),'decisions',len(prefix),'prefixes',flush=True)
if __name__=='__main__':
    os.chdir(root)
    arg=sys.argv[1]
    if arg=='freeze':freeze_set()
    elif arg=='prepare':prepare()
    elif arg=='test':execute(int(sys.argv[2]))
    elif arg=='compare':compare(NAME)
    else:raise ValueError(arg)

