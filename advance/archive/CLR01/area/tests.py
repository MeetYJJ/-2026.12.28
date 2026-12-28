#!/usr/bin/python3
"""Test margin formulas and complete controller equivalence on earlier scenes."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ('curve','audit','scripts')]
from base import *
from check_fit import untime
from equivalence import compare
import numpy as np

def controls():
    fixed0=read('analysis/curve_val/selection.json')['methods']
    opts={k:fixed0[k] for k in ['R2','Contour','Dual','TBSc']}
    old=read('workarc/controllers.json')['methods']
    assert opts['R2']==old['Active']
    opts['VisualWork']=old['VisualWork']
    assert all(p['options']==opts['R2']['options'] for p in opts.values())
    for k,f,b in [('Area','disk',6),('Light','disk',3),('Heavy','disk',12),('Linear','linear',6),('Coarse','coarse',6),('Tip','tip',6)]:
        opts[k]=dict(opts['R2'],method='Area',family=f,scale=b)
    return opts
def arc_min(s,points):
    # Exact closest arc parameter or one of the two endpoints. Radius
    # cancels by using theta/L inside atan2. Stable in the straight limit.
    o=np.array(s['p']);u=np.array(s['u']);n=np.array(s['n']);theta=s['angle']
    P=points-o;L=s['L']
    def point(t):
        return L*t[...,None]*(np.sinc(t[...,None]*theta/np.pi)*u+
                .5*t[...,None]*theta*np.sinc(.5*t[...,None]*theta/np.pi)**2*n)
    a=P@u;b=P@n
    if theta<1.e-10:t=a/L
    else:t=np.arctan2(a*(theta/L),1-b*(theta/L))/theta
    end=o+point(np.array(1.))
    if len(points)==0:return 1.e10,end
    rng=lambda D:np.linalg.norm(D,axis=-1).min()
    return min(rng(P),rng(points-end),rng(P-point(t.clip(0,1)))),end
def probe():
    r=np.random.RandomState(943771)
    results=[]
    with Pipe('area/probe') as compute:
        for i in range(1000):
            angle=r.uniform(0,np.pi*2,5)
            norms=r.uniform(0,25*np.pi/180,5)
            if i%10==0:norms[:]=0
            elif i%10==1:norms[:]=1.e-11
            elif i%10==2:norms[:]=np.radians(25.)
            q=(norms[:,None]*np.c_[np.cos(angle),np.sin(angle)]).ravel()
            h=r.uniform(0,374)
            inp=dict(s=h,q=q.tolist(),points=[])
            empty=compute(inp)
            assert empty['whole']==4 and empty['score']==0
            m=1 if i%3==0 else r.randint(2,48)
            surface=[]
            for j in range(m):
                s=empty['arcs'][r.randint(0,5)];t=r.uniform(0,1);p=s['angle']*t
                v=r.normal(size=3)
                c=np.array(s['p'])+s['L']*t*(np.sinc(p/np.pi)*np.array(s['u'])+.5*p*np.sinc(.5*p/np.pi)**2*np.array(s['n']))
                surface.append(c+v/np.linalg.norm(v)*r.uniform(26,70))
            P=np.array(surface)
            out=compute(dict(inp,points=P.tolist()))
            vals=[arc_min(s,P) for s in out['arcs']]
            exact=min(4,min(z[0] for z in vals)-30)
            tip=min(4,np.linalg.norm(P-vals[-1][1],axis=1).min()-30)
            err=exact-out['whole']
            assert -1.e-9<=err<=.020000001,(i,exact,out['whole'])
            assert out['coarse']<=exact+1.e-9 or exact==4
            assert abs(out['tip']-tip)<=1.e-9
            ideal=6*(1-(max(0,exact)/4)**2)
            assert -1.e-8<=out['score']-ideal<.060000001
            results.append(dict(i=i,points=m,max_angle=max(norms),exact=exact,lower=out['whole'],error=err,
                                  tip=tip,tip_error=tip-out['tip'],cost_error=out['score']-ideal,queries=out['calls']))
    save_csv('analysis/area_sample/margins.csv',results)
    print('PASS',stamp(),len(results),'empty + measured, analytic error',min(x['error'] for x in results),
          max(x['error'] for x in results),max(abs(x['tip_error']) for x in results),'maximum cost gap',
          max(x['cost_error'] for x in results),flush=True)
def equivalent():
    opts=controls();rec=[];legacy=hidden=decs=cuts=charged=zero=0;worst=0.
    cache=Path('review/area_smoke')
    code=[digest(k) for k in ('area/controller','workarc/sim','config/arm.json','baseline/config/p0.json','baseline/config/comparison.json',__file__)]
    with Pipe('area/controller') as test,Pipe('workarc/sim') as ext:
        def trial(w,law,p=test,**kw):
            arg=dict(law);opt=arg.pop('options')
            job=request(w,arg,487411,**opt,**kw)
            key=sha(encode([code,p is test,job]));file=cache/(key+'.json.gz')
            if file.is_file():
                cell=read(file);a=cell['x']
                assert key==cell['key'] and cell['sha']==sha(encode(a))
            else:
                a=p(job)
                dump(file,dict(key=key,x=a,sha=sha(encode(a))))
            validate(a)
            return a
        for engine,start in [('port',930000),('coil',940000)]:
            for i in range(6):
                w=read('data/curve_smoke/'+engine+'_'+str(start+i)+'.json.gz')['scenes'][i]
                ref=trial(w,opts['R2'])
                blank=trial(w,dict(opts['Area'],scale=0))
                zero+=compare(ref,blank)['decisions']
                for key,rule in opts.items():
                    a=ref if key=='R2' else trial(w,rule)
                    if rule['method']!='Area':
                        b=trial(w,rule,ext)
                        assert untime(a)==untime(b)
                        legacy+=1;continue
                    e=trial(w,dict(rule,brute=True))
                    for f in e['steps']:
                        if f.get('plan') and f['plan'].get('extra') is None:f['plan']['extra']={}
                    res=compare(e,a)
                    res.pop('H0_ms');res.pop('R1_ms')
                    decs+=res['decisions'];cuts+=res['deferred']
                    pos=0
                    for f,g in zip(e['steps'],a['steps']):
                        if g.get('execution'):
                            r=g['plan']['extra']
                            for k in ('slot','room','score','cost'):assert f['plan']['extra'][k]==r[k],(k,f,g)
                            diff=abs(r['cost']-(1-max(0,r['room']/4)**(1 if key=='Linear' else 2))*rule['scale'])
                            assert diff<1.e-12
                            worst=max(worst,diff)
                            assert r['score']==r['base_score']-r['cost']
                            pos+=int(r['cost']>0)
                    charged+=pos
                    rec.append(dict(family=engine,seed=start+i,idx=i,method=key,charged=pos,**res))
                print(stamp(),engine,i,'decisions',decs,charged,flush=True)
        for key,p in opts.items():
            w=read('data/scenes/control/sealed_690002.json.gz')['scenes'][0]
            a=trial(w,p,one=True,full=True)['steps'][0]
            w['geom'].append(dict(c=[0,280,0],h=[11,4,12],r=np.eye(3).tolist(),tag='hidden',radius=0))
            b=trial(w,p,one=True,full=True)['steps'][0]
            assert a['range']==b['range'] and a['seen']==b['seen']==0
            assert untime(a['plan'])==untime(b['plan'])
            hidden+=1
    assert charged>0 and decs>100 and legacy==60 and hidden==11 and len(rec)==72
    save_csv('analysis/area_sample/equivalent.csv',rec)
    print('PASS',stamp(),legacy,'controls',zero,'zero-weight',len(rec),'pairs',decs,'decisions',cuts,
        'deferred',charged,'positive charges',hidden,'hidden',worst,'max cost error',flush=True)
if __name__=='__main__':
    os.chdir(root)
    for m in sys.argv[1:] or ['probe','equivalent']:
        dict(probe=probe,equivalent=equivalent)[m]()

