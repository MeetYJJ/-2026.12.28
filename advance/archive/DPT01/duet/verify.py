#!/usr/bin/python3
"""Recompute support bounds from dyadic cells and original pixel returns.

Does not link to the C++ solver. Built-in scalar arithmetic is used for the
four corners and for each piece of the integrated affine vector. Each
simultaneous stop at the same prefix uses one replay of the R2 camera.
"""
import sys,math,os,collections,time
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/s) for s in ('scripts','stop')]
from inference import *
from spatial import rebuild
from replays import subset
from scipy.spatial import cKDTree

C=(math.pi*5/36)/88*(1+.94**2)**1.5
M=.94
CUT=28.5-1e-7
def bounds(p,H,v,a,t,z,curv):
    q=[z[0]-p[0]-v[0]*t,z[2]-p[2]-v[1]*t]
    dy=z[1]-p[1]-t
    far=max(math.hypot(q[0]+i*a*t,q[1]+j*a*t) for i in (-1,1) for j in (-1,1))
    h=t*(H-t)*curv/2
    b=math.hypot(*q)
    return dict(x=t,b=q,h=h,arc=math.hypot(far,dy)+h,solo=math.hypot(far+h,dy),
             base=dy*dy+b*b+(math.hypot(a*t,a*t)+h)**2)
def paired(q,r,w,a,H):
    wt=[w,1-w];pts=[q,r]
    xx=sorted(set([0.,H,q['x'],r['x']]))
    def cross(s):
        norms=[]
        for axis in [0,1]:
            total=0.
            for m,k in zip(pts,wt):
                x=m['x']
                green=min(s,x)-s*x/H
                total+=green*k*m['b'][axis]
            norms.append(total)
        return math.hypot(*norms)
    integral=sum((y-x)*(cross(x)+cross(y))/2 for x,y in zip(xx,xx[1:]))
    base=sum(k*m['base'] for m,k in zip(pts,wt))
    def shift(i,j):
        return sum(-2*k*a*m['x']*(i*m['b'][0]+j*m['b'][1]) for m,k in zip(pts,wt))
    base+=max(shift(i,j) for i in [-1,1] for j in [-1,1])
    separate=base+2*sum(k*m['h']*math.hypot(*m['b']) for m,k in zip(pts,wt))
    assert base+2*C*integral<=separate+1e-7
    return base+2*C*integral,separate

def verify(plan,points,p,H,check=None):
    rule=plan['stop'];stage=plan.get('basis',rule)
    assert (rule,stage) in [('line','line'),('arc','arc'),('solo','arc'),('solo','solo'),
                             ('joint','arc'),('joint','solo'),('joint','joint')]
    assert plan[stage]['reason']=='covered' and plan['line']['reason']=='covered'
    if stage in ('solo','joint'):assert plan['arc']['reason']!='covered'
    if stage=='joint':assert plan['solo']['reason']!='covered'
    curv=C if stage!='line' else 0.
    assert abs(plan['C']-curv)<1.e-12 and abs(plan['H']-H)<1.e-8
    nodes=plan['cells'];by={z['code']:z for z in nodes}
    assert len(by)==len(nodes)==plan[stage]['leaves'] and 1<=len(by)<=255
    # A spatial index is only used to identify the raw point. All distances
    # are evaluated again at the independently back-projected point.
    src=[]
    for z in nodes:
        for t in ([z['first'],z['second']] if 'second' in z else [z.get('first',z)]):
            src.append(tuple(t['sample']))
    if check is None:check=cKDTree(points,balanced_tree=False)
    dist,ids=check.query(np.array(src))
    assert dist.max()<1.e-8
    exact={k:tuple(points[i]) for k,i in zip(src,ids)}
    stack=[(1,0,0,0)];seen=vis=0;error=maximum=0.
    counts=collections.Counter();pairs=[];peak=0.
    while stack:
        addr,x,z,k=stack.pop()
        m=1<<k
        def near(i):return max(2*i-m,m-2*i-2,0)
        if near(x)**2+near(z)**2>m**2:continue
        vis+=1
        if addr not in by:
            assert k<8,(addr,stage)
            for i in [0,1]:
                for j in [0,1]:stack.append((addr*4+2*i+j,2*x+i,2*z+j,k+1))
            continue
        leaf=by[addr];seen+=1
        v=[M*(2*x+1-m)/m,M*(2*z+1-m)/m];a=M/m
        assert max(abs(t-l) for t,l in zip(v,leaf['v']))<1.e-12 and abs(a-leaf['a'])<1.e-12
        def evidence(s):
            t=s['t'];assert 0<=t<=H+1.e-9
            return bounds(p,H,v,a,t,exact[tuple(s['sample'])],curv)
        kind=leaf.get('kind','arc');counts[kind]+=1
        if kind=='arc':
            nominal=evidence(leaf)['arc']
        else:
            assert stage in ('solo','joint')
            A=evidence(leaf['first'])
            assert abs(math.sqrt(leaf['first']['one_squared'])-A['solo'])<1.e-8
            if kind=='solo':nominal=A['solo']
            else:
                assert kind=='joint' and stage=='joint'
                assert leaf['first']['id']!=leaf['second']['id']
                B=evidence(leaf['second']);w=leaf['weight']
                assert abs(math.sqrt(leaf['second']['one_squared'])-B['solo'])<1.e-8
                assert w*8 in range(1,8) and A['x']<=B['x']
                assert min(A['solo'],B['solo'])>=CUT-1.e-9
                value,alone=paired(A,B,w,a,H)
                nominal=math.sqrt(value)
                assert abs(math.sqrt(leaf['independent_squared'])-math.sqrt(alone))<1.e-8
                delta=B['x']-A['x']
                counts['long']+=int(delta>1e-6);counts['needs_coupling']+=int(alone>=CUT**2)
                peak=max(peak,delta)
                pairs.append(dict(code=addr,t1=A['x'],t2=B['x'],weight=w,one=A['solo'],two=B['solo'],
                       joint=nominal,individual=math.sqrt(alone),gap=CUT-nominal))
        maximum=max(maximum,nominal)
        error=max(error,abs(nominal-leaf['U']))
        assert nominal<CUT+1.e-9 and error<1.e-8
    assert vis==plan[stage]['nodes']<=255 and seen==len(by)
    assert abs(28.5-maximum-plan['margin'])<1.e-8
    if stage in ('solo','joint'):
        assert plan[stage]['duets']==counts['joint'] and plan[stage]['novel']==counts['solo']
        assert counts[stage]>0
    return dict(tag=rule.title(),basis=stage,returns=len(points),cells=len(nodes),visited=vis,
        arc=counts['arc'],solo=counts['solo'],joint=counts['joint'],long=counts['long'],
        needs_coupling=counts['needs_coupling'],max_depth_diff=peak,slack=28.5-maximum,error=error,
        depth_error=float(dist.max())),pairs

