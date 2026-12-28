#!/usr/bin/python3
"""Post-hoc, same-stream decomposition. No use in forward selection."""
from run import *
import itertools,math,numpy as np
def first(a,b,field):
    for i,(u,v) in enumerate(itertools.zip_longest(a['steps'],b['steps'])):
        if not u or not v or field(u)!=field(v):return i
    return -1
def metrics(row,old):
    y=dict(row['setup'])
    z=row['runs']
    z=dict(z,O=old[1])
    def actions(p):
        return [u['command'] for u in p.get('execution',[])]
    for key,r in z.items():
        s=r['summary'];p=r['steps'][0]
        y.update({key+'_'+k:v for k,v in dict(success=s['success'],risk=int(s['status'] in ('contact','uncertified')),
                  status=s['status'],frames=s['frames'],y=s['y'],q=s['q_motion'],stream=r['stream'],seen=p['seen'],
                  slot=p['plan'].get('extra',{}).get('slot',-1),via=sum(int(q.get('plan',{}).get('bridges',0)>0) for q in r['steps'])).items()})
        if key in 'ABCD':
            check=row['guard'][key]
            y[key+'_edges']=check['steps'];y[key+'_unproved']=check['unproved']
    for x,b in ['AB','AC','AD','BD','CD','DO']:
        a,c=z[x],z[b];name=x+b
        y[name+'_move']=first(a,c,actions)
        y[name+'_state']=first(a,c,lambda w:w['state'])
        y[name+'_slot']=first(a,c,lambda w:w.get('plan',{}).get('extra',{}).get('slot'))
        y[name+'_seen']=first(a,c,lambda w:(w['seen'],w['points'],w['observation']))
    for before,after in ['AB','CD']:
        y[before+after+'_stop']=row[(before+after).lower()]
        if y[before+'_success']<y[after+'_success']:
            assert 'uncertified' in [y[before+'_status'],y[after+'_status']],y
    return y
def counts(rows,tag,width):
    n=len(rows)
    v=dict(tag=tag,width=width,n=n,mothers=len({x['id'] for x in rows}))
    for k in 'ABCDO':
        for metric in ['success','risk']+(['unproved','edges'] if k!='O' else []):
            v[k+'_'+metric]=sum(x[k+'_'+metric] for x in rows)
    for p in ['AB','AC','AD','BD','CD','DO']:
        for f in ['move','state','slot','seen']:
            a=[x[p+'_'+f] for x in rows if x[p+'_'+f]!=-1]
            v[p+'_'+f]=len(a)
            v[p+'_initial_'+f]=sum(t==0 for t in a)
            v[p+'_median_'+f]=float(np.median(a)) if a else ''
    return v
def contrasts(rows,tag,width,W):
    G=len(rows)//200
    assert (G==1 and width in widths) or (G==4 and width=='all')
    assert [u['id'] for u in rows]==[name for name in list(groups())[:-1] for _ in range(G)]
    # +/- indicate left score minus right score, not a preference ordering
    for field in ['success','risk']:
        X={k:np.array([u[k+'_'+field] for u in rows],float) for k in 'ABCDO'}
        for a,b in ['DA','BA','DB','CA','DC','DO','OA']:
            d=X[a]-X[b]
            q=d.reshape(200,G).mean(axis=1)
            ci=np.percentile(W@q/200,[2.5,97.5])
            yield dict(tag=tag,width=width,field=field,pair=a+b,groups=200,n=G*200,
                       plus=int((d>0).sum()),minus=int((d<0).sum()),mean=d.mean(),lo=ci[0],hi=ci[1])
        assert np.array_equal(X['D']-X['A'],(X['B']-X['A'])+(X['D']-X['B']))
def main():
    seal,settings,source=fixed_sources()
    index=read(here/'index.json')
    assert [x['name'] for x in index]==list(groups())
    values=[];special=[]
    for i,p in enumerate(index):
        name=p['name']
        q,raw=pointer(name,seal);assert q==p
        ins=list(context(name,*source));assert len(raw)==len(ins)
        for row,(meta,pair,ctrl) in zip(raw,ins):
            consistent(row,meta,ctrl,settings[meta['tag']])
            t=metrics(row,ctrl);t.update(src=p['file'],sha=p['sha'])
            if name=='pair':special.append(t)
            else:values.append(t)
        if (i+1)%40==0:print(stamp(),'analysis',i+1,flush=True)
    assert len(values)==4000 and len(special)==4
    assert len({(v['id'],v['width'],v['tag']) for v in values})==4000
    save_csv(out/'cases.csv.gz',values);save_csv(out/'pair.csv',special)
    W=np.random.RandomState(620337).multinomial(200,np.full(200,.005),20000).astype(float)
    totals=[];delta=[]
    for k in rules:
        for w in ['all']+widths:
            part=[r for r in values if r['tag']==k and w in ('all',r['width'])]
            totals.append(counts(part,k,w));delta.extend(contrasts(part,k,w,W))
    save_csv(out/'totals.csv',totals);save_csv(out/'effect.csv',delta)
    assert len(delta)==350
    dump(out/'sources.json',dict(lock=seal,index=digest(here/'index.json'),n=16016,
          files={k:digest(out/k) for k in ['totals.csv','effect.csv','pair.csv','cases.csv.gz']}))
    print('PASS',stamp(),len(values),'main quartets',len(special),'diagnostic quartets')
if __name__=='__main__':
    os.chdir(root);main()

