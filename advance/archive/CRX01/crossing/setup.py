#!/usr/bin/python3
"""Crossed score and camera-direction pool. High-level controls are unchanged."""
from pathlib import Path
import sys,itertools
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/d) for d in ['curve','scripts','audit']]
from base import *
from paired_build import without_time
from grouped_comparisons import infer_grouped
import numpy as np
LABEL='CRX01'
EXE='crossing/cross'
NAME='curve_cross'
REF=['RG','RV','RU']
PRIMARY=[('R'+t,k+t) for t in 'GVU' for k in 'FT']
CHECKS={'RG':'Active','FV':'VisualWork','TG':'TBSc'}
def methods():
    saved=read('workarc/controllers.json')['methods']
    basic={v:saved[v] for v in CHECKS.values()}
    assert all(x['options']==basic['Active']['options'] for x in basic.values())
    assert all(x.get('angles',12)==12 for x in basic.values())
    assert basic['Active']['method']=='R2'
    pr={k:{n:v for n,v in basic[t].items() if n!='options'} for k,t in [('R','Active'),('T','TBSc'),('F','VisualWork')]}
    for i in 'RFT':
        for j in 'GVU':basic[i+j]=task(dict(method='Cross',pool=j,score=i,**pr),fitting())
    return basic

def pair(x,y):
    a=x['steps'];b=y['steps']
    matched=0;diff=-1;cause='complete'
    for k,(u,v) in enumerate(zip(a,b)):
        if u['state']!=v['state']:cause='state';diff=k;break
        for arg in ('seen','new','points','observation'):assert u[arg]==v[arg]
        def commands(u):return [d['command'] for d in u.get('execution') or []]
        if commands(u)!=commands(v):
            cause='command';diff=k;break
        matched+=int(bool(u.get('plan')))
    if diff<0 and len(a)!=len(b):cause='length';diff=min(len(a),len(b))
    if diff<0:
        for t in ('status','success','feed','y','q_motion','sum_abs_spool','roi_after'):
            assert x['summary'][t]==y['summary'][t],t
    return dict(frames=matched,diverge=diff,reason=cause,same=int(diff<0))

def inspect(out,testing=False):
    checks=[];common=[]
    for k,t in CHECKS.items():
        rec=pair(out[k],out[t])
        if testing:assert rec['same'],(k,rec)
        checks.append(dict(full=k,prior=t,**rec))
    for suffix in 'GVU':
        for l,r in itertools.combinations('RFT',2):
            a,b=l+suffix,r+suffix
            p=pair(out[a],out[b])
            count=0;target=0;candidate=0;tries=0;difference='';left=right=''
            for j,(x,y) in enumerate(zip(out[a]['steps'],out[b]['steps'])):
                if p['diverge']>=0 and j>p['diverge']:break
                assert x['state']==y['state']
                if 'plan' not in x:assert 'plan' not in y;break
                q,z=x['plan'],y['plan']
                assert q['trials']==z['trials'] and q['trials']<=138
                if j==0:assert q['trials']==(138 if suffix=='U' else 135)
                for v in ('signature','full_pool','g','v','unique'):
                    assert q['extra'][v]==z['extra'][v]
                count+=1
                target+=q['extra']['unique'];candidate+=q['extra']['full_pool'];tries+=q['trials']
                if j==p['diverge']:
                    left=q.get('origin','none');right=z.get('origin','none')
                    difference=q['extra']['signature']
            assert count>=1
            common.append(dict(ref=a,other=b,**p,decisions=count,different_target=target,
                      endpoints=candidate,attempts=tries,left=left,right=right,signature=difference))
    return checks,common
def sanity():
    verify_lock('crossing-plan');verify_lock('workarc')
    cfg=methods();count=0;audit=[];controls=[];hidden=0
    # CUR01 pilot geometries used only for compatibility tests.
    with Pipe(EXE) as agent,Pipe('workarc/sim',cwd=verify('WAC01')[0]) as source:
        for key in ('port_930000','coil_940000'):
            cases=read('data/curve_smoke/'+key+'.json.gz')['scenes']
            for i,w in enumerate(cases):
                outputs={}
                for k,v in cfg.items():
                    req=task_request(dict(methods=cfg),k,'',dict(id=key),i,w)
                    o=agent(req);validate(o);primary(o)
                    if k in CHECKS.values():
                        base=source(req)
                        assert without_time(base)==without_time(o)
                    if k in REF and i<2:
                        invisible=dict(c=[0.,-180.,-140.],h=[3.,1.,3.],radius=0.,tag='behind',
                                      r=[[1,0,0],[0,1,0],[0,0,1]])
                        q=agent(dict(req,one=True,scene=dict(geom=w['geom']+[invisible])))
                        for field in ('state','points','observation','seen','plan'):
                            assert without_time(o['steps'][0][field])==without_time(q['steps'][0][field])
                        hidden+=1
                    outputs[k]=o;count+=1
                x,y=inspect(outputs,True);audit.extend(x);controls.extend(y)
                print(stamp(),key,i,count,flush=True)
    assert len(controls)==108 and len(audit)==36 and hidden==12
    print('PASS',stamp(),'all',count,'trials',sum(t['same'] for t in audit),'matched histories',
          len(controls),'paired banks',sum(t['decisions'] for t in controls),'prefix decisions',hidden,'hidden',flush=True)
if __name__=='__main__':
    os.chdir(root)
    sanity()

