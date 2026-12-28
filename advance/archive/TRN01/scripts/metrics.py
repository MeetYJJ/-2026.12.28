#!/usr/bin/python3
"""Traceable step and episode summaries. Require complete versioned shards."""
import csv,io,collections,statistics,functools,concurrent.futures
from batch import *
def save_csv(file,rows):
    f=io.StringIO(newline='')
    w=None
    for r in rows:
        if w is None:
            w=csv.DictWriter(f,fieldnames=list(r),lineterminator='\n')
            w.writeheader()
        w.writerow(r)
    b=f.getvalue().encode('utf-8')
    if str(file).endswith('.gz'):b=gzip.compress(b,compresslevel=4,mtime=0)
    atomic(file,b)
def get_csv(p):
    with (gzip.open if str(p).endswith('.gz') else open)(p,'rt',encoding='utf-8',newline='') as f:
        yield from csv.DictReader(f)
def primary(o):
    s=o['summary'];v=o['steps']
    plans=[t['plan'] for t in v if 'plan' in t]
    risk=int(s['status'] in ('contact','uncertified'))
    dy=(s['y']+30)/340
    e=dict(s)
    e.update(risk=risk,contact=int(s['status']=='contact'),safe=(1-risk)*max(0.,min(1.,dy)),
        seen0=s['roi_init']/s['roi_total'],seen=s['roi_after']/s['roi_total'],
        gain=(s['roi_after']-s['roi_init'])/s['roi_total'],first_seen=int(s['first_roi']>=0),
        online_ms=s['fusion_ms']+s['decision_ms'],ms_step=s['decision_ms']/max(1,len(plans)),
        ms_observe=s['fusion_ms']/s['frames'],decisions=len(plans),
        slowest=max((t.get('decision_ms',0) for t in v),default=0),
        direct_bad=sum(t.get('straight_failed',False) for t in plans),
        used_bridge=sum(t.get('bridges',0)>0 for t in plans),
        look_cmds=sum(t.get('ds',-1)==0 for t in plans),
        no_roi=sum(t['new']==0 for t in v[1:]),
        idle=sum(t.get('dy',999)<1 for t in v),
        dx12=sum(t.get('dy',999)<12 for t in v),
        lp_calls=sum('lp' in t['extra'] for t in plans),
        lp_fail=sum('lp' in t['extra'] and not t['extra']['lp']['optimal'] for t in plans),
        lp_refine=sum('lp' in t['extra'] and t['extra']['lp']['refined'] for t in plans),
        start_clear=plans[0]['map_gap'] if plans else 0,
        final_gap=plans[-1]['map_gap'] if plans else 0)
    e['act_gain']=e['gain']/max(1,s['actions'])
    e['gain_per_s']=1000*e['gain']/max(.001,e['online_ms'])
    e['opportunities']=sum(t.get('ms_possible',0) for t in plans)
    for r in plans[0]['reasons'] if plans else ():
        e['n_'+r]=sum(t['reasons'][r] for t in plans)
    return e
def pairkeys(row):return (row['set'],row['id'],int(row['idx']))
@functools.lru_cache(maxsize=16)
def family(n,identity):
    return read(fpath(n,identity))
def collect(task):
    run,version,item=task
    ident=item['id'];tag=item['tag'];n=item['set']
    p=Path(item['file']);q=path(run,n,ident,tag)
    if p!=q or not p.is_file() or digest(p)!=item['hash'] or read(p.with_suffix('.ok'))!=item:
        raise RuntimeError('shard path or hash '+str(p))
    f=family(n,ident);values=read(p)
    assert item['n']==len(f['scenes'])==len(values)
    rows=[]
    for k,(w,o) in enumerate(zip(f['scenes'],values)):
        validate(o)
        e=dict(run=run,version=version,set=n,type=f['type'],id=ident,seed=f['seed'],idx=k,
               n=w.get('n',-1),width=w.get('width',-1),tag=tag,stream=o['stream'],
               file=str(p),file_sha=item['hash'])
        e.update(primary(o))
        e['hit_tag']='none';e['hit_obj']=e['hit_link']=-1
        if e['risk']:
            r=o['steps'][-1]['execution'][-1]
            e['hit_obj']=r['obj'];e['hit_link']=r['link'];e['hit_tag']=w['geom'][r['obj']]['tag']
        rows.append(e)
    return rows
