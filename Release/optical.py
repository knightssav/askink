"""Rebuild the photograph-only exercise on P.Herc. 343P and score recorded calls."""
import argparse, csv, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from askink import questions, ranking, update, payload, save_review
from bench import avoid, oracle, metrics
from photo import ir_image
import sources

BOX=(250,300,1600,1800)
AREA=np.s_[300:1800,250:1600]

def setup(cache):
    p,v,u=sources.load_map(cache,'v8-in')
    p,v=p[AREA],v[AREA]
    q=ranking(p,v)
    plans={s:questions(q,v,u,32,s) for s in ('reach','uncertain')}
    points=np.unique(np.vstack(list(plans.values())),axis=0)
    np.random.default_rng(3941).shuffle(points)
    return p,v,u,q,plans,points

def cards(cache,out):
    *_,points=setup(cache)
    photo=ir_image(cache)
    out.mkdir(exist_ok=False,parents=True)
    photo.crop(BOX).save(out/'field.png')
    for i in range(0,len(points),12):
        im=Image.new('RGB',(3*528,4*390),'#152322')
        for j,(x,y) in enumerate(points[i:i+12]):
            cx=x+BOX[0]
            cy=y+BOX[1]
            ox=528*(j%3)+4
            oy=390*(j//3)+4
            d=ImageDraw.Draw(im)
            for dx,dy,r,w in ((0,0,360,381),(383,121,68,137)):
                crop=photo.crop((cx-r,cy-r,cx+r+1,cy+r+1))
                patch=crop.resize((w,w),Image.Resampling.LANCZOS)
                im.paste(patch,(ox+dx,oy+dy))
                px=ox+dx+w//2
                py=oy+dy+w//2
                for k in [-1,1]:
                    for col,width in [('#510707',3),('#ff6749',1)]:
                        d.line((px+k*4,py,px+k*21,py),fill=col,width=width)
                        d.line((px,py+k*4,px,py+k*21),fill=col,width=width)
            d.text((ox+428,oy+64),str(i+j+1),font=ImageFont.load_default(27),fill='#fffce5')
        im.save(out/f'card{i//12+1}.png')
    print(len(points))

READS=[
    '0101000000?0' '0000000?0000' '000000000001' '00010?001001' '000000010000' '0000',
    '010100000000' '0000000?0000' '000000000001' '00010?001001' '000000010000' '0000'
]

def run(cache,out):
    p,v,u,q,plans,points=setup(cache)
    known,y=sources.load_labels(cache,'v8-in')
    known,y=known[AREA],y[AREA]
    lut={tuple(xy):i for i,xy in enumerate(points)}
    rows=[]
    for s,xy in plans.items():
        ref=oracle(xy,known,y)
        reads=[[None if a[lut[tuple(pt)]]=='?' else int(a[lut[tuple(pt)]]) for pt in xy] for a in READS]
        agree=[a if a==b else None for a,b in zip(*reads)]
        for who,answers in [('raw',[None]*32),('A',reads[0]),('B',reads[1]),('agree',agree),('clear_control',[0]*32),('replay',ref)]:
            pairs=[(a,b) for a,b in zip(answers,ref) if a is not None and b is not None]
            z=update(q,v,u,xy,answers) if who!='raw' else p
            for d in (0,250):
                m=avoid(known,plans.values(),u,d)
                rows.append(dict(policy=s,method=who,exclude=d,answered=32-answers.count(None),scorable=len(pairs),
                       tp=pairs.count((1,1)),tn=pairs.count((0,0)),fn=pairs.count((0,1)),fp_point=pairs.count((1,0)),
                       **metrics(y[m],z[m])))
    with out.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('cache',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--cards',action='store_true')
    args=cli.parse_args()
    if args.cards:
        cards(args.cache,args.out)
    else:
        run(args.cache,args.out)
