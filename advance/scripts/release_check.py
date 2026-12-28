#!/usr/bin/python3
"""Audit immutable inputs, independent partitions, paired runs and publication.
Use python without -O. 'scan' never opens any unfinished episode. No rediscovery or
refitting of methods. 'audit' streams source records of finished batches only.
"""
from common import *
from metrics import get_csv
import freeze,batch,progress
from xfr import scoped_path,check_names
import argparse,collections,inspect,math,os,sys,zipfile
if not __debug__:raise RuntimeError('Checks require python without -O.')
BASE=Path('manifests')
PUBLIC=BASE/'delivery.sha256'
RAW=BASE/'raw.sha256'
CACHE=Path('review/integrity')
def lock_check():
    check_names()
    paths=sorted(BASE.glob('*.lock'))+[Path('snapshot/inputs.lock')]
    count=0
    for manifest in paths:
        for line in manifest.read_text().splitlines():
            h,f=line.split('  ',1)
            assert len(h)==64 and not Path(f).is_absolute() and '..' not in Path(f).parts
            if manifest.name=='prior.lock':f=Path('..',f)
            # v0 was superseded before any WAC01 result. The original text is
            # retained byte-for-byte. The other versioned name belongs to
            # XFR01. It is verified directly in its sealed archive.
            f=scoped_path(manifest,f)
            if manifest.name=='workarc-v0.lock' and f=='docs/连续体点云总功与停止规则联合复核.md':
                f='workarc/preplan-v0.md'
            assert digest(f)==h,(manifest,f)
            count+=1
    releases={p.parent.name:freeze.verify(p.parent.name)[1] for p in sorted(Path('archive').glob('*/release.json'))}
    print('PASS',len(paths),'input locks,',count,'entries (WAC v0 text in workarc/preplan-v0.md),',len(releases),'archived builds')
    return releases
def scenes(releases,require=False,deep=False):
    V={};seeds={};geoms={};n=0
    for base in sorted(Path('data/scenes').iterdir()):
        name=base.name
        if not base.is_dir() or (not (base/'worlds.json').exists() and not require):continue
        spec=read(base/'spec.json') if name not in ('lip','lip2') else {}
        if 'lock' in spec:assert spec['lock']==releases[spec['version']]
        rows=read(base/'worlds.json')
        assert len(rows)==len({x['id'] for x in rows})
        if 'design' in spec and all('type' in group and 'start' in group and 'size' in group for group in spec['design']):
            assert ['%s_%d'%(s['type'],s['seed']) for s in batch.expand(spec)]==[x['id'] for x in rows]
        for x in rows:
            fid=x['id'];seed=int(fid.rsplit('_',1)[1])
            assert seed not in seeds,(fid,seeds.get(seed),name)
            seeds[seed]=name
            assert x['n']==len(x['geometry'])
            n+=x['n']
            for g in x['geometry']:assert geoms.setdefault(g,name)==name,(g,geoms[g],name)
            if deep:
                file=base/(fid+'.json.gz');assert digest(file)==x['hash'],file
                val=read(file)
                assert val['seed']==seed and val['type']+'_'+str(seed)==fid
                assert x['geometry']==[sha(encode(w['geom'])) for w in val['scenes']],file
        V[name]=rows
    print('PASS',len(V),'standard geometry sets,',len(seeds),'distinct mother seeds,',n,'conditions,',len(geoms),'distinct geometry payloads; no cross-set overlap')
    return V
