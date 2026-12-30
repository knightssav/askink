"""Make masked-reader contact sheets from the public infrared photograph."""
from pathlib import Path
import hashlib
import json
import argparse
from urllib.request import urlopen
from PIL import Image,ImageDraw,ImageFont
from sources import _IR

PHOTO='ir_photo_on_8.64um.png'
DIGEST='b3aa7e79ddfc38bacadd52540e5d42b93c460caa596347c62084927166153d1c'


def ir_image(cache):
    path=Path(cache)/'data'/PHOTO
    if not path.is_file():
        with urlopen('https://raw.githubusercontent.com/'+_IR+'/data/'+PHOTO,timeout=60) as response:
            b=response.read()
        if hashlib.sha256(b).hexdigest()!=DIGEST:
            raise ValueError('Incorrect image')
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('Incorrect cache')
    return Image.open(path).convert('L')


def cards(photo, plan, out):
    out.mkdir(exist_ok=True,parents=True)
    for batch in range(4):
        tile=295
        im=Image.new('RGB',(4*tile,4*tile),'#17212c')
        draw=ImageDraw.Draw(im)
        for i in range(16):
            idx=batch*16+i
            x,y=plan[idx]
            X=(i%4)*tile
            Y=(i//4)*tile
            im.paste(photo.crop((x-141,y-141,x+142,y+142)),(X+6,Y+6))
            cx=X+147;cy=Y+147
            for d in [-1,1]:
                draw.line((cx+d*6,cy,cx+d*21,cy),fill='#ff391b',width=2)
                draw.line((cx,cy+d*6,cx,cy+d*21),fill='#ff391b',width=2)
            draw.rectangle((X+6,Y+6,X+43,Y+33),fill='#17212c')
            draw.text((X+10,Y+6),str(idx+1),fill='#ffffff',font=ImageFont.load_default(21))
        im.save(out/f'cards{batch+1}.png')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    plan=json.loads(Path('evidence/hecate-9.6um.plan.json').read_text())['reach']
    cards(ir_image(args.cache),plan,args.out)
