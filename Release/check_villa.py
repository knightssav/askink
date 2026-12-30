"""Optional file discovery test against two pinned Villa source files.

Run on an isolated staging folder. Only execute the hash-checked discovery
functions. No network, model imports, native readers or Zarr writes.
"""
import argparse
import ast
from dataclasses import dataclass, replace
import hashlib
import os
from pathlib import Path
from types import SimpleNamespace
import warnings

from villa_bridge import read_json, recover, basename


# ScrollPrize/villa 521da2e0150349d3cbff46c549b5cec9ed479a37
SOURCES = {
    'data/segment.py': (
        '3cbfc2bdb47ac1904a34db7542fccd63c16e1fa9947046d72f18261884db7b0e',
        {'_LABEL_SUFFIXES', '_LABEL_EXTENSIONS', 'parse_label_asset_path',
         '_warn_if_validation_unused', 'discover_segment_labels'}),
    'preprocessing/create_label_zarrs.py': (
        '5c8b41c6b5741a79f4236a65240c3c6c06861fbe6cfb85c60fa54f5c13f86355',
        {'SKIP_DIR_NAMES', 'parse_target_image', 'is_target_image',
         'is_composite_image', 'find_target_images'}),
}


@dataclass
class InputSegment:
    segment_dir: Path
    segment_name: str
    data_config: SimpleNamespace
    inklabels: Path | None = None
    supervision_mask: Path | None = None
    validation_mask: Path | None = None


def check(source, folder):
    recover(folder)
    meta = read_json(folder/'askink.json')
    env = dict(Path=Path, os=os, replace=replace, Segment=InputSegment, warnings=warnings)
    for path, (expected, names) in SOURCES.items():
        code = (source/path).read_text(encoding='utf8').rstrip('\n') + '\n'
        if hashlib.sha256(code.encode()).hexdigest() != expected:
            raise ValueError(f'Different Villa revision for {path}')
        tree = ast.parse(code)
        tree.body = [n for n in tree.body if
                     (isinstance(n, ast.FunctionDef) and n.name in names) or
                     (isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) in names)]
        exec(compile(tree, path, 'exec'), env)
    version = meta['version']
    cfg = SimpleNamespace(label_version=f'v{version}')
    segment = InputSegment(folder, folder.name, cfg)
    found = env['discover_segment_labels'](segment, extension='.tif')
    targets = env['find_target_images'](folder)
    expected = {folder/basename(folder.name, k, version) for k in meta['pixels_sha256']}
    if set(targets) != expected:
        raise ValueError(f'Unexpected discovery results {targets}')
    for path in targets:
        parsed = env['parse_target_image'](path)
        if (getattr(found, parsed['label_kind']) != path or parsed['version_num'] != version
                or parsed['prefix'] != folder.name):
            raise ValueError(f'Version or segment mismatch for {path}')
        print('Discovered', path.name)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path, help='Villa vesuvius/src/vesuvius/ink_detection directory')
    cli.add_argument('folder', type=Path, help='a fresh staged segment')
    args = cli.parse_args()
    check(args.source, args.folder)
