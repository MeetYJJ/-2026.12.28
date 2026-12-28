#!/usr/bin/python3
"""Joint paired assessment, including true disk slack and nonconvex failures."""
from worlds import *
from check import shadow
from inference import Paired,checked,holm,permutations,BOOT,SIGN,B,P
import numpy as np
def details(name):
    cfg,items=check_all(name);rows=[]
    for item in items:
        ident=item['id'];tag=item['tag'];w=family(item['set'],ident)['scenes']
        assert item['hash']==digest(item['file'])
        for i,episode in enumerate(read(item['file'])):
            plans=[v['plan'] for v in episode['steps'] if 'plan' in v]
            s=episode['summary'];extra=[p['extra'] or {} for p in plans]
            lock=[e for e in extra if 'gate_ok' in e];assert len(lock)<=1
            z=lock[0] if lock else {}
            seq=[p['terms']['sector'] for p in plans if p.get('origin')=='entry_look' and p['chosen']>=0]
            rows.append(dict(id=ident,idx=i,tag=tag,n=w[i]['n'],width=w[i]['width'],kind=w[i]['kind'],
                positive=int(z.get('gate_ok',False)),surplus=z.get('surplus',''),status=s['status'],
                success=s['success'],risk=int(s['status'] in ('contact','uncertified')),looks=s['looks'],
                sequence=' '.join(map(str,seq)),estimate=z.get('predicted',''),solution=z.get('certified_d',''),
                axis=z.get('axis',''),file=item['file'],file_sha=item['hash']))
    save_csv(Path('analysis')/name/'aperture.csv.gz',rows)
    print('PASS',stamp(),name,len(rows),'inspection summaries',flush=True)
