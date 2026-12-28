#!/usr/bin/python3
"""Four fixed-pose observation comparisons, one paired mother per checkpoint."""
from pathlib import Path
import sys,os,math,collections,statistics,time,fcntl
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'hull'))
from worlds import *
from inference import checked
from check import shadow
import numpy as np
os.chdir(root)
base=Path('audit/paired_support')
exe=base/'compare';out=Path('analysis/support_add')
arms='Cycle Even Fixed Hull Rim'.split()
cmds='raw1 raw3 all1 all3 common'.split()
def request_paths(sim,a,b,paths,simple=False):
    assert a==b[:len(a)]
    r=sim(dict(first=dict(geom=a),second=dict(geom=b),paths=paths,simple=simple))
    assert len(r['rows'])==len(paths)
    return r['rows']
def extract(s):
    rows=[];count=[]
    for st in s['steps']:
        a=st['state'];u=st.get('plan',{}).get('extra') or {}
        if a['feed']>0 or 'predicted' not in u:break
        assert not st.get('masked',False)
        rows.append(dict(q=a['q'],eye=a['cam']['p']))
        count.append(u['crossed'])
        if 'gate_ok' in u:return dict(views=rows,counts=count,slack=u['surplus'],d=u['certified_d'],positive=int(u['gate_ok']),success=s['summary']['success'])
    return dict(views=rows,counts=count,success=s['summary']['success'])
def solve(sim,name,ident,tags=arms,widths=(0,1,2),simple=False):
    table=[];cross=[]
    g=family(name,ident)['scenes']
    raw={}
    for t in tags:
        f=path(name,name,ident,t)
        assert digest(f)==read(f.with_suffix('.ok'))['hash']
        raw[t]=read(f)
    for j in widths:
        w1,w3=g[j],g[j+3]
        assert w1['width']==w3['width']==[68,76,92][j]
        entries={(t,u):extract(raw[t][j+idx]) for t in tags for u,idx in [(1,0),(3,3)]}
        unique={encode(x['views']):x['views'] for x in entries.values()}
        rows=request_paths(sim,w1['geom'],w3['geom'],list(unique.values()),simple)
        data=dict(zip(unique,rows));width=w1['width']
        for t in tags:
            a,b=[entries[t,i] for i in (1,3)]
            n,m=map(lambda x:len(x['views']),(a,b))
            diff=next((i for i in range(min(n,m)) if a['views'][i]!=b['views'][i]),min(n,m) if n!=m else -1)
            dist=max(math.sqrt(sum((i-l)**2 for i,l in zip(v['eye'],w['eye']))) for v,w in zip(a['views'],b['views']))
            key=dict(id=ident,width=width,tag=t)
            z=dict(**key,first=diff,max_shift=dist,same=int(diff<0),ticks1=n,ticks3=m,
                   y1=a['success'],y3=b['success'],complete=int('positive' in a and 'positive' in b))
            for i,x in [(1,a),(3,b)]:
                r=data[encode(x['views'])]
                assert r['ticks']==len(x['views']) and r['count'+str(i)]==x['counts']
                assert r['valid3']-r['valid1']==r['extra']-r['lost']
                k=r['raw'+str(i)]
                if 'positive' in x:
                    assert k['positive']==x['positive'] and abs(k['slack']-x['slack'])<1.e-7
                    assert all(abs(v-w)<1.e-7 for v,w in zip(k['d'],x['d']))
                assert r['common']['slack']<=r['all1']['slack']+1.e-8
                if r['all3']['slack']>r['all1']['slack']+1.e-8:assert r['usable']>0
                info=dict(**key,source=i)
                for name0 in 'pixels valid1 valid3 extra usable lost nearer first_extra first_nearer highest'.split():
                    info[name0]=r[name0]
                for mode in 'raw_shift exact_shift compression1 compression3'.split():
                    for c,v in r[mode].items():info[mode+'_'+c]=v
                for h in cmds:
                    v=r[h];w=w1 if h.endswith('1') else w3
                    info[h+'_slack']=v['slack']
                    info[h+'_x'],info[h+'_z']=v['d']
                    assert abs(min(v['depth'])-v['slack'])<1.e-7
                    assert v['positive']==int(v['slack']>1.e-6)
                    if v['positive']:assert shadow(w,np.asarray(v['d']))>0
                    for l,value in enumerate(v['depth']):info[h+'_depth'+str(l)]=value
                    info[h]=v['positive'];z[h+str(i)]=v['positive']
                cross.append(info)
            for mode in ['raw','all']:
                aa,ab,ba,bb=[z[mode+c] for c in ('11','13','31','33')]
                z[mode+'_e']=(ba-aa+bb-ab)/2
                z[mode+'_t']=(ab-aa+bb-ba)/2
                z[mode+'_i']=bb+aa-ab-ba
                assert z[mode+'_e']+z[mode+'_t']==bb-aa
                if diff<0:assert aa==ab and ba==bb
                assert aa<=z['all11'] and bb<=z['all33']
            table.append(z)
    return table,cross
