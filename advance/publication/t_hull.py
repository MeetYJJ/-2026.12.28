"""Tables for the separate hypothesis about a straight convex entry."""
from compose import *
@register('envelope')
def envelope():
    r=select('hull_profile/enclosure','0.0 4.0 8.0 12.0 14.0',field='offset')
    return tab('偏移模长 单段偏角/° 末端纵深 直接采样 解析上界 证明半径',r,
               ['offset.v1',lambda q:val(math.degrees(float(q['theta'])),3),'terminal_y.v3','sampled.v3','analytic.v3','required.v3'])
@register('probe_diagnosis')
def hg00():
    r=select('curve_hull_recheck/support_patterns','Hull Rim Even',kind='convex')
    return tab('策略 出证数 预测减少 实际减少 平均空档/° 缺证方向数 首层缺口数',r,
             'tag positive forecast.v1 realized.v1 gap.v1 missing.v2 miss0.v2')
@register('contact_arc')
def contact_arc():
    r=data('hull_profile/first_contact')
    return tab('母场景 首触段 区间左端 解析根 区间右端 臂头纵深',r,
               [lambda t:t['id'].split('_')[-1],lambda t: str(int(t['link'])+1),'left.v6','feed.v6','right.v6','tip.v3'])


@register('blind_entry')
def blind_entry():
    raw=data('hidden_rod/witnesses')
    order=['Hull','Rim','Even','Cycle','All']
    def line(q):
        j=q['variant'];t=q['method']
        selected=order[:4] if t=='All' else [t]
        b=data('hidden_rod/results',idx=j)
        assert len(b)==13
        def count_out(status):return sum(v['status']==status for v in b)
        hit=[v for v in b if v['tag'].replace('Plus','') in selected]
        assert len(hit)==2*len(selected) and all(x['targeted']=='1' and x['contact']=='1' for x in hit)
        evidence=min(float(r['cone_sep']) for r in hit)
        return [j,'共同' if t=='All' else t,val(q['radius'],2),val(q['phi'],1),val(q['l'],2),
                val(evidence,4),str(count_out('success')),str(count_out('contact')),str(count_out('no_endpoint')+count_out('stuck'))]
    return tab('编号 目标 半径 极角/° 内端距 分离余量 抵达 接触 其余',[line(v) for v in raw])


@register('hull_dev')
def hull_development():
    r=select('curve_hull_dev/coverage','Hull_06 Even_06 Rim_06 Even_04 Rim_04 Fixed_05')
    return tab('类别 环半径 初相/° 抵达 正判 复位超限 平均空档/°',r,
      ['tag','ring.v0','phase.v1','success','positive',
       lambda x:one('curve_hull_dev/return_total',tag=x['tag'],kind='convex')['violated'],'mean.v1'])

@register('reset_dev')
def reset_dev():
    r=data('curve_hull_dev/return_step.csv.gz',blocked_alignment=1,kind='convex')
    assert len(r)==3 and all(x['id']=='hull_982102' and x['idx']=='3' for x in r)
    return tab('类别 光心偏移 单段弯角/° 判据余量 峰值收放 超额 绳号',r,
      ['tag','lens.v2',lambda t:val(math.degrees(float(t['alpha'])),2),'slack.v3','peak.v3',
      lambda t:val(float(t['peak'])-7,3),'cord'])


@register('hgval')
def pick_cycle():
    valset=read(source('hull/resolved.json'))['val']
    pick=read(source('analysis/curve_hull_val/selection.json'))
    assert (pick['ref'],pick['ds'],pick['dr'],pick['n'])==('Cycle',30,0,288)
    rows=[]
    for tag in 'Hull Cycle Even Rim EvenOpt RimOpt Fixed'.split():
        sel=valset[tag]
        d=one('curve_hull_val/gate_totals',tag=tag,section='convex')
        p=one('curve_hull_val/gate_totals',tag=tag,section='pin')
        for k,v in [('open',48),('closed',0)]:
            x=one('curve_hull_val/gate_totals',tag=tag,section=k)
            assert int(x['positive'])==v==int(x['success']) and x['risk']=='0'
        assert d['risk']=='0' and p['positive']=='48'
        rows.append([tag,count(sel['ring']),val(sel['phase'],1),d['positive'],d['certified_failure'],d['success'],
                      p['false_disk'],p['success'],p['risk']])
    return tab('方法 半径 初相 正判 正判未达 抵达 误包络 柱抵达 柱风险',rows)