def rows_file(name):return Path('analysis')/safe(name)/'episodes.csv.gz'
def summary_row(m,data):
    d=collections.Counter(x['status'] for x in data)
    fields=['risk','contact','safe','y','seen0','gain','gain_per_s','feed','looks','actions','ms_step','online_ms','decision_ms','episode_ms','q_motion','sum_abs_spool','no_roi','first_seen','n_known_end','n_cable_path','n_bend']
    row=dict(tag=m,episodes=len(data),successes=d['success'],success=d['success']/len(data))
    for f in fields:row[f]=statistics.mean(x[f] for x in data)
    for status in ('budget','contact','uncertified','no_endpoint','no_reference','no_direction','feed_cap','path_budget','timeout','lp_failure','stuck'):row['fail_'+status]=d[status]
    row['score']=row['success']-2*row['risk']
    row['time_mean_decision']=sum(x['decision_ms'] for x in data)/max(1,sum(x['decisions'] for x in data))
    return row
def check_all(name):
    folder=Path('data')/safe(name);cfg=read(folder/'run.json');rows=read(folder/'index.json')
    _,version=verify(cfg['version'])
    if version!=cfg['lock']:raise RuntimeError('release lock mismatch '+name)
    jobs=list(cases(cfg))
    if sha(encode(jobs))!=cfg['worlds']:raise RuntimeError('geometry lock mismatch '+name)
    h=digest(folder/'run.json')
    listed={(n,x['id'],t):sha(encode([h,n,x['hash'],t])) for n,x in jobs for t in cfg['methods']}
    assert len(listed)==len(rows) and listed=={(k['set'],k['id'],k['tag']):k['key'] for k in rows}
    return cfg,rows
def process(name,workers=3,save=True):
    cfg,index=check_all(name)
    tasks=[(name,cfg['version'],item) for item in index]
    table=collections.defaultdict(list)
    if workers>1:
        with concurrent.futures.ProcessPoolExecutor(max_workers=min(6,workers)) as pool:
            for items in pool.map(collect,tasks,chunksize=3):table[items[0]['tag']].extend(items)
    else:
        for task in tasks:
            items=collect(task)
            table[items[0]['tag']].extend(items)
    pairs=None;total=0
    for tag in sorted(table):
        rows=table[tag];rows.sort(key=pairkeys)
        ids=[(pairkeys(r),r['stream']) for r in rows]
        assert len(set(ids))==len(ids)
        if pairs is None:pairs=ids
        else:assert pairs==ids
        total+=len(ids)
    summary=[summary_row(k,table[k]) for k in sorted(table)]
    if save:
        f=rows_file(name)
        save_csv(f,(x for k in sorted(table) for x in table[k]))
        save_csv(f.parent/'overall.csv',summary)
        save_csv(f.parent/'events.csv.gz',(x for k in sorted(table) for x in table[k] if not x['success']))
        save_csv(f.parent/'families.csv',[dict(type=r,**summary_row(k,[u for u in table[k] if u['type']==r]))
                          for r in sorted({x['type'] for x in next(iter(table.values()))}) for k in sorted(table)])
        dump(f.parent/'summary.lock.json',dict(index=digest(Path('data')/name/'index.json'),episodes=digest(f),
             overall=digest(f.parent/'overall.csv'),n=total,version=cfg['version']))
    print('PASS',name,'complete',len(table),'methods ×',len(pairs),'=',total,flush=True)
    return summary
def select(name,summary=None):
    rows=list(get_csv('analysis/'+name+'/overall.csv')) if summary is None else summary
    groups=collections.defaultdict(list)
    for r in rows:
        group,index=r['tag'].rsplit('_',1);assert index.isnumeric()
        groups[group].append(r)
    cfg=read(Path('data')/name/'run.json')
    report=[];methods={}
    for g in sorted(groups):
        v=groups[g]
        assert len(v)<=8 and len({int(r['episodes']) for r in v})==1
        # Compare integer scores to avoid breaking exact ties by IEEE roundoff.
        def rank(r):
            risk=int(r['fail_contact'])+int(r['fail_uncertified'])
            return (2*risk-int(r['successes']),risk,r['tag'])
        pick=min(v,key=rank)
        fast=min(v,key=lambda r:(-int(r['successes']),rank(r)))
        methods[g]=cfg['methods'][pick['tag']]
        report.append(dict(group=g,selected=pick['tag'],n=pick['episodes'],success=pick['success'],risk=pick['risk'],
                        max_success_id=fast['tag'],max_success=fast['success'],max_risk=fast['risk']))
        print('%15s %-16s %5d / %d risk %.4f max %s'%(g,pick['tag'],int(pick['successes']),int(pick['episodes']),float(pick['risk']),fast['tag']))
    p=Path('analysis')/name
    save_csv(p/'choices.csv',report);dump(p/'selected.json',methods)
    return methods
if __name__=='__main__':
    os.chdir(root);ap=argparse.ArgumentParser()
    ap.add_argument('batches',nargs='+')
    ap.add_argument('--select',action='store_true');ap.add_argument('-j',type=int,default=3)
    args=ap.parse_args()
    for k in args.batches:
        summary=process(k,args.j)
        if args.select:select(k,summary)

