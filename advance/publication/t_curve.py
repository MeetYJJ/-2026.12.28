#!/usr/bin/python3
from compose import *
def risk_n(row):
    return int(row['fail_contact'])+int(row['fail_uncertified'])
@register('pcc_general')
def general():
    a=[]
    for name in 'Straight Axial Q8 Deep Contour TBSc H0 R2 R4 Masked'.split():
        rows=[one(g+'/overall',tag=name+k) for g,k in [('flex_rigid',''),('flex_arc',''),('flex_arc','_avg')]]
        assert all(int(z['episodes'])==2048 for z in rows)
        a.append([name]+[r['successes'] for r in rows]+[risk_n(r) for r in rows])
    return tab(['方法','杆抵达','弧抵达','平抵达','杆风险','弧风险','平风险'],a)
def label(k):
    return ('平' if k.endswith('_avg') else '弧' if k.startswith('PCC_') else '杆')+' '+k.replace('PCC_','').replace('_avg','')
@register('pcc_pairs')
def pairs():
    a=[]
    for name in ['PCC_R2','PCC_R2_avg']:
        postfix='_avg' if name.endswith('_avg') else ''
        for other in (['R2']+(['PCC_R2'] if postfix else [])+['PCC_'+k+postfix for k in ('Q8','Contour','TBSc','R4')]):
            d=one('results/pcc/effects',ref=name,other=other)
            a.append([label(name),label(other),pp(d['success_d']),ci(d,'success'),pp(d['risk_d']),ci(d,'risk')])
    return tab(['参照','扣除','抵达差','95% 区间','风险差','95% 区间'],a)
@register('pcc_parts')
def parts():
    tags='R2 R4 TBSc Q8 Contour'
    a=[]
    for name in tags.split():
        for suffix in ('','_avg'):
            r=one('flex_arc/overall',tag=name+suffix)
            failures=[int(r['fail_'+k]) for k in ('no_endpoint','path_budget','budget')]
            assert sum(failures)+risk_n(r)+int(r['successes'])==int(r['episodes'])
            a.append([label('PCC_'+name+suffix)]+failures+[risk_n(r),val(r['q_motion'],2),val(r['sum_abs_spool'],1)])
    return tab(['弧段模型','无端点','无路径','耗尽','风险','角运动','绳程'],a)
@register('arc_recheck')
def arc_recheck():
    z=data('arc_guard/flex_arc/totals')
    def count_all(z,k):return sum(int(r[k]) for r in z)
    a=[]
    for x,word in enumerate(('逐点','平滑')):
        v=[r for r in z if r['tag'].endswith('_avg')==bool(x)]
        assert len(v)==10
        a.append([word]+[count_all(v,k) for k in ('n','steps','via','contact','uncertified','unproved')])
    a.append(['合计']+[sum(v[k] for v in a) for k in range(1,len(a[0]))])
    return tab('跟随 回合 执行边 中继 接触 未认证 疑点',a)
@register('cc_setup')
def cc_setup():
    a=[]
    cfg=read(source('curve/early.json'))
    for name,s in cfg['worlds'].items():
        if name=='curve_transfer':continue
        assert 'design' in s
    for r in data('curve_fits/overall'):
        k=r['tag'];f=cfg['fits'][k]['options']['override']['task']['fit']
        a.append([k,f['curve'],f['movement'],r['successes'],risk_n(r),val(r['q_motion'],3),val(r['sum_abs_spool'],2)])
    return tab(['编号','λ','μ','抵达','风险','角运动 rad','绝对绳程 mm'],a)
@register('cc_early')
def cc_early():
    z=select('curve_dev/overall','Exact Mean FixedR2 R2 H0 TBSc Q8 Contour Deep R4 Masked')
    return tab(['方法','抵达','风险','无端点','帧耗尽','角运动','绝对绳程','决策 ms'],z,
          ['tag','successes',risk_n,'fail_no_endpoint','fail_budget','q_motion.v2','sum_abs_spool.v1','time_mean_decision.v2'])


@register('cc_sight')
def cc_sight():
    def line(where,name,label):
        s=one(where+'/screens',tag=name)
        r=one(where+'/overall',tag=name)
        return [label]+[s[k] for k in ('choices','positive','visible','sum_predicted','revisited')]+[r['successes'],risk_n(r)]
    a=[line('curve_sight_tune','Sight_%02d'%i,('近' if i<4 else '远')+' '+['0.5','2','8','24'][i%4]) for i in range(8)]
    a.append(line('curve_sight_dev','Sight','开发'))
    return tab('配置 已选 非空 可见 格数 复排 抵达 风险',a)
@register('cc_dual')
def cc_dual():
    a=[]
    for name in 'Sight Long SameD Dual NoCap'.split():
        group='curve_sight_dev' if name=='Sight' else 'curve_look_dev'
        r=one('curve_look_dev/discordance',tag=name,family='all')
        y=one(group+'/overall',tag=name)
        assert int(y['successes'])==int(r['plus'])+int(r['common'])
        a.append([name,r['common'],r['plus'],r['minus'],r['lost_both'],y['successes'],risk_n(y),val(y['time_mean_decision'],2)])
    return tab('方法 同成 挽回 损失 同败 抵达 风险 毫秒',a)


@register('pcc_unfiltered')
def pcc_plain():
    a=[]
    for tag in 'Q8 Contour TBSc R2 R4 Masked'.split():
        s=[];rr=[];rb=[]
        for k in [tag,'PCC_'+tag,'PCC_'+tag+'_avg']:
            q=[one('results/pcc_plain/feasibility',tag=k,blocked=b) for b in ['0','1']]
            assert [int(r['episodes']) for r in q]==[912,368] and int(q[1]['success_n'])==0
            s.append(int(q[0]['success_n']))
            rr.append(int(q[0]['risk_n']))
            rb.append(int(q[1]['risk_n']))
        a.append([tag]+s+[' / '.join(str(z) for z in v) for v in (rr,rb)])
    return tab(['方法','杆抵达','弧抵达','平抵达','未证堵风险','必堵风险'],a)
@register('pcc_plain_pairs')
def plain_pairs():
    a=[]
    for name in ['PCC_R2','PCC_R2_avg']:
        end='_avg' if name.endswith('_avg') else ''
        for other in ['R2']+(['PCC_R2'] if end else [])+['PCC_'+k+end for k in ('Q8','Contour','TBSc')]:
            d=one('results/pcc_plain/effects',ref=name,other=other)
            a.append([label(name),label(other),pp(d['success_d']),ci(d,'success'),pp(d['risk_d']),ci(d,'risk')])
    return tab(['参照','扣除','抵达差','95% 区间','风险差','95% 区间'],a)

