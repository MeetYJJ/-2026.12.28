#!/usr/bin/python3
"""Locked paired inferences. All probabilities/differences in unit fractions."""
from formal import *
import numpy as np
B=20000
P=100000
BOOT=733108
SIGN=941703
criteria=dict(min_gain=.03,alpha=.05,max_risk=.01)
fields='success risk contact safe y max_y seen0 gain first_seen first_roi actions looks half feed q_motion sum_abs_spool max_deg max_spool attempts valid paths fallback frames decisions decision_ms fusion_ms online_ms sensor_ms monitor_ms episode_ms no_roi idle direct_bad used_bridge act_gain gain_per_s lp_calls lp_fail'.split()
secondary='success risk safe y gain first_seen actions looks q_motion sum_abs_spool online_ms decision_ms'.split()
def checked(name):
    folder=Path('analysis')/name
    st=read(folder/'summary.lock.json')
    assert st['index']==digest(Path('data')/name/'index.json')
    assert st['overall']==digest(folder/'overall.csv')
    assert st['episodes']==digest(rows_file(name))
    return st
def holm(pvalues):
    order=sorted(pvalues,key=pvalues.get)
    largest=0.;out={}
    for i,name in enumerate(order):
        largest=max(largest,min(1.,(len(order)-i)*pvalues[name]));out[name]=largest
    return out
def permutations(counts):
    # counts[cluster,comparison] are integer discordance totals.
    assert counts.ndim==2 and np.array_equal(counts,np.rint(counts))
    x=counts.astype(np.float64)
    threshold=np.abs(x.sum(axis=0));k=np.zeros(x.shape[1])
    rng=np.random.RandomState(SIGN)
    for start in range(0,P,1000):
        signs=2.*rng.randint(2,size=(min(P-start,1000),len(x)),dtype=np.int8)-1
        k+=(np.abs(signs@x)>=threshold).sum(axis=0)
    return (1+k)/(P+1)
@functools.lru_cache(maxsize=5)
def boot_weights(sizes):
    rng=np.random.RandomState(BOOT)
    return np.ascontiguousarray(np.hstack([rng.multinomial(n,np.full(n,1./n),B)/(n*len(sizes)) for n in sizes]))
