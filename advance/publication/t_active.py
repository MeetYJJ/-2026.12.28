from compose import *
@register('rimmain')
def rim():
    a=[]
    for name,word in [('confirm','确认'),('stress','临界'),('foreign','外推'),('barrier','未筛选')]:
        z=data(name+'/rim_probe')
        src=one(name+'/overall',tag='R4')
        assert all(int(r['seen_change'])>0 and int(r['peek'])-int(r['base'])==int(r['seen_change']) for r in z)
        a.append([word,src['episodes'],len(z)]+[sum(int(r[k]) for r in z)
                  for k in ['unique','base','peek','direct_ok','aimed_ok','masked_ok']])
    return tab(['样本组','总数','触发','待看格','直看','侧看','R2','R4','屏蔽'],a)
@register('rimboth')
def both():
    a=[]
    for name,word in [('main','确认'),('stress','临界'),('barrier','未筛选')]:
        for k in ['R2','Masked']:
            r=one('results/'+name+'/extra_effects',family='all',ref='R4',other=k)
            a.append([word,k,pp(r['success_d']),ci(r,'success'),pp(r['risk_d']),ci(r,'risk')])
    return tab(['组别','对照','抵达差','95% 区间','风险差','95% 区间'],a)
@register('mirrors')
def mirrors():
    labels={'contact':'接触','success':'抵达','no_endpoint':'无端点'}
    a=[]
    for word,tag in [('开题 P0','P0'),('通行余量 R2','R2'),('补看 R4','R4'),('触须 TBSc','TBSc'),
                     ('首节固定右偏','tilt_fixed_pos'),('右探后屏蔽并右偏','tilt_mask_pos'),('右探后按回波偏转','tilt_peek_pos'),
                     ('右探后两步急转','follow_peek_pos')]:
        r=one('mechanisms/twin_pairs',method=tag)
        a.append([word,labels[r['right']],labels[r['left']]])
    for word,tag in [('右探后屏蔽并分步转','mask_pos'),('右探后按回波分步转','peek_pos'),('左探后按回波分步转','peek_neg')]:
        s=[]
        for wall in ('right','left'):
            r=one('mechanisms/twin_follow',key=tag,wall=wall)
            s.append(labels[r['status']]+'（'+r['frames']+' 帧）')
        a.append([word]+s)
    return tab(['决策或指定见证','右侧有挡板','左侧有挡板'],a)
@register('slots')
def slots():
    z=select('entrance/strata','P0 P3F TBSc R2 R4 RampP E0 E1 E3 E6M E6 E6R E8 E8R',section='slots')
    assert all(r['episodes']=='1024' for r in z)
    return tab(['方法','抵达','风险','双侧均通','零进给','净增点','决策及融合 ms'],z,
               'tag success_n risk_n both_n looks.v2 gain.p2 time.v1')
def significance(r):
    x=float(r['p_holm'])
    return '<0.001' if x<.001 else val(x,4)
@register('lip_gain')
def lip():
    z=data('entrance/comparisons',section='slots')
    return tab(['比较','得','失','抵达差','95% 区间','风险差','校正 p'],z,
       [lambda r:r['ref']+'−'+r['other'],'plus','minus','success_d.d2',lambda r:ci(r,'success'),'risk_d.d2',significance])
@register('offlip')
def other():
    methods='P0 R2 R4 TBSc E6 E8 E6R E8R'.split()
    a=[]
    for k in methods:
        pairs=[]
        for grp in ['single','distant','open','closed']:
            r=one('entrance/strata',tag=k,section=grp)
            pairs.append(r['success_n']+' / '+r['risk_n'])
        a.append([k]+pairs)
    return tab(['方法','单板 256','远移 256','开放 128','封闭 128'],a)


@register('peek_matched')
def peek_matched():
    title=['方法','异槽 %','可测','实测','新增','抵达','风险','覆盖 %','角运动','绳程']
    names='R4 R2 Align Small PF PS Draw1 Draw2 Draw3 Masked Drop'
    out=[]
    for tag in names.split():
        a=one('matched/summary',family='all',section='active',tag=tag)
        b=one('matched/overall',tag=tag);c=one('matched/summary',family='all',section='all',tag=tag)
        assert a['episodes']=='2125' and c['episodes']==b['episodes']=='4096'
        assert a['arrived']=='1.0' and abs(float(c['success'])-float(b['success']))<1e-8
        out.append([tag,pct(a['changed'],1),val(a['potential'],2),val(a['rim'],2),val(a['new'],1),b['successes'],
                    int(b['fail_contact'])+int(b['fail_uncertified']),pct(c['gain'],2),val(c['motion'],3),val(c['cable'],1)])
    return tab(title,out)
@register('match_diff')
def match_diff():
    out=[]
    for ref,tag,meaning in [('R4','R2','直接前进'),('R4','Align','横向对准'),('R4','Small','最小运动'),
                 ('R4','PF','目标推进'),('R4','PS','开题分数'),('R4','DrawMean','随机均值'),
                 ('R4','Masked','补看缺图'),('R2','Drop','前进缺图'),('R4-Masked','R2-Drop','两差之差')]:
        a=one('matched/comparisons',family='all',section='all',ref=ref,other=tag)
        b=None if tag in ('DrawMean','Drop','R2-Drop') else one('results/matched/effects',other=tag)
        out.append([meaning,b['success_plus'] if b else '—',b['success_minus'] if b else '—',
             pp(a['success_d']),ci(a,'success'),pp(a['risk_d']),ci(a,'risk')])
    return tab('对照 独得 独失 抵达差 抵达区间 风险差 风险区间',out)
