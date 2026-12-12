"""Smoke tests for ties, endpoint denominators and noun reweighting."""
from analyze import flags, metrics, curve, destination, G
import unittest
import numpy as np

class Analysis(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(list(flags([3,2,2,1,0])),[1,.5,.5,0,0])
        m=metrics([3,2,2,1,0],[0,1,0,1,0])
        self.assertEqual((m['captured'],m['recall'],m['precision']),(.5,.25,.25))
        self.assertAlmostEqual(m['auc'],2.5/6)
    def test_bootstrap(self):
        rng=np.random.default_rng(71)
        ix=np.array([0,0,1,2,2,2,2])
        weights=rng.multinomial(3,[1/3]*3,80)
        s=np.array([2.,1.,1.,1.,0.,0.,-1.])
        y=np.array([0,0,1,1,0,0,1])
        actual=curve([{'v':v} for v in s],'v',y,weights,ix)
        expected=[metrics(np.repeat(s,w[ix]),np.repeat(y,w[ix]))['recall'] for w in weights]
        np.testing.assert_allclose(actual,[np.nan if x is None else x for x in expected],equal_nan=True)
    def test_switch_filter(self):
        r=dict(term='x',first=5,second=6,third=7,clear=True,G1_id=6,G2_id=7,G3_id=5,
               G1_gap=.25,G2_gap=.375,G3_gap=1)
        d,_=destination([r,dict(r,clear=False)],G)
        self.assertEqual((d['queries'],d['delta'],d['terms']),(2,0,1))
        self.assertEqual(destination([r],G,'strong')[0]['delta'],-1)
    def test_no_positive(self):
        self.assertIsNone(metrics([1,2],[0,0])['recall'])
if __name__=='__main__':unittest.main()
