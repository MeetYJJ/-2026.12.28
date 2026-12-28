#!/usr/bin/python3
"""Join trajectory metadata to video frame numbers, with optional full decoding checks."""
from pathlib import Path
import sys,os,argparse,json,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from metrics import *
from replays import subset
from fractions import Fraction
os.chdir(root)
F='蛇形臂主动选向_双方法回放.mp4'
FPS,LEAD,WAIT,STEP,TAIL=24,120,22,12,35
def make():
    start=LEAD;rows=[]
    steps=list(get_csv('analysis/film/steps.csv'))
    for i,s in enumerate(get_csv('analysis/film/selection.csv'),1):
        assert int(s['number'])==i
        assert sum(int(s[k]) for k in ('upper','lower','both','none'))==int(s['whole'])
        assert digest(s['source'])==s['trace']
        q=read(s['source']);part=q['data']
        assert sha(encode(part))==q['hash']
        a,b=part['methods']
        assert a['frames'][0]['ranges']==b['frames'][0]['ranges']
        assert a['frames'][0]['state']==b['frames'][0]['state']
        both=[];seg=0
        for j,m in enumerate((a,b)):
            tag=s[['first','second'][j]]
            assert m['tag']==tag and digest(m['path'])==m['hash']==s['sha'+str(j+1)]
            raw=read(m['path'])[int(s['index'])]
            assert raw['summary']==m['summary'] and raw['stream']==m['stream']
            data=[e for e in steps if int(e['number'])==i and e['tag']==tag]
            length=int(s['frames'+str(j+1)])
            assert len(data)==len(m['frames'])==len(raw['steps'])==length
            stream=[]
            for k,(f,t,r) in enumerate(zip(m['frames'],raw['steps'],data)):
                subset(t['state'],f['state'])
                assert f['seen']==t['seen'] and k==int(r['t'])
                subset([p.get('stop',p['command']) for p in t.get('execution',[])],f['path'])
                assert m['hash']==r['hash'] and r['file']==m['path']
                assert abs(f['state']['tip'][1]-float(r['y']))<1e-8
                assert int(r['rays'])==sum(v>0 for v in f['ranges'])
                stream.append([round(float(r[v]),3) for v in ('y','angles','spool')]+[int(r['seen']),int(r['rays'])])
            seg=max(seg,len(data)-int(not m['frames'][-1]['path']))
            both.append(stream)
        row={**s,'begin':start,'last':start+WAIT+STEP*seg+TAIL,'countdown':seg,'data':both}
        rows.append(row);start=row['last']
    assert len(rows)==13 and sum(len(d) for row in rows for d in row['data'])==len(steps)==443
    return dict(file=F,fps=FPS,stride=STEP,hold=WAIT,frames=start+9*FPS,rows=rows)
def meta(path):
    raw=subprocess.check_output(['ffprobe','-v','error','-show_entries',
        'stream=codec_type,codec_name,width,height,nb_frames,duration,time_base:frame=best_effort_timestamp:chapter=start_time,end_time',
        '-threads','1','-select_streams','v:0','-show_chapters','-of','json',str(path)])
    t=json.loads(raw)
    v=t['streams'][0];assert (v['codec_name'],v['width'],v['height'])==('h264',1600,960)
    frames=t['frames'];assert int(v['nb_frames'])==len(frames)
    diffs=[abs(int(e['best_effort_timestamp'])*Fraction(v['time_base'])-Fraction(i,FPS)) for i,e in enumerate(frames)]
    assert max(diffs)<=Fraction(1,1000)
    return t['chapters'],max(diffs)
def digests(path):
    cmd=['ffmpeg','-v','error','-xerror','-nostdin','-threads','1','-i',str(path),'-map','0:v:0',
         '-vsync','0','-threads','1','-pix_fmt','yuv420p','-f','framehash','-hash','sha256','-']
    return [l.split(',')[-1].strip() for l in subprocess.check_output(cmd).decode().splitlines() if l and l[0]!='#']
def decoded(out,db):
    manifest=read(out/'film.json')
    assert all(digest(k)==h for k,h in manifest['sources'].items())
    assert manifest['master']==F and manifest['rate']==FPS and manifest['frames']==db['frames']
    assert manifest['hash']==digest(out/F)
    sections,delta=meta(out/F)
    assert len(sections)==len(manifest['chapters'])==15
    check=subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type','-of','csv=p=0',str(out/F)]).decode().splitlines()
    assert check.count('video')==1 and 'audio' not in check
    combined=digests(out/F);assert len(combined)==db['frames']
    details=[]
    for i,(physical,row) in enumerate(zip(sections,manifest['chapters'])):
        k='%02d'%i
        mark=read(out/'clips'/(k+'.json'));path=out/'clips'/(k+'.mp4')
        assert mark['hash']==row['hash']==digest(path)
        start,end=row['start'],row['end'];assert row['index']==i
        assert abs(float(physical['start_time'])-start/FPS)<.002 and abs(float(physical['end_time'])-end/FPS)<.002
        if i in range(1,14):
            assert start==db['rows'][i-1]['begin'] and end==db['rows'][i-1]['last']
            assert (out/'clips'/(k+'.png')).exists()
        h=digests(path);assert len(h)==end-start==mark['frames'] and combined[start:end]==h
        details.extend(dict(frame=start+j,chapter=k,in_clip=j,yuv420_sha256=t) for j,t in enumerate(h))
        print('PASS',stamp(),k,start,end,len(h),'decoded frames match',flush=True)
    assert len(details)==len(combined)
    return details,float(delta)
def write_assets(out,db):
    target=out/'timeline.js'
    atomic(target,b'window.timeline='+encode(db)+b';\n')
def verify(out,db,release):
    assert (out/'timeline.js').read_bytes()==b'window.timeline='+encode(db)+b';\n'
    detail,diff=decoded(out,db)
    result=Path('analysis/film') if release else out
    save_csv(result/'decoded.csv.gz',detail)
    dump(result/'decoded.json',dict(name=F,hash=digest(out/F),sources=digest(out/'timeline.js'),frames=len(detail),
      max_seconds=diff,tracks=1,frames_hash=digest(result/'decoded.csv.gz')))
    print('PASS',stamp(),len(detail),'frames and timestamps, max offset',diff,'s')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',default='review/film');p.add_argument('--release',action='store_true')
    p.add_argument('--check',action='store_true');a=p.parse_args()
    folder=Path('film' if a.release else a.out)
    assert not a.release and root/'review' in folder.resolve().parents or a.release and not Path('manifests/delivery.sha256').exists()
    db=make()
    if a.check:verify(folder,db,a.release)
    else:write_assets(folder,db)
    print('PASS',stamp(),folder,db['frames'],'frames',len(db['rows']),'cases from 443 observations')

