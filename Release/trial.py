"""Generate timed, masked 32-point forms and score them against independent labels."""
import argparse
import hashlib
import json
import secrets
from pathlib import Path

import numpy as np
from askink import (check, load_image, payload, questions, ranking, review_key,
                    save_review, stretch, update, validate_export)
from bench import avoid, metrics


def make_forms(p,valid,u,root,ref=None,*,optical=False,mode='reach'):
    check(p,valid,u)
    q=ranking(p,valid)
    codes=['reach','uncertain']
    secrets.SystemRandom().shuffle(codes)
    token=secrets.token_hex(16)
    record=dict(trial_id=token,policies=codes,mode=mode,reference_only=ref is not None)
    root.mkdir(parents=True,exist_ok=False)
    for letter,policy in zip('AB',codes):
        pts=questions(q,valid,u,32,policy)
        d=payload(p,valid,u,pts,f'Field review {letter}',ref,mode=mode,display=stretch(p,valid))
        # Do not embed the detector when the referee can use a registered photograph.
        d.update(trial_id=token,base=None,filename=f'review-{letter}.json',optical=optical)
        if ref is not None:
            d['raw']=None
        save_review(root/(letter+'.html'),d)
    return record


def validate_trial(doc,key,token):
    ans=validate_export(doc,key,32,trial=True)
    t=doc.get('elapsed_ms')
    times=doc.get('last_action_ms')
    if doc.get('trial_id')!=token or type(t) is not int or not 0<=t<=180000:
        raise ValueError('Trial ID or clock mismatch')
    if not isinstance(times,list) or len(times)!=32:
        raise ValueError('Missing decision times')
    for seen,when in zip(doc['reviewed'],times):
        if (seen and (type(when) is not int or not 0<=when<=t)) or (not seen and when is not None):
            raise ValueError('Invalid timing record')
    return ans


def score(p,v,u,record,docs,known,y):
    if not (known.shape==y.shape==v.shape==p.shape):
        raise ValueError('Scoring dimensions differ')
    q=ranking(p,v)
    mode=record['mode']
    plans={s:questions(q,v,u,32,s) for s in ('reach','uncertain')}
    if sorted(record['policies'])!=sorted(plans):
        raise ValueError('Invalid trial assignments')
    m=known&v
    result={'raw':p}
    report={'trial_id':record['trial_id'],'mode':mode}
    for letter,policy,doc in zip('AB',record['policies'],docs,strict=True):
        pts=plans[policy]
        ans=validate_trial(doc,review_key(q,v,u,pts,mode),record['trial_id'])
        result[policy]=update(q,v,u,pts,ans,mode)
        pairs=[(a,int(y[j,i])) for (i,j),a in zip(pts,ans) if a is not None and m[j,i]]
        reviewed=sum(doc['reviewed'])
        n=32-ans.count(None)
        correct=pairs.count((1,1))+pairs.count((0,0))
        ms=doc['elapsed_ms']
        report[policy]=dict(form=letter,attempted=reviewed,answered=n,skipped=reviewed-n,
                            untouched=32-reviewed,scorable=len(pairs),unknown=n-len(pairs),
                            tp=pairs.count((1,1)),tn=pairs.count((0,0)),
                            fn=pairs.count((0,1)),fp=pairs.count((1,0)),seconds=ms/1000,
                            correct_scored_per_min=round(correct*60000/ms,3) if ms else None)
    for d in (0,250):
        mask=avoid(m,plans.values(),u,d)
        t=y[mask]
        report[str(d)+'um']={s:metrics(t,z[mask]) for s,z in result.items()} if t.any() and not t.all() else None
    return report


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('scores')
    ap.add_argument('directory',type=Path)
    ap.add_argument('--pitch',required=True,type=float)
    ap.add_argument('--mask')
    ap.add_argument('--compact',action='store_true')
    ap.add_argument('--reference',help='Aligned grayscale photograph. Omit for detector-only review.')
    ap.add_argument('--score',nargs=4,metavar=('A_JSON','B_JSON','KNOWN','INK'))
    args=ap.parse_args()
    p=load_image(args.scores)
    valid=np.isfinite(p)
    if args.mask:
        support=load_image(args.mask)
        if support.shape!=p.shape:
            raise ValueError('Support mask dimensions differ')
        valid &= np.isfinite(support)&(support>0)
    u=args.pitch
    check(p,valid,u)
    root=args.directory
    private=root/'coordinator.json'
    digest=hashlib.sha256(Path(args.scores).read_bytes()).hexdigest()
    if not args.score:
        ref=load_image(args.reference) if args.reference else None
        if ref is not None:
            ref=stretch(ref,np.isfinite(ref))
        record=make_forms(p,valid,u,root,ref,mode='compact' if args.compact else 'reach')
        record.update(sha256=digest)
        private.write_text(json.dumps(record,indent=2))
        return
    record=json.loads(private.read_text())
    if digest!=record['sha256']:
        raise ValueError('Score file changed')
    aa,bb,known,ink=args.score
    k,t=load_image(known),load_image(ink)
    if k.shape!=p.shape or t.shape!=p.shape:
        raise ValueError('Scoring dimensions differ')
    docs=[json.loads(Path(path).read_text()) for path in (aa,bb)]
    print(json.dumps(score(p,valid,u,record,docs,(k>0)&np.isfinite(k)&np.isfinite(t),t>0),indent=2))


if __name__=='__main__':
    main()
