#!/usr/bin/python3
"""Cross the memory of two feasible histories at the first equal-time rejoining."""
import sys,os,itertools
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('scripts','audit','curve')]
from common import *
from metrics import get_csv,save_csv
from base import fixed,verify,verify_lock,locks
from paired_build import without_time
from convergence import command
from replays import subset
op=Path('data/rejoin')
ins=Path('analysis/redirect/matches')
out=Path('analysis/rejoin')
exe='rejoin/sim'
def input_pairs():
    verify_lock('rejoin-plan')
    verify('F01')
    sim=read('config/confirm.json')['batches']['confirm']['methods']['R2']
    index={v['sha']:v for v in read('data/redirect/index.json')}
    for i,row in enumerate(get_csv(ins/'all.csv')):
        src=index[row['source']]
        trial=read(src['file']);assert digest(src['file'])==src['sha']
        assert digest(trial['origin'])==trial['origin_sha']
        name=src['id'];num=src['idx']
        t,j,k=map(int,(row['t'],row['join'],row['order']))
        assert (src['tick'],src['key'])==(t,row['key'])
        alt,=[z for z in trial['items'] if z['choice']['order']==k]
        a=read(trial['origin'])[num]
        assert sim==a['method'] and sim['method']=='R2' and a['summary']['success']==0
        b=dict(steps=a['steps'][:t]+alt['steps'],summary=alt['summary'])
        def prefix(ep):
            return [dict(q=u['state']['q'],feed=u['state']['feed'],ds=u['plan']['ds'] if h<j else None)
                     for h,u in enumerate(ep['steps'][:j+1])]
        from metrics import family
        w=family('test',name)['scenes'][num]
        msg=request(w,sim,a['stream'],at=j,a=prefix(a),b=prefix(b))
        yield i,row,msg,a,b
