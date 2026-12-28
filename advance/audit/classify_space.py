#!/usr/bin/python3
"""Independent audit for the two unfiltered distributions. Offline only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
import numpy as np
from inference import checked
def independent(w,t,b=0.,c=0.):
    # Vectorised breadth-first check, using row vectors, true signed rod distances
    # and the tighter of two possible diagonal bounds at each subdivision.
    half=w['width']/2-30
    assert 0<half<=110 and 5<=t-(abs(b)+abs(c))*half and t+(abs(b)+abs(c))*half<=310
    directions=np.array([[-1.,-1.],[-1.,1.],[1.,1.],[1.,-1.]])
    boxes=[(np.array(r['c']),np.array(r['h']),np.array(r['r'])) for r in w['geom'] if r['radius']==0]
    rods=[(np.array(r['c']),np.array(r['h'])-np.array(r['c']),r['radius']) for r in w['geom'] if r['radius']>0]
    pts=np.zeros((1,2));low=1e9;count=0
    for i in range(15):
        size=half/(2**i)
        xz=pts
        y=xz@np.array([b,c])+t
        x=np.c_[xz[:,0],y,xz[:,1]]
        bound=max(np.sqrt(2+float(k@np.array([b,c]))**2) for k in directions)*size
        clearance=np.repeat(np.inf,len(x))
        for center,limits,R in boxes:
            gap=np.maximum(0.,np.abs((x-center)@R.T)-limits)
            clearance=np.minimum(clearance,np.linalg.norm(gap,axis=1))
        for center,v,r in rods:
            coef=np.clip((x-center)@v/(v@v),0,1)
            clearance=np.minimum(clearance,np.linalg.norm(x-center-coef[:,None]*v,axis=1)-r)
        keep=clearance+bound>=30-1e-8
        count+=len(x)
        if np.any(~keep):low=min(low,30-bound-max(clearance[~keep]))
        if not np.any(keep):
            assert low>0
            return dict(recheck_margin=low,recheck_depth=i,recheck_evaluated=count)
        if np.any(clearance>=30-1.e-9):raise ValueError('free point on alleged separating section')
        pts=(pts[keep,None,:]+.5*size*directions).reshape(-1,2)
    raise ValueError('independent verification incomplete')
def controls():
    def plate(d,a,z):return dict(c=[.5*(z+a),151,0],h=[.5*(z-a),2,190],r=np.eye(3).tolist(),radius=0,tag='plate')
    with Pipe('audit/certify_space') as prove,Pipe('audit/guard') as guard:
        for d in [0,45,59,60,61,69,113]:
            w=dict(geom=[plate(d,-220,-d*.5),plate(d,d*.5,220)],width=126)
            o=prove(dict(scene=w,width=126,extra=d>=61))
            assert o['sheet']['blocked']==(d<60)
            if d<60:v=independent(w,o['sheet']['t'])
            elif d>=61:
                assert o['template']['id']==0
                assert o['template']['trajectory'][0]==dict(feed=0,q=[0]*10)
                assert len(o['template']['trajectory'])==17
                v=guard(dict(geom=w['geom'],items=[dict(path=o['template']['trajectory'][1:])]))[0]
                assert v['unproved']==0 and v['steps']==16
            else:v='touch'
            print(stamp(),d,o['sheet'],v,flush=True)
        # An oblique slab high enough to cover the entire transverse section
        # with no horizontal section covering the whole inflated square.
        ang=np.arctan(.8);u=np.cos(ang);v=np.sin(ang)
        w=dict(geom=[dict(c=[0,160,0],h=[280,1,280],r=[[u,v,0],[-v,u,0],[0,0,1]],radius=0,tag='oblique')],width=266)
        o=prove(dict(scene=w,width=266,extra=False))['sheet']
        assert o['blocked'] and abs(o['b'])+abs(o['c'])>0
        print(o,independent(w,o['t'],o['b'],o['c']))
        print('PASS',stamp(),'space controls',flush=True)
def verify_cabin(w,kind):
    h=w['width']*.5
    assert 44<=h<=140 and (kind=='plain' or h>=90)
    assert np.max(abs(np.array(w['wall_half'])-h))<1e-6
    walls=[s for s in w['geom'] if s['tag']=='wall']
    assert len(walls)==4 and w['back']>310
    for i in [0,2]:
        for side in [-1,1]:
            j=2-i
            wall=next(b for b in walls if abs(b['c'][i]-side*(h+3))<1e-9)
            assert abs(wall['c'][j])<=1e-9 and wall['h'][j]>=h and wall['h'][i]==3
            assert wall['c'][1]==wall['h'][1] and wall['c'][1]*2>310
            assert np.all(np.asarray(wall['r'])==np.eye(3))
    if kind=='plain':
        assert len([s for s in w['geom'] if s['tag']=='flange'])==4
        assert w['openings'][0]['width']==2*h and w['openings'][0]['c']==[0.,5.,0.]
def classify(name):
    assert name in ('barrier','foreign')
    key='plain' if name=='barrier' else 'lattice'
    checked(name)
    cfg,index=check_all(name)
    for line in Path('manifests/space.lock').read_text().splitlines():
        h,p=line.split('  ',1);assert digest(p)==h
    code=digest('manifests/space.lock')
    root0=Path('data/space')/name
    tags=sorted(cfg['methods']);tab=collections.defaultdict(dict)
    for x in get_csv(rows_file(name)):
        if x['type']!=key:continue
        tab[x['set'],x['id'],int(x['idx'])][x['tag']]=x
    info=[];last=time.monotonic();fresh=0
    with Pipe('audit/certify_space') as prove,Pipe('audit/guard') as guard:
        for k,group in sorted(tab.items()):
            split,ident,i=k
            assert sorted(group)==tags
            known=[tag for tag in tags if group[tag]['success']=='1']
            h0=digest(fpath(split,ident))
            w=family(split,ident)['scenes'][i]
            verify_cabin(w,key)
            old=w.get('barrier',{});pre=old.get('blocked',False)
            dest=root0/(ident+'_%02d.json.gz'%i)
            h=sha(encode([code,h0,k,known,pre]))
            if dest.exists():
                snapshot=read(dest)
                assert snapshot['key']==h and read(dest.with_suffix('.ok'))['hash']==digest(dest)
                o=snapshot['v']
            else:
                o=prove(dict(scene=dict(geom=w['geom']),width=w['width'],extra=not known and not pre))
                g=o['sheet']
                if g['blocked']:o['independent']=independent(w,g['t'],g['b'],g['c'])
                if pre:o['first']=independent(w,old['cut'])
                r=o.get('template',{})
                if r.get('id',-1)>=0:
                    assert r['trajectory'][0]==dict(feed=0,q=[0]*10)
                    result=guard(dict(geom=w['geom'],items=[dict(path=r['trajectory'][1:])]))[0]
                    assert result['unproved']==0 and result['contact']==0 and result['lower_mm']>0
                    o['guard']=result
                dump(dest,dict(key=h,v=o))
                dump(dest.with_suffix('.ok'),dict(hash=digest(dest)))
                fresh+=1
            g=o['sheet'];extra=o.get('template',{})
            found=extra.get('id',-1)>=0
            blocked=pre or g['blocked']
            assert not ((known or found) and blocked)
            rec=dict(run=name,family=key,id=ident,idx=i,n=w['n'],width=w['width'],disposition=('blocked' if blocked else
                    'witness' if known or found else 'unknown'),blocked=int(blocked),pre=int(pre),
                    positive=int(bool(known) or found),found=int(found),known=int(bool(known)),
                    number=len(known),example=known[0] if known else '',success='|'.join(known),
                    reference=int(group['R2']['success']),status=group['R2']['status'],test=g['planes'],
                    template=extra.get('id',''),tried=extra.get('attempts',0),shortlist=extra.get('checks',0),
                    lower=extra.get('cert',{}).get('lower',''),verified=o.get('guard',{}).get('lower_mm',''),
                    file=str(dest),sha=digest(dest),geometry=h0)
            for s in 't b c margin maxlevel leaves'.split():rec[s]=g.get(s,'')
            rec['old_t']=old.get('cut','') if pre else ''
            rec['recheck']=o.get('independent',o.get('first',{})).get('recheck_margin','')
            info.append(rec)
            if time.monotonic()-last>=60:
                print(stamp(),name,len(info),'/',len(tab),'new',fresh,'admissible',sum(s['positive'] for s in info),flush=True)
                last=time.monotonic()
    summary=[]
    for f in [None]+sorted(set(s['n'] for s in info)):
        r=[s for s in info if f is None or s['n']==f]
        for w in [None]+(sorted(set(s['width'] for s in r)) if key=='plain' and f is not None else []):
            a=[u for u in r if w is None or u['width']==w]
            row=dict(family=key,n=f or 'all',width=w or 'all',total=len(a))
            for h in ['positive','pre','blocked','known','found','reference']:row[h]=sum(t[h] for t in a)
            row['critical']=row['positive']-row['reference']
            row['unknown']=row['total']-row['blocked']-row['positive']
            row['ref_blocked_contact']=sum(t['status'] in ('contact','uncertified') and t['blocked'] for t in a)
            row['ref_positive_contact']=sum(t['status'] in ('contact','uncertified') and t['positive'] for t in a)
            summary.append(row)
    path0=Path('analysis/space')/name
    save_csv(path0/'scenes.csv',info);save_csv(path0/'summary.csv',summary)
    assert len(info)==(1280 if key=='plain' else 100)
    print('PASS',stamp(),name,summary[0],flush=True)
if __name__=='__main__':
    os.chdir(root)
    for name in sys.argv[1:]:
        if name=='smoke':controls()
        else:classify(name)