def review(name):
    cfg,idx=check_all(name);checked(name)
    src,code=verify_frozen(cfg['version'])
    records={(r['id'],r['tag']):r for r in idx}
    path=Path('analysis',name);dst=Path('data/duet_checks',name)
    pref=collections.defaultdict(list);start=time.monotonic()
    for r in get_csv(path/'prefixes.csv.gz'):
        if int(r['stop']) and r['tag'] in ('Line','Arc','Solo','Joint'):
            pref[r['id']].append(r)
    proofs=[];parts=[];done=0
    files=[digest(s) for s in ('scripts/replays.py','stop/spatial.py','duet/verify.py','stop/stats.py')]
    with Pipe(cfg['program'],cwd=src) as replay:
        for key,rows in sorted(pref.items()):
            tags=sorted(set(r['tag'] for r in rows)|{'R2'})
            old={t:records[key,t] for t in tags}
            loc=dst/(key+'.json.gz');lock=sha(encode([code,files,rows,old]))
            if loc.is_file():
                m=read(loc);assert m['lock']==lock and m['hash']==sha(encode(m['out']))
                out=m['out']
            else:
                out=dict(proofs=[],pairs=[])
                files0={t:read(old[t]['file']) for t in tags}
                assert all(digest(e['file'])==e['hash'] for e in old.values())
                h=old['R2'];worlds=family(h['set'],key)['scenes']
                by=collections.defaultdict(lambda:collections.defaultdict(list))
                for r in rows:by[int(r['idx'])][int(r['tick'])].append(r)
                for i,ticks in sorted(by.items()):
                    # The base method executes whatever the gate would have
                    # truncated. Never expose the later steps to a decision.
                    req=task_request(cfg,'R2',h['set'],h,i,worlds[i])
                    full=replay(dict(req,full=True));subset(files0['R2'][i],full)
                    for tick,same in sorted(ticks.items()):
                        prefix=full['steps'][:tick+1]
                        cloud=rebuild(prefix);matcher=cKDTree(cloud,balanced_tree=False)
                        for r in same:
                            end=files0[r['tag']][i]['steps']
                            assert len(end)==len(prefix)
                            for t,u in zip(prefix,end):
                                # Full mode adds 'arc', 'line' and 'cable' to state.
                                subset(u['state'],t['state'])
                                for k in ('observation','points','seen','new'):assert t[k]==u[k]
                            p=prefix[-1]['state']['tip'];H=min(80.,310-p[1])
                            e=end[-1]['plan']['extra']
                            res,details=verify(e,cloud,p,H,matcher)
                            assert res['tag']==r['tag']
                            base=dict(id=key,idx=i,tick=tick)
                            out['proofs'].append(dict(**base,**res,src=r['file'],sha=r['sha']))
                            out['pairs'].extend(dict(**base,**b) for b in details)
                assert len(out['proofs'])==len(rows)
                dump(loc,dict(lock=lock,hash=sha(encode(out)),out=out))
            done+=1;proofs+=out['proofs'];parts+=out['pairs']
            if time.monotonic()-start>50:
                print(stamp(),name,'pixel checks',done,'/',len(pref),len(proofs),len(parts),flush=True);start=time.monotonic()
    save_csv(path/'certificates.csv',proofs)
    if parts:save_csv(path/'supports.csv.gz',parts)
    else:atomic(path/'supports.csv.gz',gzip.compress(b'id,idx,tick,code,t1,t2,weight,one,two,joint,individual,gap\n',mtime=0))
    assert sum(x['joint'] for x in proofs)==len(parts)
    print('PASS',stamp(),name,len(proofs),'disk proofs',len(parts),'two-return cells',
          sum(x['needs_coupling'] for x in proofs),'joint essential',
          max(x['error'] for x in proofs),'mm max discrepancy',flush=True)
from freeze import verify as verify_frozen
if __name__=='__main__':
    os.chdir(root)
    for name in sys.argv[1:]:review(name)

