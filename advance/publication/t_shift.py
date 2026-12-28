from compose import *
SHIFT='Space8 R2 Dual TBSc Inverse8 Early Late Space4 Space16 SameD R4 Q8 Contour'
@register('shift_all')
def shfall():
    q=select('results/shift/all',SHIFT)
    for v in q:
        assert int(v['episodes'])==2560
        r=one('shift/overall',tag=v['tag']);assert r['successes']==v['success_n']
    return tab('规则 抵达 风险 覆盖/% 关节/rad 绳程/mm 决策/ms',q,
        'tag success_n risk_n gain.p q_motion.v2 sum_abs_spool.v1 time_mean_decision.v2')
def effects3(run,name='Space8',comparisons='R2 Dual TBSc'):
    d=select('results/'+run+'/effects',comparisons,field='other',ref=name)
    assert all(r['confirmatory']=='1' for r in d)
    return tab('对照 独赢/独负 抵达差 95%区间 风险差 上界 达标',d,['other',lambda r:r['success_plus']+'/'+r['success_minus'],
        'success_d.d',lambda r:ci(r,'success'),'risk_d.d','risk_upper95.d',lambda r:'是' if int(r['passes']) else '否'])
@register('shift_fx')
def shffx():return effects3('shift')
@register('shift_case')
def shift_case():
    rows=[]
    for i in range(8):
        phase='wide-first' if i%2 else 'tight-first'
        d=select('results/shift/by_phase','R2 Dual Space8 R4 TBSc',idx=i,phase=phase)
        assert all(int(v['episodes'])==320 for v in d)
        rows.append([2+4*(i//4),68+8*((i//2)%2),'宽→窄' if i%2 else '窄→宽',*[v['success_n']+'/'+v['risk_n'] for v in d]])
    return tab('片数 窄孔 先后 R2 Dual Space8 R4 TBSc',rows)
@register('shift_gate')
def gate():
    rows=[]
    for phase,label in [('tight-first','窄→宽'),('wide-first','宽→窄')]:
        for n in [2,6]:
            q=one('shift/gate_totals',tag='Space8',count=n,phase=phase)
            u=lambda x:pct(int(q[x+'_far'])/int(q[x]),1)
            rows.append([label,n,u('early'),u('late'),q['eligible'],q['different'],q['switched']])
    return tab('先后 片数 前半/% 后半/% 可判 异于锚点 切换回合',rows)
@register('nav_rigid')
def nav_rigid():
    q=select('results/nav/all','R2 TBSc Q8 QServo Deep Contour Switch Servo Blob')
    assert all(int(v['episodes'])==2048 for v in q)
    return tab('方法 抵达 风险 新增/% 停进次数 关节/rad 决策/ms',q,
        'tag success_n risk_n gain.p looks.v q_motion.v time_mean_decision.v')

@register('nav_native')
def nav_native():
    q=select('results/curve_nav/all','R2 Switch Servo Blob QServo')
    assert all(int(v['episodes'])==2400 for v in q)
    return tab('方法 抵达 接触 未证 新增 停进 关节 绳程 决策',q,
        ['tag','success_n','contact_n',lambda r:str(int(r['risk_n'])-int(r['contact_n'])),
         'gain.p','looks.v','q_motion.v','sum_abs_spool.v1','time_mean_decision.v'])
@register('nav_primary')
def nav_primary():
    q=select('results/curve_nav/effects','Switch Servo Blob QServo',field='other',ref='R2')
    def robust(r):
        w=one('results/curve_nav/robust',other=r['other'])
        assert float(w['holm_exact'])<1.16e-7 and int(r['passes'])==1
        return pp(w['risk_upper'],3)
    return tab('对照 得 失 抵达差 95%区间 风险差 上界 同时界',q,
        ['other','success_plus','success_minus','success_d.d',lambda r:ci(r,'success'),'risk_d.d','risk_upper95.d',robust])


@register('room_fx')
def rmfx():return effects3('curve_room')
@register('room_all')
def rmall():
    q=select('results/curve_room/all','Space8 R2 Dual Inverse8 TBSc')
    assert all(int(v['episodes'])==2400 for v in q)
    return tab('规则 抵达 接触 未证 覆盖/% 关节/rad 绳程/mm 决策/ms',q,
        ['tag','success_n','contact_n',lambda r:int(r['risk_n'])-int(r['contact_n']),'gain.p','q_motion.v2','sum_abs_spool.v1','time_mean_decision.v2'])
@register('room_grid')
def rmgrid():
    out=[]
    for f,label in [('port','斜孔'),('coil','旋管')]:
        for i,d in enumerate((2,5) if f=='port' else (2,8)):
            q=select('results/curve_room/margins','R2 Dual Space8 Inverse8 TBSc',family=f,factor='count',value=str(d))
            v=one('curve_room/totals',family=f,tag='Space8',kind='dense' if i else 'sparse')
            assert v['n']==q[0]['episodes']=='600' and v['success']==q[2]['success_n']
            out.append([label,d]+[r['success_n']+'/'+r['risk_n'] for r in q]+[v['initial'],v['switch'],v['different']])
    return tab('类型 数量 R2 Dual Space8 Inverse8 TBSc 首帧 切换 改选',out)
@register('room_prefix')
def rmp():
    out=[]
    for tag in ('R2','Dual','Inverse8','TBSc'):
        r=data('curve_room/prefix.csv.gz',other=tag)
        assert len(r)==2400
        g=[int(x['first']) for x in r]
        out.append([tag,g.count(-1),g.count(0),sum(0<v<6 for v in g),sum(6<=v<11 for v in g),sum(v>=11 for v in g)])
    return tab('对照 全同 初始 第1～5拍 第6～10拍 第11拍起',out)

