import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

import villa_bridge as bridge


class VillaBridgeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.r = self.root/'reviewed'
        self.r.mkdir()
        self.out = self.root/'draft'/'unit-w012'
        self.base = self.root/'old'/self.out.name
        self.plan = dict(key='e'*64, pitch_um=9.36, xy=[[8, 2], [3, 5], [0, 0], [2, 6]])
        self.doc = dict(key=self.plan['key'], source='review', answers=[1, 0, None, None],
                        reference_answers_shown=False, reviewed=[True, True, True, False])
        (self.r/'questions.json').write_text(json.dumps(self.plan))
        (self.r/'answers.json').write_text(json.dumps(self.doc))
        a = np.zeros((7, 9), np.uint8)
        a[2, 8], a[5, 3] = 255, 127
        Image.fromarray(a).save(self.r/'answers.tif')
        Image.fromarray(np.where(a == 255, a, 0)).save(self.r/'inklabels.tif')
        Image.fromarray(np.maximum(a, (a > 0).astype('u1')*255)).save(self.r/'supervision_mask.tif')

    def test_sparse_and_restore(self):
        bridge.export(self.r, self.out, version=7, origin=(7, 3), canvas=(21, 14))
        known = bridge.plane(self.out/'unit-w012_supervision_mask_v7.tif')
        ink = bridge.plane(self.out/'unit-w012_inklabels_v7.tif')
        self.assertEqual(known.shape, (14, 21))
        self.assertEqual(np.argwhere(known).tolist(), [[5, 15], [8, 10]])
        self.assertEqual(np.argwhere(ink).tolist(), [[5, 15]])
        undo = self.root/'recovered'
        bridge.restore(self.out, undo)
        self.assertEqual(bridge.read_json(undo/'questions.json'), self.plan)
        self.assertEqual(bridge.read_json(undo/'answers.json'), self.doc)
        for path in self.r.glob('*.tif'):
            np.testing.assert_array_equal(bridge.plane(path, binary=False),
                                          bridge.plane(undo/path.name, binary=False))
        with self.assertRaises(FileExistsError):
            bridge.export(self.r, self.out)

    def prior(self, kind, xy):
        self.base.mkdir(parents=True, exist_ok=True)
        a = np.zeros((8, 10), np.uint8)
        for x, y in xy:
            a[y, x] = 255
        path = self.base/f'unit-w012_{kind}.tif'
        Image.fromarray(a).save(path)
        return path

    def test_merge(self):
        self.prior('inklabels', [(1, 2), (8, 2)])
        old = self.prior('supervision_mask', [(1, 2), (8, 2)])
        held = self.prior('validation_mask', [(5, 6)])
        meta = bridge.export(self.r, self.out, version=2, base=self.base)
        self.assertEqual(meta['added'], 1)
        self.assertEqual(np.count_nonzero(bridge.plane(old)), 2)
        self.assertEqual(np.count_nonzero(bridge.plane(self.out/'unit-w012_supervision_mask_v2.tif')), 3)
        np.testing.assert_array_equal(bridge.plane(held), bridge.plane(self.out/'unit-w012_validation_mask_v2.tif'))
        self.assertEqual(bridge.recover(self.out)[1], self.doc)

    def test_protect_validation_and_conflicts(self):
        self.prior('inklabels', [])
        self.prior('supervision_mask', [(8, 2)])
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            bridge.export(self.r, self.out, version=2, base=self.base)
        self.prior('supervision_mask', [])
        held = self.prior('validation_mask', [(3, 5)])
        with self.assertRaisesRegex(ValueError, 'touches'):
            bridge.export(self.r, self.out, version=2, base=self.base)
        held.rename(self.base/'unit-w012_validation_mask_v3.tif')
        with self.assertRaisesRegex(ValueError, 'validation data'):
            bridge.export(self.r, self.out, version=2, base=self.base)
        self.assertFalse(self.out.exists())

    def test_unsafe_records(self):
        for change in [dict(source='simulation'), dict(reference_answers_shown=True),
                       dict(reviewed=[True, False, True, True]), dict(answers=[0, 1, None, None]),
                       dict(key='a'*64), dict(answers=[1, 0, 0.2, None])]:
            with self.subTest(change=change):
                (self.r/'answers.json').write_text(json.dumps(self.doc | change))
                with self.assertRaises(ValueError):
                    bridge.export(self.r, self.out)
                self.assertFalse(self.out.exists())

    def test_invalid_geometry_and_corruption(self):
        with self.assertRaises(ValueError):
            bridge.export(self.r, self.out, origin=(1, 0))
        bridge.export(self.r, self.out)
        Image.new('L', (9, 7)).save(self.out/'unit-w012_supervision_mask_v1.tif')
        with self.assertRaisesRegex(ValueError, 'Changed'):
            bridge.recover(self.out)


if __name__ == '__main__':
    unittest.main()
