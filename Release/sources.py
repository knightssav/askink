"""Download pinned public ink maps and load detector inputs separately from labels.

python sources.py DIRECTORY            # fetch missing files and verify everything
python sources.py DIRECTORY --offline  # check an existing cache without network

See CREDITS.md for upstream licensing, data provenance and score conventions.
"""
import argparse
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.special import expit


CASES = ("0500p2", "0841", "0009b", "w058", "w060",
         "reader-v3", "reader-v2", "v8-in", "hecate-9.6um")
PITCH_UM = {"0500p2": 8.860, "0841": 9.612, "0009b": 9.604,
            **dict.fromkeys(CASES[3:], 8.64)}
_IR = "DomRusso2/ir-truth-9um/7e96b969d3a1407504db4826543136573bda78b8"
_REVISIONS = {
    "scores": "HTC682/ink-depth/36eb9f4ff0126d31482036ced3db3d62ed8d3ae4",
    "examples": "salasana7/papyrus-repair/bae01dea0e894d54e7e5ff9cf4f21455c4dad67d",
    "maps": _IR, "data": _IR,
}
SHA256 = {
    "scores/0500p2.npz": "f98d605f3e82e77a88604181ac27748510e160ae26863d5ae2995aa520592de6",
    "scores/0841.npz": "2002b44ef6a0b23e10b0135b6e154bf3e6d836fb835fcaacde86621f0f20bd08",
    "scores/0009b.npz": "0f23473622b1dce6cff91a4012d4ac64807a95c047f8604d9c3b6901003c6b44",
    "examples/w058/published.npz": "b4f046e8126064b6d2ddb6168fc425fae2f916d3ffc1f81175edd78601751456",
    "examples/w058/labels.npz": "65da1641d03c068bd2afa12f21578bdda092ade4081acbe358580b2c7beb2704",
    "examples/w060/published.npz": "e73cf5e73982b7800af399ebad45181be10a0f615683092652408bc990d5f6a3",
    "examples/w060/labels.npz": "9f5a57801380d17c09dc94a96faa847a72ed0722b0c84a43395d5ecf54195972",
    "maps/reader-v3.png": "d2abe2dc8b0b9d9f646d8e650a21edce02d10bac386b31601dcef34c70c31b52",
    "maps/reader-v2.png": "647b3d896c0ad40f60af00d80aeaea8f395d41d548bed9d2bfaa7f839e312198",
    "maps/v8-in.png": "53f09cf6f958cf28bacf9c858f25fec622ec883e977d6e30294aecb076264af3",
    "maps/hecate-9.6um.png": "bf33e2014bebfe989247041bfc497c8f172d9e8b083a81d644adb9718caf5483",
    "data/truth_ink.png": "e59ef573f32bb520b5f7ae167606ccac149cf20439e4135bbb596fd35fa9ae5e",
    "data/truth_noink.png": "52bb433693b609aa26e20edfd1c9e901b25d4230f3d35974e1125bb20807db1f",
}


def url(name):
    revision = _REVISIONS[name.split("/", 1)[0]]
    return f"https://raw.githubusercontent.com/{revision}/{name}"


def _verify(path, name):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != SHA256[name]:
        raise ValueError(f"SHA-256 mismatch for {name}. Expected {SHA256[name]}, got {digest.hexdigest()}.")
    return path


def _cached(root, name):
    path = Path(root) / name
    if not path.is_file():
        raise FileNotFoundError(f"Missing {path}. Run python sources.py {root!s} first.")
    return _verify(path, name)


def fetch(root, offline=False):
    """Download only missing assets. Refuse a corrupt cache until repaired."""
    for name in SHA256:
        path = Path(root) / name
        if offline or path.exists():
            _cached(root, name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
                partial = Path(tmp.name)
            try:
                with urlopen(url(name), timeout=60) as response, partial.open("wb") as out:
                    for block in iter(lambda: response.read(1024 * 1024), b""):
                        out.write(block)
                _verify(partial, name)
                os.replace(partial, path)
            finally:
                partial.unlink(missing_ok=True)
        print("Verified", name, flush=True)


def _png(root, name):
    with Image.open(_cached(root, name)) as image:
        return np.array(image)


def load_map(root, case):
    """Return probability-like score, detector support and nominal microns/pixel.

    No targets or certainty masks are extracted here. HTC packs its mixed scores
    in row-major order over valid locations, so that footprint is required.
    """
    if case not in CASES:
        raise ValueError(f"Unknown map {case!r}")
    if case in CASES[:3]:
        with np.load(_cached(root, f"scores/{case}.npz"), allow_pickle=False) as d:
            available = d["valid"]
            p = np.zeros(available.shape, np.float32)
            p[available] = d["mixed"]
    elif case in CASES[3:5]:
        with np.load(_cached(root, f"examples/{case}/published.npz"), allow_pickle=False) as d:
            p = expit(gaussian_filter(d["logits"], 4.0))
        available = np.ones(p.shape, bool)
    else:
        # Stored precision differs by reader. Do not stretch by observed extrema.
        p = _png(root, f"maps/{case}.png").astype(np.float32)
        p /= 65535.0 if case == "v8-in" else 255.0
        available = np.ones(p.shape, bool)
    if p.ndim != 2 or not np.isfinite(p).all() or p.min() < 0 or p.max() > 1:
        raise ValueError(f"Invalid detector scores for {case}")
    return p.astype(np.float32, copy=False), available, PITCH_UM[case]


def load_labels(root, case):
    """Return the evaluation mask and binary target. Ignore values outside the mask."""
    if case not in CASES:
        raise ValueError(f"Unknown map {case!r}")
    if case in CASES[:3]:
        with np.load(_cached(root, f"scores/{case}.npz"), allow_pickle=False) as d:
            mask = d["valid"]
            target = np.zeros_like(mask)
            target[mask] = d["votes"] >= 8
    elif case in CASES[3:5]:
        with np.load(_cached(root, f"examples/{case}/labels.npz"), allow_pickle=False) as d:
            mask, target = d["certainty"], d["ink"]
    else:
        target = _png(root, "data/truth_ink.png") > 0
        negative = _png(root, "data/truth_noink.png") > 0
        if (negative & target).any():
            raise ValueError("Conflicting infrared labels")
        mask = target | negative
    return mask, target


def load(root, case):
    """Return (scores, available, score_mask, target, pitch_um) for evaluation."""
    p, available, pitch_um = load_map(root, case)
    mask, target = load_labels(root, case)
    if p.shape != mask.shape or mask.shape != target.shape or (mask & ~available).any():
        raise ValueError(f"Score and label support disagree for {case}")
    return p, available, mask, target, pitch_um


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch and verify 13 source files for nine maps.")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--offline", action="store_true", help="Check existing files only")
    args = parser.parse_args()
    try:
        fetch(args.directory, offline=args.offline)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
