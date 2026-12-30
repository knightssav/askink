"""Secondary sensitivity analysis, designed after inspecting the first comparison."""
import csv
import argparse
import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import sources
from askink import ranking, questions, update, POLICIES
from bench import metrics, oracle, avoid


def study(params):
    name, cache = params
    p,v,u=sources.load_map(cache,name)
    q=ranking(p,v)
    plans={k:questions(q,v,u,64,k) for k in POLICIES if k!='random'}
    plans.update({f'random{i}':questions(q,v,u,64,'random',i) for i in range(20)})
    known,y=sources.load_labels(cache,name)
    score=avoid(known,plans.values(),u,0)
    result=[]
    for k,pts in plans.items():
        for count in ([64] if 'random' in k else [16,32,64]):
            a=oracle(pts[:count],known,y)
            z=update(q,v,u,pts,a)
            result.append(dict(case=name,policy=k,count=count,skip=a.count(None),
                               **metrics(y[score],z[score])))
    print(name,'done',flush=True)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache')
    parser.add_argument('output')
    parser.add_argument('--jobs',type=int, default=1)
    args=parser.parse_args()
    with ProcessPoolExecutor(args.jobs) as pool:
        data=list(pool.map(study,[(k,args.cache) for k in sources.CASES[:5]]))
    with open(args.output,'x',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(data[0][0]),lineterminator='\n')
        out.writeheader()
        for rows in data:
            out.writerows(rows)
