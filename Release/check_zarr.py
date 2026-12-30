"""Verify Villa label pyramids against staged TIFFs. Optional dependency: zarr."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import zarr

from villa_bridge import basename, plane, read_json, recover


def verify(folder):
    recover(folder)
    meta = read_json(folder/'askink.json')
    for kind in meta['pixels_sha256']:
        tif = folder/basename(folder.name, kind, meta['version'])
        verify_tiff(tif)


def verify_tiff(tif):
    """Read-only TIFF / OME-Zarr parity check, independent of review provenance."""
    tif = Path(tif)
    expected = plane(tif)
    group = zarr.open_group(str(tif.with_suffix('.zarr')), mode='r')
    levels = [d['path'] for d in group.attrs['multiscales'][0]['datasets']]
    if levels != list('012345'):
        raise ValueError(f'Unexpected pyramid levels in {tif.stem}')
    counts = []
    for level in levels:
        volume = group[level]
        if (volume.shape != (65, *expected.shape) or volume.dtype != expected.dtype
                or list(volume.attrs['_ARRAY_DIMENSIONS']) != ['z', 'y', 'x']):
            raise ValueError(f'Unexpected layout in {tif.stem} level {level}')
        for y in range(0, expected.shape[0], 512):
            for x in range(0, expected.shape[1], 512):
                window = np.s_[y:y+512, x:x+512]
                block = volume[(slice(None), *window)]
                if (not np.array_equal(block[32], expected[window])
                        or np.any(block[:32]) or np.any(block[33:])):
                    raise ValueError(f'Different pixels in {tif.stem} level {level} at {x}, {y}')
        counts.append(int(np.count_nonzero(expected)))
        expected = expected[::2, ::2]
    print(f'{tif.stem} verified at all 6 levels, nonzero counts {counts}')
    return counts


def run_villa(folder):
    """Convert copies of precisely the staged TIFFs in a clean temporary tree."""
    recover(folder)
    meta = read_json(folder/'askink.json')
    with tempfile.TemporaryDirectory() as tmp:
        sample = Path(tmp)/folder.name
        sample.mkdir()
        shutil.copyfile(folder/'askink.json', sample/'askink.json')
        for kind in meta['pixels_sha256']:
            name = basename(folder.name, kind, meta['version'])
            shutil.copyfile(folder/name, sample/name)
        subprocess.run([sys.executable, '-m',
                        'vesuvius.ink_detection.preprocessing.create_label_zarrs',
                        str(sample), '--workers', '1'], check=True)
        verify(sample)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path, help='a staged segment directory')
    cli.add_argument('--run-villa', action='store_true',
                     help='use the installed Villa CLI on temporary copies first')
    args = cli.parse_args()
    (run_villa if args.run_villa else verify)(args.folder)
