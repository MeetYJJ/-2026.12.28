#!/usr/bin/python3
from batch import *
import statistics as st,collections
def quick(name,ts=None):
    d=collections.defaultdict(list);by=collections.defaultdict(list)
    for k,e in observations(name,select=ts):
        s=e['summary'];d[k['tag']].append(s);by[k['tag']].append((k,s))
    print('tag    n   reached contact?  mean_y  mean_fwd  lookT medianTick_ms meanCPUepisode_ms  roi gain  fail')
    for m,v in sorted(d.items()):
        n=len(v);f=collections.Counter(s['status'] for s in v)
        success=f.pop('success',0);bump=f.pop('contact',0);bad=f.pop('uncertified',0)
        print('%18s %5d %5d %4d+%d %6.1f %5.1f %4.1f %7.2f %8.1f %5.1f'%(m,n,success,bump,bad,st.mean(s['y'] for s in v),st.mean(s['actions']-s['looks'] for s in v),st.mean(s['looks'] for s in v),st.median(s['decision_ms']/max(1,s['frames']-s['success']) for s in v),st.mean(s['episode_ms'] for s in v),100*st.mean((s['roi_after']-s['roi_init'])/s['roi_total'] for s in v)),dict(f))
    print('success fraction across count and across width')
    for m,v in sorted(by.items()):
        def sub(axis):
            g=collections.defaultdict(list)
            for k,s in v:g[k[axis]].append(s['success'])
            return ' '.join('%d:%.2f'%(k,st.mean(g[k])) for k in sorted(g))
        print('%15s'%m,sub('n'),sub('width'))
if __name__=='__main__':
    os.chdir(root);quick(sys.argv[1],sys.argv[2:] or None)

