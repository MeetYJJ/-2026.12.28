#!/usr/bin/python3
"""Evidence for continuous-arc point-field and cross-sectional guidance."""
from compose import *
@register('wactune')
def tunew():
    spec=read(source('workarc/spec.json'))['parameters']
    chosen=read(source('analysis/workarc_tune/selected.json'))
    rows=[]
    for k in 'Work VisualWork LPax LPvis LPmix'.split():
        pick=one('workarc_tune/choices',group=k)
        ids=[pick['selected'],pick['max_success_id']]
        pp=chosen[k]
        assert spec[ids[0]]==pp
        def score(name):
            r=one('workarc_tune/overall',tag=name)
            assert r['episodes']=='144'
            return [name[-2:],r['successes'],int(r['fail_contact'])+int(r['fail_uncertified'])]
        p,q=map(score,ids)
        assert int(144*float(pick['success'])+.5)==int(p[1])
        assert int(144*float(pick['risk'])+.5)==p[2]
        assert int(144*float(pick['max_success'])+.5)==int(q[1])
        assert int(144*float(pick['max_risk'])+.5)==q[2]
        rows.append([k,pp['rho'],pp['ratio'],*p,*q])
    return tab('方法 作用径 排斥系数 选档 抵达 风险 峰档 抵达 风险',rows)
@register('sec_params')
def sec_params():
    x=read(source('plane/spec.json'))['tune']
    res=[]
    for n in range(8):
        k='%02d'%n
        a,b=x['Plane_'+k],x['Flow_'+k]
        assert all(a[c]==b[c] for c in a if c!='method')
        res.append([k]+[a[z] for z in ['D','B','b','delta','a']]+[format(a['K'],'.5g')]+[
            ('试验','仿真','试验放大','仿真放大','短程无滤波','远程无滤波','短程滤波','远程滤波')[n]])
    return tab('档 D B b δ a K 适配设置',res)


def idw(t):
    return {'Active':'R2','VisualWork':'视觉总功','RayForce':'视觉功加停','RayTBS':'触须加停','Ray':'R2 加停'}.get(t,t)
@register('wacmain')
def resw():
    tags='Active P0 P0F Work VisualWork LPax LPvis LPmix Contour Q8 TBSc R4'
    r=select('results/workarc_test/all',tags)
    a=[]
    for t in r:
        q=one('workarc_test/overall',tag=t['tag'])
        assert q['episodes']==t['episodes']=='2400'
        rest=int(t['episodes'])-int(t['success_n'])-int(t['risk_n'])-int(q['fail_no_endpoint'])-int(q['fail_budget'])
        a.append([idw(t['tag']),t['success_n'],t['risk_n'],q['fail_no_endpoint'],q['fail_budget'],rest,
              pct(t['gain'],1),val(t['q_motion'],2),val(t['sum_abs_spool'],1),val(t['time_mean_online_frame'],1)])
    return tab('策略 抵达 风险 无端点 帧限 余项 新增 关节 绳程 耗时',a)
@register('waceff')
def effectw():
    tags='Work VisualWork LPax LPvis LPmix'
    r=select('results/workarc_test/effects',tags,field='other',ref='Active')
    out=[]
    for q in r:
        t=one('results/workarc_test/robust',ref='Active',other=q['other'])
        assert q['passes']=='1' and float(t['holm_exact'])<=5.e-67
        out.append([idw(q['other']),q['success_plus'],q['success_minus'],pp(q['success_d']),ci(q,'success'),
              pp(q['risk_d']),pp(q['risk_upper95']),pp(t['risk_upper'])])
    return tab('对照 仅本法 仅对照 抵达差 区间 风险差 单侧界 同时界',out)
@register('wacstop')
def wacstop():
    pool=[]
    for label,k in [('有见证','workarc_test'),('未筛选','workarc_plain')]:
        for tag in ('Ray','RayTBS','RayForce'):
            x=one(k+'/truncations',family='all',tag=tag)
            core=one('results/'+k+'/all',tag=x['base']);ext=one('results/'+k+'/all',tag=tag)
            assert int(core['success_n'])-int(ext['success_n'])==int(x['lost'])
            assert int(core['risk_n'])-int(ext['risk_n'])==int(x['avoided'])
            assert int(x['stop'])==int(x['lost'])+int(x['avoided'])+int(x['unused'])
            def paired(key):return core[key]+' / '+ext[key]
            pool.append([label,idw(x['base']),x['stop'],x['lost'],x['avoided'],x['unused'],
                         paired('success_n'),paired('risk_n')])
    return tab('条件 基础策略 停止 损失 避险 其余 抵达前后 风险前后',pool)


