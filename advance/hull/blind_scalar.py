#!/usr/bin/python3
"""Verify that the complete aperture search agrees with independent enumeration."""
from blind import *
import subprocess,csv,io
def scalar():
    verify_lock('hull-blind');verify_lock('hull-blind-plan')
    eyes=[]
    with Pipe(PROG) as sim:
        for t in A:
            o=sim(make(t,open_case()))
            validate(o)
            e=o['steps'][:10]
            eyes.append(dict(cams=[x['state']['cam'] for x in e],tip=e[-1]['execution'][0]['command']['tip']))
    code='hull/blind_grid'
    raw=subprocess.run([code],input=encode(eyes),stdout=subprocess.PIPE,check=True).stdout
    fixed(out/'long_double.csv',raw)
    r=list(csv.DictReader(io.StringIO(raw.decode('utf8'))))
    assert len(r)==5*24
    order=A+['All'];checks=0;total=0;hits=0
    for s in get_csv(out/'search.csv'):
        k=next(x for x in r if s['method']==order[int(x['policy'])] and float(s['radius'])==float(x['radius']))
        assert int(s['grid'])==int(k['total']) and int(s['feasible'])==int(k['found']),(s,k)
        if int(k['found']):
            assert float(s['phi'])==float(k['first_angle']) and float(s['l'])==float(k['first_l'])
            hits+=1
        checks+=1;total+=int(s['grid'])
    assert checks==81 and hits==5
    inputs=[code,'hull/blind_grid.cpp','hull/blind_scalar.py',out/'long_double.csv','manifests/hull-blind.lock']
    locks('hull-grid',inputs)
    print('PASS',stamp(),'all',checks,'radius/policy count cells,',total,'geometric tests and',hits,
          'first indices matched the scalar long-double loop. Total enumerated over all radii',
          sum(int(x['total']) for x in r),flush=True)
if __name__=='__main__':
    os.chdir(root)
    scalar()
