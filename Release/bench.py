"""Repeat a bounded-question simulation from pinned detector scores and masks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv
import json
import numpy as np
from askink import questions, ranking, update, POLICIES
import sources


def metrics(y,z):
    """Non-interpolated AP and expected hits under fractional cutoff ties."""
    if not y.any() or y.all():
        raise ValueError('Cannot score single-class mask')
    if z.dtype.kind in "biu":
        z=z.astype(float)
    ix = np.argsort(-z,kind='stable')
    a=z[ix]; t=np.cumsum(y[ix],dtype=np.int32)
    end=np.flatnonzero(np.r_[a[:-1]!=a[1:],True])
    tp=t[end]
    count=end+1
    fp=count-tp
    ap=np.sum((tp/count)*np.diff(tp,prepend=0))/tp[-1]
    budget=int(fp[-1]//20)
    j=np.searchsorted(fp,budget,side='right')
    hits,used=(tp[j-1],fp[j-1]) if j else (0,0)
    gain=(budget-used)/(fp[j]-used) if j<len(fp) else 0
    return dict(n=len(y),positives=int(tp[-1]),AP=round(float(ap),8),
                fp=budget,hits=round(float(hits+(tp[j]-hits)*gain),3))


def avoid(mask, queues, pitch, microns):
    result=mask.copy()
    r=int(np.ceil(microns/pitch))
    for xy in queues:
        for x,y in xy:
            sy=slice(max(0,y-r),min(y+r+1,mask.shape[0]))
            sx=slice(max(0,x-r),min(x+r+1,mask.shape[1]))
            rows,cols=np.ogrid[sy,sx]
            result[sy,sx] &= ((rows-y)**2+(cols-x)**2)*pitch**2>microns**2
    return result


def oracle(xy,known,y):
    return [int(y[j,i]) if known[j,i] else None for i,j in xy]


def run(job):
    cache,case,out = job
    p,v,u=sources.load_map(cache,case)
    q=ranking(p,v)
    plan={s:questions(q,v,u,64,s) for s in POLICIES}
    (out/(case+'.plan.json')).write_text(json.dumps({s:xy.tolist() for s,xy in plan.items()}))
    known,y=sources.load_labels(cache,case)
    labels={s:oracle(xy,known,y) for s,xy in plan.items()}
    (out/(case+'.answers.json')).write_text(json.dumps(labels))
    masks={'all':avoid(known,plan.values(),u,0),
           'union150':avoid(known,plan.values(),u,150),
           'union300':avoid(known,plan.values(),u,300),
           'reach250':avoid(known,[plan['reach']],u,250)}
    rows=[]
    def observe(name,z,ans,groups):
        for group in groups:
            m=masks[group]
            rows.append(dict(case=case,method=name,area=group,asked=len(ans),
                             yes=ans.count(1),no=ans.count(0),skip=ans.count(None),
                             **metrics(y[m],z[m])))
    observe('raw',p,[],masks)
    paths=plan['reach']
    a=labels['reach']
    for s in POLICIES:
        which=masks if s=='reach' else ['all','union150','union300']
        observe(s,update(q,v,u,plan[s],labels[s]),labels[s],which)
    for s in ('round','spatial'):
        observe(s,update(q,v,u,paths,a,mode=s),a,masks)
    flip=[1-z if z is not None and i%10==4 else z for i,z in enumerate(a)]
    shuffled=iter(np.random.default_rng(882).permutation([z for z in a if z is not None]).tolist())
    wrong=[next(shuffled) if z is not None else None for z in a]
    for name,ans in [('reach16',a[:16]),('reach32',a[:32]),('flipped',flip),('shuffled',wrong)]:
        observe(name,update(q,v,u,paths,ans),ans,['all','reach250'])
    print(case,[(r['method'],r['AP'],r['skip']) for r in rows if r['area']=='all'],flush=True)
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--jobs',type=int,default=1)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    with ProcessPoolExecutor(args.jobs) as pool:
        results=list(pool.map(run,[(args.cache,k,args.out) for k in sources.CASES]))
    with (args.out/'scores.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0][0]),lineterminator='\n')
        writer.writeheader()
        for rows in results:
            writer.writerows(rows)
