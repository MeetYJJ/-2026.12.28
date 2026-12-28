from compose import *
fails={'contact':'隐障接触','path_budget':'局部失败','budget':'帧耗尽','no_endpoint':'无端点','all':'合计'}
@register('timing_slots')
def slots():
    rows=[one('redirect/timing_summary',original=k) for k in fails]
    assert sum(int(r['states']) for r in rows[:-1])==735
    return tab('原结局 回合 决策帧 可恢复帧 首拍 末拍 末三拍 第二名 间断',rows,
         [lambda r:fails[r['original']]]+'n states states_fixed at_initial at_final last3 rank2 broken'.split())
@register('one_change')
def delta():
    q=data('redirect/actions.csv.gz',key='duct_520071_12',tick=10)
    rows=sorted([r for r in q if int(r['selected']) or int(r['success'])],key=lambda r:int(r['rank']))
    assert len(rows)==3 and [int(r['slot']) for r in rows]==[75,58,111]
    return tab('槽位 名次 得分 送进 初增 总增 末坐标 帧数 结局',rows,
              ['slot',lambda r:str(1+int(r['rank'])),'score.v2','ds.c','next_gain','net_gain','y.v2','frames',
               lambda r:'抵达' if int(r['success']) else fails[r['status']]])

@register('memory_parts')
def single_component():
    all0=one('rejoin/totals',group='all');ok=one('rejoin/totals',group='ok')
    assert int(all0['n'])==149 and int(ok['n'])==34
    assert not any(int(all0[k]) for k in 'physical_slot physical_result physical_status'.split())
    def cell(r,col,k):return r[col+'_'+k]+' / '+r[col+'_'+k+'_cases']
    parts={'M':'M　测量与地图','V':'V　已访位姿','T':'T　送进轨迹','U':'U　上次方向'}
    return tab('替换内容 单换后改令 单换后抵达 恢复支单换即达 恢复支还原失效',
            [[v,cell(all0,'act',k),cell(all0,'alone',k),cell(ok,'alone',k),cell(ok,'necessary',k)]
            for k,v in parts.items()])
@register('join_twelve')
def memory_case():
    q=data('rejoin/cross.csv.gz',key='duct_520071_12',t=10,slot=111,physical=0)
    assert len(q)==16 and sum(int(r['s']) for r in q)==4 and all(int(r['j'])==12 for r in q)
    assert all(int(r['s'])==int(r['V']==r['T']=='1') for r in q)
    rows=[r for r in q if r['mask'] in ('0000','1000','0010','0100','0110','1111')]
    return tab('取自替换支 已测点 去重 首槽 中点尝试 末坐标 后缀帧 结局',rows,
            [lambda r:''.join(k for k in 'MVTU' if int(r[k])) or '无','points','repeat','chosen','bridges','next_y.v2','len',
             lambda r:'抵达' if int(r['s']) else fails[r['outcome']]])


def ranking_strata(src):
    groups={'same':'同分','small':'分差小','large':'分差大','short':'不足两项','all':'总计'}
    rows=[one(src+'/strata',group=k) for k in groups]
    assert sum(int(x['n']) for x in rows[:-1])==int(rows[-1]['n'])
    return tab('首拍 场景 实际改动 回退 独达甲 独达乙 抵达甲 抵达乙 风险甲 风险乙',rows,
           [lambda r:groups[r['group']]]+'n switched fallback only_a only_b s_a s_b r_a r_b'.split())
def ranking_effect(src):
    x=one('results/'+src+'/effects',other='Swap')
    field=[('抵达率 / 百分点','success',100,3),('风险率 / 百分点','risk',100,3),
           ('新增覆盖 / 百分点','gain',100,3),('末坐标 / mm','y',1,3),
           ('关节运动 / rad','q_motion',1,4),('绳程总量 / mm','sum_abs_spool',1,3)]
    return tab('指标 原序 换序 差值 差值的95%区间',
        [[c,val(x[k+'_ref'],n,m),val(x[k+'_other'],n,m),val(x[k+'_d'],n,m,True),ci(x,k,m,n)]for c,k,m,n in field])
