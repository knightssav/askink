import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import numpy as np
import askink as a
from trial import make_forms, validate_trial
import villa_bridge


def read_html(path):
    return json.loads(re.search(r'<script id="payload" type="application/json">(.*?)</script>',path.read_text()).group(1))


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        self.p=np.arange(200*178,dtype='f').reshape(200,178)
        self.p[0,0]=-1e20
        self.v=np.ones_like(self.p,bool)
        self.q=a.ranking(self.p,self.v)
        np.save(self.root/'map.npy',self.p)

    def run_cli(self,out,*params):
        argv=['askink.py',str(self.root/'map.npy'),str(self.root/out),'--pitch','9.6','--count','32',*map(str,params)]
        with patch.object(sys,'argv',argv):
            a.main()

    def test_display_contrast_is_never_hashed(self):
        self.run_cli('batch')
        plan=json.loads((self.root/'batch/questions.json').read_text())
        doc=read_html(self.root/'batch/review.html')
        self.assertEqual(plan['key'],doc['key'])
        self.assertEqual(np.unique(self.q).size,self.q.size)
        self.assertLess(np.unique(a.stretch(self.p,self.v)).size,100)

    def test_plan_does_not_move_answers(self):
        for level in range(6):
            v=self.v.copy()
            v[100:145,70:120]=False
            for policy in a.POLICIES:
                pts=a.questions(self.q,v,9.6,8,policy,level=level,origin=(7,15))
                self.assertTrue(np.all((pts+[7,15])%2**level==0))
                self.assertTrue(v[pts[:,1],pts[:,0]].all())
                self.assertEqual(len(set(map(tuple,pts))),8)
        with self.assertRaises(ValueError):
            a.questions(self.q,v,9.6,100,level=5)

    def test_compact_is_local_and_changes_key(self):
        pts=np.array([[85,80]])
        z=a.update(self.q,self.v,10,pts,[1],'compact')
        self.assertTrue(np.all((np.where(z!=self.q)[0]-80)**2+(np.where(z!=self.q)[1]-85)**2<=60**2))
        self.assertNotEqual(a.review_key(self.q,self.v,10,pts),a.review_key(self.q,self.v,10,pts,'compact'))

    def test_prevent_contaminated_or_incomplete_records(self):
        doc=dict(source='review',reviewed=[True,True],answers=[1,None],key='key',reference_answers_shown=False)
        for changes in (dict(reference_answers_shown=True),dict(answers=[1]),dict(answers=[1,False]),
                        dict(reviewed=[False,True]),dict(reviewed=[True,0]),dict(source='guess')):
            with self.assertRaises(ValueError):
                a.validate_export(dict(doc,**changes),'key',2)

    def test_masked_forms(self):
        record=make_forms(self.p,self.v,9.6,self.root/'trial',ref=self.v.astype('f'))
        for letter,policy in zip('AB',record['policies']):
            data=read_html(self.root/'trial'/(letter+'.html'))
            self.assertIsNone(data['truth'])
            self.assertIsNone(data['raw'])
            self.assertIsNone(data['base'])
            self.assertEqual(data['key'],a.review_key(self.q,self.v,9.6,a.questions(self.q,self.v,9.6,32,policy)))
            d=dict(source='review',reviewed=[True]*32,answers=[None]*32,key=data['key'],
                   reference_answers_shown=False,last_action_ms=[250]*32,elapsed_ms=300,trial_id=record['trial_id'])
            validate_trial(d,data['key'],record['trial_id'])
            with self.assertRaises(ValueError):
                validate_trial(d,data['key'],'wrong')
            with self.assertRaises(ValueError):
                validate_trial(dict(d,elapsed_ms=5),data['key'],record['trial_id'])

    def test_level_two_crop_roundtrip(self):
        args=['--level',2,'--origin',3,9,'--compact','--policy','uncertain']
        self.run_cli('batch',*args)
        data=read_html(self.root/'batch/review.html')
        doc=dict(source='review',reviewed=[True]*32,answers=[1,0]+[None]*30,key=data['key'],reference_answers_shown=False)
        r=self.root/'answers.json'
        r.write_text(json.dumps(doc))
        self.run_cli('reviewed',*args,'--answers',r)
        with self.assertRaises(ValueError):
            villa_bridge.export(self.root/'reviewed',self.root/'wrong',canvas=(200,220))
        meta=villa_bridge.export(self.root/'reviewed',self.root/'segment',origin=(3,9),canvas=(200,220))
        self.assertEqual(meta['retention'][2],dict(level=2,observed=2,ink=1))
        csv=np.loadtxt(self.root/'reviewed/points.csv',skiprows=1,delimiter=',',dtype=int)
        self.assertEqual(csv.shape,(2,3))
        np.testing.assert_array_equal(csv[:,:2],np.array(data['questions'][:2])+[3,9])
        self.assertEqual(villa_bridge.recover(self.root/'segment')[1],doc)
        r.write_text(json.dumps(dict(doc,trial_id='pilot')))
        with self.assertRaises(ValueError):
            self.run_cli('research',*args,'--answers',r)


if __name__=='__main__':
    unittest.main()