HG2='results/curve_hull_test/'
MAINPH='Hull Cycle Even EvenOpt Rim RimOpt Fixed Drop'
FREEPH='HullTry CycleTry EvenTry RimTry FixedTry DropTry NoLook'
REFPH='R2 R4 TBSc Contour Q8'
@register('hgfinal')
def final_certs():
    result=[]
    for t in MAINPH.split():
        r=one(HG2+'all',tag=t)
        q=one('curve_hull_test/gate_totals',tag=t,section='convex')
        assert r['risk_n']==q['risk']=='0' and r['success_n']==q['success']
        assert int(q['positive'])==int(q['certified_failure'])+int(q['success'])
        result.append([t,q['positive'],q['unsupported'],q['certified_failure'],r['success_n'],pct(r['success']),
           pct(r['gain']),val(r['q_motion'],2),val(r['sum_abs_spool'],1),val(r['time_mean_online_frame'],2)])
    return tab('方法 正判 缺证 判后未达 抵达 比例 新增 关节 绳程 耗时',result)
@register('hgprim')
def final_effect():
    result=[]
    for t in ['Even','Rim','R2','Hull','EvenOpt','RimOpt']:
        r=one(HG2+'effects',ref='Cycle',other=t)
        planned=r['confirmatory']=='1'
        assert planned==(t in ['Even','Rim','R2'])
        value='—'
        if planned:
            value='<0.001' if float(r['p_holm'])<.001 else val(r['p_holm'],3)
        result.append([t,r['success_plus'],r['success_minus'],pp(r['success_d']),ci(r,'success'),value,
              pp(r['risk_d']),pp(r['risk_upper95']),('通过' if r['passes']=='1' else '未过') if planned else '描述'])
    return tab('对照 仅本法 仅对照 抵达差 双侧区间 校正概率 风险差 上界 结论',result)
@register('hgtry')
def final_free():
    rows=select(HG2+'all',FREEPH+' '+REFPH)
    out=[]
    for r in rows:
        t=r['tag'];q=one('curve_hull_test/gate_totals',tag=t,section='convex')
        x=one(HG2+'by_difficulty',tag=t,section='axis_contact')
        assert r['success_n']==q['success'] and r['risk_n']==q['risk']
        out.append([t,r['success_n'],r['risk_n'],int(r['risk_n'])-int(r['contact_n']),x['success_n'],x['risk_n'],
            pct(r['gain']),val(r['q_motion']),val(r['sum_abs_spool'],1),val(r['time_mean_online_frame'],2)])
    return tab('方法 抵达 风险 未证 需移达 需移险 新增 关节 绳程 耗时',out)
@register('hgneg')
def outside():
    a=[]
    for t in 'Cycle Hull Even Rim EvenOpt RimOpt Fixed FixedTry DropTry R2 R4 TBSc'.split():
        q=[one(HG2+'by_cell',tag=t,variant=i) for i in (6,7,8)]
        r=one('curve_hull_test/gate_totals',tag=t,section='pin')
        assert q[-1]['success_n']==r['success'] and q[-1]['risk_n']==r['risk']
        c=t not in ('DropTry','R2','R4','TBSc')
        a.append([t,q[0]['success_n'],q[1]['risk_n'],r['positive'] if c else '—',r['false_disk'] if c else '—',
                  r['unsafe_dropped'] if c else '—',r['moved'],r['success'],r['risk']])
    return tab('方法 开放抵达 封板风险 正判 误包络 直段侵入 有送进 抵达 风险',a)
