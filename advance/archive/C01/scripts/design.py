#!/usr/bin/python3
from common import *
import itertools
def design(j,k,size):
    return [dict(type='matrix',start=j,size=size,counts=[1,2,4,6],widths=[70,80,94,112]),
            dict(type='duct',start=k,size=size,counts=[0,3,6,10],widths=[86,96,108,126])]
splits=dict(tune=(110000,120000,12),dev=(210000,220000,24),val=(310000,320000,48),test=(510000,520000,200),reserve=(710000,720000,200))
def worlds(*keys,version='S01'):
    return {key:dict(version=version,design=design(*splits[key])) for key in keys}
def tuned():
    d={}
    def block(m,parameters,trials):
        assert len(trials)==8
        for i,row in enumerate(trials):d[m+('_%02d'%i)]=dict(method=m,**dict(zip(parameters.split(),row)))
    block('P3F','rate optical feed',[(.78,0,1),(.78,0,3),(.78,.5,2),(.55,.5,2),(.40,.8,2),(.32,1.,2),(.55,1.,2),(.78,1.,2)])
    block('Deep','quantile gain smooth',[(.95,1,.12),(.90,1,0),(.98,1,0),(.995,1,0),(.95,.78,.25),(.98,.78,.25),(.95,1.3,0),(.98,1.3,0)])
    block('Q8','quantile gain smooth',[(.40,1,0),(.40,.75,.15),(.40,1.35,0),(.40,1,.38),(.60,1,0),(.60,.75,.15),(.60,1.35,0),(.60,1,.38)])
    block('Contour','edge area gain smooth',[(.06,.025,1,.12),(0,.01,1.,0),(.12,.02,1,0),(.22,.02,1.,0),(0,.05,.76,.2),(.10,.05,.76,.2),(0,.02,1.32,0),(.12,.02,1.32,.12)])
    work=[(67,8000),(48,3000),(48,18000),(67,2200),(67,25000),(90,2200),(90,8000),(90,25000)]
    block('Work','rho ratio',work)
    block('VisualWork','rho ratio range',[(r,a,b) for (r,a),b in zip(work,[72,55,72,110,72,72,110,55])])
    block('H0','look beta feed',[(96,4,10),(64,4,10),(80,2,12),(80,8,8),(108,2,12),(112,8,8),(135,4,10),(162,4,10)])
    return d
def experiment(candidates,vers='S01',split='tune',**kv):
    return dict(version=vers,set=split,methods=candidates,**kv)
def save(name,batches,worldkeys=()):
    dump('config/'+name+'.json',dict(worlds=worlds(*worldkeys),batches=batches))
if __name__=='__main__':
    os.chdir(root)
    save('tune',dict(tune=experiment(tuned())),['tune','dev'])
    base='P0 P3 Coverage Push Axial Straight Random Q8 Contour H0'.split()
    save('originals',dict(originals=experiment({m:m for m in base},split='dev')))

