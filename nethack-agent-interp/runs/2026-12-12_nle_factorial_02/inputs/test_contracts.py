"""Model-free tests against accidental label leakage and denominator mistakes."""
import unittest,math,random,json,copy
import numpy as np
from policy import choose,parse,xml,DIR,O
from study import trials,fit,correct,D,OPP,dual,maps,gridtext,text
from stats import holm,sign,interval,read,IDS,index
class Contracts(unittest.TestCase):
    def test_tie_order(self):
        self.assertEqual(choose(dict.fromkeys(D,0.)),'west')
        self.assertEqual(choose(dict(north=1.,south=1.,east=-1.,west=0.)),'north')
    def test_invalid_tool(self):
        for k in D:
            self.assertEqual(parse(xml(k)),k)
            self.assertIsNone(parse(xml(k)+' extra'))
        self.assertIsNone(parse('north'))
    def test_inference_ignores_answer_fields(self):
        dev=read('dev')
        old=fit(dev)
        for a in dev:
            a['goal']='wrong'
            a['id']='t99'
        self.assertEqual(fit(dev),old)
        for a in read('neutral'):
            self.assertEqual(correct(a,1),correct(dict(logits=a['logits']),1))
    def test_invariance_to_common_offset(self):
        x={'logits':dict(north=-1.,south=-2.,east=-3.,west=4.)}
        y={'logits':{k:v+17. for k,v in x['logits'].items()}}
        self.assertEqual(correct(x,1),correct(y,1))
    def test_matches_goal_only(self):
        for r in maps('test'):
            for g in D:
                x=dual(r,g,'G');y=dual(r,OPP[g],'X')
                self.assertEqual(x,y)
                a=text(x,mark='G')
                b=text(y,mark='X')
                self.assertEqual(sum(m!=n for m,n in zip(a,b,strict=True)),1)
    def test_map_denominator(self):
        draw=np.zeros((12,48),dtype=int)
        self.assertRaises(AssertionError,interval,[0.]*192,draw)
        self.assertEqual(interval([1.]*48,draw)['positive'],48)
    def test_exact(self):
        self.assertEqual(sign(0,0),1)
        self.assertEqual(sign(48,0),2.**-47)
        self.assertEqual(sign(7,5),sign(5,7))
        self.assertEqual(holm([.02,.004,.03,.8]),[.06,.016,.06,.8])
    def test_no_double_counting(self):
        self.assertRaises(AssertionError,index,[dict(id='t00',goal='west')]*2)
    def test_one_camera(self):
        for r in maps('test'):
            self.assertEqual(len({gridtext(gr).replace('G','.') for gr in r['grids'].values()}),1)
            for goal,grid in r['grids'].items():
                self.assertEqual(grid[4][4],'@')
                x,y={'north':(4,2),'east':(6,4),'south':(4,6),'west':(2,4)}[goal]
                self.assertEqual(grid[y][x],'G')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    unittest.main()
