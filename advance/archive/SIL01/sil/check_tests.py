#!/usr/bin/python3
"""Calibration on fully enumerated small sign-flip distributions."""
from estimates import *
from itertools import product
def check():
    rng=np.random.default_rng(2807104)
    tested=0
    for ref in PHASES:
        job=contrasts(ref)
        fixture={s:{k:rng.integers(0,7,size=9) for k in [ref]+list(job)} for s in ('success','risk')}
        scores=tests_sil(ref,fixture,6,job)
        flips=np.array(list(product((-1,1),repeat=9)))
        p={}
        for k,row in scores.items():
            assert job[k]==row['endpoint']
            d=fixture[job[k]][ref]-fixture[job[k]][k]
            actual=np.mean(np.abs(flips@d)>=abs(d.sum()))
            assert actual==row['p_exact']
            assert abs(actual-row['p_sign'])<.012
            p[k]=row['p_sign'];tested+=1
        seen=0
        for j,k in enumerate(sorted(p,key=p.get)):
            seen=max(seen,min(1.,p[k]*(len(job)-j)))
            assert seen==scores[k]['p_holm']
    test=dict(episodes=2400,p_holm=.049,risk_plus=25,risk_minus=49,risk_hi=-.001,success_lower95=-.01,
         success_plus=95,success_minus=23,success_lo=.01,risk_upper95=.01)
    for term in ('risk','success'):
        assert passes_sil(test,term) and not passes_sil(dict(test,p_holm=.05),term)
    for edit in (dict(risk_hi=0.),dict(risk_plus=26),dict(success_lower95=-.0101)):
        assert not passes_sil(dict(test,**edit),'risk')
    for edit in (dict(success_lo=0.),dict(success_plus=94),dict(risk_upper95=.0101)):
        assert not passes_sil(dict(test,**edit),'success')
    print('PASS',stamp(),tested,'exact-enumeration checks, Holm and both decision boundaries')
if __name__=='__main__':check()

