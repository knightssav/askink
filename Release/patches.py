"""Run the second-source check on all examples from Scroll Ink Brush's Compare page."""
import argparse, base64, csv, hashlib, json, zlib
from pathlib import Path
from urllib.request import urlopen
import numpy as np
from askink import ranking, questions, update, POLICIES
from bench import metrics, oracle, avoid

INDEX=json.loads(Path(__file__).with_name('followup').joinpath('patches.json').read_text())

def load(root):
    page=root/'Compare.html.data' if (root/'Compare.html.data').is_file() else root/'Compare.html'
    if not page.exists():
        url='https://raw.githubusercontent.com/{repository}/{commit}/{file}'.format(**INDEX)
        with urlopen(url,timeout=90) as response:
            data=response.read()
        if hashlib.sha256(data).hexdigest()!=INDEX['sha256']:
            raise ValueError('Unexpected source')
        root.mkdir(parents=True,exist_ok=True)
        page.write_bytes(data)
    data=page.read_bytes()
    if hashlib.sha256(data).hexdigest()!=INDEX['sha256']:
        raise ValueError('Incorrect cache')
    rows=json.JSONDecoder().raw_decode(data.decode().split('const examples=')[1])[0]
    for case,item in zip(INDEX['cases'],rows,strict=True):
        raw=zlib.decompress(base64.b64decode(item['data']))
        if hashlib.sha256(raw).hexdigest()!=case['packet_sha256'] or case['origin_yx']!=[item['top'],item['left']]:
            raise ValueError('Unexpected packet')
        a,r=np.frombuffer(raw,dtype=np.uint8).reshape(2,1024,1024)
        yield case,a.astype('f')/255,r

def run(root,mode="reach"):
    for case,p,r in load(root):
        u=case['microns']
        v=np.ones_like(p,bool)
        q=ranking(p,v)
        plan={s:questions(q,v,u,8,s) for s in POLICIES}
        known=r!=0
        y=r==2
        test=avoid(known,plan.values(),u,0)
        for count in (2,4,8):
            far=avoid(test,[plan[s][:count] for s in ('reach','uncertain')],u,250)
            for policy in ('raw',*POLICIES):
                xy=plan.get(policy,[])[:count]
                answers=oracle(xy,known,y)
                z=update(q,v,u,xy,answers,mode) if len(xy) else p
                for d,m in ((0,test),(250,far)):
                    t=y[m]
                    row=metrics(t,z[m]) if t.any() and not t.all() else dict(n=len(t),positives=int(t.sum()),AP=None,fp=None,hits=None)
                    yield dict(tile=case['id'],questions=count,exclude=d,policy=policy,
                               yes=answers.count(1),no=answers.count(0),skip=answers.count(None),**row)
        print(case['id'],flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument("--compact",action="store_true")
    args=ap.parse_args()
    with args.output.open('x',newline='') as f:
        for i,row in enumerate(run(args.cache,'compact' if args.compact else 'reach')):
            if i==0:
                writer=csv.DictWriter(f,fieldnames=list(row),lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
