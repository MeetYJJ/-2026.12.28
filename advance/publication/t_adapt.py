#!/usr/bin/python3
from compose import *
@register('nav_params')
def nav_params():
    a=[]
    for tag in ['Switch','Servo','Blob','QServo']:
        group=[]
        for g in ['nav_tune','curve_nav_tune']:
            pick=one(g+'/choices',group=tag)
            chosen=pick['selected']; r=one(g+'/overall',tag=chosen)
            p=read(source('analysis/'+g+'/recommended.json'))[tag].copy()
            p.pop('options',None)
            assert p['method']==tag and pick['n']==r['episodes']
            assert close_rate(pick['success'],r['success']) and close_rate(pick['risk'],r['risk'])
            group.append((p,[r['successes'],int(r['fail_contact'])+int(r['fail_uncertified'])]))
        assert group[0][0]==group[1][0]
        p=group[0][0]
        params='，'.join(name+'='+str(p[k]) for k,name in [('eta','η'),('quantile','分位'),('tau','τ'),('kappa','κ'),('smooth','ν')] if k in p)
        a.append([tag,params]+group[0][1]+group[1][1])
    return tab(['方法','调参保留值','杆抵达','杆风险','弧抵达','弧风险'],a)
def close_rate(x,y):
    return abs(float(x)-float(y))<1.e-10

