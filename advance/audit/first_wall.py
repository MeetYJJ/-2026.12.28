#!/usr/bin/python3
"""Diagnostic only. Recompute exact proposed endpoint separation and nearest point at a halted edge."""
import sys,math
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/s) for s in ('scripts','curve')]
from base import *
from inference import checked
import numpy as np
N='workarc_plain'
TAGS=('P0','P0F','Active','R4','Ray','TBSc','VisualWork')
BASE=Path('analysis/first_wall')
STEPS=Path('data/wall_ends')
def measure(result,cmds,world,items):
    if not cmds:return
    facts=result(dict(geom=world['geom'],items=cmds))
    assert len(items)==len(facts)
    for (s,key),a in zip(items,facts):
        assert 0<=a['ub']-a['lb']<=.00010001
        x,y,z=a['surface']
        s.update({key+'_'+k:v for k,v in dict(lb=a['lb'],ub=a['ub'],link=a['link'],u=a['at'],
            type=world['geom'][a['obj']]['tag'],x=x,y=y,z=z,
            blind=max(abs(x)/1.1,abs(z)/.825)-y).items()})
        if key=='end' and not s['first_stopped']:assert a['ub']>0
        # until_t is an explicit overlap witness, not the earlier safe_t.
        if key=='hit':assert a['ub']<.00011,(s,a)
def explain(scene,items,j,ident,pipe):
    rows=[];cmds=[];keys=[]
    for tag,records in items.items():
        o=records[j];v=o['steps'][0]
        assert abs(v['state']['feed'])<1.e-10 and max(map(abs,v['state']['cam']['p']))<1.e-10
        assert np.max(np.abs(np.subtract(v['state']['cam']['f'],[0,1,0])))<1.e-10
        p=v['plan'];s=o['summary'];prev=v.get('execution',[])
        halt=bool(prev and 'stop' in prev[-1])
        z=dict(id=ident,idx=j,width=scene['width'],n=scene['n'],blocked=int(scene['barrier']['blocked']),tag=tag,
               status=s['status'],success=s['success'],contact=int(s['status']=='contact'),actions=s['actions'],
               selected=int(p['chosen']>=0),first_stopped=int(halt),complete=0,
               initial_gain=v['seen'],u_norm='',lateral='',dy='',dx='',dz='',advance='',ds='',tick_contact='',
               initial_score=p.get('score',''),plan_first=p['first'],chosen=p['chosen'],
               safe_t='',until_t='',travel_bound='',hit_feed='',hit_tag='')
        for key in ['end','hit']:
            for k in 'lb ub link u type x y z blind'.split():z[key+'_'+k]=''
        if prev:
            z['ds']=p['ds'];z['u_norm']=math.hypot(*p['u'])
            if len(prev)==1+int(p['bridges']>0):
                end=prev[-1]['command'];x,y,u=end['tip']
                z.update(complete=1,lateral=math.hypot(x,u),dx=x,dy=y+30,dz=u,advance=end['feed'])
                keys.append((z,'end'));cmds.append(end)
            else:assert halt
        if s['status'] in ('contact','uncertified'):
            hit=o['steps'][-1]['execution'][-1]
            if s['status']=='contact':
                z['tick_contact']=s['actions']-1
                z['hit_tag']=scene['geom'][hit['obj']]['tag']
                step=o['steps'][-1];seq=step['execution']
                x=step['state'] if len(seq)==1 else seq[-2]['command']
                b=hit['command'];t=hit['until_t'];s0=hit['safe_t']
                dq=np.subtract(b['q'],x['q'])
                ds=b['feed']-x['feed']
                h=dict(q=(x['q']+t*dq).tolist(),feed=x['feed']+t*ds)
                assert np.linalg.norm(x['q']+s0*dq-hit['stop']['q'])<1.e-8
                bound=abs(ds)+sum((4.5-i)*88*math.hypot(*a) for i,a in enumerate(dq.reshape(5,2)))
                z.update(safe_t=s0,until_t=t,travel_bound=bound*(t-s0),hit_feed=h['feed'])
                keys.append((z,'hit'));cmds.append(h)
        rows.append(z)
    measure(pipe,cmds,scene,keys)
    return [dict(sorted(z.items())) for z in rows]
