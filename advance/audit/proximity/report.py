#!/usr/bin/python3
"""Paired first-action versus later-action contrasts, with the whole cohort denominator."""
from run import *
from inference import boot_weights
import argparse
PAIR=['00','10','01','11']
KEYS=['success','risk','gain','q_motion','sum_abs_spool','y']
def signs(lo,hi):
    return 1 if lo>0 else (-1 if hi<0 else 0)
def episode(state,k):
    r=primary(state)
    return {**{name+k:r[name] for name in KEYS},'stop'+k:r['status']}
def one_record(id0,branch,old,new,f):
    j=branch['idx'];tick=branch['tick'];changed=tick>=0
    assert tick==first_change([old,new])
    core=dict(id=id0,idx=j,family=f['type'],width=f['scenes'][j]['width'],n=f['scenes'][j]['n'],
              tick=tick,changed=int(changed),anchor='',complete='',substep='',step0='',step1='',
              nearest0='',nearest1='',link0='',link1='',segment0='',segment1='',measurement0='',measurement1='',
              delta_seen='',delta_cost='',price='',reorders='',x0='',y0='',z0='',x1='',y1='',z1='')
    # Suffix 00,10,01,11 for the policy pair is kept distinct from
    # a single digit identifying a proposed endpoint on the shared prefix.
    for k in 'lower0 upper0 lower1 upper1 truth0 truth1 difflo diffhi delta sign caplo caphi caps caps_shift class'.split():
        core[k]=''
    if changed:
        t0,t1=old['steps'][tick],new['steps'][tick];p,q=t0['plan'],t1['plan']
        info=q['extra'];core['anchor']=int(branch['anchor']);core['complete']=int('endpoints' in branch)
        for k,step in enumerate([t0,t1]):
            if step.get('execution'):
                a=step['execution'][-1]['command']
                core['step'+str(k)]=step['plan']['ds']
                for u,x in zip('xyz',a['tip']):core[u+str(k)]=x
        if all('ds' in step for step in (p,q)):
            core['substep']=('equal' if p['ds']==q['ds'] else ('shorter' if q['ds']<p['ds'] else 'longer'))
        if branch['anchor'] and 'room' in info:
            c,c1=info['room0'],info['room']
            core.update(measurement0=c,measurement1=c1,delta_seen=c1-c,
                    delta_cost=info['cost0']-info['cost'],price=info['score0']-info['base_score'],
                    reorders=int(info['slot']!=info['anchor']))
            for val,k in [(c,'cost0'),(c1,'cost')]:
                assert abs(6*(1-(min(4,max(0,val))/4)**2)-info[k])<1.e-7
        if 'endpoints' in branch:
            a,b=branch['endpoints']
            for k,item in enumerate((a,b)):
                suf=str(k);core['nearest'+suf]=item['object_type'];core['link'+suf]=item['link']
                core['lower'+suf]=item['lb'];core['upper'+suf]=item['ub']
                core['truth'+suf]=.5*(item['lb']+item['ub']);core['segment'+suf]=item['at']
            lo=b['lb']-a['ub'];hi=b['ub']-a['lb']
            lower=min(4,b['lb'])-min(4,a['ub']);upper=min(4,b['ub'])-min(4,a['lb'])
            core.update(difflo=lo,diffhi=hi,delta=(lo+hi)/2,sign=signs(lo,hi),caplo=lower,caphi=upper,
                        caps=signs(lower,upper),caps_shift=(lower+upper)/2)
            if core['delta_seen']!='':
                # 0.02 mm upper rounding error for the clipped measured gap.
                core['class']=signs(core['delta_seen']-.02000001,core['delta_seen']+.02000001)
        arm=branch['branches']
        assert len(arm)==2
        for z,v,h in zip(arm,(new,old),branch['audit']):
            assert not h['unproved'] and untime(z['steps'][tick])==untime(v['steps'][tick])
            assert z['summary']['success']==int(z['summary']['status']=='success')
    else:arm=[old,new]
    for u,v in zip(PAIR,[old,*arm,new]):core.update(episode(v,u))
    for k in KEYS:
        x,y,z,w=[core[k+j] for j in PAIR]
        core['total_'+k]=w-x
        core['intro_'+k]=.5*(y-x+w-z)
        core['after_'+k]=.5*(z-x+w-y)
        core['interaction_'+k]=w-y-z+x
        assert abs(core['intro_'+k]+core['after_'+k]-core['total_'+k])<1.e-9
    return core
def collect(n):
    verify_lock('proximity');verify_lock('area-held')
    cfg,records=check_all(n)
    assert checked(n)['n']==26400
    meta=read(DIR/n/'index.json')
    assert meta['origin']==n and meta['hash']==sha(encode(meta['records']))
    assert len(meta['records'])==400
    lookup={(v['id'],v['tag']):v for v in records}
    rows=[];checks=sumsteps=0;spent=time.monotonic()
    for r,(key,g) in zip(meta['records'],cases(cfg)):
        ident=r['id'];assert ident==g['id'] and key==n and digest(r['file'])==r['hash']
        a=read(r['file']);assert a['meta']==g and a['hash']==sha(encode(a['rows']))
        k=family(n,ident);pair=[lookup[ident,z] for z in ['R2','Area']]
        assert a['index']==pair and all(digest(x['file'])==x['hash'] for x in pair)
        assert a['lock']==sha(encode([g,pair,meta['version']]))
        rr,ar=[read(x['file']) for x in pair]
        for i,b in enumerate(a['rows']):
            assert b['idx']==i;rows.append(one_record(ident,b,rr[i],ar[i],k))
            for step in b.get('audit',[]):checks+=1;sumsteps+=step['steps']
    assert len(rows)==2400 and checks==sum(2*r['changed'] for r in rows)
    print('PASS',stamp(),n,len(rows),'paired',checks,'closed-loop substitutions',sumsteps,'new edges',flush=True)
    return rows
