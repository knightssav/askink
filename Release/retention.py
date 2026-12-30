"""Verify rank changes and pyramid retention using only published reference answers."""
import argparse
import csv
from pathlib import Path
import numpy as np
import sources
from askink import questions, ranking, update
from bench import metrics, avoid, oracle


def study(root, example=None):
    for case in sources.CASES[:5]:
        p,v,u=sources.load_map(root,case)
        q=ranking(p,v)
        plan={(s,l):questions(q,v,u,32,s,level=l) for s in ('reach','uncertain') for l in (0,2)}
        known,y=sources.load_labels(root,case)
        m=avoid(known,plan.values(),u,0)
        for (s,l),pts in [(('raw',0),[]),*plan.items()]:
            a=oracle(pts,known,y)
            z=update(q,v,u,pts,a) if a else p
            indicators={}
            counts=[]
            for level in range(6):
                kept=[ans for (x,j),ans in zip(pts,a) if ans is not None and x%2**level==0 and j%2**level==0]
                indicators[f'supervised_{level}']=len(kept)
                indicators[f'ink_{level}']=sum(kept)
                counts.append([len(kept),sum(kept)])
            if example and s=='reach' and case in sources.CASES[1:5]:
                directory=example/case/f'grid-{l}'
                directory.mkdir(exist_ok=False,parents=True)
                with (directory/'reference.csv').open('x',newline='') as f:
                    writer=csv.writer(f,lineterminator='\n')
                    writer.writerow(['x','y','ink'])
                    for (x,j),ans in zip(pts,a):
                        writer.writerow([x,j,ans])
                print(case,'grid',l,'width',p.shape[1],'height',p.shape[0],counts,flush=True)
            yield dict(case=case,policy=s,level=l,skips=a.count(None),**indicators,**metrics(y[m],z[m]))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--fixtures',type=Path)
    args=ap.parse_args()
    with args.output.open('x',newline='') as f:
        for i,row in enumerate(study(args.cache,args.fixtures)):
            if i==0:
                writer=csv.DictWriter(f,fieldnames=list(row),lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
