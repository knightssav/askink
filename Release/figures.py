"""Rebuild the illustrated comparisons or the offline infrared example."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from askink import ranking,update,payload,save_review,questions
from bench import oracle,avoid
from field_check import CALLS,parse
from photo import ir_image
import sources

NAMES={'0500p2':'P.Herc. 500P2','0841':'P.Herc. 841','0009b':'P.Herc. 9B','w058':'P.Herc. 1447  /  58',
       'w060':'P.Herc. 1447  /  60','hecate-9.6um':'P.Herc. 343P  /  Hecate',
       'reader-v3':'P.Herc. 343P  /  Reader V3','reader-v2':'P.Herc. 343P  /  Reader V2','v8-in':'P.Herc. 343P  /  v8-in'}


def draw(case,cache,root):
    p,v,m,y,u=sources.load(cache,case)
    plan={s:np.array(a) for s,a in json.loads(Path(f'evidence/{case}.plan.json').read_text()).items()}
    xy=plan['reach']
    q=ranking(p,v)
    a=oracle(xy,m,y)
    ranked=update(q,v,u,xy,a)
    sets=[('Detector',p),('Round brush',update(q,v,u,xy,a,'round')),('AskInk',ranked),('Reference',None)]
    if case in CALLS:
        sets.insert(2,('AI answers',update(q,v,u,xy,parse(CALLS[case]))))
    panel=Image.new('RGB',(len(sets)*420+40,630),'#fffdf8')
    d=ImageDraw.Draw(panel)
    title=ImageFont.load_default(30)
    small=ImageFont.load_default(21)
    d.text((25,14),NAMES[case]+'     /     64 questions per assisted map',fill='#12352f',font=title)
    score=avoid(m,plan.values(),u,0)
    bg=score & ~y
    # Show results at a matched false call allowance. Do not use any threshold to choose questions.
    for i,(caption,z) in enumerate(sets):
        if z is None:
            chosen=y
        else:
            num=int(bg.sum()//20)
            k=z[bg]
            cutoff=np.partition(k,len(k)-num)[len(k)-num]
            chosen=z>=cutoff
        rgba=np.full((*m.shape,3),[206,211,207],dtype='uint8')
        rgba[m]=[252,249,241];rgba[chosen&m]=[31,43,40]
        im=Image.fromarray(rgba)
        im.thumbnail((404,430),Image.Resampling.LANCZOS)
        x=28+i*420
        d.text((x,69),caption,fill='#157067' if caption=='AskInk' else '#203333',font=small)
        panel.paste(im,(x+(404-im.width)//2,110+(430-im.height)//2))
    d.text((25,558),'Dark = selected. Gray = unscored. Approx. 5% false calls per map, including display ties. AI = detector only.',font=small,fill='#42504d')
    d.text((25,590),'AskInk and round brush use published answers. Vesuvius Challenge / CC BY-NC 4.0. See CREDITS.md for sources.',font=small,fill='#42504d')
    panel.save(root/(case+'.png'))


def demo(cache,dest,case='hecate-9.6um'):
    p,v,u=sources.load_map(cache,case)
    xy=questions(ranking(p,v),v,u)
    m,y=sources.load_labels(cache,case)
    if case=='hecate-9.6um':
        ref=np.asarray(ir_image(cache),dtype='f')/255
        data=payload(p,v,u,xy,'P.Herc. 343P · Hecate 9.6 µm',ref,oracle(xy,m,y))
    else:
        data=payload(p,v,u,xy,NAMES[case]+' · Reader V3',None,oracle(xy,m,y))
        data['credits']='salasana7 · Y. Nader et al. · D. Russo · '
    save_review(dest,data)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache')
    parser.add_argument('dest',type=Path)
    parser.add_argument('--demo',action='store_true')
    parser.add_argument('--case',choices=['hecate-9.6um','w058','w060'],default='hecate-9.6um')
    args=parser.parse_args()
    if args.demo:
        demo(args.cache,args.dest,args.case)
    else:
        args.dest.mkdir(exist_ok=True)
        for case in sources.CASES:
            draw(case,args.cache,args.dest)
