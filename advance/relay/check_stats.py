#!/usr/bin/python3
"""Numerical regression test against a previous, separately sealed comparison."""
from result import *
def run_checks():
    q=[x for x in get_csv('analysis/results/main/effects.csv') if x['confirmatory']=='1']
    a,b='R2',[t['other'] for t in q]
    y=collections.defaultdict(collections.Counter);z=collections.defaultdict(collections.Counter)
    for r in get_csv('analysis/confirm/episodes.csv.gz'):
        label=r['tag']
        if label not in b and label!=a: continue
        ident=r['id']
        y[label][ident]+=int(r['success'])
        z[label][ident]+=int(r['risk'])
    assert all(len(c)==400 for c in y.values()) and len(y)==8
    def form(x):return {k:np.array([v[t] for t in sorted(y[a])]) for k,v in x.items()}
    result=thresholds(a,form(y),form(z),16,b)
    for old in q:
        u=result[a,old['other']]
        for k in ['p_sign','p_holm']:
            assert abs(float(old[k])-u[k])<1.e-12
        assert int(old['success_plus'])-int(old['success_minus'])==u['gain']
        assert int(old['risk_plus'])-int(old['risk_minus'])==u['risk_count']
    print('PASS',stamp(),len(q),'families of tests, identical counts and corrected probabilities')
if __name__=='__main__':run_checks()

