"""Crossed histories on the same U1, D1 test geometry. No independent repetition."""
from compose import *
K=('11','01','10','00')
TAGS=' '.join(x+k for x in 'UD' for k in K)
D='curve_retain/'
@register('mem_pilot')
def sample():
    z=[]
    u=select('retain_sample/fusion','U11 U01 U10 U00',id='elbow_1900000',idx=0)
    for r in u:
        key=r['tag'][1:]
        b=one('retain_sample/fusion',id=r['id'],idx=0,tag='D'+key)
        n=[r[j] for j in ('initial','probe','insert','turn')]
        assert n==[b[j] for j in ('initial','probe','insert','turn')]
        z.append([key]+[('用' if k=='1' else '舍') for k in key]+n)
    return tab('编号 探视 送进 初始 第8帧 第13帧 第14帧',z)
@register('mem_all')
def pop():
    out=[]
    for r in select(D+'conditions',TAGS,cell='joint'):
        k=r['tag'];a=one('results/'+D+'primary',tag=k)
        assert r['n']==a['episodes']=='2560' and r['success']==a['success_n'] and r['risk']==a['risk_n']
        out.append([k,r['success'],r['risk'],r['changed'],r['at14'],r['changed_scale'],val(r['n14'],0),val(r['q_motion']),val(r['spool'],1)])
    return tab('编号 抵达 风险 变令 首帧 换尺度 点数 关节量 绳程',out)
@register('mem_primary')
def primary():
    out=[]
    for a in 'UD':
        for k in ['01','10']:
            r=one('results/'+D+'effects',ref=a+'11',other=a+k)
            assert r['confirmatory']=='1'
            out.append([a+k,r['success_plus']+'/'+r['success_minus'],pp(r['success_d']),ci(r,'success'),
                 '<0.001' if float(r['p_holm'])<.001 else val(r['p_holm'],3),
                 pp(r['risk_d']),pp(r['risk_upper95']),'是' if r['passes']=='1' else '否'])
    return tab('参照 得/失 抵达差 区间 校正概率 风险差 上界 通过',out)
@register('mem_density')
def density():
    out=[]
    for a in ('U','D'):
        for k in K:
            z=[a+k]
            for den in ['n1','n4']:
                r=one(D+'conditions',tag=a+k,cell=den)
                assert r['n']=='1280'
                z+=[r['success'],r['risk'],r['changed'],pct(r['gain'])]
            out.append(z)
    return tab('编号 一达 一险 一变 增量/% 四达 四险 四变 增量/%',out)
@register('mem_diag')
def controls():
    out=[]
    for k in TAGS.split():
        z=[k]
        for key in 'near far open closed'.split():
            r=one(D+'conditions',tag=k,cell=key)
            assert r['n']=='320'
            z.append('/'.join(r[t] for t in ('success','risk','changed')))
        out.append(z)
    return tab('编号 仅入口 仅后段 开放 封闭',out)
@register('mem_cause')
def cause():
    q=select('memory_points/cross','U01 U10 U00 D01 D10 D00',scope='all',subset='all')
    return tab('窗口 分歧 O同全 O同删 O异 R同全 R同删 R异 同时 交互',q,
        ['tag','changed','O_F','O_M','O_T','R_F','R_M','R_T',
            lambda x:sum(int(x[i]) for i in ['MM','MT','TM','TT']),'FF'])
@register('mem_real')
def real():
    out=[]
    for k in ['U01','U10','U00','D01','D10','D00']:
        r=one('memory_points/cross',tag=k,scope='all',subset='all')
        def e(val):
            a=data('memory_points/cross',tag=k,scope='all',subset='goal'+str(val))
            if not a:return '0'
            s=a[0]
            return '/'.join(map(str,[s['changed'],int(s['MF'])+int(s['TF']),int(s['FM'])+int(s['FT'])]))
        out.append([k,val(r['full_avg'],0),val(r['kept_avg'],0),val(r['moved_avg'],0),
           val(r['max_mm_max'],3),val(r['max_score_max'],3),e(1),e(-1)])
    return tab('窗口 全格 存格 换点 位移 变分 收益 损失',out)

