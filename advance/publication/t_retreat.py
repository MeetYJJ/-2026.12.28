"""Evidence on moving the camera backwards by symmetric bending."""
from compose import *
@register('lift_travel')
def costs():
    steps=data('retreat_pilot/load_steps')
    loads=data('retreat_pilot/loads')
    assert len(steps)==128 and len(loads)==8
    rows=[]
    for g in loads:
        v=[x for x in steps if x['number']==g['number']]
        assert len(v)==16
        rows.append([g['number'],val(v[0]['tilt'],3),val(v[0]['phase'],1),
                val(g['flat_motion'],3),val(g['lift_motion'],3),
                val(g['flat_travel'],2),val(g['lift_travel'],2),
                val(g['worst_step'],3),val(g['peak_drive'],2)])
    return tab('组 倾角 初相/° 运动F 运动L 绳程F 绳程L 整臂峰值 单绳峰值',rows)

@register('lift_ring')
def rings():
    rows=[]
    for y in [6.75,10.75,28.75]:
        for r in [20,25,30]:
            def frac(k,x):
                b=data('retreat_pilot/rings',y=y,radius=r,kind=k)
                assert len(b)==8 and sum(int(t['n']) for t in b)==115200
                a=sum(int(t[x+'_yes']) for t in b)
                m=sum(int(t[x+'_unknown']) for t in b)
                return a/1152,(a+m)/1152
            def out(k,x):
                a,b=frac(k,x)
                return val(a,3) if a==b else val(a,3)+'–'+val(b,3)
            rows.append([val(y,2),r]+[out('center',t) for t in ['flat','lift']]+[out('sphere',t) for t in ['flat','lift']])
    return tab('纵深 横距 Flat球心 Lift球心 Flat射线 Lift射线',rows)
@register('lift_case')
def pin():
    records=data('pixel_loss/result')
    lookup={'open':'空室','ball':'球体','rod':'圆头杆'}
    status={'contact':'接触','success':'抵达'}
    assert len(records)==6
    return tab('环境 轨迹 近场点数 偏移幅值 插入量 末端纵深 结局',
       [[lookup[v['world']],v['tag'],v['near'],val(math.hypot(float(v['axis_x']),float(v['axis_z'])),2),
         val(v['feed'],5),val(v['end_y'],4),status[v['status']]] for v in records])


RT='curve_retreat_test'
RS='results/'+RT+'/'
@register('ret_select')
def ret_select():
    pick=read(source('analysis/curve_retreat_dev/selected.json'))
    val0=read(source('analysis/curve_retreat_val/selection.json'))
    assert val0['ref']==pick['matched']=='Flat' and val0['ds']==val0['dr']==0
    out=[]
    for t in 'Flat Lift Arc Track Field'.split():
        a=select('curve_retreat_dev/choices',' '.join('%s_%02d'%(t,i) for i in range(8)),section='rods')
        b=one('curve_retreat_val/choices',tag=t,section='rods')
        assert all(r['n']=='180' for r in a) and b['n']=='432'
        assert pick['picks'][t]['tag']==t+'_00'
        assert pick['methods'][t]==val0['methods'][t]
        out.append([t]+[r['success']+' / '+r['risk'] for r in a]+[b['success']+' / '+b['risk']])
    return tab('策略 00 01 02 03 04 05 06 07 验证',out)
@register('ret_all')
def ret_all():
    out=[]
    for t in 'Flat Lift Arc Track Field Masked NoLook R2 R4 Q8 Contour TBSc'.split():
        q=one(RS+'all',tag=t);z=one(RS+'axis',tag=t,section='blocked')
        assert q['episodes']=='2880' and z['episodes']=='2331'
        assert int(one(RT+'/choices',section='open',tag=t)['success'])==320
        assert one(RT+'/choices',section='closed',tag=t)['success']=='0'
        out.append([t,q['success_n'],q['risk_n'],q['contact_n'],int(q['risk_n'])-int(q['contact_n']),
                    z['success_n'],z['risk_n'],val(q['q_motion'],3),val(q['sum_abs_spool']),val(q['time_mean_online_frame'])])
    return tab('策略 抵达 风险 接触 未证 受阻达 受阻险 关节 绳程 耗时',out)