def totals(raw):
    output=[]
    for tag in TAGS:
        for width in [0,88,104,128,154]:
            v=[r for r in raw if tag==r['tag'] and (not width or r['width']==width)]
            assert len(v)==(5120 if not width else 1280)
            u=[r for r in v if r['complete']]
            mask=[p for p in v if p['tick_contact']==0]
            m=[p for p in mask if p['complete']]
            poss=[p for p in v if p['contact']]
            def quant(rows,k,q):
                return float(np.percentile([x[k] for x in rows],q)) if rows else ''
            output.append(dict(tag=tag,width=width,n=len(v),initial=sum(r['selected'] for r in v),complete=len(u),
                success=sum(r['success'] for r in v),contact=len(poss),wall=sum(r['hit_tag']=='wall' for r in poss),
                first=len(mask),first_measured=len(m),first_wall=sum(r['hit_tag']=='wall' for r in mask),
                end_contact=sum(r['end_ub']<0 for r in m),end_clear=sum(r['end_lb']>0 for r in m),
                end_uncertain=sum(r['end_lb']<=0<=r['end_ub'] for r in m),
                end_wall=sum(r['end_ub']<0 and r['end_type']=='wall' for r in m),
                blind=sum(r['hit_blind']>0 for r in mask),rim=sum(abs(r['hit_y'])<1.e-7 for r in mask),
                tip=sum(r['hit_link']==4 and r['hit_u']>.999999 for r in mask),
                q10=quant(u,'lateral',10),median=quant(u,'lateral',50),q90=quant(u,'lateral',90),
                u_median=quant(u,'u_norm',50),advance=quant(u,'dy',50),lb=quant(u,'end_lb',50),
                blind_min=quant(mask,'hit_blind',0),changed=sum(r['plan_first']!=r['chosen'] for r in v)))
    save_csv(BASE/'summary.csv',output)
    for z in output:
        if z['width']==0:print(z['tag'],z['first'],z['end_contact'],z['end_clear'],z['blind'],z['rim'],z['median'],flush=True)
def main():
    verify_lock('workarc-held')
    assert checked(N)['n']==76800
    cfg,index=check_all(N);files={(x['id'],x['tag']):x for x in index}
    t=Path('audit/proximity/measure')
    if not t.exists():t=Path('review/proximity-build/measure')
    token=[digest(z) for z in [t,Path(__file__),'analysis/proximity/check.csv']]
    now=time.monotonic();rows=[];out=[]
    with Pipe(t) as pipe:
        for group,x in cases(cfg):
            h=x['id'];meta={k:files[h,k] for k in TAGS};assert all(digest(d['file'])==d['hash'] for d in meta.values())
            sig=sha(encode([x,meta,token]));f=STEPS/(h+'.json.gz')
            if f.exists():
                old=read(f)
                assert old['signature']==sig and old['hash']==sha(encode(old['results']))
                results=old['results']
            else:
                records={k:read(z['file']) for k,z in meta.items()}
                results=[]
                for j,w in enumerate(family(group,h)['scenes']):results.extend(explain(w,records,j,h,pipe))
                dump(f,dict(signature=sig,hash=sha(encode(results)),results=results))
            assert len(results)==16*len(TAGS)
            out.append(dict(id=h,hash=digest(f),file=str(f)));rows+=results
            if time.monotonic()-now>45:
                now=time.monotonic();print(stamp(),len(out),'of 320 mothers',flush=True)
    assert len(out)==320
    dump(STEPS/'index.json',out)
    save_csv(BASE/'locus.csv.gz',rows);totals(rows)
    print('PASS',stamp(),len(rows),'starts',sum(r['complete'] for r in rows),'endpoints',sum(r['contact'] for r in rows),'arrests')
if __name__=='__main__':os.chdir(root);main()
