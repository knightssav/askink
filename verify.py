"""Verify the contents of the unpacked handoff. Python 3, standard library only."""
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parent
rows = (root/'SHA256SUMS').read_text(encoding='utf8').splitlines()
for row in rows:
    expected, name = row.split('  ',1)
    path = (root/name).resolve()
    if root not in path.parents or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise SystemExit('Check failed for '+name)
print('Verified',len(rows),'files.')