def metadata(releases,V,require=False):
    rec={}
    for p in sorted(Path('data').glob('*/run.json')):
        cfg=read(p)
        if 'methods' not in cfg:continue
        k=p.parent.name
        status=progress.status(k,True)
        if not require and status['state']!='有汇总':continue
        assert status['state']=='有汇总',k
        assert releases[cfg['version']]==cfg['lock'],k
        groups=cfg['set'] if isinstance(cfg['set'],list) else [cfg['set']]
        worlds=[(g,w) for g in groups for w in V[g]]
        assert sha(encode(worlds))==cfg['worlds'],k
        idx=read(p.parent/'index.json')
        h=digest(p)
        expected={(g,x['id'],t):(x['n'],sha(encode([h,g,x['hash'],t]))) for g,x in worlds for t in cfg['methods']}
        assert len(idx)==len(expected) and sum(z['n'] for z in idx)==status['total'],k
        for z in idx:
            key=z['set'],z['id'],z['tag']
            assert expected.pop(key)==(z['n'],z['key']),key
            assert str(batch.path(k,*key))==z['file'],key
        stats={x['tag']:x for x in get_csv('analysis/'+k+'/overall.csv')}
        assert set(stats)==set(cfg['methods']),k
        size=sum(w['n'] for _,w in worlds)
        for t,a in stats.items():
            assert int(a['episodes'])==size and int(a['successes'])+sum(int(x) for f,x in a.items() if f.startswith('fail_'))==size,(k,t)
            assert abs(float(a['risk'])*size-(int(a['fail_contact'])+int(a['fail_uncertified'])))<1e-6
        rec[k]=dict(run=k,version=cfg['version'],sets=' '.join(groups),mothers=len(worlds),conditions=size,methods=len(stats),
                    episodes=status['total'],shards=len(idx),lock=cfg['lock'],inputs=h,index=digest(p.parent/'index.json'),
                    table=digest(Path('analysis',k,'overall.csv')),summary=digest(Path('analysis',k,'summary.lock.json')),
                    excluded='HG00 pilot, uninitialised Rim score' if k=='curve_hull_pilot' else '')
    print('PASS',len(rec),'completed standard batches,',sum(x['episodes'] for x in rec.values()),'episode runs, including shared controls and tuning')
    return rec
def close(a,b):return math.isclose(float(a),float(b),rel_tol=1e-9,abs_tol=1e-9)
def effects(rec):
    checked=0;out=[]
    for q in sorted(Path('analysis/results').glob('*/all.csv')):
        scope=q.parent;tfile=scope/'trace.json'
        overall={row['tag']:row for row in get_csv(q)}
        if scope.name.startswith('stop_'):
            combined={}
            links=read(scope/'sources.json')
            assert set(links)=={scope.name,scope.name+'_arc'}
            for k,st in links.items():
                assert k in rec and st==read(Path('analysis',k,'summary.lock.json'))
                for u in get_csv('analysis/'+k+'/overall.csv'):
                    assert u['tag'] not in combined
                    combined[u['tag']]=u
            assert set(overall)==set(combined)
            for k,r in overall.items():
                u=combined[k]
                assert r['episodes']==u['episodes'] and r['success_n']==u['successes']
                assert int(r['risk_n'])==int(u['fail_contact'])+int(u['fail_uncertified'])
                for f in 'gain safe y q_motion sum_abs_spool online_ms decision_ms'.split():assert close(r[f],u[f]),(scope.name,k,f)
        if tfile.exists():
            z=read(tfile)
            for p,h in z.get('inputs',{}).items():assert digest(p)==h,p
            for run,s in z['batches'].items():
                assert run in rec and s==read(Path('analysis',run,'summary.lock.json')),run
            assert sorted(overall)==sorted(z['methods']) and all(int(a['episodes'])==z['n'] for a in overall.values())
        chosen=overall
        if scope.name.startswith(('curve_junction_','curve_transit_','curve_dispatch_','curve_retain','curve_external')):
            p=scope/'primary.csv'
            if not p.is_file():
                if not tfile.is_file():continue
                raise FileNotFoundError(p)
            chosen={a['tag']:a for a in get_csv(p)}
            assert set(chosen)==set(overall)
            mult=(5,4) if scope.name=='curve_external' else (3,2)
            assert all(mult[0]*int(chosen[t]['episodes'])==mult[1]*int(r['episodes']) for t,r in overall.items())
        e=scope/'effects.csv'
        if not e.exists():continue
        seen=set()
        for r in get_csv(e):
            if not all(f in r for f in ['success_plus','success_minus','risk_plus','risk_minus']):continue
            a,b=r['ref'],r['other']
            n=int(r['episodes'])
            assert r['family'] in ('all','joint','retreat'),(scope,r['family'])
            assert n==int(chosen[a]['episodes'])==int(chosen[b]['episodes']),(scope,a,b,n)
            assert (a,b) not in seen
            seen.add((a,b))
            for prop in ['success','risk']:
                i,j=int(chosen[a][prop+'_n']),int(chosen[b][prop+'_n'])
                plus,minus,both=[int(r[prop+'_'+s]) for s in ('plus','minus','both')]
                assert i==plus+both and j==minus+both and 0<=both<=min(i,j)<=max(i,j)<=n and plus+minus+both<=n,(scope,a,b,prop)
                assert close(r[prop+'_d'],(i-j)/n)
            for f in ['gain','safe','y','q_motion','sum_abs_spool','online_ms','decision_ms']:
                if f+'_d' in r:assert close(r[f+'_d'],float(chosen[a][f])-float(chosen[b][f])),(scope,a,b,f)
            checked+=1
        if seen:out.append(scope.name)
    print('PASS',checked,'contrasts (both directions retained when supplied), paired counts and mean differences in',len(out),'tables')
    return checked