def check(x,msg,a,b):
    ts=x['trials']
    j=msg['at']
    cap=read('config/arm.json')['task']['frames']
    assert len(ts)==32
    for d,y in enumerate((a,b)):
        u=ts[31*d]
        assert x['ab'[d]]['physical']==y['steps'][j]['state']
        assert u['stream']==msg['stream'] and u['method']==msg['policy']
        z=without_time(y['steps'][j:]);other=without_time(u['steps'])
        if z!=other:
            subset(z,other);subset(other,z)
            raise ValueError('different original suffix')
        for f in ('success','y','status','roi_after'):
            assert y['summary'][f]==u['summary'][f]
        assert len(z)==u['summary']['frames']
        for k,v in enumerate(ts[16*d:16*d+16]):
            assert (v['physical'],v['bits'])==(d,k)
            assert v['stream']==msg['stream'] and v['method']==msg['policy']
            f=v['steps'][0]
            assert f['state']==z[0]['state'] and f['observation']==z[0]['observation']
            assert v['summary']['frames']+j<=cap
            for col in ('seen','new','points'):
                assert f[col]==ts[16*d+8*(k//8)]['steps'][0][col]
            assert len(v['steps'])==v['summary']['frames']
    return True
def smoke():
    with Pipe(exe) as sim:
        tried=0
        for i,row,msg,a,b in input_pairs():
            if i==0 or (row['key'],row['t'],row['order'])==('duct_520071_12','10','111'):
                x=sim(msg)
                assert check(x,msg,a,b)
                tried+=1
                print(stamp(),'aligned',i,row['key'],row['t'],row['order'],flush=True)
            if tried==2:break
        assert tried==2
    print('PASS',stamp(),'four original suffixes, 64 equal-exposure runs')
def freeze():
    verify_lock('rejoin-plan')
    assert 'four original suffixes' in Path('logs/rejoin-test.txt').read_text().splitlines()[-1]
    files=['rejoin/'+z for z in ('build.py main.cpp resume.hpp history.inc sim run.py').split()]
    files+=[ins/(k+'.csv') for k in ('all','cases','states')]
    files+='manifests/rejoin-plan.lock config/arm.json config/confirm.json baseline/config/p0.json baseline/config/comparison.json archive/F01/code.lock scripts/common.py scripts/batch.py scripts/metrics.py scripts/paired_build.py scripts/replays.py audit/convergence.py audit/intervene.py'.split()
    locks('rejoin',files)
    print('PASS',stamp(),'rejoin fixed',digest('manifests/rejoin.lock'),flush=True)
def run():
    verify_lock('rejoin')
    idx=[]
    fhash=digest('manifests/rejoin.lock')
    with Pipe(exe) as sim:
        for i,row,msg,a,b in input_pairs():
            base=op/'parts'/('%03d.json.gz'%i);commit=base.with_suffix('.ok')
            meta=dict(id=i,key=row['key'],tick=int(row['t']),slot=int(row['order']),join=int(row['join']),schema=fhash,
                     message=sha(encode(msg)),source=row['source'],file=str(base))
            if commit.exists():
                q=read(commit);assert dict(meta,sha=digest(base))==q
                raw=read(base);assert raw['meta']==meta
                x=raw['output'];check(x,msg,a,b)
            else:
                x=sim(msg);check(x,msg,a,b)
                dump(base,dict(meta=meta,output=x))
                q=dict(meta,sha=digest(base));dump(commit,q)
            idx.append(q)
            if len(idx)%10==0:print(stamp(),len(idx),'paired',32*len(idx),'suffixes',flush=True)
    assert len(idx)==149
    fixed(op/'index.json',encode(idx)+b'\n')
    print('PASS',stamp(),len(idx)*32,'runs',len(idx)*2,'original suffixes')
def stats():
    verify_lock('rejoin')
    table=[];pairs=[]
    idx=read(op/'index.json')
    for q,x in zip(idx,input_pairs()):
        i,row,msg,a,b=x
        assert q['id']==i and q['sha']==digest(q['file']) and q['message']==sha(encode(msg))
        data=read(q['file'])['output']
        assert check(data,msg,a,b)
        n=msg['at'];ts=data['trials']
        meta=dict(pair=i,key=q['key'],t=q['tick'],slot=q['slot'],j=n,status=row['original'],b=row['status'],recovered=int(row['ok']))
        blocks=[]
        for d in range(2):
            group=[]
            for k in range(16):
                u=ts[d*16+k];p=u['steps'][0];w=u['summary']
                slot,state,via=command(p);bits=format(k,'04b')
                item=dict(meta,physical=d,mask=bits,arm=k,**dict(zip('MVTU',map(int,bits))),
                           chosen=slot,plan=state,bridges=via,ds=p['plan'].get('ds',-1),
                           rank=p['plan'].get('rank',-1),repeat=p['plan']['reasons']['duplicate'],
                           first_delta=int(command(p)!=command(ts[d*16]['steps'][0])),
                           same_alt=int(command(p)==command(ts[d*16+15]['steps'][0])),
                           new=p['new'],points=p['points'],seen=p['seen'],next_y=w['y'],outcome=w['status'],
                           s=w['success'],risk=int(w['status'] in ('contact','uncertified')),len=w['frames'],
                           roi_end=w['roi_after'],source=q['sha'])
                group.append(item);table.append(item)
            blocks.append(group)
        v,z=blocks
        cross=lambda t:sum(t(r,s) for r,s in zip(v,z))
        mech=lambda r:(r['chosen'],r['plan'],r['bridges'])
        T=data['a']['track'];U=data['b']['track']
        normmax=lambda x,y:max(abs(i-j) for i,j in zip(x,y))
        pair=dict(meta,dq=float(row['dq']),ds=float(row['ds']),different_track=int(T!=U),
                  same_track_tol=int(len(T)==len(U) and all(normmax(i,j)<=1.e-7 for i,j in zip(T,U))),
                  delta_prior=normmax(data['a']['prior'],data['b']['prior']),changed=int(mech(v[0])!=mech(z[15])),
                  physical_slot=cross(lambda r,s:mech(r)!=mech(s)),physical_result=cross(lambda r,s:r['s']!=s['s']),
                  physical_status=cross(lambda r,s:r['outcome']!=s['outcome']),
                  min_swaps=min([bin(k).count('1') for k,r in enumerate(v) if r['s']]+[5]),
                  rescues=sum(r['s'] for r in v),drops=sum(v[k]['s'] and not v[k|h]['s'] for k in range(16) for h in (8,4,2,1) if not(k&h)))
        assert pair['changed']==int(row['disagree']) and v[0]['s']==0 and z[15]['s']==meta['recovered']
        for col,k in zip('MVTU',(8,4,2,1)):
            pair['alone_'+col]=v[k]['s']
            pair['necessary_'+col]=z[15]['s']*(1-z[15-k]['s'])
            pair['act_'+col]=v[k]['first_delta']
            pair['sole_'+col]=int(mech(z[15])!=mech(z[15-k]))
        pairs.append(pair)
    assert len(idx)==149==len(pairs) and len(table)==4768
    save_csv(out/'pairs.csv',pairs)
    save_csv(out/'cross.csv.gz',table)
    def counts(rows):
        return dict(n=len(rows),cases=len({r['key'] for r in rows}),families=len({r['key'].rsplit('_',1)[0] for r in rows}))
    def summary(group,select):
        rows=[r for r in pairs if select(r)]
        v=dict(group=group,**counts(rows))
        for col in list(pairs[0])[list(pairs[0]).index('alone_M'):]+['changed','physical_slot','physical_result','physical_status','drops']:
            part=counts([r for r in rows if r[col]])
            v[col]=part['n'];v[col+'_cases']=part['cases']
        for k in range(1,6):v['min'+str(k)]=sum(r['min_swaps']==k for r in rows)
        return v
    agg=[summary('all',lambda r:True),summary('ok',lambda r:r['recovered']),summary('changed',lambda r:r['changed']),
         summary('both',lambda r:r['changed'] and r['recovered'])]
    save_csv(out/'totals.csv',agg)
    cells=[]
    for d,k in itertools.product(range(2),range(16)):
        part=[r for r in table if r['physical']==d and r['arm']==k]
        vals=dict(physical=d,mask=format(k,'04b'),**counts(part))
        for col in ('s','risk','first_delta','same_alt'):
            v=counts([r for r in part if r[col]])
            vals[col]=v['n'];vals[col+'_cases']=v['cases']
        vals['recovered']=sum(r['s']*r['recovered'] for r in part)
        cells.append(vals)
    save_csv(out/'cells.csv',cells)
    print('PASS',stamp(),'all telemetry aligned')
    print(agg[0]);print(agg[1])
if __name__=='__main__':
    os.chdir(root)
    dict(smoke=smoke,freeze=freeze,run=run,stats=stats)[sys.argv[1]]()
