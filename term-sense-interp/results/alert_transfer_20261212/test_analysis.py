"""In-memory checks for the eligibility ledger, tied quotas and log losses. No model or real test data."""
import unittest,math
from unittest.mock import patch
import analysis_v2 as a

class TestAnalysis(unittest.TestCase):
    def test_ledger_keeps_word_and_risk_separate(self):
        source=[dict(id='t',source='test',G=['甲'],O=['乙'])]
        forecasts=[dict(id='t',model='qwen',reason='eligible',old='甲',history=['甲']*4,sense='G',term='test',prob=dict(old=.1,latest=.02,trajectory=.04))]
        forecasts.extend(dict(id=str(i),model='qwen',reason='unstable') for i in range(239))
        raw=[dict(id=x['id'],arm=k,output='乙' if k=='G1' else '甲' if k!='E2' else '丙') for x in forecasts for k in a.ARMS]
        with patch.object(a,'read',side_effect=[source,forecasts,raw]):
            _,rows=a.ledger('qwen')
        r,=rows
        self.assertEqual((r['early_word'],r['old']),('甲',.1))
        self.assertEqual([r[k+'_change'] for k in a.ARMS],[1,0,0,1])
        self.assertEqual([r[k+'_opposite'] for k in a.ARMS],[1,0,0,0])
        self.assertEqual(r['E2_unlisted'],1)
    def test_tied_budget(self):
        rows=[dict(sense='G',old=.2,latest=.1,trajectory=.3) for i in range(4)]
        result=a.budget(rows,a.np.array([0.,.5,1.,0.]),True)
        self.assertEqual(result['size'],1)
        self.assertEqual(result['captured'],{k:.5 for k in a.VIEWS})
    def test_loss(self):
        rows=[dict(sense='O',term=t,old=.25,latest=.4,trajectory=.5,A=0,B=0,D=0,top=0,full=0,**{
               k+'_'+label:int(t=='x' and k=='G2' and label!='unlisted') for k in a.ARMS for label in ('opposite','lost','change','unlisted')}) for t in ['x','y']]
        g=a.compare(rows,['G1','G2'],True)
        self.assertEqual(g['rate'],.25)
        self.assertAlmostEqual(g['loss']['trajectory'],math.log(2))
        self.assertAlmostEqual(g['gain']['old']['mean'],-.25*math.log(.25)-.75*math.log(.75)-math.log(2))
        self.assertEqual(g['concordance']['A'],.5)
        self.assertGreater(g['zero_event_draws'],0)
if __name__=='__main__':unittest.main()
