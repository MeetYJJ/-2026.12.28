#!/usr/bin/python3
"""Separate audit of paired clustered signs and distribution-free one-sided margins."""
import math,sys,itertools,collections,csv
from fractions import Fraction
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import *
from metrics import get_csv,save_csv
labels='P3F Q8 Contour Deep Work VisualWork H0'.split()
def signs(v):
    t=abs(sum(v))
    if not t:return 1<<len(v),1<<len(v)
    hist=[1]
    shift=0
    for x in sorted(abs(k) for k in v):
        d=hist+[0]*(2*x)
        for i,m in enumerate(hist):d[i+2*x]+=m
        shift+=x;hist=d
    assert hist==hist[::-1] and sum(hist)==1<<len(v)
    return 2*sum(hist[:shift-t+1]),1<<len(v)
def adjust(d):
    order=sorted(d,key=d.get);raw=[d[k]*(len(order)-j) for j,k in enumerate(order)]
    return dict(zip(order,[min(1.,max(raw[:k+1])) for k in range(len(order))]))
def gmean(numer,den):
    return 0. if 0 in numer else math.exp(math.fsum(math.log(u/den) for u in numer)/len(numer))
def criterion(nums,den,shift):
    if not all(nums):return Fraction(1,1)
    return min(Fraction(1,1),(den*shift)**len(nums)/math.prod(nums))
def check():
    for x in [[],[1,2,3,6],[0,0,-1,1],[-1]*8,[0],[-5,3,4,6,-16],[-4,1,0,12,16,2]]:
        a,b=signs(x);c=sum(abs(sum(i*j for i,j in zip(z,x)))>=abs(sum(x)) for z in itertools.product([-1,1],repeat=len(x)))
        assert (a,b)==(c,2**len(x))
    assert adjust(dict(a=.005,b=.025,c=.02))==dict(a=.015,c=.04,b=.04)
    assert criterion([16]*4,16,Fraction(99,100))==Fraction(99,100)**4
    assert abs(gmean([17,8,16],16)-(17/32)**(1./3))<1e-10
def run():
    check()
    table=Path('analysis/results/confirm')
    path=Path('analysis/verification')
    trace=read(table/'trace.json')
    assert digest('analysis/confirm/episodes.csv.gz')==trace['batches']['confirm']['episodes']
    records={k:{} for k in labels+['R2']}
    for r in get_csv('analysis/confirm/episodes.csv.gz'):
        if r['tag'] not in records:continue
        base=records[r['tag']]
        key=(r['type'],r['id'],int(r['idx']),r['stream'],r['width'],r['n'])
        assert key not in base
        base[key]=(int(r['success']),int(r['risk']))
    order=sorted(records['R2'])
    assert all(len(s)==6400 and set(order)==set(s) for s in records.values())
    group=collections.defaultdict(list)
    for k in order:group[k[:2]].append(k)
    assert len(group)==400 and all(len(g)==16 for g in group.values())
    assert collections.Counter(k[0] for k in group)==dict(duct=200,matrix=200)
    bench={k['other']:k for k in get_csv(table/'effects.csv') if int(k['confirmatory'])}
    assert set(bench)==set(labels)
    tmp=[];result=[];hom={};joint={}
    for label in labels:
        D=[];H=[]
        for (fam,ident),ids in group.items():
            dx=[sum(records['R2'][k][j]-records[label][k][j] for k in ids) for j in (0,1)]
            D.append(dx[0]);H.append(dx[1]);tmp.append(dict(family=fam,id=ident,other=label,delta_success=dx[0],delta_risk=dx[1],n=16))
        n=len(D)
        g=[16+s for s in D];b=[16-h for h in H]
        total=16.*n
        num,den=signs(D)
        exact=Fraction(num,den)
        hom[label]=exact
        pc=criterion(g,16,Fraction(103,100));pr=criterion(b,16,Fraction(99,100))
        joint[label]=max(pc,pr)
        standard=bench[label]
        assert abs(float(standard['success_d'])-sum(D)/total)<1.e-10
        assert abs(float(standard['risk_d'])-sum(H)/total)<1.e-10
        r=dict(ref='R2',other=label,groups=n,success=sum(D)/total,risk=sum(H)/total,
               num=num,den=den,exact_p=float(exact),mc_p=standard['p_sign'],mc_holm=standard['p_holm'],
               success_bound_p=float(pc),risk_bound_p=float(pr),joint_bound_p=float(joint[label]))
        for mult in (1,14):
            adj=(.05/mult)**(1./n)
            r['lower_success_'+str(mult)]=gmean(g,16)*adj-1
            r['upper_risk_'+str(mult)]=1-gmean(b,16)*adj
        result.append(r)
    adj=adjust(hom);bh=adjust(joint)
    for x in result:
        k=x['other'];x['exact_holm']=float(adj[k]);x['joint_bound_holm']=float(bh[k])
        print(k,'sign',x['exact_holm'],'joint',x['joint_bound_holm'],'L,U',x['lower_success_14'],x['upper_risk_14'])
    save_csv(path/'cluster_totals.csv',tmp)
    save_csv(path/'conservative.csv',result)
    print('PASS integer enumeration, source balance and original estimates')
if __name__=='__main__':
    os.chdir(root)
    run()

