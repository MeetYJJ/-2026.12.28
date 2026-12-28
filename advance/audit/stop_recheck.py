#!/usr/bin/python3
"""Replay all positive transfer certificates. Track long prefixes separately."""
from pathlib import Path
import sys,faulthandler
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/k) for k in ['stop','scripts']]
import spatial
from common import *
from collections import Counter
def certs(name):
    save=spatial.save_csv
    status=Counter()
    def checked(p,rows):
        assert str(p)=='analysis/'+name+'/recheck.csv'
        if not rows:
            print(stamp(),'EMPTY',name,'no certificate to re-evaluate')
            return
        status.update(r['tag'] for r in rows)
        save(Path('analysis/stop_transfer_detail')/(name+'.csv'),rows)
    def progress(p):
        for z in ordinary(p):
            if z.get('reason')=='cover':print(stamp(),name,z['id'],z['idx'],z['tag'],flush=True)
            yield z
    ordinary=spatial.get_csv
    spatial.get_csv=progress;spatial.save_csv=checked
    try:
        spatial.examine(name,10**6)
    finally:spatial.get_csv=ordinary;spatial.save_csv=save
    direct=Counter(t['tag'] for t in ordinary(Path('analysis')/name/'prefixes.csv.gz') if t['reason']=='cover')
    assert direct==status
    print('PASS',name,'all',sum(direct.values()),flush=True)
if __name__=='__main__':
    os.chdir(root)
    for k in sys.argv[1:]:
        faulthandler.dump_traceback_later(125,repeat=True)
        certs(k)
        faulthandler.cancel_dump_traceback_later()

