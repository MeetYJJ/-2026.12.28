#!/usr/bin/python3
"""Observation thumbnails for offline browsers with no local H.264 decoder."""
from chapter import *
import tempfile
def build(out,db,complete):
    dest=out/'measurements'
    dest.mkdir(parents=True,exist_ok=True)
    for i,row in enumerate(db['rows'],1):
        key='%02d'%i
        clip=out/'clips'/(key+'.mp4')
        if not complete and not clip.exists():break
        hashval=digest(clip);raw=read(clip.with_suffix('.json'))
        assert raw['hash']==hashval and raw['frames']==row['last']-row['begin']
        times=[WAIT+j*STEP for j in range(row['countdown']+1)]
        index=dest/(key+'.json');v='select='+ '+'.join('eq(n\\,%d)'%t for t in times)
        proof=sha(encode([hashval,v,digest('screen/stills.py')]))
        if index.exists():
            meta=read(index)
            if meta['key']==proof and all((dest/t).exists() and digest(dest/t)==h for t,h in meta['hashes'].items()):continue
        hashes={}
        with tempfile.TemporaryDirectory(dir=dest) as work:
            cmd=['ffmpeg','-v','error','-nostdin','-threads','1','-i',str(clip),'-vf',v,'-vsync','0','-q:v','2',
                '-start_number','0','-threads','1',str(Path(work)/(key+'_%02d.jpg'))]
            subprocess.run(cmd,check=True)
            for j,t in enumerate(times):
                f=key+'_%02d.jpg'%j
                src=Path(work)/f
                assert src.stat().st_size>10000 and t<raw['frames']
                hashes[f]=digest(src);os.replace(src,dest/f)
            assert not list(Path(work).glob('*.jpg'))
        dump(index,dict(key=proof,clip=hashval,ticks=times,hashes=hashes))
        print('PASS',stamp(),key,len(hashes),'observed instants, including terminal pose',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',default='review/film');p.add_argument('--release',action='store_true');p.add_argument('--partial',action='store_true')
    a=p.parse_args();folder=Path('film' if a.release else a.out)
    assert not a.release and root/'review' in folder.resolve().parents or a.release and not Path('manifests/delivery.sha256').exists()
    build(folder,make(),not a.partial)

