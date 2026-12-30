"""Optional Villa shape and patch test. Use existing label Zarrs, no CT data."""
import argparse
from pathlib import Path
import shutil
import tempfile
import zarr

from vesuvius.ink_detection.config import InkDataConfig
from vesuvius.ink_detection.data.segment import gather_segments
from vesuvius.ink_detection.data.patch_finding_default import find_segment_patches
from vesuvius.ink_detection.preprocessing import validate_segments
from vesuvius.ink_detection.volume_io import open_volume
from villa_bridge import plane


def check(folder, scale, coverage):
    version = 'v1'
    with tempfile.TemporaryDirectory() as tmp:
        segment = Path(tmp)/'shape_only'/folder.name
        segment.mkdir(parents=True)
        for kind in ('inklabels','supervision_mask'):
            name = f'{folder.name}_{kind}.tif' 
            shutil.copyfile(folder/name, segment/name)
            shutil.copytree((folder/name).with_suffix('.zarr'), (segment/name).with_suffix('.zarr'))
        dummy = segment/(folder.name+'.zarr')
        volume = zarr.open_group(str(dummy), mode='w')
        h,w = plane(folder/name).shape
        for level in range(6):
            volume.create_dataset(str(level), dtype='u1', shape=(21,h,w),
                                  chunks=(21,128,128), fill_value=0)
            h, w = (h+1)//2, (w+1)//2
        if validate_segments.main([tmp, '--workers', '1', '--version-id', version, '--no-progress']):
            raise ValueError('Villa rejected the labels or geometry')
        config = InkDataConfig.from_mapping(dict(
            patch_size=(21,64,64), patch_overlap=0.5, patch_min_labeled_coverage=coverage,
            datasets=[dict(segments_path=segment.parent, segment_names=[segment.name],
                           surface_volume_path=str(dummy), volume_scale=scale)],
            label_version=version))
        selected, = gather_segments(config)
        train, held = find_segment_patches(selected, open_volume)
        return len(train),len(held)
