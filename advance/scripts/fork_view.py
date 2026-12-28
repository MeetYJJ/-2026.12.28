#!/usr/bin/python3
"""Standalone two-way replay of an actual archived one-step intervention."""
import sys,collections,itertools,os,re,argparse
from pathlib import Path
from common import *
from metrics import family,get_csv,save_csv,fpath
from freeze import verify
import special_replays as rep
from audit.intervene import verified
from paired_build import without_time
folder=Path('viewer/branches')
index=Path('data/redirect/index.json')
stat=Path('analysis/redirect')
cache=Path('analysis/branches')
def ui(base,public):
    base.mkdir(parents=True,exist_ok=True)
    for f in 'viewer.css view.js pair.js pair.css index.html pair.html'.split():
        t=Path('viewer',f).read_text()
        t=t.replace('<a href="choices.html">单步检验 ↗</a>', '')
        back='../../recovery.html' if public else 'summary.csv'
        t=t.replace('<a href="../index.html">实验报告 ↗</a>',f'<a href="{back}">'+('返回分支表' if public else '结果表')+' ↗</a>')
        t=t.replace('离线仿真回放 · 深度观测与全臂运动','单步替换 · 仅供事后诊断')
        t=t.replace('共用几何与起点　·　独立执行和观测','原轨迹与指定替换　·　仅供事后诊断')
        t=t.replace('同场景选向对照','单步分支对照')
        t=t.replace("Switch:'离线反事实 · 仅一次转向',","Switch:'离线反事实 · 仅一次转向',Alt:'指定单次替换 · 离线',")
        atomic(base/f,t.encode())
    atomic(base/'adhoc.js',b'window.extraTrial=null;\n')
def marker(k,t,s):
    return k+'_%02d_%03d'%(t,s)
def registry():
    verified()
    verify('F01')
    items=read(index)
    h={(x['key'],x['tick']):x for x in items}
    assert len(h)==len(items)==735
    return h
def decode(h,k,t,s):
    part=h[k,t]
    path=Path(part['file'])
    assert digest(path)==part['sha'] and read(path.with_suffix('').with_suffix('.ok'))==part
    u=read(path);id0=part['id'];i=part['idx']
    z=[r for r in u['items'] if r['choice']['order']==s]
    if not z:raise ValueError('slot absent at this tick')
    item,=z
    if item['outcome']['selected']:raise ValueError('This is the original slot. Pick another slot.')
    assert digest(u['origin'])==u['origin_sha']
    old=read(u['origin'])[i];truth=family('test',id0)['scenes'][i]
    other=dict(steps=old['steps'][:t]+item['steps'],summary=item['summary'],stream=old['stream'],method=old['method'])
    assert old['summary']['success']==0
    assert other['steps'][t]['plan']['extra']['forced']==s
    return part,u,truth,item,old,other
