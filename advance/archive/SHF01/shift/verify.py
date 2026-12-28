#!/usr/bin/python3
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
C='audit/arc_guard'
def trial(x):
    return dict(summary=x['summary'],steps=[dict(state=t['state'],execution=t.get('execution',[])) for t in x['steps']])
def initial():
    cfg,index=check_all('flex_arc')
    tested=0
    with Pipe(C) as pipe:
        for group,k in [('port',930000),('coil',940000)]:
            f=read('data/curve_smoke/%s_%d.json.gz'%(group,k))
            for w in f['scenes']:
                a=pipe(dict(geom=w['geom'],items=[dict(path=f['witness'])]))[0]
                assert a['unproved']==0 and a['lower_mm']>0 and a['steps'] in (16,17)
                tested+=1
        used=collections.Counter()
        for z in get_csv(rows_file('flex_arc')):
            reason=z['status']
            if used[reason]>=8:continue
            used[reason]+=1
            v=read(z['file'])[int(z['idx'])]
            w=family(z['set'],z['id'])['scenes'][int(z['idx'])]
            o=pipe(dict(geom=w['geom'],items=[trial(v)]))[0]
            assert o['unproved']==0 and o['lower_mm']>0 and o['contact']==int(reason=='contact')
            assert o['uncertified']==int(reason=='uncertified')
            if used[reason]==1:print(reason,o,flush=True)
        assert used['contact'] and used['success'] and used['uncertified']
        print('PASS',stamp(),tested,'witnesses',used,flush=True)
def verify_arcs(name):
    cfg,index=check_all(name)
    assert cfg.get('program') in ['continuum/pcc','curve/select','sight/sim','stop/arc','shift/sim'] or 'curve_' in name
    checked(name)
    codes=[digest(k) for k in (C,'audit/arc_guard.cpp','shift/verify.py')]
    base=Path('data/arc_guard')/name
    tags=sorted(cfg['methods'])
    roster={(v['set'],v['id'],v['tag']):v for v in index}
    output=[];fresh=0;clock=time.monotonic();start=clock
    with Pipe(C) as guard:
        for key,x in cases(cfg):
            ident=x['id'];r=family(key,ident)
            dest=base/(ident+'.json.gz')
            ins=[roster[key,ident,t] for t in tags]
            for f in ins:assert digest(f['file'])==f['hash']
            h=sha(encode([codes,x,ins]))
            if dest.exists():
                rep=read(dest);assert rep['lock']==h and rep['hash']==sha(encode(rep['results']))
                rows=rep['results']
            else:
                records=[read(f['file']) for f in ins]
                rows=[]
                for i,w in enumerate(r['scenes']):
                    entries=[trial(a[i]) for a in records]
                    names=tags[:];hashes=[f['hash'] for f in ins]
                    if r['type'] in ('port','coil','shift') and 'witness' in r:
                        names.append('reference');hashes.append(x['hash'])
                        entries.append(dict(path=r['witness']))
                    try:
                        obs=guard(dict(geom=w['geom'],items=entries))
                    except Exception:
                        print('AUDIT ERROR',name,key,ident,i,flush=True);raise
                    assert len(obs)==len(names)
                    for tag,req,row,source in zip(names,entries,obs,hashes):
                        status=req.get('summary',{}).get('status','reference')
                        assert row['uncertified']==int(status=='uncertified') and row['contact']==int(status=='contact')
                        rows.append(dict(run=name,split=key,id=ident,idx=i,tag=tag,status=status,source=source,**row))
                dump(dest,dict(lock=h,results=rows,hash=sha(encode(rows))))
                fresh+=len(rows)
            output+=rows
            if time.monotonic()-clock>60:
                print(stamp(),name,ident,len(output),fresh,'new',round(time.monotonic()-start,2),'s',flush=True)
                clock=time.monotonic()
    totals=[]
    for tag in sorted({r['tag'] for r in output}):
        a=[v for v in output if v['tag']==tag]
        out=dict(tag=tag,n=len(a))
        for k in ['steps','unproved','probes','via','contact','uncertified']:out[k]=sum(r[k] for r in a)
        out['unresolved_good']=sum(r['unproved'] for r in a if r['status'] in ('success','reference'))
        out['min_bound']=min(r['lower_mm'] for r in a)
        for k in ['center_error','axis_error','eye_error','bend_error','wire_error','bend_deg','wire','depth']:out[k]=max(r[k] for r in a)
        out['max_hit_gap']=max((r['hit_gap'] for r in a if r['contact']),default='')
        totals.append(out)
    folder=Path('analysis/arc_guard')/name
    save_csv(folder/'episodes.csv.gz',output)
    save_csv(folder/'totals.csv',totals)
    save_csv(folder/'exceptions.csv',[r for r in output if r['unproved']])
    assert all(not row['unresolved_good'] for row in totals)
    print('PASS',stamp(),name,len(output),'traces',sum(r['steps'] for r in totals),'edges',
          sum(r['unproved'] for r in totals),'unresolved',max(r['center_error'] for r in totals),'max tip error',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for name in sys.argv[1:]:
        if name=='smoke':initial()
        else:verify_arcs(name)