class Paired:
    """Store a compact complete balanced array. Fail on any unmatched stream or missing cell."""
    def __init__(self,runs):
        self.metrics={};self.files={};self.prefix={}
        master=None
        for run in runs:
            st=checked(run)
            current=None;ids=[];paths=[];values=[];total=0
            def conclude():
                nonlocal master
                if current is None:return
                if master is None:master=ids
                assert current not in self.metrics and ids==master
                self.metrics[current]=np.asarray(values,dtype=float)
                self.files[current]=paths;self.prefix[current]=run
            for r in get_csv(rows_file(run)):
                if current!=r['tag']:
                    conclude()
                    current=r['tag'];ids=[];paths=[];values=[]
                ids.append((r['set'],r['type'],r['id'],int(r['idx']),r['stream'],int(r['n']),float(r['width'])))
                paths.append((r['file'],r['file_sha']))
                values.append([float(r[k]) for k in fields])
                total+=1
            conclude()
            assert total==st['n']
        self.keys=master;self.tags=sorted(self.metrics)
        self.x=np.stack([self.metrics[k] for k in self.tags])
        self.metrics.clear()
        assert np.all(np.isfinite(self.x))
        self.N=len(master)
        assert len({(s,i,j) for s,t,i,j,*_ in master})==self.N
        self.types=np.array([t for s,t,*_ in master])
        self.mom=np.array([i for s,t,i,*_ in master])
        self.width=np.array([k[6] for k in master]);self.count=np.array([k[5] for k in master])
        self.families=sorted(set(self.types))
    def val(self,name,mask=None):
        a=self.x[:,:,fields.index(name)]
        return a if mask is None else a[:,mask]
    def summary(self,mask,**parts):
        x=self.x[:,mask,:]
        assert x.shape[1]>0
        means=x.mean(axis=1)
        for i,tag in enumerate(self.tags):
            r=dict(tag=tag,**parts,episodes=x.shape[1],groups=len(set(self.mom[mask])))
            r.update(dict(zip(fields,means[i])))
            for k in ['success','risk','contact','first_seen','lp_calls','lp_fail']:
                r[k+'_n']=int(x[i,:,fields.index(k)].sum())
            r['time_mean_decision']=r['decision_ms']/max(1e-12,r['decisions'])
            r['time_mean_fusion']=r['fusion_ms']/max(1e-12,r['frames'])
            r['time_mean_online_frame']=r['online_ms']/max(1e-12,r['frames'])
            k=x[i,:,fields.index('first_roi')]
            r['mean_first_if_seen']=float(k[k>=0].mean()) if (k>=0).any() else ''
            for k in ['max_deg','max_spool']:
                r['peak_'+k]=x[i,:,fields.index(k)].max()
            for f in ['online_ms','decision_ms','gain','y']:
                vals=np.percentile(x[i,:,fields.index(f)],[5,50,95])
                r.update({f+'_p'+str(j):v for j,v in zip([5,50,95],vals)})
            yield r
    def details(self,dest,cells=True):
        flat=np.ones(self.N,dtype=bool)
        save_csv(dest/'all.csv',self.summary(flat))
        save_csv(dest/'group.csv',(x for f in self.families for x in self.summary(self.types==f,family=f)))
        if not cells:return
        def cellsect():
            for f in self.families:
                z=self.types==f
                for w in sorted(set(self.width[z])):
                    for n in sorted(set(self.count[z&(self.width==w)])):
                        yield from self.summary(z&(self.width==w)&(self.count==n),family=f,count=n,width=w)
        def margin():
            for f in self.families:
                z=self.types==f
                for k,x in [('width',self.width),('count',self.count)]:
                    for v in sorted(set(x[z])):
                        yield from self.summary(z&(x==v),family=f,factor=k,value=v)
        save_csv(dest/'cells.csv',cellsect())
        save_csv(dest/'margins.csv',margin())
    def cluster(self,mask):
        # One row per independently generated mother. All variants of a
        # mother move together in every resample and every sign flip.
        ids=[];sizes=[];blocks=[]
        for f in self.families:
            use=mask&(self.types==f)
            if not use.any():continue
            r=sorted(set(self.mom[use]));sizes.append(len(r));ids+=r
            for name in r:blocks.append(np.flatnonzero(use&(self.mom==name)))
        assert len(set(map(len,blocks)))==1
        return tuple(sizes),ids,np.stack(blocks)
    def effects(self,ref,mask,confirm=False,**parts):
        tags=self.tags;idx=tags.index(ref)
        sizes,mothers,blocks=self.cluster(mask)
        assert len(set(sizes))==1
        G,L=blocks.shape
        W=boot_weights(sizes)
        if confirm:
            assert sizes==(200,200) and L==16 and ref==selected()
            assert set(prespecified)<=set(tags)
        stat={}
        for key in secondary:
            a=self.val(key)[:,blocks]
            means=a.mean(axis=2).T
            delta=means[:,idx:idx+1]-means
            ci=np.percentile(W@delta,[2.5,97.5,95.],axis=0)
            stat[key]=(means.mean(axis=0),delta.mean(axis=0),ci)
        X=self.val('success')[:,blocks].sum(axis=2).T
        raw=permutations(X[:,idx:idx+1]-X) if confirm else None
        adj=holm({k:float(raw[tags.index(k)]) for k in prespecified if k!=ref}) if confirm else {}
        for i,k in enumerate(tags):
            if i==idx:continue
            row=dict(**parts,ref=ref,other=k,groups=G,variants=L,episodes=G*L)
            for key in secondary:
                base,d,ci=stat[key]
                row.update({key+'_ref':base[idx],key+'_other':base[i],key+'_d':d[i],key+'_lo':ci[0,i],key+'_hi':ci[1,i]})
            for outcome in ('success','risk'):
                a,z=self.val(outcome)[:,blocks][[idx,i]]
                row[outcome+'_plus']=int((a>z).sum());row[outcome+'_minus']=int((a<z).sum())
                row[outcome+'_plusgroups']=int((a>z).any(axis=1).sum())
                row[outcome+'_both']=int((a*z).sum())
            rawU=stat['risk'][2][2,i]
            zero=(1-.05**(1./G)) if row['risk_plusgroups']==0 else 0.
            risk=max(zero,rawU) if not row['risk_plusgroups'] else rawU
            row.update(risk_boot_U95=rawU,zero_floor=zero,risk_upper95=risk,
                       p_sign=raw[i] if confirm else '',p_holm=adj.get(k,''),
                       confirmatory=int(k in adj),passes='')
            if k in adj:
                row['passes']=int((row['success_plus']-row['success_minus'])*100>=3*G*L and
                                  row['success_lo']>0 and adj[k]<criteria['alpha'] and
                                  risk<=criteria['max_risk']+1e-12)
            yield row
    def traces(self,ref):
        i=self.tags.index(ref);klist=['success','risk','gain','safe','online_ms']
        vals={k:self.val(k) for k in klist}
        for g,(s,f,m,j,rng,n,w) in enumerate(self.keys):
            for t,other in enumerate(self.tags):
                if t==i:continue
                v=dict(ref=ref,other=other,split=s,family=f,id=m,idx=j,count=n,width=w,stream=rng)
                for k,q in vals.items():
                    a,b=q[i,g],q[t,g]
                    v[k+'_a']=a;v[k+'_b']=b;v[k+'_d']=a-b
                (v['path_a'],v['sha_a']),(v['path_b'],v['sha_b'])=self.files[ref][g],self.files[other][g]
                yield v
    def infer(self,dest,ref,confirmation=False,combine=True,cells=True):
        flat=np.ones(self.N,dtype=bool)
        self.details(dest,cells=cells)
        if combine:
            save_csv(dest/'effects.csv',self.effects(ref,flat,confirm=confirmation,family='all'))
        save_csv(dest/'by_family.csv',(x for f in self.families for x in self.effects(ref,self.types==f,family=f)))
        save_csv(dest/'paired.csv.gz',self.traces(ref))
        dump(dest/'trace.json',dict(batches={k:checked(k) for k in sorted(set(self.prefix.values()))},
             n=self.N,groups=len(set(self.mom)),methods=self.tags,ref=ref,B=B,P=P,boot=BOOT,sign=SIGN))