@register('swap_uj')
def swap_uj():return ranking_strata('opening')
@register('swap_uj_cost')
def swap_uj_cost():return ranking_effect('opening')
@register('swap_arc')
def swap_arc():return ranking_strata('curve_first')
@register('swap_arc_cost')
def swap_arc_cost():return ranking_effect('curve_first')


@register('two_plates')
def two_plates():
    result=[]
    for tag in ('R2','Swap'):
        bins=[]
        for code in 'ABCD':
            q=data('partition/diagnosis/outcomes',tag=tag,arm=code)
            assert len(q)==2 and q[0]['stream']!=q[1]['stream']
            assert all(q[0][k]==q[1][k] for k in 'first env image end_y initial status frames hit'.split())
            z=q[0]
            bins.append(({'success':'抵达','contact':'接触','budget':'帧尽'}[z['status']])+' '+val(z['end_y']))
        result.append([tag,*bins])
    return tab('首拍 A（1，1） B（2，1） C（1，2） D（2，2）',result)
@register('flip_scores')
def flip_scores():
    q=data('partition/diagnosis/scores')
    stream=q[0]['stream'];rows=[]
    for tag in ['R2','Swap']:
        s=data('partition/diagnosis/scores',tag=tag,stream=stream)
        for z in [r for r in s if r['env']=='A']:
            a,b=[r for r in s if r['slot']==z['slot']]
            assert a['env']=='A' and b['env']=='D'
            assert a['nominal']==b['nominal'] and a['endpoint']==b['endpoint']
            rows.append([tag,a['slot'],count(a['ds']),val(a['nominal'],3),val(a['margin'],3),
                   val(b['margin'],3),val(a['endpoint'],3),str(a['frame'])+' / '+str(b['frame'])])
    return tab('首拍 槽号 送进 其余项 一片余量 两片余量 端点隙 来源帧',rows)


@register('rescue_auc')
def rescued_pair_credit():
    terms={'score':'原有评分','gap':'端点整臂余量','ds':'送进量','next_gain':'下帧实得'}
    rr=[]
    for k,label in terms.items():
        for same in [0,1]:
            if same and k=='ds':continue
            x=one('redirect/rank_pairs',method=k,equal=same,origin='all')
            assert int(x['cases'])==43
            rr.append([label,'相同' if same else '不限',x['states'],x['n'],x['t'],pct(x['rate']),pct(x['macro'])])
    return tab('比较量 送进量 可比帧 配对数 同值对 按对 按帧',rr)


PLATE_TAGS=['R2','Swap','TBSc','Contour','Q8']
@register('plate_box')
def result_box():
    rows=select('partition/totals',' '.join(PLATE_TAGS),width='all')
    def joint(k):return lambda r:r[k+'_success']+' / '+r[k+'_risk']
    for r in rows:
        assert r['AD_initial_seen']==r['n']=='800' and all(int(r[k+'_unproved'])==0 for k in 'ABCD')
    return tab('算法 A B C D 原六片 首命令变 换流变',rows,['tag']+[joint(k) for k in 'ABCDO']+['AD_initial_move','DO_move'])
@register('plate_effect')
def result_sense():
    def diff(r):return f"{int(r['plus'])-int(r['minus']):+d}".replace('-','−').replace('+0','0')
    rows=[]
    for k in PLATE_TAGS:
        effects={t:one('partition/effect',tag=k,width='all',field='success',pair=t) for t in 'BA DB CA DC DA'.split()}
        assert effects['BA']['plus']==effects['DC']['plus']=='0'
        a=effects['DA'];rows.append([k]+[diff(v) for v in effects.values()]+[a['plus']+' / '+a['minus'],
            pp(a['mean']),'［'+val(a['lo'],2,100)+'，'+val(a['hi'],2,100)+'］'])
    return tab('算法 B−A D−B C−A D−C D−A 增/失 率差 95%区间',rows)

