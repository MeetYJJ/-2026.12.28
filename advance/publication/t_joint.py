"""JCT01 and TRN01. Primary section always uses the first eight crossed cells."""
from compose import *
JVAL='Hand Keep HandEarly Ready UniformHand UniformKeep UniformHandEarly UniformReady Cycle R2'
JMAIN='Hand Keep HandEarly Ready Saved Cycle Even UniformHand UniformKeep UniformHandEarly UniformReady RimOpt FixedTry DropTry NoLook R2 Dual TBSc Contour'
TVAL='U5 U1 D5 D1 U5B U1B D5B D1B'
def paired_section(prefix,row,field='cell'):
    r=one(prefix+'/conditions',**{field:'joint','tag':row})
    v=one('results/'+prefix+'/primary',tag=row)
    assert all(r[a]==v[b] for a,b in [('episodes','episodes'),('success','success_n'),('risk','risk_n')])
    return r
def atwo(prefix,names):
    for k in names.split():
        d=paired_section('curve_'+prefix+'_dev',k)
        z=paired_section('curve_'+prefix+'_val',k)
        assert d['episodes']=='192' and z['episodes']=='384'
        yield k,d,z
@register('jct_valid')
def jval():
    rows=[]
    for k,d,z in atwo('junction',JVAL):
        rows.append([k,d['success'],d['risk'],z['success'],z['risk'],z['hands'] if k not in ['R2','Cycle'] else '—',
                     z['miss'],z['budget'],int(z['endpoint'])+int(z['path'])])
        assert int(z['episodes'])==sum(int(z[m]) for m in ['success','risk','miss','budget','endpoint','path'])
    return tab('方法 开发达 开发险 抵达 风险 移交 停止 耗尽 几何',rows)
@register('jct_edges')
def edges():
    base='curve_junction_val/held_edge'
    out=[]
    for k,method in [('UniformKeep','限两段'),('UniformHand','全段')]:
        d=select(base,'0.0 0.5 1.0',field='time',tag=k)
        if k=='UniformKeep':
            d=d[:2]+[one(base,time=d[0][c],tag=k) for c in ('safe','first_unsafe')]+d[2:]
        for x in d:
            assert float(x['hi'])-float(x['lo'])<2.1e-8
            g=float(x['hi'])
            out.append([method,val(x['time'],6),val(x['feed'],1),val(x['tip_y'],2),
                val(x['proximal'],4),val(x['distal'],4),val(g,5) if abs(g)>1.e-5 else val(g,7),
                '是' if x['executed']=='1' else '否'])
    return tab('拟合 参数 进给 臂头 前两段 后三段 净距 已达',out)
@register('jct_factors')
def jtrial():
    details=[]
    for k in JMAIN.split():
        r=paired_section('curve_junction_test',k)
        v=one('results/curve_junction_test/primary',tag=k)
        assert int(r['episodes'])==2560
        details.append([k,r['success'],r['risk'],r['near'],r['deep'],r['budget'],pct(v['gain']),val(v['q_motion']),val(v['time_mean_decision'])])
    return tab('方法 抵达 风险 近孔 远孔 耗尽 覆盖/% 关节 决策',details)
@register('jct_primary')
def jprimary():
    r=select('results/curve_junction_test/effects','R2 TBSc Cycle Even UniformHand RimOpt',field='other',ref='Hand')
    assert all(t['confirmatory']=='1' for t in r)
    return tab('对照 独赢/独负 抵达差 95%区间 风险差 上界 达标',r,
        ['other',lambda x:x['success_plus']+'/'+x['success_minus'],'success_d.d',lambda x:ci(x,'success'),'risk_d.d','risk_upper95.d',lambda x:'是' if int(x['passes']) else '否'])
@register('trn_valid')
def trval():
    rows=[]
    for k,d,z in atwo('transit',TVAL):
        rows.append([k,d['success'],d['risk'],z['success'],z['risk'],z['positive'],z['missing'],
                     z['budget'],z['deadline'],int(z['endpoint'])+int(z['path'])])
    return tab('规则 开发达 开发险 抵达 风险 取证 缺证 耗尽 早停 无解',rows)


@register('trn_review')
def trn_review():
    a=data('transit_review/counts')
    return tab('顺序 入口 原5 原1 原0.25 短5 短1 短0.25 不足 有替代',a,
      'tag near full6 full30 full120 short6 short30 short120 lost alternate')
@register('trn_layer')
def t_layer():
    a=select('transit_layers/proof','U5 U1')
    return tab('方法 横移 竖移 条目 来源 余量 穷举余量 层号 扇区号',a,'tag dx.v3 dz.v3 entries pixels slack.v3 slack_all.v3 critical_layer critical_sector')
@register('dsp_evidence')
def devidence():
    r=select('dispatch_dev/timing_summary','6 7 8',field='first',type='all')
    return tab('首证 例数 首证余量 八次余量 中心差 无变动 抵达 进给不足',r,'first n surplus_first.v2 surplus_all.v2 shift_change.v2 aligned success deficit')


DVAL='D1 First Half Third TwoThird Cap6 Cap7 Equal7 Late7 Plus Cache'
@register('dsp_validation')
def dspval():
    out=[]
    for r in select('curve_dispatch_val/conditions',DVAL,cell='joint'):
        assert int(r['episodes'])==384
        u=one('results/curve_dispatch_val/primary',tag=r['tag'])
        assert r['success']==u['success_n'] and r['risk']==u['risk_n']
        out.append([r['tag'],r['success'],r['risk'],r['withheld'],r['budget'],int(r['path'])+int(r['endpoint']),
                    val(r['images']),r['late_win'],val(r['q_motion']),val(r['cables_mm'],1)])
    return tab('规则 抵达 风险 缺证 耗尽 无解 探视 末段 关节 绳程',out)
@register('dsp_swapval')
def dspval2():
    r=select('curve_dispatch_val/swaps','D1 First Half')
    assert all(x['cap']==x['cap_other'] and x['images']==x['images_other'] for x in r)
    return tab('规则 换视数 改变数 实测达 交换达 抵达差 95%区间',r,
        ['tag','images','changes','success','success_other','success_d.d',lambda t:ci(t,'success')])