@register('ret_test')
def ret_test():
    out=[]
    for a,b in [('Lift','Flat')]+[('Flat',k) for k in 'Arc Track Field TBSc'.split()]:
        q=one(RS+'primary',ref=a,other=b)
        assert q['episodes']=='2880' and q['groups']=='320' and q['p_holm']==q['risk_p_holm']
        out.append([a,b,q['success_plus'],q['success_minus'],pp(q['success_d'],3),ci(q,'success',100,3),
                    pp(q['risk_d'],3),pp(q['risk_upper95'],3),val(q['p_holm'],5)])
    return tab('甲 乙 甲独达 乙独达 抵达差 95%区间 风险差 风险上界 校正概率',out)
@register('ret_looks')
def ret_looks():
    items=data(RT+'/pose_pairs.csv.gz',kind='rods')
    assert len(items)==2880 and all(r['matched']=='9' and r['same']=='1' and r['masked']=='8' for r in items)
    out=[]
    for k,lab in [('raw','近端原始回波'),('frames','有回波的帧数'),('cloud','抽稀后测点')]:
        a,b=[[int(r[t+'_'+k]) for r in items] for t in ('flat','lift')]
        out.append([lab]+[val(sum(c)/len(c),3) for c in (a,b)]+[sum(i>j for i,j in zip(b,a)),
               sum(i==j for i,j in zip(b,a)),sum(i<j for i,j in zip(b,a)),a.count(0),b.count(0)])
    return tab('观测量 Flat Lift 增加 不变 减少 Flat空 Lift空',out)
@register('ret_cells')
def ret_cells():
    tags='Flat Lift Arc Track Field Masked'.split()
    out=[]
    for k in (1,3,7):
        for w in (66,72,82):
            rows=select(RS+'cells',' '.join(tags),count=k,width=w)
            assert all(r['episodes']=='320' for r in rows)
            out.append([k,w]+[r['risk_n'] for r in rows]+[int(rows[1]['risk_n'])-int(rows[0]['risk_n'])])
    return tab('杆数 内径 Flat Lift Arc Track Field Masked 后移差',out)


RETSEEN='Flat Lift Arc Track Field NoLook'
@register('ret_seen')
def seen_counts():
    q=select(RT+'/exposure',RETSEEN,level='all')
    for row in q:
        assert row['n']=='2880' and row['rods']=='10560' and row['blockers']=='3160'
        assert row['n_other']==row['n_occluded']=='0'
        assert row['lost_near']==row['missed_blockers']
        assert sum(int(row[z]) for z in ('n_seen','n_pixel','n_hidden'))==10560
    return tab('探视 已测 视锥外 像素隙 全见例 漏阻挡 锥外漏 隙间漏 端差',q,
         'tag n_seen n_hidden n_pixel seen_all missed_blockers blocked_outside blocked_pixel miss_mm.v4')
@register('ret_observed')
def ret_observed():
    out=[]
    for k in RETSEEN.split():
        a=data(RT+'/rods.csv.gz',tag=k,contact_source=1)
        assert len(a)==int(one(RS+'all',tag=k)['risk_n'])
        b=[r for r in a if r['status']=='contact']
        c=[r for r in a if r['status']=='uncertified']
        assert len(a)==len(b)+len(c)
        def top(rr):
            assert all(r['exposure'] in ('measured','outside','pixel') for r in rr)
            return [sum(r['exposure']==j for r in rr) for j in ('measured','outside','pixel')]
        out.append([k,len(a)]+top(b)+top(c)+[sum(float(x[f])<=0 for x in a) for f in ('disc','parallel')])
    return tab('探视 风险 触已见 触锥外 触像隙 疑已见 疑锥外 疑像隙 盘交 直交',out)
@register('ret_diff')
def ret_diff():
    a,b=[{(r['id'],r['idx'],r['obj']):r for r in data(RT+'/rods.csv.gz',tag=k)} for k in ('Flat','Lift')]
    assert a.keys()==b.keys() and len(a)==10560
    rows=[]
    for status,txt in [('measured','实际测到'),('outside','连续锥外'),('pixel','像素间隙')]:
        p=[k for k,r in a.items() if r['exposure']==status]
        out=[txt,len(p)]
        for z in ['measured','outside','pixel']:
            q=[k for k in p if b[k]['exposure']==z]
            out+= [len(q),sum(int(a[k]['obstructs']) for k in q)]
        rows.append(out)
    assert sum(x[1] for x in rows)==len(a)
    return tab('Flat归类 杆数 测到 其中阻挡 锥外 其中阻挡 像隙 其中阻挡',rows)

