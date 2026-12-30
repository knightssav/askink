"""Draw the four full-field comparisons and an overlay of the retained coordinates."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont
import sources
from askink import ranking,questions,update
from bench import avoid,oracle
from figures import NAMES

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('cache')
ap.add_argument('directory',type=Path)
args=ap.parse_args()
args.directory.mkdir(exist_ok=True)

def plate(case):
    p,v,known,y,u=sources.load(args.cache,case)
    q=ranking(p,v)
    plans={(s,l):questions(q,v,u,32,s,level=l) for s in ('reach','uncertain') for l in (0,2)}
    m=avoid(known,plans.values(),u,0)
    bg=m&~y
    labels=['Detector','Uncertainty · L2','AskInk · L2','Reference']
    images=[p]
    for s in ('uncertain','reach'):
        xy=plans[s,2]
        images.append(update(q,v,u,xy,oracle(xy,known,y)))
    images.append(None)
    panel=Image.new('RGB',(1600,503),'#fffdf8')
    d=ImageDraw.Draw(panel)
    for i,(name,z) in enumerate(zip(labels,images)):
        selected=y
        if z is not None:
            k=z[bg]
            idx=len(k)-int(len(k)//20)
            selected=z>=np.partition(k,idx)[idx]
        canvas=np.full((*y.shape,3),[212,217,211],dtype=np.uint8)
        canvas[m]=[253,249,240]
        canvas[m&selected]=[27,48,43]
        field=Image.fromarray(canvas)
        field.thumbnail((384,380),Image.Resampling.LANCZOS)
        panel.paste(field,(i*400+(400-field.width)//2,70+(380-field.height)//2))
        d.text((i*400+200,43),name,fill='#00675a' if i==2 else '#193832',anchor='mm',font=ImageFont.load_default(27))
    d.text((800,477),f'{NAMES[case]}   /   32 reference questions per assisted map   /   Gray pixels unscored   /   Vesuvius Challenge, CC BY-NC 4.0',anchor='mm',fill='#32544d',font=ImageFont.load_default(21))
    panel.save(args.directory/(case+'-grid.png'))
    if case!='0841':
        return
    fig=Image.new('RGB',(1500,648),'#122e2a')
    draw=ImageDraw.Draw(fig)
    coords=plans['reach',0]
    pts=plans['reach',2]
    for i,(title,xy) in enumerate(zip(['Original questions','Retained at L2','Aligned questions','Retained at L2'],[coords,coords,pts,pts])):
        left=20+i*370
        canvas=np.full((*v.shape,3),[37,65,59],dtype='uint8')
        canvas[v]=np.array([224,226,211])-q[v,None]*[150,139,135]
        mapim=Image.fromarray(canvas)
        mapim.thumbnail((347,482),Image.Resampling.LANCZOS)
        xoff=left+(352-mapim.width)//2
        fig.paste(mapim,(xoff,72))
        marks=0
        for (x,j),a in zip(xy,oracle(xy,known,y)):
            if a is None or (i%2==1 and (x%4 or j%4)):
                continue
            px=xoff+(x+.5)*mapim.width/v.shape[1]
            py=72+(j+.5)*mapim.height/v.shape[0]
            draw.ellipse((px-5,py-5,px+5,py+5),fill='#ffa154' if i<2 else '#46f6cc',outline='#192822',width=2)
            marks+=1
        draw.text((left+176,40),title,fill='#fffdf8',anchor='mm',font=ImageFont.load_default(28))
        draw.text((left+176,584),f'{marks} positions',fill='#ffb364' if i<2 else '#69e3cb',anchor='mm',font=ImageFont.load_default(24))
    draw.text((750,625),'P.Herc. 841   /   Enlarged markers on the same frozen score map   /   Vesuvius Challenge, CC BY-NC 4.0',anchor='mm',fill='#c9d9d6',font=ImageFont.load_default(21))
    fig.save(args.directory/'retention.png')

for case in sources.CASES[1:5]:
    plate(case)