def effects(n,rows):
    tags=['total','intro','after','interaction','first_base','later_given_first','later_base','first_given_later']
    d0=sorted(rows,key=lambda r:(r['family'],r['id'],r['idx']))
    assert sorted(collections.Counter(v['id'] for v in rows).values())==[6]*400
    assert sorted(collections.Counter(v['family'] for v in rows).values())==[1200,1200]
    def run(group,fam):
        out=[]
        for k in KEYS:
            vec=np.array([[z[k+j] for j in PAIR] for z in group],dtype=float)
            x,y,z,w=vec.T
            c=np.array([w-x,.5*(y-x+w-z),.5*(z-x+w-y),w-y-z+x,y-x,w-y,z-x,w-z]).T
            assert np.max(abs(c[:,0]-c[:,1]-c[:,2]))<1.e-8
            mu=vec.mean(axis=0)
            m=c.reshape(-1,6,len(tags)).mean(axis=1)
            dist=boot_weights((200,200) if fam=='all' else (200,))@m
            q=np.percentile(dist,[2.5,97.5],axis=0)
            for i,t in enumerate(tags):
                out.append(dict(family=fam,outcome=k,contrast=t,mothers=len(m),cases=len(vec),
                    y00=mu[0],y10=mu[1],y01=mu[2],y11=mu[3],d=m[:,i].mean(),lo=q[0,i],hi=q[1,i],
                    plus=int(np.count_nonzero(c[:,i]>1.e-9)),minus=int(np.count_nonzero(c[:,i]<-1.e-9))))
        return out
    allr=run(d0,'all')
    u=next(r for r in get_csv('analysis/results/'+n+'/effects.csv') if r['ref']=='Area' and r['other']=='R2')
    for k in ('success','risk'):
        z=next(x for x in allr if x['outcome']==k and x['contrast']=='total')
        for v in ['lo','hi','d']:assert abs(z[v]-float(u[k+'_'+v]))<1.e-10,(z,u[k+'_'+v])
    for f in sorted({r['family'] for r in d0}):allr+=run([z for z in d0 if z['family']==f],f)
    return allr
def showrows(rows):
    def summary(f,key,u):
        def count(val,w=1):return sum(i[val]==w for i in u)
        def value(k,fn=np.mean):
            xs=[i[k] for i in u if i[k]!='']
            return float(fn(xs)) if xs else ''
        t=[q for q in u if q['complete']==1 and q['anchor']==1 and q['delta_seen']!='']
        return dict(family=f,group=key,n=len(u),m=len(t),anchor=count('anchor'),changed=count('changed'),
                    equal=count('substep','equal'),shorter=count('substep','shorter'),longer=count('substep','longer'),
                    increased=count('sign'),decreased=count('sign',-1),overlap=count('sign',0),
                    cap_plus=count('caps'),cap_minus=count('caps',-1),cap_zero=count('caps',0),
                    seen_gain=count('class'),seen_loss=count('class',-1),seen_amb=count('class',0),
                    opposed=sum(i['class']==1 and i['sign']==-1 for i in t),
                    confirmed=sum(i['class']==1 and i['sign']==1 for i in t),
                    pos=count('total_success'),neg=count('total_success',-1),
                    risk_pos=count('total_risk'),risk_neg=count('total_risk',-1),
                    s00=sum(r['success00'] for r in u),s10=sum(r['success10'] for r in u),
                    s01=sum(r['success01'] for r in u),s11=sum(r['success11'] for r in u),
                    r00=sum(r['risk00'] for r in u),r10=sum(r['risk10'] for r in u),
                    r01=sum(r['risk01'] for r in u),r11=sum(r['risk11'] for r in u),
                    median_tick=value('tick',np.median),median_seen=value('delta_seen',np.median),
                    mean_seen=value('delta_seen'),median_true=value('delta',np.median),
                    mean_true=value('delta'),mean_capped=value('caps_shift'),max_change_upper=value('diffhi',max))
    for f in ['all']+sorted(set(t['family'] for t in rows)):
        v=[r for r in rows if f=='all' or r['family']==f]
        yield summary(f,'total',v)
        exchanged=[r for r in v if r['changed']]
        yield summary(f,'changed',exchanged)
        for k,name in [(1,'better'),(-1,'worse'),(0,'ambiguous')]:
            yield summary(f,name,[r for r in exchanged if r['sign']==k])
        yield summary(f,'equal_step',[r for r in exchanged if r['substep']=='equal'])
        yield summary(f,'step_change',[r for r in exchanged if r['substep']!='equal'])
        yield summary(f,'gain',[r for r in exchanged if r['total_success']>0])
        yield summary(f,'loss',[r for r in exchanged if r['total_success']<0])
def write_report(n):
    u=collect(n);dest=Path('analysis/proximity')/n
    save_csv(dest/'starts.csv.gz',u)
    vals=effects(n,u)
    save_csv(dest/'effects.csv',vals)
    save_csv(dest/'summary.csv',showrows(u))
    c=collections.Counter()
    for r in u:
        for k in ['success','risk']:
            c[k,''.join(str(int(r[k+i])) for i in PAIR)]+=1
    save_csv(dest/'patterns.csv',(dict(metric=k,pattern=b,cases=w) for (k,b),w in sorted(c.items())))
    print('PASS',stamp(),n,'all endpoints and locked success and risk intervals',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for n in sys.argv[1:]:
        assert n in NAMES
        write_report(n)
