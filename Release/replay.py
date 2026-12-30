"""Recompute and compare the recorded benchmark, without running a model."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--jobs',type=int,default=2)
    args=ap.parse_args()
    cache=args.cache.resolve()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    src=Path(__file__).resolve().parent
    common=['--jobs',str(args.jobs)]
    def call(name,target,*params):
        subprocess.run([sys.executable,name+'.py',str(cache),str(target),*params],
                       cwd=src,check=True,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'})
    def match(a,b):
        if a.read_bytes()!=b.read_bytes():
            raise ValueError(f'Different results in {a} and {b}')
    ev=out/'evidence'
    call('bench',ev,*common)
    call('budgets',ev/'budgets.csv',*common)
    call('field_check',ev/'closed.csv')
    call('blind',ev/'infrared.csv')
    for expected in (src/'evidence').iterdir():
        if expected.suffix in ('.csv','.json'):
            match(expected,ev/expected.name)
    for k in ('observed','fixed','panels','patches','optical','retention','compact','phase'):
        flags={'phase':common,'compact':['--compact']}.get(k,[])
        dest=out/(k+'.csv')
        call('patches' if k=='compact' else k,dest,*flags)
        match(src/'followup'/dest.name,dest)
    print('All recorded Python benchmark results reproduced.')

if __name__=='__main__':
    main()
