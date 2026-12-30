import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from PIL import Image

import askink
import bench


class TestAskInk(unittest.TestCase):
    def setUp(self):
        self.p=np.random.default_rng(1234).random((210,260),dtype='f')
        self.v=np.ones_like(self.p,dtype=bool)
        self.v[:,40:90]=False
        self.u=20.
        self.q=askink.ranking(self.p,self.v)
        self.pts=askink.questions(self.q,self.v,self.u)

    def test_reproducible_and_unique(self):
        for policy in askink.POLICIES:
            pts=askink.questions(self.q,self.v,self.u,64,policy)
            np.testing.assert_array_equal(pts,askink.questions(self.q,self.v,self.u,64,policy))
            self.assertTrue(self.v[pts[:,1],pts[:,0]].all())
            self.assertEqual(len(set(map(tuple,pts))),64)

    def test_rank_ties_and_monotonicity(self):
        a=np.array([[5,1,5,8]],dtype='f')
        q=askink.ranking(a,np.ones_like(a,bool))
        self.assertEqual(q[0,0],q[0,2])
        self.assertTrue(q[0,1]<q[0,0]<q[0,3])

    def test_no_target_dependency(self):
        # An unavailable pixel is not an observation.
        self.p[~self.v]=1e9
        np.testing.assert_array_equal(self.q,askink.ranking(self.p,self.v))
        mask=self.v.copy()
        xy=self.pts
        mask[xy[0,1],xy[0,0]]=False
        no=bench.oracle(xy,mask,np.zeros_like(mask))
        self.assertIsNone(no[0])
        self.assertEqual(no[1],0)

    def test_questions_from_constant_and_narrow_maps(self):
        v=np.eye(104,dtype=bool)
        p=np.ones_like(v,dtype='f')
        xy=askink.questions(askink.ranking(p,v),v,8,36)
        self.assertTrue((xy[:,0]==xy[:,1]).all())
        with self.assertRaises(ValueError):askink.questions(p,v,8,105)

    def test_skip_preserves_all(self):
        z=askink.update(self.q,self.v,self.u,self.pts,[None]*64)
        np.testing.assert_array_equal(z,self.q)

    def test_locality_and_sign(self):
        q=self.q
        for value,direction in [(1,1),(0,-1)]:
            out=askink.update(q,self.v,self.u,[[110,100]],[value])
            changed=out!=q
            yy,xx=np.where(changed)
            self.assertTrue(self.v[changed].all())
            self.assertTrue((np.hypot(xx-110,yy-100)<=60).all())
            self.assertGreater((out[100,110]-q[100,110])*direction,0)
            self.assertTrue(((out-q)*direction>=0).all())

    def test_rejects_invalid_input(self):
        for args in [([[1,1]],[3]), ([[68,1]],[0]), ([[0,1]],[1,0])]:
            with self.assertRaises(ValueError):askink.update(self.q,self.v,self.u,*args)
        for u in [0, -1, np.inf, np.nan]:
            with self.assertRaises(ValueError):askink.questions(self.q,self.v,u)

    def test_fractional_ties(self):
        for n in [10,20,36]:
            y=np.array([1]*n+[0]*40,bool)
            r=bench.metrics(y,np.ones_like(y))
            self.assertAlmostEqual(r['AP'],n/(n+40),places=6)
            self.assertEqual(r['fp'],2)
            self.assertAlmostEqual(r['hits'],n/20)
        y=np.r_[np.ones(10),np.zeros(100)].astype(bool)
        self.assertEqual(bench.metrics(y,y.astype('f'))['AP'],1.)

    def test_distance_exclusion(self):
        v=np.ones((15,15),bool)
        m=bench.avoid(v, [np.array([[0,0],[10,10]])], 10, 50)
        self.assertFalse(m[4,3])
        self.assertFalse(m[10,5])
        self.assertTrue(m[4,4])
        self.assertTrue(v.all())

    def test_roundtrip(self):
        def run(*args):
            with patch.object(sys,'argv',['askink.py',*map(str,args)]):askink.main()
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            p=root/'a.npy'
            np.save(p,self.p)
            run(p,root/'batch','--pitch',20)
            plan=json.loads((root/'batch/questions.json').read_text())
            doc=dict(key=plan['key'],source='review',answers=[1,0]+[None]*62,
                     reference_answers_shown=False,reviewed=[True]*3+[False]*61)
            path=root/'reply.json'
            path.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):run(p,root/'oops','--pitch',21,'--answers',path)
            out=root/'test'
            run(p,out,'--pitch',20,'--answers',path)
            self.assertEqual(np.count_nonzero(askink.load_image(out/'supervision_mask.tif')),2)
            self.assertEqual(np.count_nonzero(askink.load_image(out/'inklabels.tif')),1)
            doc['source']='simulation'
            path.write_text(json.dumps(doc))
            run(p,root/'sim','--pitch',20,'--answers',path)
            self.assertFalse((root/'sim/inklabels.tif').exists())
            self.assertTrue((root/'sim/simulation.tif').exists())


if __name__=='__main__':
    unittest.main()