@register('wac_peak')
def topwork():
    spec=read(source('audit/peak.json'))
    rows=[]
    for key in ('Work','VisualWork','LPax','LPvis','LPmix'):
        label=spec[key]['selected']
        def item(v):return one('results/curve_peak/all',tag=v)
        a,b=item(key),item(label)
        e=one('results/curve_peak/effects',ref='Active',other=label)
        assert int(a['episodes'])==int(b['episodes'])==2400
        rows.append([idw(key),a['success_n'],b['success_n'],a['risk_n'],b['risk_n'],pct(b['gain']),
                  val(b['q_motion']),val(b['sum_abs_spool'],1),pp(e['success_d']),ci(e,'success')])
    return tab('总功 原达 峰达 原险 峰险 新增 关节 绳程 差值 区间',rows)


@register('wac_unscreened')
def unscreened():
    tags='Active Ray TBSc RayTBS VisualWork RayForce Work LPax LPvis LPmix P0 P0F R4 Q8 Contour'
    rows=[]
    for v in select('results/workarc_plain/all',tags):
        t=v['tag'];g=one('workarc_plain/overall',tag=t)
        assert v['episodes']==g['episodes']=='5120'
        others=int(v['episodes'])-int(v['success_n'])-int(v['risk_n'])
        assert others>=0
        rows.append([idw(t),v['success_n'],v['contact_n'],g['fail_uncertified'],others,
               pct(v['gain'],2),val(v['q_motion'],2),val(v['sum_abs_spool'],1),val(v['time_mean_decision'],2)])
    return tab('策略 抵达 接触 未证 其余 新增 角运动 绳量 决策',rows)

@register('wac_proof')
def proof():
    rows=[]
    for tag in ('Ray','RayTBS','RayForce'):
        x=one('workarc_plain/truncations',family='all',tag=tag)
        for b in (1,0):
            v=one('results/workarc_plain/stops_by_proof',tag=tag,blocked=b)
            y=one('results/workarc_plain/by_proof',tag=tag,blocked=b)
            assert y['episodes']==v['n'] and v['remaining']==y['risk_n']
            rows.append([idw(x['base']),('必堵' if b else '未定'),v['n'],v['stop'],v['lost'],
                      v['avoided'],v['remaining'],v['unused'],y['success_n']])
    return tab('原选向 条件 回合 停止 损失 避险 余险 其余 抵达',rows)

@register('wac_unfx')
def unfx():
    rows=[]
    for a,b in [('Active','TBSc'),('Active','VisualWork'),('Ray','Active'),
            ('RayTBS','TBSc'),('RayForce','VisualWork'),('Ray','RayTBS'),('Ray','RayForce')]:
        v=one('results/workarc_plain/effects',ref=a,other=b)
        assert v['episodes']=='5120' and v['confirmatory']=='0'
        rows.append([a+'−'+b,pp(v['success_d'],2),ci(v,'success'),
                     pp(v['risk_d'],2),ci(v,'risk'),pp(v['gain_d'],2)])
    return tab('配对 抵达差 抵达区间 风险差 风险区间 新增差',rows)


@register('wall_methods')
def w_endpoint():
    order='P0 P0F Active R4 Ray TBSc VisualWork'
    records=select('first_wall/summary',order,width=0)
    for r in records:
        v=one('results/workarc_plain/all',tag=r['tag'])
        assert r['complete']==r['initial'] and r['contact']==v['contact_n']
    return tab('方法 指令 横移 纵移 余量 首接触 接触 侧壁 抵达',records,
        [lambda r:idw(r['tag']),'initial','median.v2','advance.v2','lb.v2','first','contact','wall','success'])
@register('wall_width')
def w_width():
    r=select('first_wall/summary','88 104 128 154',field='width',tag='P0')
    assert all(x['first']==x['first_wall']==x['end_contact']==x['rim']==x['tip']==x['blind'] for x in r)
    return tab('管宽 横移P10 中位 P90 纵移 首接触 端点侵入 最近侧壁 视锥差',r,
               'width q10.v1 median.v1 q90.v1 advance.v1 first end_contact end_wall blind_min.v1')


