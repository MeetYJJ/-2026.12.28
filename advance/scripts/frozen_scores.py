#!/usr/bin/python3
"""Read-only score decomposition, conditional on the *same* frozen P0 bank.
Counterfactual ranking keeps the already evaluated local paths fixed."""
from metrics import *
import numpy as np
from scipy.stats import rankdata
folder=Path('analysis/fixed_pool')
functions=['S','noOverlap','endNoF','endNoG','endNoCost','G','F','best']
def estimates():
    p=read('baseline/config/p0.json')['policy'];w1,w2,w3,w4=p['w']
    h=read('config/arm.json')['sensor']['voxel'];n=12500
    coeff=w1*n*h**3/p['gain_volume']
    fixed(folder/'geometry.json',encode(dict(volume=p['gain_volume'],size=h,den=n,
               w=p['w'],outside=w1*h**3/p['gain_volume'],roi=w1*h**3/p['gain_volume']+w2/n,
               implicit=coeff,direct=w2,total=coeff+w2))+b'\n')
    index=[x for x in read('data/pose_frames/index.json') if x['mode']=='count']
    assert len(index)==512
    choices=[];byScene=collections.defaultdict(dict);correlation=[];trial=[];counts=[]
    for j,x in enumerate(index):
        assert digest(x['file'])==x['hash']
        raw=read(x['file'])['output'];m=raw['methods']['P0']
        assert raw['nroi']==n
        k0=m['plan']['chosen']
        refs=m.get('references',[])
        assert len(refs)<=8
        meta=dict(id=x['id'],slot=x['slot'],tick=x['tick'],initial=raw['seen'],file=x['file'],hash=x['hash'])
        key=x['id']+'_'+x['slot']
        endpoints=m.get('options',[])
        matrix=[]
        for i,o in enumerate(endpoints):
            c=o['check'];t=o['values'];g,f,a,b,s=(t[k] for k in ['G','F','P','Q','S'])
            assert abs(s-w1*g-w2*f+w3*a+w4*b)<1.e-9 and abs(s-o['score'])<1.e-9
            out=w1*g-coeff*f
            assert out>=-1.e-9
            z=dict(index=i,order=o['order'],path=c['path'],status=c['status'],risk=c['risk'],actual=c['gain'],
                   total=c['new'],roi=f*n,elsewhere=out*p['gain_volume']/(w1*h**3),
                   S=s,noOverlap=s-coeff*f,endNoF=s-w2*f,endNoG=s-w1*g,endNoCost=w1*g+w2*f,
                   G=g,F=f,P=a,Q=b,best=c['gain'])
            matrix.append(z)
        path0=[z for z in matrix if z['path']]
        for tag in functions:
            top=max(path0,key=lambda z:z[tag],default={})
            k=top.get('index',-1)
            if tag=='S':assert k==k0
            d=dict(meta,method=tag,picked=k,order=top.get('order',-1),status=top.get('status','none'),
                   changed=int(k0!=k),arrived=int(top.get('status')=='arrived'),
                   useful=int(top.get('actual',0)>0),gain=top.get('actual',0),total=top.get('total',0),risk=top.get('risk',0),
                   pred_roi=top.get('roi',''),pred_elsewhere=top.get('elsewhere',''))
            choices.append(d);byScene[key][tag]=d
        for name,collection in [('paths',path0),('arrivals',[v for v in path0 if v['status']=='arrived'])]:
            def rho(k,l):
                if len(set(q[k] for q in collection))<2 or len(set(q[l] for q in collection))<2:return ''
                a=rankdata([q[k] for q in collection]);b=rankdata([q[l] for q in collection])
                return float(np.corrcoef(a,b)[0,1])
            stat=dict(meta,condition=name,n=len(collection))
            for k,l in [('S','actual'),('G','actual'),('F','actual'),('G','F'),('G','total'),('elsewhere','actual'),('noOverlap','actual')]:
                stat[k+'_'+l]=rho(k,l)
            correlation.append(stat)
        for i,v in enumerate(m.get('trials',[])):
            # Reconstruct the relative pose-error trend and the effect of
            # the added carriage, conditional only on online selection.
            if v['ref']<0:continue
            p0=np.array(refs[v['ref']]['p'])
            current=np.array(raw['state']['cam']['p'])
            after=float(np.linalg.norm(p0-current-np.array([0,v['ds'],0])))
            keep=v['accepted']>=0;win=keep and v['accepted']==k0
            norm=float(np.linalg.norm(v['guide']));jump=v['a']*norm;eps=float(np.linalg.norm(v['eps']))
            trial.append(dict(meta,i=i,ref=v['ref'],sigma_min=raw['sigma'][-1],sigma_max=raw['sigma'][0],
                 guided=norm,alpha=v['a'],jump=jump,eps=eps,dominant=int(eps>jump),
                 tiny=int(jump<.01),was=v['old_error'],after_slide=after,now=v['err_mm'],
                 closer=int(v['err_mm']<v['old_error']),beat_slide=int(v['err_mm']<after),
                 turn=v['err_full'],axis=v['err_axis'],excess=v['stretch'],linear=v['linear_error'],
                 accepted=int(keep),selected=int(win),why=v['why']))
        if j%64==63:print(stamp(),j+1,'banks',len(trial),'proposals',flush=True)
    save_csv(folder/'choices.csv.gz',choices);save_csv(folder/'correlations.csv.gz',correlation)
    save_csv(folder/'trials.csv.gz',trial);summary=[];changes=[]
    for slot in ['all','entry','first','middle','limit']:
        def use(r):return slot=='all' or r['slot']==slot
        for pop in ('proposed','accepted','selected'):
            R=[z for z in trial if use(z) and (pop=='proposed' or z[pop])]
            cols='sigma_min guided alpha jump eps dominant tiny was after_slide now closer beat_slide turn axis excess linear'.split()
            t=dict(slot=slot,population=pop,n=len(R))
            for k in cols:
                a=np.array([v[k] for v in R]);t[k]=np.mean(a) if len(a) else ''
                t[k+'_median']=np.median(a) if len(a) else ''
                t[k+'_p95']=np.percentile(a,95) if len(a) else ''
            summary.append(t)
        for a in ['paths','arrivals']:
            z=[k for k in correlation if use(k) and k['condition']==a]
            r=dict(slot=slot,condition=a,banks=len(z))
            for k in ('S_actual','G_actual','F_actual','G_F','G_total','elsewhere_actual','noOverlap_actual'):
                v=[s[k] for s in z if s[k]!='']
                r[k]=np.mean(v) if v else '';r[k+'_n']=len(v);r[k+'_median']=np.median(v) if v else ''
            counts.append(r)
        fields='changed arrived useful gain total risk'.split()
        weights=np.random.RandomState(73091)
        W=np.hstack([weights.multinomial(64,[1/64]*64,20000) for _ in range(2)])/128
        def mat(k):
            a=[r for r in choices if use(r) and r['method']==k]
            a.sort(key=lambda z:(z['id'],z['slot']))
            assert len(a)==(512 if slot=='all' else 128)
            return np.array([[r[k] for k in fields] for r in a]).reshape(128,-1,len(fields))
        ref=mat('S')
        for tag in functions:
            x=mat(tag);d=x-ref
            lo,hi=np.percentile(W@d.mean(axis=1),[2.5,97.5],axis=0)
            r=dict(slot=slot,method=tag,states=len(x)*x.shape[1],mothers=128)
            for i,k in enumerate(fields):
                r[k]=x[:,:,i].mean();r[k+'_d']=d[:,:,i].mean();r[k+'_lo']=lo[i];r[k+'_hi']=hi[i]
            changes.append(r)
    save_csv(folder/'effects.csv',changes);save_csv(folder/'linearity.csv',summary);save_csv(folder/'rho.csv',counts)
    examples=[]
    for k,m in byScene.items():
        a,b=m['G'],m['F']
        if not (a['arrived'] and b['arrived']):continue
        if a['total']>b['total'] and a['gain']<b['gain']:
            examples.append(dict(scene=k,file=a['file'],sha=a['hash'],G=a['picked'],F=b['picked'],
                total_G=a['total'],total_F=b['total'],ROI_G=a['gain'],ROI_F=b['gain'],
                difference=b['gain']-a['gain'],pred_G_view_G=a['pred_elsewhere']+a['pred_roi'],
                pred_G_view_F=b['pred_elsewhere']+b['pred_roi'],pred_F_view_G=a['pred_roi'],pred_F_view_F=b['pred_roi']))
    examples.sort(key=lambda v:(-v['difference'],v['scene']))
    save_csv(folder/'conflicts.csv',examples)
    print('PASS decomposed',len(choices),'choices. Observed map/ROI conflicts',len(examples),flush=True)
if __name__=='__main__':os.chdir(root);estimates()