@register('hgveto')
def veto():
    out=[]
    for k,lab in [('convex','凸孔'),('open','开放'),('closed','封闭'),('pin','小柱')]:
        q=one('curve_hull_veto/summary_veto',kind=k)
        x=one('curve_hull_test/gate_totals',tag='Cycle',section=k)
        assert q['n']==x['episodes'] and q['success']==x['success'] and q['risk']==x['risk']
        assert int(q['arrive'])+int(q['lost'])==int(q['success']) and int(q['leftover'])+int(q['avoided'])==int(q['risk'])
        out.append([lab]+[q[c] for c in 'n positive disk surface stops lost avoided arrive leftover'.split()])
    return tab('组别 总数 正判 圆内 层内 叫停 失达 避险 抵达 余险',out)


@register('additional')
def extra_plate():
    a=[]
    for t in ['Fixed','Even','Hull','Rim','Cycle']:
        q=one('support_add/decomposition',tag=t,width=68)
        r=one('support_add/sensor',tag=t,width=68)
        assert q['n']=='320' and int(r['paths'])==640 and r['raw1_raw3_inc']=='0'
        assert int(q['raw33'])-int(q['raw11'])==float(q['raw_e'])+float(q['raw_t'])
        a.append([t]+[q[c] for c in 'raw11 raw31 raw13 raw33'.split()]
                 +['%+.1f'%float(q[c]) for c in ['raw_e','raw_t']]+[q['y1'],q['y3']])
    return tab('方法 H11 H31 H13 H33 环境项 轨迹项 一板达 三板达',a)
@register('sup_nest')
def exact_nested():
    a=[]
    for w in ['68','76','92','all']:
        q=one('support_add/sensor',tag='all',width=w)
        assert q['all1_common_inc']==q['raw1_raw3_inc']==q['all1_all3_inc']==q['exact_shift_up']==q['lost']==q['extra']=='0'
        a.append([w if w!='all' else '合计',q['paths'],q['nearer'],q['raw_shift_up'],q['raw_shift_down'],
                  q['raw1_raw3_dec'],q['all1_all3_dec'],q['raw1_all1_inc'],q['raw3_all3_inc']])
    return tab('孔径 轨迹 变近像素 支持升 支持降 失证 逐线失证 一板补 三板补',a)


@register('hgcontrol')
def ctl_pairs():
    rootname='curve_hull_test/'
    out=[]
    for t in 'Cycle Hull Even Rim Fixed'.split():
        q=one(rootname+'view_totals',kind='convex',ref=t,other=t+'Try')
        z=one(rootname+'return_total',kind='convex',tag=t)
        assert q['n']==q['views']=='1920'
        assert q['cert']==q['complete']==z['positive_issued']
        assert q['wins']=='0'
        steps=data(rootname+'return_step.csv.gz',kind='convex',tag=t,positive=1,issued=1)
        later=[r for r in steps if r['success']==r['refused']=='0']
        assert len(steps)==int(z['positive_issued'])==int(z['stopped'])+len(later)+int(q['xs'])
        for r in later:
            assert digest(source(r['file']))==r['source']
            x=read(r['file'])[int(r['idx'])]
            assert x['summary']['status']=='no_endpoint' and x['summary']['feed']==24.
            p=x['steps'][-1]['plan']
            assert p['reasons']['known_end']==1 and p['margin']==.8
        out.append([t,q['cert'],int(q['n'])-int(q['cert']),z['stopped'],z['violated'],val(z['max_step'],3),
                    q['xs'],q['ys'],q['losses'],q['yr']])
    return tab('策略 正判 缺证 回位停 超绳程 最大绳量 有证达 试进达 加达 试进险',out)
@register('hgviews')
def views():
    ls=[]
    for t,k in [('Cycle','Hull'),('Cycle','Even'),('Fixed','Drop'),('FixedTry','DropTry')]:
        q=one('curve_hull_test/view_totals',kind='convex',ref=t,other=k)
        assert q['n']=='1920'
        ls.append([t,k,q['views'],q['lost'],q['additional'],q['wins'],q['losses'],q['risk_more'],q['risk_less']])
    return tab('甲 乙 同探视 甲独证 乙独证 甲独达 乙独达 甲独险 乙独险',ls)

