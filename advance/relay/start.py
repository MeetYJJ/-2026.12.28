#!/usr/bin/python3
"""RLY01 launcher repair. Disambiguate the geometric input function before validation."""
import argparse,fcntl
from pathlib import Path
import launch,geometry,metrics
if not __debug__:raise RuntimeError('Run with assertions enabled.')
def bind():
    # launch.py imported geometry.collect and then the name was replaced
    # by the CSV collector from metrics. The original snapshot stays intact.
    assert launch.collect in (metrics.collect,geometry.collect)
    launch.collect=geometry.collect
    assert launch.prep.__globals__['collect'] is geometry.collect
    assert metrics.process.__globals__['collect'] is metrics.collect
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['check','val','prepare','held','all'],nargs='?',default='check')
    parser.add_argument('jobs',type=int,nargs='?',default=3)
    args=parser.parse_args()
    if not 1<=args.jobs<=5:parser.error('worker count 1..5')
    with Path('review/relay.lck').open('w') as fp:
        fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
        launch.verify_lock('relay-start')
        launch.verify_lock('relay')
        launch.verify(launch.LABEL)
        bind()
        assert launch.read('relay/design.json')==launch.registry()
        for k in ('relay-validation','relay-choice','relay-held','relay-complete'):
            if launch.ready(k):launch.verify_lock(k)
        print('PASS',launch.stamp(),'RLY01 geometric input and episode functions bound separately',flush=True)
        if args.mode!='check':launch.go(args.mode,args.jobs)

