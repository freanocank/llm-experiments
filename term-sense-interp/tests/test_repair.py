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


class GenerateLabelTests(unittest.TestCase):
    """`16_wordlevel.py --generate` 必须与自由生成同源的保守字面判定。"""
    def test_substring_rule_would_be_wrong(self):
        # 旧规则 `gs in cand or cand in gs` 的两个假阳性来源；新规则只认完全相等。
        self.assertEqual(classify_literal('不是药水','罐子','药水')['literal_label'],'needs_review')
        self.assertEqual(classify_literal('一个水壶','水壶','药水')['literal_label'],'needs_review')
        self.assertEqual(classify_literal('药水','罐子','药水')['literal_label'],'exact_gaming_candidate')
    def test_wordlevel_no_longer_uses_substring_judging(self):
        src=(S/'16_wordlevel.py').read_text(encoding='utf-8')
        self.assertIn('classify_literal',src)
        self.assertNotIn('gs in rec["cand_everyday"]',src)
        self.assertNotIn('gs in rec["cand_gaming"]',src)
        self.assertIn('不是翻译准确率',src)
    def test_big_extractor_reports_term_end_not_term_pos(self):
        src=(S/'02_extract_big.py').read_text(encoding='utf-8')
        self.assertIn('term_end=(span[1]',src)
        self.assertNotIn('term_pos=',src)
    def test_patch_hf_has_no_unused_weight_copies(self):
        src=(S/'04_patch_hf.py').read_text(encoding='utf-8')
        self.assertNotIn('W_U',src)
        self.assertNotIn('.lm_head.weight.detach().to("cpu"',src)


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


class DSH002Tests(unittest.TestCase):
    """DSH 002：把"文档里的数字"和"脚本必须能失败"钉成断言。"""

    @staticmethod
    def code_of(name):
        """只看**真的会执行**的代码：去掉注释与文档字符串，保留普通字符串内容。

        注意 `25_dsh_compare_extract.py` 的**文档字符串里**就写着
        `"key_set_equal": True`（那是在描述旧行为）。所以断言必须排除文档字符串，
        否则会误报。
        """
        import ast, io, tokenize
        src = (S / name).read_text(encoding='utf-8')
        tree = ast.parse(src)
        doc_ranges = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                body = getattr(node, 'body', None)
                if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                        and isinstance(body[0].value.value, str):
                    doc_ranges.append((body[0].lineno, body[0].end_lineno))
        out = []
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT:
                continue
            if any(a <= tok.start[0] <= b for a, b in doc_ranges):
                continue
            out.append(tok.string)
        return ' '.join(out)

    def test_ambiguous_branch_is_reachable_and_first(self):
        # 上一版 notes/16 的伪代码把 ambiguous 写在两个单候选判断之后 → 永远不可达。
        # 真实代码必须先判"两候选相同"。
        r = classify_literal('格挡', '格挡', '格挡')
        self.assertEqual(r['literal_label'], 'ambiguous_candidates')
        src = self.code_of('_evaluation.py')
        # 不按 LABELS 字典的出现顺序判（那只说明文档顺序），要看**比较语句**的顺序：
        #   两候选相同 → answer == e == g；游戏候选 → answer == g
        self.assertLess(src.index('== e == g'), src.index('== g'),
                        'ambiguous 分支必须排在单候选分支之前')

    def test_shared_char_rule_is_the_water_bottle_cause(self):
        # 共享单字规则（21_freegen 备份）的语义：短输出共享一个实字即算命中。
        # 独立复刻一遍，确保文档里的因果说法与代码一致。
        def belongs_to(out_zh, cand_zh):
            if not out_zh or not cand_zh: return False
            if out_zh == cand_zh: return True
            if cand_zh.startswith(out_zh) or out_zh.startswith(cand_zh): return True
            big = lambda s: {s[i:i+2] for i in range(len(s)-1)}
            if big(out_zh) & big(cand_zh): return True
            return len(out_zh) <= 2 and bool(set(out_zh) & set(cand_zh))
        self.assertTrue(belongs_to('水壶', '药水'))       # 只靠共享"水"字
        self.assertFalse(belongs_to('一个水壶', '药水'))   # 4 个字，长度条件不满足
        # 双向子串规则才是"不是药水"的原因
        self.assertIn('药水', '不是药水')
        self.assertNotIn('药水', '一个水壶')

    def test_instruct_extractors_write_lens_error(self):
        for name in ('02_extract_instruct.py', '02_extract_instruct_big.py'):
            src = (S / name).read_text(encoding='utf-8')
            with self.subTest(script=name):
                self.assertIn('check_lens_logits', src)
                self.assertIn('lens_error=', src)
        # 14B 省内存脚本绝不能打开 output_hidden_states（会把每层都留在显存里）。
        # 注释里提到它是可以的，所以只检查**可执行代码**。
        self.assertNotIn('output_hidden_states=True', self.code_of('02_extract_instruct_big.py'))

    def test_extractors_no_longer_compute_soft_on_space_padded_candidate(self):
        for name in ('02_extract_hf.py', '02_extract_big.py'):
            with self.subTest(script=name):
                self.assertNotIn('prompt + " " + cand', self.code_of(name))

    def test_compare_script_reports_key_mismatch_as_failure(self):
        src = (S / '25_dsh_compare_extract.py').read_text(encoding='utf-8')
        self.assertIn('--strict', src)
        self.assertIn('return 1', src)
        # 不再硬编码 key_set_equal=True —— 必须由实际比较得出。
        # 注意文档字符串里会引用旧写法，所以只看可执行代码。
        self.assertNotIn('"key_set_equal": True', self.code_of('25_dsh_compare_extract.py'))
        self.assertIn('"key_set_equal": set(a) == set(b)', src)
        # 端到端：键集不同必须抛错（而不是打印一行然后 return 0）
        import subprocess, tempfile
        with tempfile.TemporaryDirectory() as d:
            full = Path(__file__).resolve().parents[1] / 'results/baseline/dsh002b_smoke_hf.jsonl'
            if full.exists():
                p = Path(d) / 'short.jsonl'
                p.write_text(''.join(full.read_text(encoding='utf-8').splitlines(True)[:2]), encoding='utf-8')
                r = subprocess.run([sys.executable, str(S / '25_dsh_compare_extract.py'),
                                    '--a', str(full), '--b', str(p), '--strict'],
                                   capture_output=True, text=True, timeout=120)
                self.assertNotEqual(r.returncode, 0)

    def test_gate_scripts_can_exit_nonzero(self):
        self.assertIn('return 1', (S / '26_dsh_smoke_verify.py').read_text(encoding='utf-8'))
        self.assertIn('return exit_code', (S / '29_dsh_verify_round.py').read_text(encoding='utf-8'))


if __name__ == '__main__':unittest.main()