def stats(name,ref='Hull',official=False):
    out=Path('analysis')/name
    details(name)
    st=checked(name)
    pairs=Paired([name])
    case_fields='positive unsupported moved success risk false_disk false_contact unsafe_dropped missed certified_failure bridge'.split()
    controls='Even Rim R2'.split()
    if official:assert name=='curve_hull_test' and set([ref]+controls)<=set(pairs.tags)
    rows=[];ex=[];mask={};seen={}
    summary=get_csv(out/'episodes.csv.gz')
    against=iter(get_csv(out/'aperture.csv.gz'))
    rec={(x['id'],int(x['idx']),x['tag']):x for x in against}
    def point(text):return np.asarray(json.loads(text)) if text else None
    for t in summary:
        k=(t['id'],int(t['idx']),t['tag'])
        w=family(t['set'],t['id'])['scenes'][k[1]]
        d=rec.pop(k)
        assert t['status']==d['status']
        m=w['kind']
        valid=int(d['positive'])
        axis=point(d['axis'])
        sol=point(d['solution'])
        if axis is not None:assert np.linalg.norm(axis)<=14.0000001
        entered=int(t['success'])
        false=0;slack='';would_hit=''
        if sol is not None:
            slack=shadow(w,sol)
            false=int(valid and slack<=0)
            assert not false or m=='pin'
            if m=='pin':
                # At s=68 the straight distal centerline covers every pin
                # height, and the offset equals d/.91. Exact signed slack
                # of that sub-arc against the radial obstacle.
                would_hit=shadow(w,sol/.91)+.02+.11*np.linalg.norm(sol/.91)
        first=int(w['initial']['objects']>0)
        near=int(w['initial']['changed'][0]>0) if k[1]>=3 else 0
        assert w['kind']!='convex' or w['initial']['valid']>0
        seen[k[:2]]=near
        mask[k[:2]]=first
        e={**d,'tag':k[2],'idx':k[1],'positive':valid,'wall0':first,'noticed':near,'success':entered,
           'risk':int(t['risk']),'unsupported':int(sol is not None and not valid),
           'moved':int(float(t['feed'])>0.),'missed':int(not valid and entered),'false_disk':false,
           'true_margin':slack,'straight_pin_slack':would_hit,'false_contact':int(valid and int(t['risk'])),
           'unsafe_dropped':int(valid and would_hit!='' and would_hit<0),
           'bridge':int(t['used_bridge']),'certified_failure':int(valid and not entered)}
        if valid and m!='pin':
            assert m in ('open','convex') and e['risk']==0
        if valid:assert axis is not None and np.linalg.norm(axis-sol)<1e-9
        if t['tag'] in ('Hull','Rim','Even') and entered:assert valid
        if e['false_disk'] or e['certified_failure']:ex.append(e)
        rows.append(e)
    assert not rec and len(rows)==st['n']
    save_csv(out/'slack.csv.gz',rows)
    save_csv(out/'exceptions.csv',ex)
    def aggregate():
        for t in pairs.tags:
            a=[r for r in rows if r['tag']==t]
            assert len(a)==pairs.N
            for kind in ['convex','open','closed','pin']:
                keep=[x for x in a if x['kind']==kind]
                yield dict(tag=t,section=kind,episodes=len(keep),**{k:sum(x[k] for x in keep) for k in case_fields})
    save_csv(out/'gate_totals.csv',aggregate())
    dest=Path('analysis/results')/name
    walls=np.asarray([bool(mask[(k[2],k[3])]) for k in pairs.keys])
    visible=np.asarray([bool(seen[(k[2],k[3])]) for k in pairs.keys])
    idx=np.asarray([k[3] for k in pairs.keys])
    core=idx<6
    assert np.all(pairs.count[core]==np.where(idx[core]<3,1,3))
    assert np.all(pairs.width[core]==np.asarray([68,76,92])[idx[core]%3])
    save_csv(dest/'all.csv',pairs.summary(core))
    save_csv(dest/'cells.csv',(r for i in range(6) for r in pairs.summary(idx==i,family='hull',
             count=(1 if i<3 else 3),width=[68,76,92][i%3])))
    save_csv(dest/'by_cell.csv',(r for i in range(9) for r in pairs.summary(idx==i,variant=i)))
    save_csv(dest/'by_difficulty.csv',(r for k,f in [('axis_contact',walls),('axis_free',~walls),('observed',visible),('blind',~visible)]
               if (f&core).any() for r in pairs.summary(f&core,section=k)))
    save_csv(dest/'paired.csv.gz',pairs.traces(ref))
    sizes,mothers,blocks=pairs.cluster(core)
    assert blocks.shape[1]==6
    if official:assert sizes==(320,)
    z=pairs.val('success')[:,blocks].sum(axis=2).T
    d=permutations(z[:,[pairs.tags.index(ref)]]-z)
    adj=holm({t:float(d[pairs.tags.index(t)]) for t in controls}) if official else {}
    contrast=[]
    for x in pairs.effects(ref,core,family='all'):
        t=x['other']
        x['p_sign']=float(d[pairs.tags.index(t)])
        if t in adj:
            x.update(confirmatory=1,p_holm=adj[t],passes=int((x['success_plus']-x['success_minus'])*100>=3*x['episodes'] and
                x['success_lo']>0. and adj[t]<.05 and x['risk_upper95']<=.01+1.e-12))
        contrast.append(x)
    save_csv(dest/'effects.csv',contrast)
    dump(dest/'trace.json',dict(batches={name:st},n=int(core.sum()),mask='idx < 6',groups=len(mothers),
             methods=pairs.tags,ref=ref,B=B,P=P,boot=BOOT,sign=SIGN,
             inputs={str(p):digest(p) for p in [out/'slack.csv.gz',out/'gate_totals.csv',out/'aperture.csv.gz']}))
    print('PASS',stamp(),name,len(mothers),'mothers',len(rows),'episodes',len(contrast),'comparisons',flush=True)
if __name__=='__main__':
    os.chdir(root)
    name=sys.argv[1]
    stats(name,official=name=='curve_hull_test')