SEC='results/curve_plane/'
SECM='R2 Plane Flow PlaneExp FlowExp PlaneSim FlowSim PlaneZero FlowZero TBSc Contour Q8'
@register('sec_tune')
def tuned_grid():
    rows=[]
    for i in range(8):
        z=[f'{i:02d}']
        for name in ['Plane','Flow']:
            t=name+'_'+z[0]
            q=one('curve_plane_tune/overall',tag=t)
            n=int(q['successes']);nr=int(q['fail_contact'])+int(q['fail_uncertified'])
            assert int(q['episodes'])==144
            z.extend([n,nr,n-2*nr,'选用' if one('curve_plane_tune/choices',group=name)['selected']==t else '—'])
        rows.append(z)
    return tab('档 P抵达 P风险 P净分 P选择 V抵达 V风险 V净分 V选择',rows)
@register('sec_res')
def sec_main():
    a=[]
    for t in SECM.split():
        z=one(SEC+'all',tag=t);v=one('curve_plane/overall',tag=t)
        assert z['success_n']==v['successes'] and z['episodes']=='2400'
        f=[int(v['fail_'+i]) for i in ('no_endpoint','path_budget','feed_cap','budget')]
        assert int(z['success_n'])+int(z['risk_n'])+sum(f)==2400
        a.append([t,z['success_n'],z['risk_n'],*f,pct(z['gain']),val(z['q_motion']),val(z['sum_abs_spool'],1),val(z['time_mean_online_frame'],2)])
    return tab('方法 抵达 风险 无端点 路径 行程 帧限 新增 关节 绳程 耗时',a)
@register('sec_d')
def sec_change():
    rows=[]
    for t in ['Plane','Flow','TBSc']:
        for f,s in [('all','合计'),('port','斜孔'),('coil','旋管')]:
            r=one(SEC+('effects' if f=='all' else 'by_family'),ref='R2',other=t,family=f)
            g=[one(SEC+'all',tag=k) if f=='all' else one(SEC+'group',tag=k,family=f) for k in ['R2',t]]
            assert int(g[0]['success_n'])-int(g[1]['success_n'])==int(r['success_plus'])-int(r['success_minus'])
            rows.append([t,s,g[0]['success_n'],g[1]['success_n'],r['success_plus'],r['success_minus'],
                         pp(r['success_d']),ci(r,'success'),pp(r['risk_d']),pp(r['gain_d'])])
    return tab('对照 条件 R2 对照达 仅R2 仅对照 抵达差 区间 风险差 新增差',rows)
@register('sec_signal')
def section_signal():
    a=[]
    for k in 'Plane Flow PlaneExp FlowExp PlaneSim FlowSim PlaneZero FlowZero'.split():
        r=one('curve_plane/section',family='all',tag=k)
        n=int(r['steps'])
        assert int(r['empty'])+int(r['nonempty'])==n
        a.append([k,n,r['empty'],pct(r['empty_rate']),val(float(r['total'])/n,1),
                  r['turns'],r['any_turn'],val(math.degrees(float(r['mean_rad'])),3)])
    return tab('方法 决策数 空截面 空比例 均点数 非零角 回合数 平均角',a)
@register('sec_grid')
def expanded_setting():
    d=[]
    for j,r in enumerate(data('section_grid/within')):
        assert int(r['setting'])==j
        p=one('section_grid/fixed',spec='Plane_%02d'%j)
        v=one('section_grid/fixed',spec='Flow_%02d'%j)
        assert p['success']==r['plane'] and v['success']==r['flow']
        d.append([j,r['plane'],r['flow'],r['plane_risk'],r['flow_risk'],r['p_only'],r['f_only'],
                  pp(r['diff']),pp(p['diff']),pp(v['diff'])])
    return tab('档 P抵达 V抵达 P风险 V风险 仅P 仅V P−V R2−P R2−V',d)
@register('sec_bounds')
def choice_bounds():
    return tab('接口 固定最优 分格最高 逐例并集 R2抵达 仅R2 仅并集',data('section_grid/ceilings'),
               ['group','fixed','cells','union','reference','without','opposite'])

