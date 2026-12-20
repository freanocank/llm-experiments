import json
from pathlib import Path
import unittest
import numpy as np
from analyze import comparison, contrast, features, NAMES, strata, week_check
from snapshot import check_cleaners, exclusion, stages, text_key


class Audit(unittest.TestCase):
    def test_published_shift(self):
        report = json.loads(Path(__file__).with_name("summary.json").read_bytes())
        i = report["features"].index("question")
        final = report["groups"]["chatgpt"]["final"]
        self.assertEqual((final["n"], final["selected_n"]), (17921, 806))
        observed = final["selected"][i]
        expected = final["band"]["random_mean"][i]
        self.assertEqual([round(100 * x, 2) for x in
                          (final["pool"][i], observed, expected, observed - expected)],
                         [18.96, 20.35, 27.31, -6.96])
        for group in report["groups"].values():
            values = group["final"]
            if "band" in values:
                band = values["band"]
                np.testing.assert_allclose(
                    np.asarray(values["selected"]) - band["random_mean"],
                    band["shift"], atol=2e-6)

    def test_provenance(self):
        config = dict(model='example', effort='low')
        row = dict(cleaned_by=dict(model='example', reasoning_effort='low'))
        self.assertEqual(check_cleaners({1: row}, config), 1)
        with self.assertRaises(ValueError):
            check_cleaners({1: row, 2: {}}, config)
        with self.assertRaises(ValueError):
            check_cleaners({1: row}, dict(config, effort='high'))

    def test_legacy(self):
        f = stages(dict(masked=False, primary='-', second='D', publication_screen='-', result='keep'))
        self.assertTrue(f['rescued'] and f['rescued_kept'] and f['keep'] and not f['first'])
        with self.assertRaises(ValueError):
            stages(dict(masked=True, primary='J', second='D', publication_screen='-', result='keep'))

    def test_quotes_and_cues(self):
        self.assertTrue(exclusion('“示例”'))
        self.assertTrue(exclusion('甲\n乙'))
        self.assertTrue(exclusion('> 引用'))
        self.assertFalse(exclusion('甲乙'))
        f = dict(zip(NAMES, features('甲，乙。难道吗？')))
        self.assertTrue(f['rhetorical_cue'] and f['question'])
        self.assertEqual(f['sentence'], 3)
        self.assertEqual(text_key('Ａ 乙！'), text_key('a乙'))

    def test_randomization(self):
        x = np.array([[0.], [0.], [1.], [1.]])
        y = np.array([False, False, True, True])
        a = contrast(x,y,[np.arange(4)],True)
        self.assertEqual(a['shift'],[0.5])
        self.assertEqual(a['matched_gap'],[1.0])
        self.assertEqual(a['random_95'],[[0.0],[1.0]])
        b = contrast(x,y,[np.arange(2),np.arange(2,4)],True)
        self.assertEqual(b['supported'],0)
        self.assertEqual(b['shift'],[0.0])
        self.assertEqual(b['random_95'],[[1.0],[1.0]])

    def test_complement_and_support(self):
        x = np.array([[1.], [0.], [1.], [1.]])
        y = np.array([True, False, True, True])
        d = contrast(x,y,[np.arange(4)],True)
        self.assertEqual(d['random_95'],[[0.666667],[1.0]])
        self.assertEqual(d['random_mean'],[0.75])
        self.assertEqual(d['supported'],3)
        self.assertEqual(comparison([],x,y),dict(n=4, selected_n=3))

    def test_week_reweighting(self):
        x = np.arange(60, dtype=float).reshape(-1, 1)
        y = np.arange(60)%3 == 0
        w = np.arange(60)//3
        rows = [(None,)*7 + (week,) for week in w]
        groups = [np.arange(3),np.arange(3,25),np.arange(25,60)]
        out = week_check(rows,x,y,groups)
        brute = []
        for week in range(20):
            mask = y & (w!=week)
            v = x[mask].sum()
            for ix in groups:
                part = ix[w[ix]!=week]
                if len(part):
                    v -= x[part].mean()*y[part].sum()
            brute.append(v/mask.sum())
        np.testing.assert_allclose(np.ravel(out['leave_one_range']),
                                   [min(brute), max(brute)],atol=1e-6)

    def test_strata(self):
        rows = [(None,None,'channel',1,2,t,None) for t in ('甲','乙乙','丙'*6)]
        self.assertEqual(len(strata(rows,'exact')),3)
        self.assertEqual(len(strata(rows,'band')),2)


if __name__ == '__main__':
    unittest.main()
