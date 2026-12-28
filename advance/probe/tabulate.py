#!/usr/bin/python3
"""Summarize the profile data and preserve every source key. No model selection."""
from run import *
import numpy as np
STAGES='init reference generate endpoint score path other offline'.split()
out=Path('analysis/probe')
def main():
    version=verify()
    laws=setup();candidates=[law['tag'] for law in laws]
    source=read(d/'index.json')
    reference={(v['id'],v['slot']):v for v in get_csv('analysis/fixed_pool/choices.csv.gz') if v['method']=='F'}
    rows=[];units=[]
    for meta in source:
        f=meta['file'];assert digest(f)==meta['hash']
        raw=read(f);before=reference[meta['id'],meta['slot']]
        data=raw['data']['methods'];units.append(dict(id=meta['id'],slot=meta['slot'],**raw['units']))
        assert set(data)==set(candidates)
        for k,value in data.items():
            result=value.get('check',{})
            plan=value['plan'];pick=value.get('order',-1)
            row=dict(id=meta['id'],slot=meta['slot'],tag=k,file=f,hash=meta['hash'],
                n_input=raw['data']['seen'],tick=raw['data']['tick'],load=raw['load'][0],sequence=raw['order'].index(k),
                rank=plan.get('rank',-1),end=plan['chosen'],pick=pick,first=plan['first'],
                changed=int(pick!=data['P0'].get('order',-1)),references=value['refs'],attempts=value['attempts'],
                solved=value['solved'],legal=value['valid'],n_path=plan['n_path'],
                status=result.get('status',plan['status']),arrived=int(result.get('status')=='arrived'),
                useful=result.get('valid',0),gain=result.get('gain',0),risk=result.get('risk',0),seen=result.get('new',0),
                fallback=int(plan['first']>=0 and plan['first']!=plan['chosen']),
                reorder=int(k=='EndF' and int(before['order'])!=pick),gain_before=int(before['gain']),
                original=value['ms'],clock_reads=value['stages']['reads'])
            for t in ['wall','cpu']:
                for stage in STAGES:row[t+'_'+stage]=value['stages'][stage][t]
                row[t]=sum(row[t+'_'+stage] for stage in STAGES if stage!='offline')
            assert row['wall']>0 and row['cpu']>0
            rows.append(row)
    assert len(rows)==512*len(candidates)
    assert len({(r['id'],r['slot'],r['tag']) for r in rows})==len(rows)
    for group in controls:
        assert len([r for r in rows if r['tag']==group])==512
    def stats(tag,slot):
        raw=[r for r in rows if r['tag']==tag and (slot=='all' or r['slot']==slot)]
        v=dict(slot=slot,tag=tag,n=len(raw))
        for field in 'references attempts solved legal n_path arrived gain seen useful risk fallback original clock_reads wall cpu load'.split()+[
            k+'_'+u for k in ['cpu','wall'] for u in STAGES]:
            x=np.array([r[field] for r in raw])
            v[field]=np.mean(x);v[field+'_median']=np.median(x);v[field+'_p95']=np.percentile(x,95)
        v['n_gain']=sum(r['gain'] for r in raw);v['n_risk']=sum(r['risk'] for r in raw)
        v['n_useful']=sum(r['useful'] for r in raw)
        v['different_step']=sum(r['changed'] for r in raw)
        v['vs_offline']=sum(r['reorder'] for r in raw)
        v['ms_ratio']=v['wall']/v['cpu']
        return v
    totals=[stats(t,k) for k in ['all','entry','first','middle','limit'] for t in candidates]
    ref=[r for r in totals if r['tag']=='P0' and r['slot']=='all'][0]
    assert ref['n_gain']==390713 and ref['n_risk']==45 and ref['n_useful']==368
    summary=dict(version=version,indices=digest(d/'index.json'),n=len(units),
           max={k:max(x[k] for x in units if x[k]!='') for k in ['guides','proposals','scores']},
           equal={k:sum(x[k] for x in units) for k in ['pick','endpoint','outcome']})
    save_csv(out/'paired.csv.gz',rows);save_csv(out/'summary.csv',totals);save_csv(out/'units.csv',units)
    dump(out/'trace.json',summary)
    print('PASS',stamp(),len(rows),summary,flush=True)
if __name__=='__main__':main()

