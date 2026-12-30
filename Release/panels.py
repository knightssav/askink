"""Replay on the three inkbench validation panels. Keep all methods on the same support."""
from pathlib import Path
import argparse, csv, hashlib, json
from urllib.request import urlopen
import numpy as np
from PIL import Image
from askink import ranking, questions, update, POLICIES
from bench import metrics, oracle, avoid

INDEX=json.loads(Path(__file__).with_name('followup').joinpath('panels.json').read_text())

def panels(root):
    for item in INDEX['cases']:
        spec=item['source']
        path=root/Path(spec['file']).name
        if not path.exists():
            url='https://raw.githubusercontent.com/{repository}/{commit}/'.format(**INDEX)+spec['file']
            with urlopen(url,timeout=60) as response:
                data=response.read()
            if hashlib.sha256(data).hexdigest()!=spec['sha256']:
                raise ValueError('Unexpected source')
            root.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=spec['sha256']:
            raise ValueError('Incorrect cache')
        im=np.asarray(Image.open(path))
        h,w=item['shape']
        if im.shape!=(h,3*w+20) or not np.all((im[:,:w]==0)|(im[:,:w]==255)):
            raise ValueError('Unexpected panels')
        a,b=im[:,w+10:2*w+10],im[:,-w:]
        v=(a>0)|(b>0)
        if v.sum()!=item['supported_pixels']:
            raise ValueError('Support differs')
        yield item['id'],dict(single=a.astype('f')/255,ensemble=b.astype('f')/255),v,im[:,:w]==255,item['microns']

def analysis(root):
    for name,maps,v,y,u in panels(root):
        q={k:ranking(p,v) for k,p in maps.items()}
        paths={(k,s):questions(q[k],v,u,16,s) for k in q for s in POLICIES}
        mask=avoid(v,paths.values(),u,0)
        for n in (4,8,16):
            far=avoid(mask,[xy[:n] for (k,s),xy in paths.items() if s in ('reach','uncertain')],u,250)
            for k,p in maps.items():
                for mode in ('compact','reach'):
                    for s in ('raw',*POLICIES):
                        xy=paths.get((k,s),[])[:n]
                        a=oracle(xy,v,y)
                        z=update(q[k],v,u,xy,a,mode)
                        wrong=(q[k]>=.5)!=y
                        after=(z>=.5)!=y
                        for d,m in ((0,mask),(250,far)):
                            t=y[m]
                            row=metrics(t,(p if s=='raw' else z)[m]) if t.any() and not t.all() else dict(n=len(t),positives=int(t.sum()),AP=None,fp=None,hits=None)
                            yield dict(case=name,model=k,questions=n,mode=mode,policy=s,exclude=d,yes=a.count(1),no=a.count(0),
                                       fixed=int((m&wrong&~after).sum()),harmed=int((m&~wrong&after).sum()),**row)
        print(name,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('output',type=Path)
    args=ap.parse_args()
    with args.output.open('x',newline='') as f:
        for i,row in enumerate(analysis(args.cache)):
            if i==0:
                writer=csv.DictWriter(f,fieldnames=list(row),lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
