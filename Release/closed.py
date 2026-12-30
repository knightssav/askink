"""Visual-only exercise on two closed-scroll fields, without reference labels."""
from pathlib import Path
import argparse
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import sources

def cards(cache,out,case):
    p,v,u=sources.load_map(cache,case)
    out.mkdir(exist_ok=True,parents=True)
    pts=json.loads(Path(f'evidence/{case}.plan.json').read_text())['reach']
    a=Image.fromarray(np.round(255*np.clip((.81-p)/.58,0,1)).astype('uint8'))
    for batch in range(4):
        tile=344
        im=Image.new('RGB',(tile*4,tile*4),'#171e2a')
        dr=ImageDraw.Draw(im)
        for i in range(16):
            idx=batch*16+i
            x,y=pts[idx]
            X=(i%4)*tile; Y=(i//4)*tile
            region=Image.new('L',(569,569),139)
            region.paste(a,(284-x,284-y))
            im.paste(region.resize((335,335),Image.Resampling.LANCZOS),(X+4,Y+4))
            cx=X+171;cy=Y+171
            for d in [-1,1]:
                dr.line((cx+d*6,cy,cx+d*20,cy),fill='#ff5921',width=2)
                dr.line((cx,cy+d*6,cx,cy+d*20),fill='#ff5921',width=2)
            dr.rectangle((X+4,Y+4,X+49,Y+32),fill='#171e2a')
            dr.text((X+9,Y+4),str(idx+1),fill='#ffffff',font=ImageFont.load_default(21))
        im.save(out/f'cards{batch+1}.png')
    a.thumbnail((1100,850))
    a.save(out/'context.png')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache')
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    for k in ['w058','w060']:
        cards(args.cache,args.out/k,k)