def report(key):
    base=Path('analysis')/'results'/key
    runs=['confirm','comparison'] if key=='main' else [key]
    z=Paired(runs)
    if key=='limiting':
        z.details(base,cells=True);return
    if key=='variation':
        z.infer(base,'R2__base',cells=False)
        flat=np.ones(z.N,dtype=bool)
        out=[]
        for law in ['Contour','TBSc','R2','R4']:
            out.extend(x for x in z.effects(law+'__base',flat,scope=law) if x['other'].startswith(law+'__'))
        save_csv(base/'within.csv',out)
        return
    if key=='barrier':
        flags=np.array([family(s,i)['scenes'][j]['barrier']['blocked'] for s,f,i,j,*_ in z.keys])
        assert z.val('success')[:,flags].sum()==0
        save_csv(base/'feasibility.csv',(x for blocked in (False,True) if (flags==blocked).any() for x in
                 z.summary(flags==blocked,proof='blocked' if blocked else 'undecided')))
    ref='R2' if key=='removal' else selected()
    z.infer(base,ref,confirmation=key in ['main','confirm'],combine=key!='foreign',
            cells=key!='foreign')
    print('PASS effects',key,ref,z.N,len(z.tags))
def test():
    assert holm(dict(a=.01,b=.04,c=.03))==dict(a=.03,c=.06,b=.06)
    weights=boot_weights((3,5))
    assert weights.shape==(B,8) and np.allclose(weights[:,:3].sum(1),.5) and np.allclose(weights.sum(1),1.)
    x=np.array([[0,1,-1,2],[0,1,-1,2],[0,1,-1,2],[0,1,-1,2]])
    z=permutations(x)
    assert z[0]==1 and z[1]==z[2]==z[3] and abs(z[1]-.125)<.006
    p=Paired(['r2dev'])
    parts=list(p.effects('R2',np.ones(p.N,dtype=bool)))[0]
    assert parts['success_hi']==parts['success_lo']==0 and parts['zero_floor']>.05
    assert p.cluster(p.types=='matrix')[2].shape==(24,16)
    p=Paired(['devbase'])
    a=list(p.effects('H0',np.ones(p.N,dtype=bool)))
    x=next(x for x in a if x['other']=='Contour')
    assert x['success_plus']-x['success_minus']==762-694 and abs(x['success_d']-68/768)<1e-10
    assert len(list(p.traces('H0')))==(len(p.tags)-1)*p.N
    print('PASS fixed count, tie, Holm, sign symmetry, paired clusters, zero-event bound, development row trace')
if __name__=='__main__':
    os.chdir(root)
    for k in sys.argv[1:]:
        if k=='test':test()
        else:report(k)