def unit():
    verify_lock('support-add-plan')
    with Pipe(exe) as s:
        pose=dict(q=[0.]*10,eye=[0.,0.,0.])
        for clear in [False,True]:
            a=[] if clear else [box([0,90,0],[250,1,250],'back')]
            b=a+[box([0,26,0],[240,1,240],'leaf')]
            q=request_paths(s,a,b,[[pose]],True)[0]
            assert q['pixels']==3072
            if clear:
                assert q['usable']==q['extra']==3072 and q['nearer']==0
            else:
                assert q['usable']==0 and q['nearer']==3072 and q['lost']==0
            p=request_paths(s,b,b,[[pose]],True)[0]
            assert p['raw1']==p['raw3'] and p['all1']==p['all3']==p['common']
        r,c=solve(s,'curve_hull_val','hull_982200',arms,[0],True)
        assert all(x['complete'] and x['ticks1']==x['ticks3']==9 for x in r)
        save_csv(out/'check_pairs.csv',r);save_csv(out/'check_exposures.csv',c)
    print('PASS',stamp(),'missing and shared pixels, identical geometry, exact brute-force arrays,',len(c),'paths x 2 worlds',flush=True)
def freeze():
    verify_lock('support-add-plan')
    assert 'PASS' in Path('logs/support-add-check.txt').read_text().splitlines()[-1]
    locks('support-add',[base/k for k in ['build.sh','compare.cpp','compare','run.py','stats.py']]+[
        'manifests/support-add-plan.lock','manifests/hull-choice.lock','archive/CUR01/code.lock','archive/HG02/code.lock',
        'archive/F01/code.lock','hull/check.py','config/arm.json','logs/support-add-check.txt','data/curve_hull_test/index.json'])
    print('PASS',stamp(),digest('manifests/support-add.lock'))
def run():
    verify_lock('support-add')
    name='curve_hull_test'
    assert checked(name)['n']==57600
    cfg,index=check_all(name)
    h=digest('manifests/support-add.lock')
    folder=Path('review/support_add')/h;folder.mkdir(exist_ok=True,parents=True)
    lock=(folder/'work.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    shards=collections.defaultdict(dict)
    for i in index:
        if i['tag'] in arms:
            assert digest(i['file'])==i['hash']
            shards[i['id']][i['tag']]=i
    allr=[];allc=[];clock=time.monotonic()
    assert len(shards)==320
    with Pipe(exe) as sim:
        for j,(ident,files) in enumerate(sorted(shards.items()),1):
            assert set(arms)==set(files)
            proof=sha(encode([h,files,digest(fpath(name,ident))]))
            part=folder/(ident+'.json.gz')
            if part.exists():
                data=read(part);assert data['input']==proof and sha(encode(data['records']))==data['hash']
                rows,checks=data['records']
            else:
                rows,checks=solve(sim,name,ident)
                dump(part,dict(input=proof,hash=sha(encode([rows,checks])),records=[rows,checks]))
            assert len(rows)==15 and len(checks)==30
            allr.extend(rows);allc.extend(checks)
            if j in (1,2) or time.monotonic()-clock>45:
                print(stamp(),j,'/ 320',len(allr),'pairs',flush=True);clock=time.monotonic()
    save_csv(out/'pairs.csv.gz',allr);save_csv(out/'exposures.csv.gz',allc)
    dump(out/'run.json',dict(input=h,files={k:digest(out/k) for k in ('pairs.csv.gz','exposures.csv.gz')},
          n=len(allr),complete=sum(x['complete'] for x in allr)))
    print('PASS',stamp(),len(allr),'pairs',len(allc),'recorded view sequences',flush=True)
if __name__=='__main__':
    {'unit':unit,'freeze':freeze,'run':run}[sys.argv[1]]()