def stamp_code():
    return sha(''.join(inspect.getsource(f) for f in [close,semantic,batch.stream,encode]).encode())
def semantic(row,save):
    """Stream the simulation record and the exported CSV in their own order.
    The integer totals and denominators are rebuilt directly, without metrics.primary.
    """
    k=row['run'];d=Path('data',k);a=Path('analysis',k)
    cfg=read(d/'run.json');q=iter(get_csv(a/'episodes.csv.gz'))
    stream0=cfg.get('stream',44129)
    fails=iter(get_csv(a/'events.csv.gz'));totals=collections.defaultdict(collections.Counter)
    items=sorted(read(d/'index.json'),key=lambda r:(r['tag'],r['set'],r['id']))
    n=0
    for z in items:
        p=Path(z['file'])
        assert read(p.with_suffix('.ok'))==z and digest(p)==z['hash'],p
        vals=read(p)
        assert len(vals)==z['n'],p
        t=z['tag']
        counts=totals[t]
        for i,o in enumerate(vals):
            r=next(q)
            s=o['summary'];v=o['steps']
            assert (r['run'],r['version'],r['tag'],r['set'],r['id'],int(r['idx']))==(k,row['version'],t,z['set'],z['id'],i),p
            assert r['file']==str(p) and r['file_sha']==z['hash']
            assert int(r['stream'])==o['stream']==batch.stream(stream0,z['id'],i)
            assert r['status']==s['status'] and int(r['success'])==s['success']==int(s['status']=='success')
            assert int(r['risk'])==int(s['status'] in ('uncertified','contact'))
            assert int(r['contact'])==int(s['status']=='contact')
            assert len(v)==s['frames'] and 0<=s['roi_init']<=s['roi_after']<=s['roi_total']
            assert s['roi_after']==sum(w['new'] for w in v)
            assert close(r['gain'],(s['roi_after']-s['roi_init'])/s['roi_total'])
            assert s['max_deg']<=25.000001 and (not s['success'] or s['min_lower']>0)
            for f in ['max_deg','max_spool','y','frames','roi_after','roi_total','roi_init','q_motion','sum_abs_spool','decision_ms','fusion_ms','feed','looks']:
                assert close(r[f],s[f]),(k,p,i,f)
            if not s['success']:assert next(fails)==r
            counts[s['status']]+=1
            for f in ['gain','decision_ms','fusion_ms','q_motion','sum_abs_spool','y']:counts[f]+=float(r[f])
            n+=1
    assert next(q,None) is None and next(fails,None) is None
    assert n==row['episodes']
    for e in get_csv(a/'overall.csv'):
        c=totals[e['tag']]
        assert int(e['successes'])==c['success']
        for f,x in e.items():
            if f.startswith('fail_'):assert int(x)==c[f[5:]]
        for f in ['gain','decision_ms','q_motion','sum_abs_spool','y']:
            assert close(e[f],c[f]/row['conditions'])
        assert close(e['online_ms'],(c['decision_ms']+c['fusion_ms'])/row['conditions'])
    if save:dump(CACHE/(k+'.json'),dict(row=row,validator=stamp_code(),failures=digest(a/'events.csv.gz')))
    print('PASS',stamp(),k,n,'raw-to-table episodes',flush=True)
