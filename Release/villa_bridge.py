"""Stage reviewed points as Villa label TIFFs, or recover the review from them."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

import numpy as np
from PIL import Image


PAIR = ('inklabels', 'supervision_mask')
VALIDATION = 'validation_mask'


def read_json(path):
    return json.loads(path.read_text(encoding='utf8'))


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def plane(path, shape=None, binary=True):
    with Image.open(path) as img:
        if (img.format != 'TIFF' or img.mode != 'L' or img.n_frames != 1
                or img.tag_v2.get(274, 1) != 1 or img.tag_v2.get(262, 1) != 1):
            raise ValueError(f'{path} must be one upright 8-bit grayscale TIFF')
        if shape is not None and img.size != tuple(shape[::-1]):
            raise ValueError(f'{path} does not match the expected canvas')
        a = np.array(img)
    if binary and np.any((a != 0) & (a != 255)):
        raise ValueError(f'{path} must use 0 and 255')
    return a


def answered(plan, doc, shape):
    if doc.get('source') != 'review' or doc.get('reference_answers_shown') is not False or doc.get('trial_id'):
        raise ValueError('Expected a review with no reference answers revealed')
    if not re.fullmatch('[a-f0-9]{64}', plan.get('key', '')) or plan['key'] != doc.get('key'):
        raise ValueError('Plan key mismatch')
    xy, seen, labels = plan['xy'], doc['reviewed'], doc['answers']
    if not all(isinstance(a, list) and len(a) == len(xy) for a in (xy, seen, labels)):
        raise ValueError('Expected one status and one response per question')
    marks = {}
    visited = set()
    for (x, y), flag, a in zip(xy, seen, labels):
        if (type(x) is not int or type(y) is not int or not 0 <= x < shape[1]
                or not 0 <= y < shape[0] or (x, y) in visited):
            raise ValueError('Duplicate or invalid question coordinate')
        visited.add((x, y))
        if type(flag) is not bool or (a is not None and (not flag or type(a) is not int or a not in (0, 1))):
            raise ValueError('Invalid response or review status')
        if a is not None:
            marks[x, y] = a
    if not marks:
        raise ValueError('No reviewed ink or clear points')
    return marks


def review_planes(shape, marks):
    a = np.zeros(shape, np.uint8)
    for (x, y), value in marks.items():
        a[y, x] = 255 if value else 127
    return dict(answers=a, inklabels=(a == 255).astype('u1')*255,
                supervision_mask=(a != 0).astype('u1')*255)


def prior(base, segment, version):
    """Read one explicitly selected label version, including its validation mask."""
    masks = {}
    for kind in (*PAIR, VALIDATION):
        paths = [base / f'{segment}_{kind}{suffix}.{ext}'
                 for suffix in ([f'_v{version}', ''] if version == 1 else [f'_v{version}'])
                 for ext in ('tif', 'tiff')]
        matches = [p for p in paths if p.is_file()]
        if kind == VALIDATION and not matches:
            if any(p.name.lower().startswith(f'{segment}_validation_mask'.lower()) for p in base.iterdir()):
                raise ValueError('Found validation data but no matching versioned TIFF')
            continue
        if len(matches) != 1:
            raise ValueError(f'Expected exactly one {kind} TIFF at v{version}')
        masks[kind] = plane(matches[0], masks[PAIR[0]].shape if masks else None)
    return masks


def basename(segment, kind, version):
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]*', segment) or segment == 'unused':
        raise ValueError('Use a simple Villa segment directory name')
    if type(version) is not int or version < 1:
        raise ValueError('Version must be a positive integer')
    return f'{segment}_{kind}_v{version}.tif'


def recover(root):
    meta = read_json(root/'askink.json')
    if meta.pop('metadata_sha256') != digest(meta):
        raise ValueError('Modified review metadata')
    plan, doc = meta['plan'], meta['review']
    masks = {}
    for kind in (*PAIR, VALIDATION):
        if kind == VALIDATION and kind not in meta['pixels_sha256']:
            continue
        name = basename(meta['segment'], kind, meta['version'])
        a = plane(root/name, meta['canvas_wh'][::-1])
        if hashlib.sha256(a).hexdigest() != meta['pixels_sha256'][kind]:
            raise ValueError(f'Changed pixels in {name}')
        masks[kind] = a
    dx, dy = meta['origin_xy']
    labels = [None]*len(plan['xy'])
    for i in meta['answered_indices']:
        x, y = plan['xy'][i]
        if masks['supervision_mask'][y+dy, x+dx] != 255:
            raise ValueError('Missing supervision at answered point')
        labels[i] = int(masks['inklabels'][y+dy, x+dx] == 255)
    doc['answers'] = labels
    if digest([plan, doc]) != meta['review_sha256']:
        raise ValueError('Recovered decisions or plan do not match the original review')
    shape = tuple(meta['crop_wh'][::-1])
    return plan, doc, review_planes(shape, answered(plan, doc, shape))


def export(reviewed, output, version=1, origin=(0, 0), canvas=None, base=None, base_version=1):
    if output.exists():
        raise FileExistsError(output)
    segment = output.name
    basename(segment, PAIR[0], version)
    plan, doc = (read_json(reviewed/name) for name in ('questions.json', 'answers.json'))
    if 'origin_xy' in plan and list(origin) != plan['origin_xy']:
        raise ValueError('Staging origin must match the planned origin')
    if (reviewed/'simulation.tif').exists() or doc.get('source') != 'review':
        raise ValueError('Simulation cannot supply labels')
    manual = plane(reviewed/'answers.tif', binary=False)
    h, w = manual.shape
    marks = answered(plan, doc, manual.shape)
    for kind, expected in review_planes(manual.shape, marks).items():
        actual = manual if kind == 'answers' else plane(reviewed/f'{kind}.tif', manual.shape)
        if not np.array_equal(expected, actual):
            raise ValueError(f'{kind}.tif disagrees with the review record')
    if not base and base_version != 1:
        raise ValueError('A base version requires a base directory')
    if base:
        if base.name != segment or version <= base_version or base_version < 1 or canvas:
            raise ValueError('Use a matching base folder and a newer version. Base sets the canvas')
        masks = prior(base, segment, base_version)
        height, width = masks['inklabels'].shape
    else:
        width, height = canvas or (w, h)
        if min(width, height) < 2 or width*height > Image.MAX_IMAGE_PIXELS*2:
            raise ValueError('Use a 2D canvas within Pillow image size limits')
        masks = {kind: np.zeros((height, width), np.uint8) for kind in PAIR}
    dx, dy = origin
    if min(dx, dy) < 0 or dx + w > width or dy + h > height:
        raise ValueError('Review crop is outside the label canvas')
    new = 0
    ink, known = masks['inklabels'], masks['supervision_mask']
    for (x, y), a in marks.items():
        x, y = x+dx, y+dy
        if VALIDATION in masks and masks[VALIDATION][y, x]:
            raise ValueError(f'Point ({x}, {y}) touches a validation pixel')
        if (known[y, x] or ink[y, x]) and ink[y, x] != 255*a:
            raise ValueError(f'Conflicting label at ({x}, {y})')
        new += int(known[y, x] == 0)
        ink[y, x], known[y, x] = 255*a, 255
    retention=[]
    for level in range(6):
        k=2**level
        values=[a for (x,y),a in marks.items() if (x+dx)%k==0 and (y+dy)%k==0]
        retention.append(dict(level=level,ink=sum(values),observed=len(values)))
    if retention[plan.get('level',0)]['observed']!=len(marks):
        raise ValueError('Marks do not align to the planned pyramid level')
    meta = dict(retention=retention,segment=segment, version=version, base_version=base_version if base else None,
                origin_xy=list(origin), crop_wh=[w, h], canvas_wh=[width, height],
                plan=plan, review={k: v for k, v in doc.items() if k != 'answers'},
                answered_indices=[i for i, a in enumerate(doc['answers']) if a is not None],
                review_sha256=digest([plan, doc]), added=new,
                pixels_sha256={k: hashlib.sha256(a).hexdigest() for k, a in masks.items()})
    meta['metadata_sha256'] = digest(meta)
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/segment
        stage.mkdir()
        for kind, a in masks.items():
            Image.fromarray(a).save(stage/basename(segment, kind, version), compression='tiff_lzw')
        (stage/'askink.json').write_text(json.dumps(meta, indent=2), encoding='utf8')
        recover(stage)
        stage.rename(output)
    return meta


def restore(root, output):
    plan, doc, planes = recover(root)
    output.mkdir(parents=True)
    for name, obj in [('questions', plan), ('answers', doc)]:
        (output/f'{name}.json').write_text(json.dumps(obj, indent=2), encoding='utf8')
    for name, a in planes.items():
        Image.fromarray(a).save(output/f'{name}.tif')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest='command', required=True)
    stage = cmd.add_parser('export', help='write a new segment directory')
    stage.add_argument('reviewed', type=Path)
    stage.add_argument('output', type=Path)
    stage.add_argument('--version', type=int, default=1)
    stage.add_argument('--origin', type=int, nargs=2, default=(0, 0), metavar=('X', 'Y'))
    stage.add_argument('--canvas', type=int, nargs=2, metavar=('WIDTH', 'HEIGHT'))
    stage.add_argument('--base', type=Path, help='existing segment TIFF folder, read only')
    stage.add_argument('--base-version', type=int, default=1)
    undo = cmd.add_parser('restore', help='recover original review JSON and masks')
    undo.add_argument('root', type=Path)
    undo.add_argument('output', type=Path)
    args = vars(cli.parse_args())
    try:
        if args.pop('command') == 'export':
            record = export(**args)
            print("Retained reviewed positions at levels 0-5", [r['observed'] for r in record['retention']])
            print(f"Verified {len(record['answered_indices'])} decisions, {record['added']} newly supervised pixels")
        else:
            restore(**args)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as e:
        cli.error(str(e))
