"""XFR01 — retain all 11 policies and both out-of-model controls."""
from compose import *
TAGS='D1 First Half Local TBS Contour VisualWork Dual R2 FixedTry DropTry'
D='curve_external/'
RES='results/'+D
@register('xfr_assumptions')
def designs():
    a=data('curve_geometry/curve_external')
    out=[]
    for f,label in [('blindslot','斜缝'),('blindrod','杆对')]:
        fut=[r for r in a if r['family']==f]
        assert len(fut)==1600 and all(r['trials']=='1' for r in fut)
        for h in ('66','78','0','-1'):
            z=[r for r in fut if r['gate']==h]
            assert len(z)==(640 if int(h)>0 else 160)
            counts=[sum(int(r['blocked']) for r in z if r['width']==w and r['n']==n)
                    if len(z)>160 or (n,w)==('2','70') else '—'
                    for n in ('2','5') for w in ('70','82')]
            out.append([label,{'0':'无门','-1':'小柱'}.get(h,h),*counts,
                        val(min(float(r['support_mm']) for r in z),3),
                        val(max(float(r['bend_deg']) for r in z),2),val(max(float(r['spool']) for r in z),3)])
    return tab('后段 入口 2×70 2×82 5×70 5×82 下界 偏角 绳程',out)
def sets(q='joint'):
    return select(D+'conditions',TAGS,cell=q,family='all')
@register('xfr_results')
def outcome():
    out=[]
    for r in sets():
        k=r['tag'];o=one(RES+'primary',tag=k)
        assert r['episodes']==o['episodes']=='2560' and o['success_n']==r['success'] and o['risk_n']==r['risk']
        assert 0<=int(r['missing'])<=int(r['stuck'])
        rem=2560-sum(int(r[x]) for x in 'success risk missing budget'.split())
        out.append([k,r['success'],r['risk'],r['missing'],r['budget'],rem,
                    r['cert'] if k not in ['Dual','R2'] else '—',r['handoff'] if k not in ['Dual','R2'] else '—',val(r['q_motion'])])
    return tab('规则 抵达 风险 缺证 耗尽 其他 取证 转交 关节量',out)
@register('xfr_primary')
def primary():
    out=[]
    for a,b in [('D1',q) for q in 'Local TBS Contour VisualWork Dual'.split()]+[('FixedTry','DropTry')]:
        r=one(RES+'effects',ref=a,other=b)
        assert r['confirmatory']=='1'
        out.append([b if a=='D1' else '遮图',r['success_plus']+'/'+r['success_minus'],pp(r['success_d']),
                 ci(r,'success'),'<0.001' if float(r['p_holm'])<.001 else val(r['p_holm'],3),
                 pp(r['risk_d']),pp(r['risk_upper95']),'通过' if r['passes']=='1' else '未过'])
    return tab('比较 得/失 抵达差 区间 校正概率 风险差 上界 判定',out)
@register('xfr_legs')
def stages():
    out=[]
    for r in sets():
        z=[r['tag']]
        for f in ('blindslot','blindrod'):
            t=one(D+'conditions',cell='joint',family=f,tag=r['tag'])
            assert int(t['episodes'])==1280
            z.extend([t['success'],t['hit_entry'],int(t['risk'])-int(t['hit_entry'])])
        z.extend([val(r['cables'],1),pct(r['gain'])])
        out.append(z)
    return tab('规则 缝达 门险 余险 杆达 门险 余险 绳程 增量/%',out)
@register('xfr_probe')
def diagnostics():
    out=[]
    for a,b in zip(sets('far'),sets('pin')):
        assert a['tag']==b['tag'] and a['episodes']==b['episodes']=='320'
        out.append([a['tag'],a['success'],a['risk'],a['missing'],b['success'],b['risk'],b['hit_pin'],
                b['cert'] if b['tag'] not in ('R2','Dual') else '—',b['false_claim'] if b['tag'] not in ('R2','Dual') else '—'])
    return tab('方法 无门达 无门险 缺证 柱达 柱险 柱触发 取证 误证',out)

