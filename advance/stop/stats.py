#!/usr/bin/python3
"""Independent paired inference with a one-sided cost on losses of success."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inference import *
from tests import prefix
from scipy.stats import beta
reference={'Cover':'R2','MaxRay':'R2','Late':'R2','CoverFixed':'R2','RayFixed':'R2',
           'CoverR4':'R4','CoverTBSc':'TBSc','CoverContour':'Contour',
           'ArcCover':'ArcR2','ArcMaxRay':'ArcR2'}
def check_prefixes(name):
    cfg,index=check_all(name)
    checked(name)
    labels=sorted(set(cfg['methods'])&set(reference))
    base=Path('analysis')/name
    records={(x['set'],x['id'],x['tag']):x for x in index}
    target=Path('data/stop_prefixes')/name
    out=[];clock=time.monotonic()
    code=[digest(t) for t in ['stop/stats.py','stop/tests.py']]
    for key,x in cases(cfg):
        ident=x['id'];files={}
        for tag in cfg['methods']:
            q=records[key,ident,tag];files[tag]=q['file']
            assert digest(files[tag])==q['hash']
        loc=target/(ident+'.json.gz')
        lock=sha(encode([code,x,[records[key,ident,t] for t in sorted(files)]]))
        if loc.exists():
            r=read(loc);assert lock==r['lock'] and r['hash']==sha(encode(r['data']))
            rows=r['data']
        else:
            rows=[];all0={tag:read(p) for tag,p in files.items()}
            for tag in labels:
                ref=reference[tag];r=all0[ref];v=all0[tag]
                params=cfg['methods'][tag]
                assert cfg['methods'][ref]=={k:p for k,p in params.items() if k not in ('rule','tolerance')}
                for idx,(u,o) in enumerate(zip(r,v)):
                    assert u['stream']==o['stream']
                    k=prefix(u,o,deep=False)
                    s=primary(o);a=primary(u)
                    assert s['success']<=a['success'] and s['risk']<=a['risk']
                    terms=[z['plan']['extra'] for z in o['steps'] if 'plan' in z]
                    c=sum(t['gate_ms'] for t in terms)
                    assert 0<=c<=s['decision_ms']+1.e-6
                    stage=len(o['steps'])-1
                    late=int(bool(k) and o['steps'][-1]['state']['feed']+(25-stage)*22<340.)
                    outer=terms[-1] if k else {}
                    if k:assert k==params['rule'] and (k!='late' or late)
                    rows.append(dict(run=name,id=ident,idx=idx,family=ident.split('_')[0],tag=tag,ref=ref,
                        steps=len(terms),gate_ms=c,decision_ms=s['decision_ms'],cost_diff=s['online_ms']-a['online_ms'],
                        tests=sum(t['tests'] for t in terms),status=s['status'],original=a['status'],stop=int(bool(k)),
                        reason=k or '',tick=stage if k else -1,late=late,
                        lost=a['success']-s['success'],avoided=a['risk']-s['risk'],remaining=s['risk'],
                        unused=int(bool(k) and not a['risk'] and not a['success']),
                        y=s['y'],depth=outer.get('depth',''),margin=outer.get('margin',''),radius=outer.get('radius',''),
                        delta=outer.get('delta',''),file=files[tag],before=files[ref],sha=records[key,ident,tag]['hash']))
            dump(loc,dict(lock=lock,data=rows,hash=sha(encode(rows))))
        out+=rows
        if time.monotonic()-clock>60:
            print(stamp(),name,len(out),'prefix pairs',flush=True);clock=time.monotonic()
    save_csv(base/'prefixes.csv.gz',out)
    sums=[]
    for tag in labels:
        for t in ['all']+sorted(set(x['family'] for x in out)):
            r=[x for x in out if x['tag']==tag and (t=='all' or x['family']==t)]
            f=dict(family=t,tag=tag,base=reference[tag],n=len(r))
            for k in ['steps','gate_ms','tests','decision_ms','cost_diff','stop','late','lost','avoided','remaining','unused']:f[k]=sum(x[k] for x in r)
            assert f['lost']+f['avoided']+f['unused']==f['stop']
            f['per_call_ms']=f['gate_ms']/f['steps'];f['per_episode_change_ms']=f['cost_diff']/len(r)
            f['early_risk']=sum(x['avoided'] and not x['late'] for x in r)
            sums.append(f)
    save_csv(base/'truncations.csv',sums)
    print('PASS',stamp(),name,len(out),'aligned prefix trajectories',flush=True)
def contrasts(z,mask,primary=False,**parts):
    sz,mother,blocks=z.cluster(mask);G,L=blocks.shape
    W=boot_weights(sz)
    tasks={**reference}
    pairs=[(t,r) for t,r in tasks.items() if t in z.tags]+[('Cover','MaxRay')]
    if primary:assert G==400 and L==16
    group=[('Cover','R2'),('MaxRay','R2'),('Cover','MaxRay')]
    a=z.val('risk')[:,blocks].sum(axis=2).T
    ds=z.val('success')[:,blocks]
    pr=permutations(np.stack([a[:,z.tags.index(t)]-a[:,z.tags.index(r)] for t,r in pairs],axis=1))
    adjusted=holm({key:float(p) for key,p in zip(pairs,pr) if key in group}) if primary else {}
    rows={}
    for ref in set(r for t,r in pairs):
        for x in z.effects(ref,mask,**parts):
            if (x['other'],ref) in pairs:
                # effects() returns ref - other; reverse into treated - untreated.
                a0=x.copy();a0['ref'],a0['other']=x['other'],x['ref']
                for q in secondary:
                    a0[q+'_ref']=x[q+'_other'];a0[q+'_other']=x[q+'_ref']
                    a0[q+'_d']=-x[q+'_d']
                    a0[q+'_hi']=-x[q+'_lo'];a0[q+'_lo']=-x[q+'_hi']
                for q in ('success','risk'):
                    a0[q+'_plus']=x[q+'_minus'];a0[q+'_minus']=x[q+'_plus']
                    a0[q+'_plusgroups']=int((z.val(q)[z.tags.index(x['other']),blocks]>z.val(q)[z.tags.index(ref),blocks]).any(axis=1).sum())
                for key in ['risk_boot_U95','zero_floor','risk_upper95']:del a0[key]
                rows[x['other'],ref]=a0
    for pair,p in zip(pairs,pr):
        h,t=pair;x=rows[pair]
        d=ds[z.tags.index(t)]-ds[z.tags.index(h)]
        count=int((d>0).any(axis=1).sum())
        loss=d.mean(axis=1)
        tail=float(np.percentile(W@loss,95))
        zero=(1.-.05**(1./G)) if count==0 else 0.
        ub=max(tail,zero) if count==0 else tail
        x.update(lost_groups=count,loss=float(loss.mean()),loss_boot_U95=tail,zero_floor=zero,loss_U95=ub,
                 any_loss_group_U95=1. if count==G else float(beta.ppf(.95,count+1,G-count)),
                 p_sign=float(p),p_holm=adjusted.get(pair,''),confirmatory=int(pair in adjusted))
        if pair in adjusted:
            x['passes']=int(100*(x['risk_plus']-x['risk_minus'])<=-G*L and x['risk_hi']<0 and
                            x['p_holm']<.05 and ub<=.01+1e-12)
        yield x
def analyze(name):
    for n in (name,name+'_arc'):check_prefixes(n)
    zz=Paired([name,name+'_arc'])
    folder=Path('analysis/results')/name
    zz.details(folder,cells=name!='stop_out')
    flat=np.ones(zz.N,dtype=bool)
    save_csv(folder/'effects.csv',contrasts(zz,flat,name=='stop_test',family='all'))
    if len(zz.families)>1:
        save_csv(folder/'by_family.csv',(r for t in zz.families for r in contrasts(zz,zz.types==t,family=t)))
    save_csv(folder/'paired.csv.gz',(x for ref in ['R2','R4','TBSc','Contour','ArcR2','MaxRay']
        for x in zz.traces(ref) if reference.get(x['other'])==ref or (ref=='MaxRay' and x['other']=='Cover')))
    if name=='stop_test':
        flags=np.array([family(s,i)['scenes'][j]['barrier']['blocked'] for s,f,i,j,*_ in zz.keys],dtype=bool)
        assert zz.val('success')[:,flags].sum()==0
        save_csv(folder/'by_proof.csv',(x for flag in (0,1) for x in zz.summary(flags==flag,blocked=flag)))
    dump(folder/'sources.json',{n:checked(n) for n in (name,name+'_arc')})
    print('PASS',stamp(),name,len(zz.tags),'paired rules',zz.N,flush=True)
if __name__=='__main__':
    os.chdir(root)
    for n in sys.argv[1:]:analyze(n)

