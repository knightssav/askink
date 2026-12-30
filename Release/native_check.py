"""Read public replay fixtures through the proposed importer and the Villa converter.

Use an environment with the patch applied, vc_reader and zarr. This runs
only in a temporary directory. No sparse sample is placed in a training tree.
"""
import csv
from pathlib import Path
import subprocess
import tempfile
import sys

import numpy as np
from check_zarr import verify_tiff
from probe import check
from villa_bridge import plane

ROOT=Path(__file__).resolve().parent
DIMS={'0841':(1728,3072),'0009b':(2112,1472),'w058':(1536,1152),'w060':(1536,1152)}


def execute(folder):
    with (ROOT/'followup/retention.csv').open() as f:
        table={(r['case'],r['level']):r for r in csv.DictReader(f) if r['policy']=='reach'}
    for (case,(w,h)) in DIMS.items():
        for level in ('0','2'):
            grid=f'grid-{level}'
            path=ROOT/'integration/fixtures'/case/grid/'reference.csv'
            output=folder/grid/case
            command=[sys.executable,'-m','vesuvius.ink_detection.preprocessing.']
            def call(module,*args):
                subprocess.run(command[:2]+[command[2]+module,*map(str,args)],check=True)
            call('points_to_labels',path,output,'--width',w,'--height',h)
            with path.open() as f:
                pts=list(csv.DictReader(f))
            call('create_label_zarrs',output,'--workers',1)
            for kind,key in [('supervision_mask','supervised'),('inklabels','ink')]:
                tif=output/f'{case}_{kind}.tif'
                expected=np.zeros((h,w),np.uint8)
                for r in pts:
                    if r['ink'] and (key=='supervised' or r['ink']=='1'):
                        expected[int(r['y']),int(r['x'])]=255
                np.testing.assert_array_equal(plane(tif),expected)
                kept=verify_tiff(tif)
                if kept!=[int(table[case,level][f'{key}_{i}']) for i in range(6)]:
                    raise ValueError(f'Incorrect retention for {case} level {level}')
                print('PASS',case,grid,kind,*kept,flush=True)
            for coverage in (0.0,0.05):
                try:
                    count,held=check(output,2,coverage)
                    if held:
                        raise ValueError('Unexpected validation patches')
                    status='ok'
                except ValueError as exc:
                    if 'no nonzero voxels' in str(exc):
                        status='empty'
                    elif 'no valid patches' in str(exc):
                        status='filtered'
                    else:
                        raise
                    count=0
                print('PROBE',case,grid,coverage,status,count,flush=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        execute(Path(temp))
