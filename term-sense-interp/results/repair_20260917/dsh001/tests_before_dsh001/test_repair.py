import importlib.util
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

S = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(S))
from _evaluation import classify_literal
from _readout import candidate_ids, first_token_id, continuation_ids
from _run_guard import prepare_run, finish_run, _LOCKS


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, S/file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class EvaluationTests(unittest.TestCase):
    def test_known_false_positives_are_not_accepted(self):
        for output,e,g in [('水壶','罐子','药水'),('头像','证件照','爆头'),
                           ('小偷','爬行','小兵'),('不是药水','罐子','药水'),
                           ('我不知道','罐子','药水'),('抽','绘画','抽牌')]:
            with self.subTest(output=output):
                self.assertEqual(classify_literal(output,e,g)['literal_label'],'needs_review')
    def test_exact_not_semantic(self):
        r=classify_literal('“药水”。\n其他输出','罐子','药水')
        self.assertEqual(r['literal_label'],'exact_gaming_candidate')
        self.assertEqual(r['semantic_verdict'],'not_reviewed')
        self.assertTrue(r['has_extra_lines'])
    def test_keep_meaningful_latin_and_numbers(self):
        self.assertEqual(classify_literal('药水2','罐子','药水')['literal_label'],'needs_review')
    def test_empty_non_chinese_and_identical(self):
        for a,e,g,label in [('', 'a','b','empty'),('tank','坦克','肉盾','no_chinese'),('格挡','格挡','格挡','ambiguous_candidates')]:
            self.assertEqual(classify_literal(a,e,g)['literal_label'],label)


class FakeTokenizer:
    def __call__(self,text,**kw):return {'input_ids': {'p':[7], 'p一人':[7,4,5], '一人':[4,5]}[text]}
    def decode(self,ids):return {4:'',5:'一人',7:':'}[ids[0]]


class TokenTests(unittest.TestCase):
    def test_boundary_preserved_and_proxy_unavailable(self):
        t=FakeTokenizer()
        self.assertEqual(candidate_ids(t,'一人')[0],[4,5])
        self.assertIsNone(first_token_id(t,'一人')[0])
        self.assertEqual(continuation_ids(t,'p','一人'),[4,5])
    def test_merge_is_rejected(self):
        class M(FakeTokenizer):
            def __call__(self,text,**kw):return {'input_ids':[7] if text=='p' else [9,5]}
        with self.assertRaises(ValueError):continuation_ids(M(),'p','一人')


class RunTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)
        self.model=self.p/'model';self.model.mkdir();(self.model/'config.json').write_text('{}')
        self.script=self.p/'run.py';self.script.write_text('# test')
        self.out=self.p/'result.jsonl';self.rows=[{'term':'a','condition':'c','prompt':'old'}]
    def unlock(self):
        for lock in _LOCKS:lock.close()
        _LOCKS.clear()
    def tearDown(self):self.unlock();self.tmp.cleanup()
    def guard(self,rows=None):return prepare_run(self.out,rows or self.rows,self.model,{'dtype':'float32'},self.script)
    def test_legacy_is_preserved(self):
        self.out.write_text('{}\n')
        with self.assertRaises(RuntimeError):self.guard()
        self.assertEqual(self.out.read_text(),'{}\n')
    def test_prompt_drift_is_rejected(self):
        self.guard();self.unlock()
        with self.assertRaises(RuntimeError):self.guard([{'term':'a','condition':'c','prompt':'new'}])
    def test_completion_is_key_based(self):
        mf=self.guard();finish_run(mf,[])
        self.assertEqual(json.loads(mf.read_text())['status'],'partial')
        finish_run(mf,self.rows)
        self.assertEqual(json.loads(mf.read_text())['status'],'complete')
    def test_duplicate_input_rejected(self):
        with self.assertRaises(ValueError):self.guard(self.rows*2)
    def test_concurrent_run_rejected(self):
        self.guard()
        with self.assertRaises(RuntimeError):self.guard()


class AnalysisTests(unittest.TestCase):
    def test_unusable_last_layer_excluded(self):
        mod=module('patch_analysis','06_patch_analysis.py')
        rows=[{'term':'a','layer':L,'mode':'term_src','shift':1.,'margin':0.,'base_margin':-1.,'usable_layer':L==0} for L in [0,27]]
        r=mod.summarize(rows)
        self.assertEqual(r['selected_layer'],0)
        self.assertEqual(r['excluded']['unusable_or_unspecified_layer'],1)
        self.assertEqual(r['status'],'descriptive_only')
        with self.assertRaises(ValueError):mod.summarize(rows,27)
    def test_frozen_glossary(self):
        from prompts import instruct_prompt_from_record
        r={'term':'ace','condition':'cond7_glossary_clean','sentence':'x','prompt':'术语表：ace\n固定解释\nx'}
        self.assertIn('固定解释',instruct_prompt_from_record(r))
        with self.assertRaises(ValueError):instruct_prompt_from_record({**r,'prompt':'x'})
    def test_item_arithmetic_real_fixture(self):
        import contextlib,io
        mod=module('item','20_item_variance.py')
        rows=[]
        for term in ['a','b','c','d','e']:
            for src in ['sent1','sent2']:
                for condition,margin in [('cond1_default',1.),('cond2_gaming',5.)]:
                    rows.append(dict(term=term,src=src,condition=condition,margin_readout=margin,shift_type='test'))
        out=io.StringIO()
        with contextlib.redirect_stdout(out):mod.summarize(rows,'test','no-file')
        self.assertIn('= +4.00 nats',out.getvalue())


class TorchTests(unittest.TestCase):
    def test_lens_missing_norm_fails(self):
        import torch
        from _lens import check_lens_logits,make_lens_hf
        from types import SimpleNamespace as N
        model=N(lm_head=N(weight=torch.eye(3)),model=N(norm=N(weight=torch.tensor([2.,3.,4.]))),config=N(rms_norm_eps=1e-6))
        lens=make_lens_hf(model);x=torch.tensor([4.,2.,1.]);expected=x/torch.sqrt((x*x).mean()+1e-6)*model.model.norm.weight
        check_lens_logits(lens(x),expected)
        with self.assertRaises(RuntimeError):check_lens_logits(lens(x,already_normed=True),expected)
        with self.assertRaises(RuntimeError):check_lens_logits(torch.tensor([float('nan')]),torch.tensor([1.]))
    def test_controls_match_distance_not_vector_norm(self):
        import torch
        from _patch_controls import control_vectors
        orig=torch.tensor([10.,2.,4.]);src=orig+torch.tensor([.2,.1,.1]);donor=torch.tensor([3.,-2.,1.])
        c=control_vectors(orig,src,donor,torch.Generator().manual_seed(4));distance=(src-orig).norm()
        for name in ['term_rand_delta','term_donor_delta']:
            self.assertTrue(torch.allclose((c[name]-orig).norm(),distance,atol=1e-6))
        self.assertTrue(torch.equal(c['term_self'],orig))


if __name__=='__main__':unittest.main()
