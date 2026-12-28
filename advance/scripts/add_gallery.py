#!/usr/bin/python3
"""Labeled, paired replay selections. No ranking claims are derived from this list."""
from metrics import *
def append(keep,eligible,load,ok,fail,risk,stage):
    clusters=[('entrance','E8 E8R E6 E6M E0 E6R E3 R2 R4 Contour TBSc')]
    def choose(run,where,groups,queries,pattern=None):
        if stage=='pending' and not all((Path('analysis')/g[0]/'summary.lock.json').exists() for g in groups):return
        data=load(run,groups[0][1])
        if pattern is not None:data={k:r for k,r in data.items() if pattern(k)}
        assert data
        for key,text,fn,method,tick in queries:
            q=eligible(data,key,text,where,fn,groups,method,tick,True)
            if q:keep.append(q)
    choose('entrance','窄口补看',clusters,[
        ('small_lip','64 mm · 探视后通过',lambda a:int(a['E8']['width'])==64 and ok(a,'E8') and risk(a,'E6M'),'E8',5),
        ('extra_lip','六次失败 · 八次抵达',lambda a:ok(a,'E8') and fail(a,'E6'),'E8',6)],
           lambda k:2<=k[2]<10)
    choose('entrance','窄口补看',clusters,[('far_lip','远移孔板 · 探视后交回 R2',
           lambda a:ok(a,'E8R') and fail(a,'E8'),'E8R',8)],lambda k:k[2]==10)
    lenses=[('curve_dev','R2 H0 Exact Mean TBSc R4 Contour Q8 Deep'),('curve_sight_dev','Sight'),
            ('curve_look_dev','Dual NoCap SameD Long')]
    for token,title,case,idx,k,start in [('short','80 mm 短视距反例','port_932004',0,1,'H0'),
            ('recover','双尺度避免接触','port_932003',3,1,'Dual'),
            ('over','远处直线误罚可行转弯','coil_942009',3,1,'R2')]:
        keep.append(('连续体开发反例',token,title,'curve_dev',case,idx,k,start,lenses,1))
    for ix,label in [(1,'一片 · 原序抵达'),(5,'两片 · 换序抵达')]:
        keep.append(('增设隔板的影响','flip'+str(ix),label+' · 80 mm','test','matrix_510144',ix,11,'R2',
                     [('confirm','R2 H0 TBSc Contour Q8'),('opening','Swap')],1))
    keep.append(('停止判断','certificate','验证组 · 仅用已测点覆盖截面','stop_val','plain_961000',4,4,'Cover',
                 [('stop_val','Cover MaxRay R2 Late RayFixed CoverFixed')],1))
    shots=[('curve_hull_recheck','Hull Even Rim HullTry EvenTry R2')]
    choose('curve_hull_recheck','凸入口试算',shots,[
        ('hull_trial','实测支持充足 · 移轴抵达',lambda a:ok(a,'Hull') and risk(a,'R2'),'Hull',8),
        ('hull_miss','未能取得证据 · 均匀探视抵达',lambda a:a['Hull']['status']=='stuck' and ok(a,'Even'),'Hull',8)],
        lambda k:k[2]<6)
    choose('curve_hull_recheck','凸入口试算',shots,[
        ('hull_pin','小柱破坏凸性 · 判据误通过',lambda a:risk(a,'Hull'),'Hull',8)],
        lambda k:k[2]==8)
    for row in get_csv('analysis/film/selection.csv'):
        i=int(row['number'])
        title='%02d　%s · %s / %s'%(i,row['label'],row['first'],row['second'])
        keep.append(('双方法影片','film%02d'%i,title,row['set'],row['id'],int(row['index']),0,
                     row['first'],[(row['run'],row['first']+' '+row['second'])],int(row[row['bucket']])))
    if stage not in ('complete','pending'):return
    choose('handoff','等帧入口',[('handoff','Gate FixedGate E8 E8R Even8 Trace8 Phase6 Active6 E6 R2')],[
        ('offset_pass','入口探视可行 · 条件转交',lambda a:ok(a,'Gate') and fail(a,'R2'),'Gate',8),
        ('offset_miss','条件转交未能抵达',lambda a:fail(a,'Gate') and ok(a,'R2'),'Gate',8),
        ('offset_even','等帧均匀探视亦可通过',lambda a:ok(a,'Gate') and ok(a,'FixedGate') and fail(a,'R2'),'FixedGate',8)],
           lambda k:2<=k[2]<12)
    for run,section,token in [('stop_test','停止判断','bar'),('stop_free','停止判断','open')]:
        choose(run,section,[(run,'R2 MaxRay Cover RayFixed Late TBSc Contour'),(run+'_arc','ArcR2 ArcCover ArcMaxRay')],[
            (token+'_halt','预先停止 · R2 发生接触',lambda a:risk(a,'R2') and a['MaxRay']['status']=='stuck','MaxRay',None),
            (token+'_cost','提前停止损失一次抵达',lambda a:ok(a,'R2') and a['MaxRay']['status']=='stuck','MaxRay',None),
            (token+'_zero','零门槛挡住可行转弯',lambda a:ok(a,'R2') and ok(a,'MaxRay') and a['RayFixed']['status']=='stuck','RayFixed',None),
            (token+'_blind','停止条件未能防止接触',lambda a:risk(a,'MaxRay'),'MaxRay',None)])
    choose('goal','覆盖与进给',[('goal','P0 P135 EndF EndF135 BothF BothF135 Feed FeedEnd P3F P3End Coverage OnlyF Mix1 Mix10 Mix100 R2')],[
           ('g_end','只更换末级评分后抵达',lambda a:fail(a,'P0') and ok(a,'EndF'),'EndF',3),
           ('g_cost','改成末级推进收益后失败',lambda a:ok(a,'P0') and fail(a,'EndF'),'EndF',None),
           ('g_trap','纯观测评分与通行余量',lambda a:fail(a,'OnlyF') and ok(a,'R2'),'OnlyF',3)])
    methods=' '.join(sorted(read('data/eco_test/run.json')['methods']))
    choose('eco_test','总角运动限制',[('eco_test',methods)],[
           ('eco_bind','2 rad · 超预算停止',lambda a:a['R2_00']['status']=='stuck' and ok(a,'TBSc_00'),'R2_00',None),
           ('eco_pass','2 rad · 余量策略通过',lambda a:ok(a,'R2_00') and fail(a,'TBSc_00'),'R2_00',7)])
    nav='Switch QServo Servo Blob'
    choose('nav','相机居中',[('nav','R2 Contour Q8 TBSc '+nav)],[
           ('nav_joint','居中与进给联合控制',lambda a:ok(a,'Servo') and fail(a,'Switch'),'Servo',6),
           ('nav_r2','弯道 · 余量与居中',lambda a:ok(a,'R2') and fail(a,'Servo'),'Servo',None)])
    final=read('analysis/curve_val/selection.json')['chosen']
    assert final in ('R2','Dual','Sight')
    groups=[('curve_test','R2 H0 Exact Mean TBSc Q8 Contour Deep R4 Masked Sight Dual SameD NoCap Long'),('curve_nav',nav),('curve_first','Swap')]
    for fam,caption in [('port','斜孔'),('coil','弯管')]:
        choose('curve_test','连续体独立检验',groups,[
             (fam+'_chosen',caption+' · 验证保留者抵达',lambda a:ok(a,final) and fail(a,'Exact'),final,7),
             (fam+'_lost',caption+' · 验证保留者未抵达',lambda a:fail(a,final),final,None),
             (fam+'_baseline',caption+' · 触须法单独通过',lambda a:ok(a,'TBSc') and fail(a,final),'TBSc',7),
             (fam+'_benefit',caption+' · 余量法通过，触须未通过',lambda a:ok(a,final) and fail(a,'TBSc'),final,7)],
             lambda z:z[1].startswith(fam+'_'))
    choose('curve_transfer','连续体外推',[('curve_transfer',groups[0][1])],[
           ('cc_unseen','迁移后抵达',lambda a:ok(a,final),final,7),
           ('cc_break','迁移后未抵达',lambda a:fail(a,final),final,None)])
    methods='Space8 R2 Dual Inverse8 Space4 Space16 Early Late SameD R4 TBSc Contour Q8'
    for i,side in enumerate(('先窄后宽','先宽后窄')):
        choose('shift','变口径通道',[('shift',methods)],[
            ('change'+str(i),side+' · 主动切换后通过',lambda a:ok(a,'Space8') and (fail(a,'R2') or fail(a,'Dual')),'Space8',7),
            ('miss'+str(i),side+' · 切换后未通过',lambda a:fail(a,'Space8'),'Space8',None)],
            lambda key:key[2]%2==i)

    force=read('workarc/controllers.json')['force']
    g='Active Work VisualWork LPax LPvis LPmix TBSc Q8 Contour P0 P0F R4 Ray RayForce RayTBS'
    choose('workarc_test','连续弧点云总功',[('workarc_test',g),('curve_peak','TopWork TopLPax TopLPmix TopLPvis')],[
        ('work_cc','选向抵达 · 总功对照未达',lambda a:ok(a,'Active') and fail(a,force),'Active',5),
        ('work_reverse','选向未达 · 总功对照抵达',lambda a:fail(a,'Active') and ok(a,force),force,5),
        ('work_p0','开题三式移植 · 弧段',lambda a:ok(a,'P0') and ok(a,'Active'),'P0',1)])
    choose('workarc_plain','连续弧停止判断',[('workarc_plain',g)],[
        ('work_stop','停止器避免接触',lambda a:risk(a,'Active') and a['Ray']['status']=='stuck','Ray',None),
        ('work_loss','停止器放弃一次抵达',lambda a:ok(a,'Active') and a['Ray']['status']=='stuck','Ray',None),
        ('work_hit','停止器未能避免风险',lambda a:risk(a,'Ray'),'Ray',None)])
    sec='R2 Plane Flow PlaneExp FlowExp PlaneSim FlowSim PlaneZero FlowZero Q8 TBSc Contour'
    choose('curve_plane','截面选向',[('curve_plane',sec)],[
         ('sec_both','截面方向与余量共同抵达',lambda a:ok(a,'R2') and ok(a,'Flow') and ok(a,'Plane'),'Plane',7),
         ('sec_shift','方向有用 · 跟踪未通过',lambda a:ok(a,'Flow') and fail(a,'Plane'),'Flow',7),
         ('sec_favor','截面法通过 · 余量法未通过',lambda a:ok(a,'Plane') and fail(a,'R2'),'Plane',7),
         ('sec_r2','余量法通过 · 截面均未通过',lambda a:ok(a,'R2') and fail(a,'Plane') and fail(a,'Flow'),'R2',7)])


    # For each diagnostic condition store the size of its complete stratum.
    # The first in lexical geometry/index order is representative by rule only.
    def compares(run,where,token,methods,pair,pattern=None,tick=None,extra=()):
        left,right=pair.split()
        assert left in methods.split() and right in methods.split()
        title=lambda k:k+' 抵达 · '+(right if k==left else left)+' 未达'
        queries=[(token+'_a',title(left),lambda a:ok(a,left) and fail(a,right),left,tick),
                 (token+'_b',title(right),lambda a:ok(a,right) and fail(a,left),right,tick),
                 (token+'_both',left+'、'+right+' 均抵达',lambda a:ok(a,right) and ok(a,left),left,tick),
                 (token+'_neither',left+'、'+right+' 均未达',lambda a:fail(a,right) and fail(a,left),left,None)]
        choose(run,where,[(run,methods),*extra],queries,pattern)
    compares('curve_cross','方向库与打分','library','Active VisualWork TBSc RG RU RV FG FU FV TG TU TV','RU FU',tick=6)
    compares('curve_room','开度切换','space','Space8 R2 Dual Inverse8 TBSc','Space8 Dual',tick=9)
    hullset='Hull Even Cycle Rim CycleTry Fixed FixedTry DropTry R2 EvenOpt RimOpt'
    compares('curve_hull_test','入口证据与换视','support',hullset,'Cycle Even',lambda k:k[2]<6,8)
    for number,idx in ((1,0),(3,3)):
        keep.append(('加板与主动换视','aperture'+str(number),str(number)+' 板 · 前孔 68 mm · 探视序列',
                     'curve_hull_test','hull_983000',idx,8,'Hull',[('curve_hull_test','Hull Fixed Even Cycle Rim')],1))
    chosen=read('analysis/curve_hull_val/selection.json')['ref']
    choose('curve_hull_veto','反查能否阻止接触',[('curve_hull_veto',chosen+' Veto')],[
         ('veto_save','反查后拒绝有风险的移动',lambda a:risk(a,chosen) and a['Veto']['status']=='stuck','Veto',8),
         ('veto_hit','反查后仍有风险',lambda a:risk(a,'Veto'),'Veto',8),
         ('veto_miss','反查放弃可通过的入口',lambda a:ok(a,chosen) and fail(a,'Veto'),'Veto',8)])
    compares('curve_retreat_test','以弯曲换视','retreat','Lift Flat Track Field Arc R2 R4 TBSc Contour NoLook Masked','Lift Flat',lambda k:k[2]<9,6)
    for name,where in [('area','整臂间隙与圆孔'),('slots','整臂间隙与长缝')]:
        compares('curve_'+name,where,'area_'+name,'Area R2 Dual Coarse Light Heavy Linear Tip TBSc Contour VisualWork',
                 'Area R2',tick=7)
    compares('curve_junction_test','近端与远端','nearfar',
             'UniformHand UniformKeep Hand Keep HandEarly UniformHandEarly Dual R2 Cycle FixedTry DropTry',
             'UniformHand Hand',lambda k:k[2]<8,8)
    compares('curve_transit_test','分层与前视','transit',
             'D1 U1 U5 D5 U1B U5B D1B D5B Hand TBS Contour MatchCycle Fixed VisualWork',
             'D1 U5',lambda k:k[2]<8,8)
    compares('curve_dispatch_test','何时结束换视','dispatch',
             'D1 First Half Local TBS Contour VisualWork Cap6 Cap7 Equal7 Late7 Third TwoThird',
             'D1 Half',lambda k:k[2]<8,6)
    fov=' '.join(s+'__'+m for s in ('N40','N64','W40','W64') for m in ('R4','R2','Masked','Align','TBSc'))
    compares('curve_fov','视野与分辨率','crop',fov,'N40__R4 N40__R2',tick=5)
    for fam,label in [('blindslot','盲口与长缝'),('blindrod','盲口与杆对')]:
        compares('curve_external',label,fam,'D1 First Half Local TBS Contour VisualWork Dual R2 FixedTry DropTry',
                 'D1 Dual',lambda k:k[2]<8 and k[1].startswith(fam+'_'),9)
    compares('curve_retain','换视历史','retain','U11 U10 U01 U00 D11 D10 D01 D00','D11 D01',lambda k:k[2]<8,14)
    for name in ('corridor','direct'):
        stop='R2 Ray Dense Line Arc Cover Dual TBSc VisualWork GVisualWork GTBSc'
        choose('curve_'+name+'_test','弯曲与判停', [('curve_'+name+'_test',stop)],[
            (name+'_save','曲率证书阻止一次风险',lambda a:risk(a,'R2') and a['Arc']['status']=='stuck','Arc',None),
            (name+'_cost','曲率证书阻断一次抵达',lambda a:ok(a,'R2') and a['Arc']['status']=='stuck','Arc',None),
            (name+'_free','直线停下 · 允许弯曲后抵达',lambda a:a['Line']['status']=='stuck' and ok(a,'Arc'),'Arc',None),
            (name+'_gap','稀疏射线停下 · 允许弯曲后抵达',lambda a:a['Ray']['status']=='stuck' and ok(a,'Arc'),'Ray',None),
            (name+'_lost','稀疏射线停下 · 曲率不足以判停',lambda a:a['Ray']['status']=='stuck' and risk(a,'Arc'),'Arc',None)])


    keep.append(('弯曲与判停','angle_gap','加深单点搜索仍不排除 · 验证',
                 'curve_direct_val','plain_2320000',8,0,'Line',[('curve_direct_val','R2 Dense Ray Line Arc Cover')],1))
    for run in ('curve_duet','curve_plain_duet'):
        ctl='R2 Ray Dense Line Arc Solo Joint'
        group=[(run,ctl)]
        choose(run,'单测点与双测点',group,[
            (run+'_over','单测点早停 · 减少接触或未决',lambda a:risk(a,'Arc') and a['Solo']['status']=='stuck','Solo',None),
            (run+'_save','双测点早停 · 减少接触或未决',lambda a:risk(a,'Solo') and a['Joint']['status']=='stuck','Joint',None),
            (run+'_loss','双测点早停 · 损失抵达',lambda a:ok(a,'Solo') and a['Joint']['status']=='stuck','Joint',None),
            (run+'_open','未能证明 · 仍有风险',lambda a:risk(a,'Joint') and a['Line']['status']=='stuck','Line',None)])
        receipt=Path('analysis',run,'certificates.csv')
        if stage!='pending' or receipt.exists():
            evidence=[r for r in get_csv(receipt) if r['tag']=='Joint' and int(r['needs_coupling'])]
            if evidence:
                v=evidence[0]
                keep.append(('单测点与双测点',run+'_witness','同一曲线的偏移约束',run,v['id'],
                            int(v['idx']),int(v['tick']),'Joint',group,len(evidence)))
