"""Make two standalone infrared forms or score returned JSON using only local files."""
import argparse
from pathlib import Path
import json

import numpy as np
from optical import setup, AREA, BOX
from photo import ir_image
import sources
from trial import make_forms, score
from askink import review_key
from bench import oracle


def make(cache,root):
    p,v,u,q,plans,_=setup(cache)
    ref=np.asarray(ir_image(cache).crop(BOX),dtype='f')/255
    record=make_forms(p,v,u,root,ref,optical=True)
    known,y=sources.load_labels(cache,'v8-in')
    (root/'coordinator.json').write_text(json.dumps(record,indent=2))
    np.savez_compressed(root/'private.npz',p=p,v=v,u=u,known=known[AREA],y=y[AREA])
    coordinator(root,record,q,v,u,plans,known[AREA],y[AREA])


def coordinator(root,record,q,v,u,plans,known,y):
    forms=[]
    for letter,s in zip('AB',record['policies']):
        xy=plans[s]
        forms.append(dict(letter=letter,policy='AskInk' if s=='reach' else 'Uncertainty',
                          key=review_key(q,v,u,xy),truth=oracle(xy,known,y)))
    template=Path(__file__).with_name('coordinator.template').read_text(encoding='utf8')
    key=dict(id=record['trial_id'],forms=forms)
    (root/'Coordinator.html').write_text(template.replace('__KEY__',json.dumps(key)),encoding='utf8')


def grade(root,aa,bb):
    docs=[json.loads(Path(a).read_text(encoding='utf8')) for a in (aa,bb)]
    record=json.loads((root/'coordinator.json').read_text())
    with np.load(root/'private.npz',allow_pickle=False) as a:
        return score(a['p'],a['v'],float(a['u']),record,docs,a['known'],a['y'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    cmd=ap.add_subparsers(required=True,dest='action')
    new=cmd.add_parser('make')
    new.add_argument('cache',type=Path)
    new.add_argument('folder',type=Path)
    run=cmd.add_parser('score')
    run.add_argument('A')
    run.add_argument('B')
    run.add_argument('--folder',type=Path,default=Path(__file__).resolve().parent.parent/'Pilot')
    args=ap.parse_args()
    if args.action=='make':
        make(args.cache,args.folder)
    else:
        print(json.dumps(grade(args.folder,args.A,args.B),indent=2))
