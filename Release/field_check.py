"""Compare recorded detector-only AI calls with the frozen simulated queue."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import sources
from askink import ranking,update
from bench import avoid,oracle,metrics
from blind import parse

CALLS={
    'w058': '?1?0011101111?11' '1?1?1101110011?0' '00111?0?11101000' '0110101110??1000',
    'w060': '0?00110?0?000??1' '000????0?10?1000' '0?01???10010?100' '??1000000000?0?1',
}

def compare(cache,out):
    rows=[]
    for case,s in CALLS.items():
        a=parse(s)
        p,v,m,y,u=sources.load(cache,case)
        plan=json.loads(Path(f'evidence/{case}.plan.json').read_text())
        xy=np.array(plan['reach'])
        ans=oracle(xy,m,y)
        pairs=[(x,t) for x,t in zip(a,ans) if x is not None and t is not None]
        print(case,'answered',64-a.count(None),'comparable',len(pairs),
              'correct',sum(x==t for x,t in pairs),'ink/ink',pairs.count((1,1)),
              'clear/clear',pairs.count((0,0)),'miss',pairs.count((0,1)),'false',pairs.count((1,0)))
        q=ranking(p,v)
        for method,answers in [('raw',[]),('AI',a),('oracle',ans)]:
            z=update(q,v,u,xy,answers) if answers else p
            for dist in (0,250):
                score=avoid(m,[np.array(pts) for pts in plan.values()] if not dist else [xy],u,dist)
                rows.append(dict(case=case,method=method,excluded_um=dist,**metrics(y[score],z[score])))
                print(rows[-1])
    with open(out,'x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache')
    parser.add_argument('output')
    args=parser.parse_args()
    compare(args.cache,args.output)
