#!/usr/bin/python3
"""Structured decision table for every failed original state, not just successful redirections."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import *
from metrics import get_csv
from fork_view import marker,registry,chosen
def build(ready):
    h=registry()
    a=Path('analysis/redirect')
    sel={(r[0],r[1],r[2]):(marker(*r[:3]),r[3]) for r in chosen()}
    inputs=[a/p for p in ['timing.csv','availability.csv','actions.csv.gz','matches/all.csv','failures.csv']]+[Path('data/redirect/index.json')]
    if ready:
        link=Path('viewer/branches/catalog.json')
        inputs.extend([link,Path('analysis/rejoin/cross.csv.gz'),Path('analysis/rejoin/pairs.csv')])
        assert {v[0] for v in sel.values()}=={g['key'] for g in read(link)}
    cases={}
    for v in get_csv(a/'timing.csv'):
        k=v['key']
        cases[k]=dict(key=k,original=v['original'],successes=int(v['successes']),count=int(v['alternatives']),
                 fixed=int(v['states_fixed']),last=int(v['last']),gap=int(v['broken']),decisions=[None]*int(v['states']))
    for q in get_csv(a/'availability.csv'):
        k=q['key'];t=int(q['t']);m=h[k,t]
        assert m['n']==int(q['slots']) and m['selected']==int(q['selected_slot'])
        cases[k]['decisions'][t]=dict(t=t,y=float(q['y']),slots=int(q['slots']),original=m['selected'],
                n=int(q['others']),ok=int(q['recover']),file=m['file'],hash=m['sha'],rows=[])
    # The compact arrays have a schema. No rounding of measured values here.
    fields='slot rank ds dx dz score gap selected executed arrived bridges next_gain net_gain y frames status success risk'.split()
    n=0;used=set();links=0
    for q in get_csv(a/'actions.csv.gz'):
        k=q['key'];t=int(q['tick']);s=int(q['slot']);z=k,t,s
        d=cases[k]['decisions'][t]
        assert q['file']==d['file'] and q['sha']==d['hash'] and z not in used
        used.add(z)
        cast=lambda c:str if c=='status' else float if c in ('ds','dx','dz','score','gap','y') else int
        row=[cast(c)(q[c]) for c in fields]
        assert int(q['selected'])==int(d['original']==s)
        label,j=sel.get(z,('',-1));links+=int(bool(label))
        d['rows'].append(row+[label,j])
        n+=1
    for c in cases.values():
        assert all(d is not None for d in c['decisions'])
        for d in c['decisions']:
            d['rows'].sort(key=lambda x:x[1])
            assert d['slots']==len(d['rows'])
            assert list(range(d['slots']))==[x[1] for x in d['rows']]
            assert d['n']==sum(1 for r in d['rows'] if not r[7])
            assert d['ok']==sum(r[16] for r in d['rows'] if not r[7])
        assert c['successes']==sum(d['ok'] for d in c['decisions'])
        assert c['count']==sum(d['n'] for d in c['decisions'])
        assert c['last']==max(d['t'] for d in c['decisions'] if d['ok'])
    assert n==42384 and links==len(sel) and len(cases)==43
    memory={};labels='physical arm chosen plan bridges ds repeat s outcome next_y points seen'.split()
    if ready:
        items={}
        for q in get_csv('analysis/rejoin/pairs.csv'):
            k,t,s=q['key'],int(q['t']),int(q['slot'])
            label,j=sel[k,t,s];assert j==int(q['j'])
            items[int(q['pair'])]=label
            memory[label]=dict(j=j,dq=float(q['dq']),ds=float(q['ds']),table=[])
        for q in get_csv('analysis/rejoin/cross.csv.gz'):
            m=memory[items[int(q['pair'])]]
            cast=lambda c:str if c in ('plan','outcome') else float if c in ('ds','next_y') else int
            row=[cast(f)(q[f]) for f in labels]
            assert len(m['table'])==row[0]*16+row[1]
            m['table'].append(row)
        assert len(memory)==149 and all(len(m['table'])==32 for m in memory.values())
    dest=Path('dashboard/recovery-data.js')
    atomic(dest,b'window.RECOVERY='+encode(dict(fields=fields+['link','join'],cases=list(cases.values()),
                      memory=memory,labels=labels,ready=ready))+b';\n')
    dump(dest.with_suffix('.json'),dict(cases=len(cases),actions=n,links=links,matched=len(memory),ready=ready,
                      sources={str(k):digest(k) for k in inputs},sha256=digest(dest)))
    print('PASS',stamp(),dest,n,'actions',len(cases),'cases',links,'3D branches',len(memory),'rejoins')
if __name__=='__main__':
    os.chdir(root)
    build('--preview' not in sys.argv)