def produce(base,h,requests,public):
    ui(base,public)
    rep.viewroot=base
    records=[];catalog=[];done={}
    codes=[digest(f) for f in ('scripts/special_replays.py','scripts/replays.py',__file__,'audit/intervene','manifests/redirect.lock')]
    pol=read('data/confirm/run.json')['methods']
    store=cache/'parts' if public else base/'checks'
    with Pipe('audit/intervene') as sim:
        for k,t,s,join in requests:
            p,u,w,alt,A,B=decode(h,k,t,s)
            ident,n=p['id'],p['idx']
            assert A['method']==pol['R2']
            label=marker(k,t,s)
            gs=digest(fpath('test',ident))
            j=request(w,A['method'],A['stream'],exhaustive=pol['H0'],at=t,order=s,full=True)
            def encode_one(token,method,trial,src,d,other):
                doc=store/(token+'.json');record=base/'records'/(token+'.js')
                signature=sha(encode([codes,token,method,src,d,gs]))
                if token in done:return done[token]
                if doc.is_file() and record.is_file():
                    meta=read(doc)
                    if meta['signature']==signature and meta['out']['sha']==digest(record):
                        done[token]=meta['out'];return meta['out']
                # Use the same executable for the two branches. at=-1 never
                # causes a change. Check every shared field except elapsed time.
                z=sim(j if other else dict(j,at=-1))
                kind='redirect' if other else 'confirm'
                if other:assert z['steps'][t]['plan']['extra']['forced']==s
                info=dict(run=kind,set='test',id=ident,idx=n,method=method,arm=rep.real['arm'],sensor=rep.grid,task=rep.real['task'],
                       overrides=dict(step=t,order=s,rank=alt['choice']['rank'],origin=u['origin'],origin_sha=u['origin_sha']) if other else {},
                       settings=A['method'],kind='uj',world=w['geom'],n=w['n'],width=w['width'],source=src,hash=d,
                       geometry=gs,version='离线替换' if other else 'F01')
                result=rep.generate_trace(token,info,trial,z)
                dump(doc,dict(signature=signature,out=result))
                done[token]=result;return result
            a=encode_one(k+'_original','R2',A,u['origin'],u['origin_sha'],False)
            b=encode_one(label+'_alt','Alt',B,p['file'],p['sha'],True)
            title=ident+' / %02d · 拍 %d · 槽 %d'%(n,t,s)
            if join>=0:title+=' · 第 %d 拍再会'%join
            catalog.append(dict(group='再会分支' if join>=0 else '单次替换',key=label,title=title,set='test',id=ident,index=n,
                    tick=t,start='R2',n=w['n'],width=w['width'],options=[a,b]))
            tx=alt['choice'];outcome=alt['outcome']
            records.append(dict(key=k,label=label,tick=t,slot=s,rank=tx['rank']+1,join=join,success=outcome['success'],
                    original=A['summary']['status'],status=outcome['status'],states=outcome['frames'],
                    before=a['sha'],after=b['sha'],source=p['sha'],raw=p['file']))
            if len(catalog)%10==0:print(stamp(),len(catalog),len(done),'traces',flush=True)
    dump(base/'catalog.json',catalog);atomic(base/'catalog.js',b'window.trials='+encode(catalog)+b';\n')
    save_csv(base/'summary.csv',records)
    print('PASS',stamp(),len(catalog),'branches',len(done),'traces',sum(i['count'] for i in done.values()),'frames',flush=True)
    return catalog
def chosen():
    lookup={}
    for x in get_csv(stat/'matches/all.csv'):lookup[x['key'],int(x['t']),int(x['order'])]=int(x['join'])
    assert len(lookup)==149
    for x in get_csv(stat/'failures.csv'):
        assert x['recoverable']=='1'
        lookup.setdefault((x['key'],int(x['last']),int(x['late_slot'])),-1)
    return [(*k,v) for k,v in sorted(lookup.items())]
def main():
    os.chdir(root)
    ap=argparse.ArgumentParser(description='单次替换后准确重放两条轨迹，拍号与槽号从零开始。')
    ap.add_argument('key',nargs='?');ap.add_argument('tick',nargs='?',type=int);ap.add_argument('slot',nargs='?',type=int)
    ap.add_argument('--gallery',action='store_true')
    args=ap.parse_args()
    h=registry()
    if args.gallery:
        if args.key:ap.error('no key with --gallery')
        produce(folder,h,chosen(),True)
    else:
        if (args.key,args.tick) not in h or args.slot is None or args.slot<0:
            ap.error('expected KEY TICK SLOT listed in analysis/redirect/actions.csv.gz')
        current=args.key,args.tick,args.slot
        label=marker(*current)
        dest=Path('review/branches')/label
        selected={r[:3]:r[3] for r in chosen()}
        produce(dest,h,[(*current,selected.get(current,-1))],False)
        print((root/dest/'pair.html').as_uri()+'?scene='+label+'&tick='+str(args.tick)+'&view=tip')
if __name__=='__main__':main()
