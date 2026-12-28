#!/usr/bin/python3
"""Read-only progress. Report hashes and committed counts, never candidate scores."""
from common import *
import argparse,fcntl
def edges(file):
    with file.open('rb') as f:
        first=json.loads(f.readline())
        f.seek(0,2);n=f.tell()
        f.seek(max(n-32768,0))
        for line in reversed(f.readlines()):
            try:return first,json.loads(line)
            except ValueError:continue
    raise ValueError(file)
def active(p):
    if not p.exists():return False
    with p.open('rb') as f:
        try:fcntl.flock(f,fcntl.LOCK_SH|fcntl.LOCK_NB)
        except BlockingIOError:return True
        return False
def status(key,validate=False):
    f=Path('data',key);where=f/'events.jsonl'
    if not where.exists():return dict(batch=key,state='未启动')
    if key=='curve_null':
        records=list(f.glob('raw/*/*.json.stamp'))
        latest=max(records,key=lambda r:r.stat().st_mtime) if records else None
        n=len(records)
        stamp=read(latest) if latest else None
        if validate and stamp:assert digest(stamp['file'])==stamp['hash']
        done=Path('analysis',key,'report.json').is_file()
        state='已出表' if done else '运行中' if active(where) else '待汇总' if n==768 else '待续跑'
        return dict(batch=key,version='NUL01',nmethods=24,done=n,total=768,progress=100.*n/768,
                    last_utc=stamp['end'] if stamp else '—',state=state,
                    status='单步状态，两个预算口径'+('，末片正确' if validate and stamp else ''))
    h,z=edges(where)
    if 'event' not in h:
        if key not in ('inverse','pose_frames'):raise ValueError('unknown batch '+key)
        return dict(batch=key,state='单步另计')
    count=z['count'] if z['event']=='complete' else z['done']
    total=h['total']
    assert count<=total
    cfg=read(f/'run.json')
    summary=Path('analysis',key,'summary.lock.json')
    locked=active(f/'run.lck')
    state='运行中' if locked else '待续跑'
    check='—'
    if z['event']=='complete':
        if not summary.exists():state='待汇总'
        else:
            st=read(summary)
            state='有汇总'
            assert st['index']==z['sha'] and st['n']==count==total and st['version']==cfg['version']
        if validate:
            assert digest(f/'index.json')==z['sha']
            if summary.exists():
                assert st['episodes']==digest(summary.parent/'episodes.csv.gz')
                assert st['overall']==digest(summary.parent/'overall.csv')
            check='已核摘要'
    elif z['event']=='commit' and validate:
        assert digest(z['file'])==z['hash']
        check='末片正确'
    return dict(batch=key,state=state,version=cfg['version'],nmethods=len(cfg['methods']),done=count,total=total,
                progress=round(100*count/total,2),last_utc=z['utc'],status=check)
def replay_status(path,validate=False):
    """Count unique committed shards. Event counters start from zero on every restart."""
    folder=path.parent
    cfg=read(path)
    rigid='versions' in cfg
    raw=folder/('parts' if rigid else 'trials')
    total=int(cfg['count' if rigid else 'n'])
    committed=list(raw.glob('*/*.json.ok'))
    count=0;latest=0;claims={}
    for file in committed:
        header=read(file)
        p=Path(header['file'])
        assert p.with_suffix('.ok')==file and p.is_file(),p
        assert p.as_posix() not in claims
        claims[p.as_posix()]=header
        count+=int(header['n'])
        latest=max(latest,file.stat().st_mtime)
        if validate:
            assert digest(p)==header['hash' if rigid else 'sha'],p
    index=folder/'index.json'
    assert count<=total
    if count==total and index.exists() and validate:
        assert sorted(claims.values(),key=lambda r:r['file'])==read(index)
    name=folder.parent.name+'/'+folder.name
    state='运行中' if active(folder/'guard.lck') else '待续跑'
    if count==total and index.exists():
        complete=(folder/('recomputed_table.csv' if rigid else 'count.json')).is_file()
        if folder.name=='confirm':complete &= (folder/'recomputed_effects.csv').is_file()
        if complete:state='已出表'
    return dict(batch=name,version='F01' if rigid else 'CUR03',nmethods=len(cfg.get('tags',[])) if rigid else '—',
                done=count,total=total,progress=round(100.*count/total,2),
                last_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime(latest)) if latest else '—',state=state,
                status='分片摘要已核' if validate else '—',folder=str(folder),parts=len(claims))
def main(a):
    single=a.names==['curve_null'] and not a.review
    rows=[]
    for name in ([] if a.review else a.names or sorted(x.parent.name for x in Path('data').glob('*/run.json') if (x.parent/'events.jsonl').is_file())):
        x=status(name,a.hash)
        if a.open and x['state'] in ('有汇总','单步另计'):continue
        if not a.names and x['state']=='单步另计':continue
        rows.append(x)
    if a.review:
        dirs=a.names or ['review/replay','review/curve_replay','review/demo']
        for d in dirs:
            for p in sorted(Path(d).glob('*/inputs.json')):
                record=replay_status(p,a.hash)
                if not a.open or record['state']!='已出表':rows.append(record)
    if a.json:
        print(json.dumps(rows,ensure_ascii=False,indent=2));return
    print(stamp(),'独立复算按已提交且去重的归档分片计数。已出表仅表示文件齐备。' if a.review else
          '连续弧单步复核按 192 个母场景的四个状态计数。' if single else '仅统计标准闭环批次，重复方法和不同分区均计为独立运行次数。')
    for r in rows:
        print('%-29s %-6s %-4s %7d / %7d   %6.2f%%  %-21s  %s  %s'%(r['batch'],r.get('version','—'),
              r.get('nmethods','—'),r.get('done',0),r.get('total',0),r.get('progress',0.),r.get('last_utc','—'),
              r['state'],r.get('status','')))
    if 'curve_null' not in a.names:
        print('所列',len(rows),'个批次，已提交',sum(v.get('done',0) for v in rows),'个回合。'+('请用 tables 或 curve-tables 独立核表。' if a.review else '专门的单步、反事实、计时和重放另计。'))
if __name__=='__main__':
    os.chdir(root)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('names',nargs='*')
    ap.add_argument('--open',action='store_true',help='仅显示没有最终汇总的批次')
    ap.add_argument('--hash',action='store_true',help='核对汇总、索引或末次提交的摘要')
    ap.add_argument('--review',action='store_true',help='仅统计独立重算。可提供一个或多个 --out 的目录名。与 --hash 同用会逐片校验。')
    ap.add_argument('--json',action='store_true')
    main(ap.parse_args())