def stream_batches(rec,mode,selection=()):
    ready=checked=0
    # A deep checkpoint is valid only AFTER both complete published hash
    # manifests have passed again. Pre-publication audits cannot satisfy it.
    certified=(digest(RAW),digest(PUBLIC)) if mode=='deep' else None
    validator=stamp_code()
    for k,r in sorted(rec.items(),key=lambda z:z[1]['episodes']):
        if selection and k not in selection:continue
        m=CACHE/(k+'.json')
        marker=dict(row=r,validator=validator,failures=digest(Path('analysis',k,'events.csv.gz')))
        if certified is not None:
            m=CACHE/'deep'/(k+'.json')
            marker.update(raw=certified[0],public=certified[1])
        if m.is_file() and read(m)==marker:
            ready+=r['episodes']
            continue
        semantic(r,mode=='audit')
        if certified is not None:dump(m,marker)
        checked+=r['episodes']
    print('PASS raw-to-table',checked,'now,',ready,'with identical indices and summaries in this audit')
def included(p,raw):
    s=p.parts
    # One-off user replay pointer is intentionally mutable. All original
    # catalog entries and all packaged record payloads remain checked.
    if p==Path('viewer/adhoc.js'):return False
    if p in (PUBLIC,RAW) or p.suffix in ('.pyc','.lck','.building') or p.name.endswith('~'):return False
    if any(v.startswith('.') or v=='__pycache__' for v in s):return False
    if s[0]=='review' and (len(s)<2 or s[1] not in ('curve_replay','replay')):return False
    if s[0]=='logs' and p.name.startswith('release-'):return False
    if s[0]=='data':
        # Index manifests are in the short inventory too. Full runs, intermediate
        # states, generated worlds, other compressed payloads go into the deep list.
        heavy='parts' in s or p.suffix in ('.gz','.ok') or len(s)>3
        return raw==heavy
    if s[0]=='review':
        return raw==any(v in s for v in ('trials','worlds','parts'))
    return not raw
def walk(raw):
    for base in (['data','review'] if raw else ['.']):
        for d,dirs,files in os.walk(base,followlinks=False):
            dirs[:]=sorted(t for t in dirs if not t.startswith('.') and t!='__pycache__' and not (Path(d)/t).is_symlink())
            for name in sorted(files):
                p=Path(d)/name
                if not included(p,raw):continue
                assert not p.is_symlink() and p.is_file() and not any(c in str(p) for c in '\n\r\\')
                yield p
def seal(q,files):
    content=bytearray();size=0;n=0
    for p in files:
        n+=1
        size+=p.stat().st_size
        content.extend((digest(p)+'  '+str(p)+'\n').encode())
        if n%50000==0:print(stamp(),q,n,size,'bytes',flush=True)
    assert n>50
    atomic(q,content)
    print('WROTE',q,n,'files,',size,'bytes',digest(q))
def verify_hashes(p):
    subprocess.run(['sha256sum','--quiet','--strict','-c',str(p)],check=True)
    print('PASS',p,len(p.read_bytes().splitlines()),'file hashes',digest(p))


