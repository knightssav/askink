"""AskInk. Select a batch of binary ink questions on a 2-D detector map."""
import argparse
import csv
import base64
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

LENGTH = 0.4  # mm
RADIUS = 3 * LENGTH
BAND = 0.5
STRENGTH = 0.75
POLICIES = ('reach', 'uncertain', 'spread', 'random', 'peak')


def check(p, valid, pitch):
    if p.ndim != 2 or valid.shape != p.shape or valid.dtype != bool or not valid.any():
        raise ValueError('Supply a 2-D score and a nonempty matching boolean mask')
    if not np.isfinite(p[valid]).all() or not 0.25 <= pitch <= 100:
        raise ValueError('Need finite valid scores and a pitch between 0.25 and 100 microns')


def ranking(p, valid):
    """Monotone working score, preserving ties. A heuristic, not a probability."""
    values = p[valid]
    unique, inv, counts = np.unique(values, return_inverse=True, return_counts=True)
    ranks = (np.cumsum(counts) - counts * 0.5) / len(values)
    q = np.zeros_like(p, dtype='f')
    q[valid] = (ranks**4)[inv]
    return q


def questions(q, valid, pitch, count=64, policy='reach', seed=101, *, level=0, origin=(0,0)):
    """Precompute the entire queue without reading any answers. Return [x,y] in pixels."""
    check(q, valid, pitch)
    if count < 1 or policy not in POLICIES:
        raise ValueError('Invalid count or policy')
    if type(level) is not int or not 0 <= level <= 5:
        raise ValueError('Use a pyramid level from 0 to 5')
    if len(origin)!=2 or any(type(i) is not int or i<0 for i in origin):
        raise ValueError('Expected nonnegative integer X and Y offsets')
    stride = 2**level
    step = max(1, round(95/pitch/stride))*stride
    # Regular physical sampling. Also handle empty or exceptionally narrow footprints.
    while True:
        # Choose the grid before any reviews. A retained point on the full
        # canvas satisfies (x + dx) % stride == (y + dy) % stride == 0.
        start = np.array([((step//2+offset+stride//2)//stride*stride-offset) % step
                          for offset in origin])
        grid = np.s_[start[1]::step, start[0]::step]
        v = valid[grid]
        if step == stride or v.sum() >= count:
            break
        step = max(1, step//stride//2)*stride
    a = q[grid].astype(float)
    y, x = np.nonzero(v)
    if count > len(y):
        raise ValueError('More questions than available pixels on the requested grid')
    size = LENGTH*1000/(pitch*step)
    if policy == 'random':
        pick = np.random.default_rng(seed).choice(len(y), count, replace=False)
        return np.column_stack((x[pick], y[pick]))*step + start
    if policy == 'spread':
        priority = np.ones(len(y))
    elif policy == 'uncertain':
        priority = (a*(1-a))[v]
    elif policy == 'peak':
        priority = a[v]
    else:
        # Sum uncertain support influenced by each possible answer. Quantize only
        # the candidate's score to keep the planner linear in the grid size.
        levels = 16
        bucket = np.rint(a*levels).astype(int)
        weight = (a*(1-a))**0.7 * v
        score = np.zeros_like(a)
        for b in range(levels+1):
            nearby = weight*np.exp(-((a-b/levels)/BAND)**2)
            amount = gaussian_filter(nearby, size/np.sqrt(2), mode='constant')
            which = bucket == b
            score[which] = amount[which]
        priority = score[v]
    priority = priority + 1e-12
    remaining = np.ones(len(y))
    picked = []
    for _ in range(count):
        i = int(np.argmax(priority*remaining))
        picked.append(i)
        dsq = (y-y[i])**2 + (x-x[i])**2
        remaining = np.minimum(remaining, -np.expm1(-0.5*dsq/size**2))
    return np.column_stack((x[picked], y[picked]))*step + start


def update(q, valid, pitch, points, answers, mode='reach'):
    """Return an unclipped review score. No inferred pixel is a human label."""
    check(q, valid, pitch)
    if mode not in ('reach', 'spatial', 'round', 'compact'):
        raise ValueError('Unknown propagation')
    result = q.copy()
    width, strength = (LENGTH/2, STRENGTH/2) if mode == 'compact' else (LENGTH, STRENGTH)
    half = int(np.ceil(max(0.2, 3*width)*1000/pitch))
    if len(answers) > len(points):
        raise ValueError('More answers than points')
    for (x,y), value in zip(points, answers):
        if not (0 <= x < q.shape[1] and 0 <= y < q.shape[0] and valid[y,x]):
            raise ValueError('Point outside map')
        if value is None:
            continue
        if type(value) not in (int, bool) or value not in (0,1):
            raise ValueError('An answer must be 1, 0 or null')
        if mode == 'round':
            # Targeted 0.2 mm radius hard brush. Subsequent marks override earlier ones.
            radius = 0.2
        else:
            radius = 3*width
        sy = slice(max(0,y-half),min(y+half+1,q.shape[0]))
        sx = slice(max(0,x-half),min(x+half+1,q.shape[1]))
        ry,rx = np.ogrid[sy,sx]
        d2 = ((ry-y)**2 + (rx-x)**2)*(pitch/1000)**2
        keep = (d2 <= radius**2) & valid[sy,sx]
        if mode == 'round':
            result[sy,sx][keep] = value
            continue
        local = q[sy,sx]
        delta = ((local-q[y,x])/BAND)**2 if mode in ('reach','compact') else 0.
        w = np.exp(-0.5*(d2/width**2+delta))
        result[sy,sx] += (strength*(value-q[y,x])*w*keep).astype('f')
    return result


def load_image(path):
    if Path(path).suffix.lower() == '.npy':
        a = np.load(path, allow_pickle=False)
    else:
        with Image.open(path) as f:
            if getattr(f,'n_frames',1) != 1:
                raise ValueError('Supply one 2-D plane, not a stack')
            a = np.array(f)
    if a.ndim!=2 or a.dtype.kind not in 'uifb':
        raise ValueError('Expected a single-channel numeric image')
    return a.astype('f')


def review_key(q, valid, pitch, points, mode="reach", level=0, origin=(0,0)):
    h = hashlib.sha256()
    for a in [np.array(q.shape, '<i8'), q.astype('<f4'), valid,
              np.array([pitch,LENGTH,BAND,STRENGTH],'<f8'), np.array(points,'<i8')]:
        h.update(a.tobytes())
    if mode == "compact":
        h.update(b"compact-v1-half-width-and-strength")
    elif mode != "reach":
        raise ValueError("Unknown review mode")
    if level or any(origin):
        h.update(b"pyramid" + np.array([level,*origin],'<i8').tobytes())
    return h.hexdigest()


def validate_export(doc, key, count, *, trial=False):
    if (not isinstance(doc,dict) or doc.get('key') != key or
        doc.get('source') not in ('review','simulation') or
        type(doc.get('reference_answers_shown')) is not bool):
        raise ValueError('Review plan mismatch or missing provenance')
    values, seen = doc.get('answers'), doc.get('reviewed')
    if not all(type(a) is list and len(a) == count for a in (values,seen)):
        raise ValueError('Expected a response and review flag for every slot')
    for a,done in zip(values,seen):
        if type(done) is not bool or (a is not None and
            (type(a) is not int or a not in (0,1) or not done)):
            raise ValueError('Invalid or unreviewed answer')
    if doc['source']=='review' and doc['reference_answers_shown']:
        raise ValueError('Answer key already seen. No label masks can be generated.')
    if trial and (doc['source']!='review' or not doc.get('trial_id')):
        raise ValueError('Only an unexposed trial form can be scored')
    return values


def stretch(x,mask):
    if not mask.any():
        raise ValueError('No finite display values')
    a,b=float(np.min(x[mask])),float(np.max(x[mask]))
    return np.where(mask,(x.astype(float)-a)/max(b-a,1e-12),0)


def payload(p, v, pitch, points, title, ref=None, labels=None, *, mode='reach', display=None, level=0, origin=(0,0)):
    def png(a):
        f = io.BytesIO()
        Image.fromarray(np.round(np.clip(a,0,1)*255).astype('uint8')).save(f,format='PNG')
        return 'data:image/png;base64,'+base64.b64encode(f.getvalue()).decode('ascii')
    q = ranking(p,v)
    if ref is not None and ref.shape != p.shape:
        raise ValueError('Reference and detector map must be co-registered and the same shape')
    return dict(title=title, pitch=pitch, width=p.shape[1],height=p.shape[0],
                questions=points.tolist(), key=review_key(q,v,pitch,points,mode,level,origin), level=level, origin=list(origin), base=png(q), update_mode=mode,
                raw=png(np.where(v,p if display is None else display,0)), mask=png(v),reference=png(ref) if ref is not None else None,
                truth=labels)


def save_review(path, data):
    template = Path(__file__).with_name('review.html').read_text(encoding='utf8')
    blob = json.dumps(data, ensure_ascii=True, allow_nan=False).replace('<',r'\u003c')
    if template.count('__PAYLOAD__') != 1:
        raise RuntimeError('Review template is incomplete')
    Path(path).write_text(template.replace('__PAYLOAD__',blob), encoding='utf8')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('scores',help='grayscale PNG/TIFF or NPY, higher means more likely ink')
    cli.add_argument('output',type=Path,help='new directory')
    cli.add_argument('--pitch',type=float,required=True,help='microns per pixel')
    cli.add_argument('--mask',help='optional support image, nonzero = available')
    cli.add_argument('--reference',help='optional aligned grayscale photograph for reviewers')
    cli.add_argument('--count',type=int,default=64)
    cli.add_argument('--answers',help='JSON from a previous review with the same inputs and count')
    cli.add_argument('--policy',choices=['reach','uncertain'],default='reach')
    cli.add_argument('--compact', action='store_true',help='Use half the width and strength for each correction')
    cli.add_argument('--level',type=int,default=0,choices=range(6),help='Align planned points for the specified Villa pyramid level')
    cli.add_argument('--origin',type=int,nargs=2,default=(0,0),metavar=('X','Y'),help='Top left of crop in the full-resolution target')
    args = cli.parse_args()
    mode='compact' if args.compact else 'reach' 
    p = load_image(args.scores)
    v = np.isfinite(p)
    if args.mask:
        mask = load_image(args.mask)
        if mask.shape != v.shape:
            raise ValueError('Incompatible mask shape')
        v &= np.isfinite(mask) & (mask>0)
    check(p,v,args.pitch)
    q = ranking(p,v)
    points = questions(q,v,args.pitch,args.count,args.policy,level=args.level,origin=args.origin)
    key = review_key(q,v,args.pitch,points,mode,args.level,args.origin)
    out = args.output
    if args.answers:
        doc = json.loads(Path(args.answers).read_text(encoding='utf8'))
        labels = validate_export(doc,key,len(points))
        if doc.get('trial_id'):
            raise ValueError('Score this research form with its coordinator instead of exporting labels')
        result = update(q,v,args.pitch,points,labels,mode)
        manual = np.zeros_like(q,dtype='uint8')
        for (x,y), z in zip(points,labels):
            if z is not None:
                manual[y,x] = 255 if z else 127
        out.mkdir(parents=True,exist_ok=False)
        Image.fromarray(np.where(v,result,np.nan).astype('f')).save(out/'ranking.tif')
        if doc['source'] == 'simulation':
            Image.fromarray(manual).save(out/'simulation.tif')
        else:
            with (out/'points.csv').open('x', newline='') as f:
                writer=csv.writer(f,lineterminator='\n')
                writer.writerow(('x','y','ink'))
                for (x,y),a in zip(points,labels):
                    if a is not None:
                        writer.writerow((x+args.origin[0],y+args.origin[1],a))
            Image.fromarray(manual).save(out/'answers.tif')
            Image.fromarray((manual==255).astype('uint8')*255).save(out/'inklabels.tif')
            Image.fromarray((manual!=0).astype('uint8')*255).save(out/'supervision_mask.tif')
        (out/'answers.json').write_text(json.dumps(doc))
    else:
        ref = load_image(args.reference) if args.reference else None
        if ref is not None:
            ref = stretch(ref,np.isfinite(ref))
        data = payload(p,v,args.pitch,points,Path(args.scores).stem,ref,mode=mode,display=stretch(p,v),level=args.level,origin=args.origin)
        out.mkdir(parents=True,exist_ok=False)
        save_review(out/'review.html',data)
    (out/'questions.json').write_text(json.dumps(dict(key=key,pitch_um=args.pitch,policy=args.policy,mode=mode,level=args.level,origin_xy=args.origin,
                                                      xy=points.tolist()),indent=2))


if __name__ == '__main__':
    main()
