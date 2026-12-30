"""An exploratory check. Score the fixed visual answers recorded in the study."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import sources
from bench import oracle, avoid, metrics
from askink import ranking, update

# Ordered responses to 64 numbered infrared crops, with ? for abstentions.
# The two calls used the same AI family. Neither saw the ink masks or scores.
READS = [
    '000?0000000000?0' '00000000?00011?1' '0000?0000?000000' '?00?00?000000000',
    '000?0000000000?0' '00000000?0?011?1' '0000?0000?000000' '?00?00?000000000',
]


def parse(s):
    assert len(s)==64
    return [int(c) if c in '01' else None for c in s]


def run(root, out):
    plan=json.loads(Path('evidence/hecate-9.6um.plan.json').read_text())
    points=np.array(plan['reach'])
    labels=list(map(parse,READS))
    known,y=sources.load_labels(root,'hecate-9.6um')
    truth=oracle(points,known,y)
    for a in labels:
        pairs=[(t,b) for t,b in zip(truth,a) if t is not None and b is not None]
        print('answered',64-a.count(None),'comparable',len(pairs),'correct',
              sum(t==b for t,b in pairs),'ink/ink',pairs.count((1,1)),
              'clear/clear',pairs.count((0,0)),'miss',pairs.count((1,0)),'false',pairs.count((0,1)))
    print('truth',truth)
    results=[]
    for name in ['hecate-9.6um','v8-in','reader-v2','reader-v3']:
        p,v,u=sources.load_map(root,name)
        q=ranking(p,v)
        for method,ans in [('raw',[]),('AI1',labels[0]),('AI2',labels[1]),('oracle',truth)]:
            z=update(q,v,u,points,ans) if ans else p
            for dist in (0,250):
                m=avoid(known,[points],u,dist)
                results.append(dict(case=name,method=method,excluded_um=dist,**metrics(y[m],z[m])))
                print(name,method,dist,results[-1]['AP'],results[-1]['hits'])
    with open(out,'x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(results)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache')
    parser.add_argument('output')
    args=parser.parse_args()
    run(args.cache,args.output)