def publication():
    def check_inputs(hashes):
        for f,h in hashes.items():assert digest(f)==h,f
    for item in read('dashboard/sources.json'):
        check_inputs(item['sources'])
        assert digest(Path('dashboard/studies',item['name']+'.js'))==item['sha256']
    catalog=read('viewer/catalog.json')
    assert Path('viewer/catalog.js').read_bytes()==b'window.trials='+encode(catalog)+b';\n'
    assert len(catalog)==len({c['key'] for c in catalog})
    traces={}
    for group in catalog:
        assert group['start'] in {z['method'] for z in group['options']}
        for z in group['options']:
            assert traces.setdefault(z['token'],z)==z
    for token,z in traces.items():
        assert digest(Path('viewer/records',token+'.js'))==z['sha'],token
        assert digest(z['file'])==z['file_sha'],token
    print('PASS',len(catalog),'replay cases,',len(traces),'records linked to source shards')
    extra=read('dashboard/recovery-data.json')
    assert extra['ready'] and extra['sha256']==digest('dashboard/recovery-data.js')
    assert [extra[k] for k in ('cases','actions','links','matched')]==[43,42384,192,149]
    check_inputs(extra['sources'])
    bundle=Path('viewer/branches')
    sub=read(bundle/'catalog.json')
    assert len(sub)==len({f['key'] for f in sub})==extra['links']
    assert (bundle/'catalog.js').read_bytes()==b'window.trials='+encode(sub)+b';\n'
    for group in sub:
        assert [h['method'] for h in group['options']]==['R2','Alt']
        for e in group['options']:
            assert digest(bundle/'records'/(e['token']+'.js'))==e['sha']
            assert digest(e['file'])==e['file_sha']
    print('PASS registered single-step alternatives and rejoined branches')
    sys.path.insert(0,str(root/'publication'))
    import compose
    for name,src in [(compose.TITLE,None),('论文实验章节_精简',sorted(Path('publication/concise').glob('*.md')))]:
        dest=Path('docs',name+'.md')
        z=read(dest.with_suffix('.sources.json'))
        assert digest(dest)==z['document'] and digest('publication/compose.py')==z['compiler']
        check_inputs(z['input_files'])
        for val in z['items'].values():check_inputs(val['inputs'])
        assert dest.read_text()==compose.compile_book(dest,src,write=False),name
        with zipfile.ZipFile(dest.with_suffix('.docx')) as book:assert book.testzip() is None
        assert dest.with_suffix('.pdf').read_bytes().startswith(b'%PDF-')
        print('PASS',name,z['pages'],'pages,',z['numbers'],'from source data')
    file=Path('docs/实验数据与可编辑图表.xlsx');sheet=read(file.with_suffix('.sources.json'))
    check_inputs(sheet['inputs'])
    assert digest(file)==sheet['hash']
    with zipfile.ZipFile(file) as z:assert z.testzip() is None
    print('PASS workbook',len(sheet['tables']),'sheets and dashboard')
    packet=read('docs/paper.json')
    assert len(packet['files'])==12
    check_inputs({'docs/'+f:h for f,h in packet['files'].items()})
    for run in ('replay/confirm','replay/comparison','curve_replay/curve_test','curve_replay/curve_transfer'):
        path=Path('review',run)
        z=read(path/'inputs.json')
        assert (path/'recomputed_table.csv').is_file()
        if run!='replay/comparison':assert (path/'recomputed_effects.csv').is_file()
        if run.startswith('replay/'):assert z['mode']=='all',run
    for k in ('README.md','docs/原算法漏洞与改进记录.md','docs/论文可用结论与尚缺证据.md','viewer/catalog.json','viewer/pair.html','index.html'):
        assert Path(k).is_file(),k
def main():
    os.chdir(root)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['scan','audit','seal','verify','deep','inventory'])
    ap.add_argument('keys',nargs='*',help='only for incremental audit')
    ap.add_argument('--public-only',action='store_true')
    a=ap.parse_args()
    if a.keys and a.mode!='audit':ap.error('only audit accepts keys')
    m=a.mode;strict=m not in ('scan','audit')
    if m in ('verify','deep'):verify_hashes(PUBLIC)
    if m=='deep':verify_hashes(RAW)
    R=lock_check()
    V=scenes(R,strict,m in ('audit','inventory','deep'))
    rec=metadata(R,V,strict)
    effects(rec)
    if m in ('audit','deep'):
        assert not set(a.keys)-rec.keys()
        stream_batches(rec,m,a.keys)
    if m=='inventory':
        from metrics import save_csv
        save_csv('analysis/release/batches.csv',rec.values())
        save_csv('analysis/release/sets.csv',[dict(partition=k,seeds=len(rows),variants=sum(x['n'] for x in rows),
                 first=rows[0]['id'],last=rows[-1]['id'],hash=digest(Path('data/scenes',k,'worlds.json'))) for k,rows in sorted(V.items())])
    elif strict:
        publication()
        assert [{k:str(v) for k,v in r.items()} for r in rec.values()]==list(get_csv('analysis/release/batches.csv'))
        if m=='seal':
            if not a.public_only:seal(RAW,walk(True))
            assert RAW.is_file()
            import itertools
            seal(PUBLIC,itertools.chain([RAW],walk(False)))
    print(stamp(),'PASS',m,flush=True)
if __name__=='__main__':main()

