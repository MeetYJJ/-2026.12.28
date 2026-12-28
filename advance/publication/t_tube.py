"""Continuous angular domain, local path graphs and stopping."""
from compose import *
@register('yldexamples')
def examples():
    u=[]
    for k,name in [('misaligned','偏孔'),('bend','双环')]:
        z=one('corridor/exact',case=k)
        u.append([name,z['raw'],z['pts'],val(z['ray'],3),val(z['more'],3),
                  val(z['minimum'],3),z['nodes'],'排除' if z['line']=='covered' else '保留'])
    return tab('例子 原点数 留点数 原方向 加密圈 已知路径 查格数 直线族',u)

STOPS='Ray Dense Line Arc Cover'.split()
OTHERS='Dual TBSc Contour VisualWork'.split()
CO='curve_corridor_';DI='curve_direct_'
def rgate(zone,tag,stage='test'):
    base=zone+stage+'/'
    r=one(base+'overall',tag=tag)
    if tag in STOPS+['G'+x for x in OTHERS]:
        t=one(base+'truncations',family='all',tag=tag)
        q=one(base+'overall',tag=t['base'])
        assert int(q['successes'])-int(r['successes'])==int(t['lost'])
        assert int(r['fail_contact'])+int(r['fail_uncertified'])==int(t['remaining'])
        assert int(q['fail_contact'])+int(q['fail_uncertified'])==int(t['remaining'])+int(t['avoided'])
        return dict(**t,s=r['successes'],ris=t['remaining'])
    return dict(s=r['successes'],ris=int(r['fail_contact'])+int(r['fail_uncertified']),stop='—')
@register('yld_choice')
def decide():
    out=[]
    for tag in ['R2']+STOPS:
        a,b=[rgate(d,tag,'val') for d in [CO,DI]]
        q='—'
        if tag in ['Dense','Line','Arc']:
            v=one('corridor/ranking',tag=tag)
            assert int(v['gain_n'])==int(a['s'])-int(rgate(CO,'Ray','val')['s'])
            q='是' if v['eligible']=='1' else '否'
        out.append([tag,a['s'],a['ris'],a['stop'],b['s'],b['ris'],b['stop'],q])
    return tab('规则 见证达 见证险 停止 直管达 直管险 停止 合格',out)
@register('yld_test')
def test():
    out=[]
    for k in ['R2']+STOPS+[q for t in OTHERS for q in [t,'G'+t]]:
        row=[k]
        for z in [CO,DI]:
            v=rgate(z,k)
            r=one('results/'+z+'test/all',tag=k)
            assert int(v['s'])==int(r['success_n']) and int(v['ris'])==int(r['risk_n'])
            row.extend([v['s'],v['ris'],v['stop'],pct(r['gain'])])
        out.append(row)
    return tab('方法 见证达 见证险 停止 增量/% 直管达 直管险 停止 增量/%',out)
@register('yld_confirm')
def primary_gate():
    out=[]
    gain=data('results/corridor/primary')
    limits=data('results/corridor/limits')
    assert len(gain)==2 and len(limits)==3
    for r,label in zip(gain+limits,['见证达','直管险','见证险','直管达','直管险']):
        first='p_holm' in r
        out.append([label,r['tag']+'−'+r['other'],r['plus']+'/'+r['minus'],pp(r['effect']),
                '［'+pct(r['lo'])+'，'+pct(r['hi'])+'］' if first else pp(r['upper_guarded']),
                ('<0.001' if float(r['p_holm'])<.001 else val(r['p_holm'],3)) if first else '—',
                '是' if r['benefit' if first else 'passes']=='1' else '否'])
    return tab('量 方向 增/减 差 区间或上界 校正概率 达标',out)
@register('yld_changes')
def stops():
    out=[]
    for k in STOPS+['G'+t for t in OTHERS]:
        a,b=[rgate(d,k) for d in [CO,DI]]
        z=one('results/'+DI+'test/stops_by_proof',tag=k,blocked=1)
        out.append([k,a['lost'],a['avoided'],a['unused'],b['lost'],b['avoided'],b['unused'],z['avoided'],b['early_risk']])
    return tab('方法 丢达 免险 余停 丢达 免险 余停 必堵 及早',out)
@register('yld_cost')
def cost():
    z=[]
    for k in STOPS+['G'+t for t in OTHERS]:
        row=[k]
        for p in [CO,DI]:
            y=rgate(p,k);n=int(y['steps'])
            row+=[n,val(int(y['tests'])/n,1),val(y['per_call_ms'],3),val(y['per_episode_change_ms'],1,1,True)]
        z.append(row)
    return tab('方法 次数 查询 耗时 整回合差 次数 查询 耗时 整回合差',z)


@register('dpt_control')
def controls_both():
    mapping=dict(open='保留',arc='单点弧',line='直线',joint='联合')
    keys=['misaligned','bend','tangent','wall','empty','ring19','ring22','ring24','ring26','ring27']
    ls=['偏孔','双环','相切','封板','无点','环 19','环 22','环 24','环 26','环 27']
    q=[]
    for k,s in zip(keys,ls):
        a=one('duet/unit',example=k)
        q.append([s]+[mapping[a[u]] for u in ['line','arc','solo','joint']])
    return tab('点集 Line Arc Solo Joint',q)
@register('dpt_leaves')
def development_leaf():
    r=data('duet/example')
    assert all(v['id']=='plain_2320044' and v['idx']=='4' and v['tick']=='10' for v in r)
    assert len(r)==4
    return tab('格号 纵深一 纵深二 权重 单点一 单点二 各自偏移 联合 余量',r,
          'code t1.v2 t2.v2 weight.v3 one.v2 two.v2 individual.v2 joint.v3 gap.v3')

