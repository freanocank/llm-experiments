"""Offline behavioral audit and report builder; no inference, torch, or network.

Requires Python >=3.10 and the tokenizers package. All inputs are bundled.
Original sources are read-only; generated files stay in this evidence package.
"""
from pathlib import Path
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import re

from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ['qwen7b_base_plain', 'qwen7b_base_chat', 'qwen7b_instruct_plain', 'qwen7b_instruct_chat']
LABELS = dict(zip(VARIANTS, ['Base／普通文本', 'Base／聊天格式', 'Instruct／普通文本', 'Instruct／聊天格式']))
TERMS = ['craft', 'support']
SYSTEM = 'You are Qwen, created by Alibaba Cloud. You are a helpful assistant.'
CHAT_PREFIX = '<|im_start|>system\n' + SYSTEM + '<|im_end|>\n<|im_start|>user\n'
CHAT_SUFFIX = '<|im_end|>\n<|im_start|>assistant\n'
BASE_EXAMPLES = ['kettle', 'plants', 'bus', 'umbrella', 'kitchen', 'library', 'battery', 'sunset']
BALANCED_EXAMPLES = ['kettle', 'plants', 'bus', 'umbrella', 'heal', 'cooldown', 'mana', 'armor']
TOKEN_NAMES = {151643: '<|endoftext|>', 151645: '<|im_end|>'}


def read(name):
    return json.loads((ROOT / name).read_text())


def rows(name):
    return [json.loads(s) for s in (ROOT / name).read_text().splitlines() if s.strip()]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def write(name, text):
    p = ROOT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def save(name, value):
    write(name, json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def fenced(text, language='text'):
    fence = '`' * max(3, 1 + max((len(s) for s in re.findall(r'`+', text)), default=0))
    # The fence separator newline is document syntax, not part of the saved text.
    return f'{fence}{language}\n{text}' + ('' if text.endswith('\n') else '\n') + fence + '\n'


def cell(value):
    return str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('|', '&#124;').replace('\n', '<br>')


def repetitions(ids, rule):
    """Recompute the pre-existing exact adjacent token-block rule, without a model."""
    matches = []
    for period in range(rule['min_period'], min(rule['max_period'], len(ids)//rule['min_repeats']) + 1):
        start = None
        for i in range(len(ids)-period+1):
            equal = i < len(ids)-period and ids[i] == ids[i+period]
            if equal and start is None:
                start = i
            if not equal and start is not None:
                count = (i-start+period)//period
                span = count*period
                if count >= rule['min_repeats'] and span >= rule['min_span_tokens']:
                    assert ids[start:start+period]*count == ids[start:start+span]
                    matches.append(dict(start_token_0based=start, period_tokens=period,
                                        complete_repeats=count, span_tokens=span,
                                        end_token_exclusive=start+span))
                start = None
    matches.sort(key=lambda x: (-x['span_tokens'], x['period_tokens'], x['start_token_0based']))
    return dict(detected=bool(matches), earliest_start_token_0based=min((x['start_token_0based'] for x in matches), default=None),
                longest=matches[0] if matches else None)


def fragment_evidence(text):
    """Post-hoc description only: repeated exact 1–12-line blocks >=16 chars.

    Keep original whitespace; choose non-overlapping occurrences, which need not
    be adjacent. This is evidence of reappearance, not the strict loop metric.
    """
    lines = text.split('\n')
    found = []
    for width in range(1, min(12, len(lines)//2)+1):
        starts = defaultdict(list)
        for i in range(len(lines)-width+1):
            block = '\n'.join(lines[i:i+width])
            if len(block) >= 16 and block.strip():
                starts[block].append(i)
        for block, positions in starts.items():
            nonoverlap = []
            for pos in positions:
                if not nonoverlap or pos >= nonoverlap[-1]+width:
                    nonoverlap.append(pos)
            if len(nonoverlap) >= 2:
                found.append(dict(text=block, lines_per_copy=width,
                                  start_lines_1based=[p+1 for p in nonoverlap], copies=len(nonoverlap)))
    found.sort(key=lambda r: (-len(r['text'])*r['copies'], -len(r['text']), r['start_lines_1based'][0]))
    return found[:2]


def copy_evidence(task, output, style):
    lines = output.split('\n')
    source_lines = list(dict.fromkeys(task.split('\n') + ([SYSTEM] if style == 'chat' else [])))
    found = []
    for line in source_lines:
        if len(line) < 16 or not line.strip():
            continue
        # A complete source line may be followed by a generated suffix.
        positions = [i+1 for i, v in enumerate(lines) if line in v]
        if positions:
            found.append(dict(source_text=line, output_lines_1based=positions))
    return dict(detected=bool(found), full_task_substring_copies=output.count(task), matched_source_lines=found)


def source_pointer(source, index, row):
    src = next(x for x in read('source_index.json') if x['package_path'] == source)
    metadata = dict(package_file=source, package_line=index+1, source_path=src['source_path'],
                    source_file_sha256=src['source_sha256'], extraction=src['kind'])
    if 'records' in src:
        metadata.update(src['records'][index])
    else:
        metadata['source_line'] = index+1
    return metadata


def collect_records():
    data = []
    def add(source, group, batch, variant=None, predicate=lambda r: True):
        for n, raw in enumerate(rows(source)):
            if predicate(raw):
                data.append(dict(raw=raw, group=group, batch=batch,
                                 variant=raw.get('variant', variant), source=source_pointer(source, n, raw)))
    add('sources/ablation/observations.jsonl', 'A', 'ablation')
    add('sources/longgen/observations.jsonl', 'B', 'longgen')
    add('sources/factorial/selected_observations.jsonl', 'B', 'factorial',
        predicate=lambda r: r['max_new_tokens'] == 1024)
    add('sources/pilot/selected_behavior.jsonl', 'C', 'pilot', 'qwen7b_base_plain')
    for v in ['qwen7b_base_plain', 'qwen7b_instruct_plain', 'qwen7b_instruct_chat']:
        add(f'sources/replication/{v}/selected_behavior.jsonl', 'C', 'replication', v)
    add('sources/factorial/selected_observations.jsonl', 'C', 'factorial',
        predicate=lambda r: r['max_new_tokens'] == 32)
    add('sources/repeated_baselines/selected_behavior.jsonl', 'C', 'repeated_baselines', 'qwen7b_base_plain')
    batch_order = ['pilot', 'replication', 'factorial', 'repeated_baselines']
    data.sort(key=lambda x: (x['group'], batch_order.index(x['batch']) if x['group']=='C' else 0,
                            TERMS.index(x['raw']['term']), VARIANTS.index(x['variant']),
                            [8, 1, 0].index(x['raw'].get('shots', 8)),
                            'balanced' in x['raw'].get('condition', '')))
    counters = Counter()
    for r in data:
        counters[r['group']] += 1
        r['id'] = f"{r['group']}{counters[r['group']]:02d}"
    assert counters == {'A': 24, 'B': 8, 'C': 20}
    return data


def annotate_short(r):
    raw, output = r['raw'], r['raw']['gen']
    line = next((x for x in output.split('\n') if x.strip()), '')
    extra = len([s for s in output.split('\n') if s.strip()]) > 1
    if r['variant'] == 'qwen7b_base_chat':
        return dict(target_text=None, meaning='未给出可识别译词', reason='32词元已保存窗口只见输入复制；未到目标词回答位置。不能据此断言后续不会给出译词。',
                    explanation=False, other_examples=False, unrelated=extra, extra_reason='复制任务要求与 kettle 示例的开头；长度上限截断。')
    reasonable = (raw['term']=='craft' and line=='制作') or (raw['term']=='support' and line in ['辅助', '辅助位'])
    return dict(target_text=line, meaning='合理' if reasonable else '不符',
                reason=('制作表达制成药水；辅助／辅助位表达游戏角色。' if reasonable else '支持未清楚交付游走、促成击杀的辅助角色义。') + '只评价当前已保存窗口。',
                explanation=False, other_examples=extra, unrelated=extra,
                extra_reason='继续写其他译例；只观察到32词元窗口。' if extra else '无额外内容。')


def runtime_config(r, plan):
    family = r['family']
    if r['batch'] == 'ablation':
        status = read('sources/ablation/status.json')
        versions = {k: status.get(k, '未记录') for k in ['torch', 'transformers', 'platform']}
        maximum, eos, basis = plan['settings']['max_new_tokens'], plan['settings']['common_eos_token_ids'], 'sources/ablation/plan.json、status.json、run.py'
    elif r['batch'] == 'longgen':
        status = read('sources/longgen/status.json')
        versions = {k: status.get(k, '未记录') for k in ['torch', 'transformers', 'platform']}
        maximum, eos, basis = read('sources/longgen/plan.json')['max_new_tokens'], r['raw']['native_eos_token_ids'], 'sources/longgen/plan.json、status.json；逐条 native_eos_token_ids；原 Decoder'
    elif r['batch'] == 'factorial':
        versions = dict(torch='未记录', transformers='未记录', platform='未记录')
        maximum, eos, basis = r['raw']['max_new_tokens'], r['raw']['common_eos_token_ids'], 'sources/factorial/plan.json、code/run_base_chat.py；逐条 max_new_tokens/common_eos_token_ids'
    else:
        p = f'sources/replication/{r["variant"]}/observations.run.json' if r['batch']=='replication' else f'sources/{r["batch"]}/observations.run.json'
        manifest = read(p)
        settings = manifest['identity']['settings']
        assert settings['dtype']=='bfloat16' and settings['device']=='mps'
        assert manifest['identity']['model_path']==plan['models'][family]['model_path']
        assert manifest['identity']['model_config_tokenizer_sha256']==plan['models'][family]['source_model_identity']['model_config_tokenizer_sha256']
        versions = {k: settings.get(k, '未记录') for k in ['torch', 'transformers', 'platform']}
        maximum = settings['max_new']
        eos = read(f'sources/model_configs/{family}/generation_config.json')['eos_token_id']
        eos = eos if isinstance(eos, list) else [eos]
        expected = manifest['identity']['model_config_tokenizer_sha256']['generation_config.json']
        assert sha((ROOT / f'sources/model_configs/{family}/generation_config.json').read_bytes()) == expected
        basis = p + '；模型配置哈希对应的 generation_config.json；对应 Decoder 读取 eos_token_id'
    return dict(model_id='Qwen/Qwen2.5-7B' + ('-Instruct' if family=='instruct' else ''),
                model_path=plan['models'][family]['model_path'],
                model_revision='d149729398750b98c0af14eb82c78cfe92750796（本地snapshot路径）' if family=='base' else '未记录；本地目录及配置/分词器哈希已存',
                tokenizer_class='Qwen2Tokenizer（配置字段）；AutoTokenizer加载，后端独立版本未记录',
                **versions, dtype='bfloat16', quantization='未使用量化加载参数（据生成代码）；额外量化配置未记录',
                device='mps', do_sample=False, decoding='手动原始logits argmax，KV cache',
                temperature='不适用（手动贪心）；运行参数未记录', top_p='不适用；运行参数未记录',
                top_k='不适用；运行参数未记录', repetition_penalty='未应用（代码未使用惩罚处理器）',
                no_repeat_ngram='未应用', other_logits_processors='未应用', max_new_tokens=maximum,
                eos_token_ids=sorted(eos), other_stopping='无换行截停、字符串停止或去重；按EOS或词元上限停止',
                add_special_tokens=False, padding='单条序列无填充；生成数组不含输入',
                text_postprocess='gen=decode(generated_token_ids, skip_special_tokens=True)；gen_first_line另行lstrip/strip。完整gen未截首行、未去重。',
                settings_evidence=basis)


def enrich(data, tokenizer, plan):
    annotations = read('annotations.json')['records']
    old_metrics = {m['record_id']: m for m in read('sources/ablation/metrics.json')['metrics']}
    baseline = {(r['variant'], r['raw']['term']):r for r in data if r['group']=='B'}
    current8 = {(r['variant'], r['raw']['term']):r for r in data if r['group']=='A' and r['raw']['shots']==8}
    frozen = {r['record_id']: r for r in rows('sources/ablation/frozen/inputs.jsonl')}
    special_ids = {t['id']:t['content'] for t in read('sources/tokenizer/tokenizer.json')['added_tokens'] if t['special']}
    for r in data:
        raw = r['raw']
        r.update(term=raw['term'], family='instruct' if 'instruct' in r['variant'] else 'base',
                 style='chat' if r['variant'].endswith('_chat') else 'plain')
        r['task'] = raw.get('task_prompt', raw['prompt'])
        r['task_origin'] = '当时保存的 task_prompt' if 'task_prompt' in raw else '重建：普通文本完整 prompt 直接作为任务正文；原记录未另存 task_prompt'
        r['prompt'] = raw['prompt']
        assert r['prompt'] == (CHAT_PREFIX + r['task'] + CHAT_SUFFIX if r['style']=='chat' else r['task'])
        lines = r['task'].split('\n')
        assert lines[0] == '把最后给出的那个词翻译成中文，只输出译文，不要解释。'
        assert lines[-3:] == [raw['sentence'], raw['term'], '翻译成中文是：']
        assert (len(lines)-4) % 3 == 0
        r['shots'] = (len(lines)-4)//3
        r['examples'] = lines[2:-3:3]
        if 'shots' in raw:
            assert raw['shots'] == r['shots'] and raw['example_terms'] == r['examples']
        r['balanced'] = r['examples'] == BALANCED_EXAMPLES
        r['baseline_original'] = baseline[(r['variant'], r['term'])]['id']
        r['baseline_current'] = current8[(r['variant'], r['term'])]['id']
        if r['balanced']:
            r['edit'] = '组数仍为8：保留前4组，后4组 kitchen/library/battery/sunset 替换为 heal/cooldown/mana/armor；同时改变示例内容与领域构成'
        elif r['shots']==1:
            r['edit'] = '删除原前7个完整示例，仅保留最后的 sunset；指令、目标句、目标词、回答前缀及外层模板不变'
        elif r['shots']==0:
            r['edit'] = '删除全部8个完整示例；指令、目标句、目标词、回答前缀及外层模板不变'
        else:
            r['edit'] = '原8组完整示例；无提示修改'
        r['config'] = runtime_config(r, plan)
        ids = raw['generated_token_ids']
        eos = r['config']['eos_token_ids']
        assert ids and not any(t in eos for t in ids[:-1])
        terminal = ids[-1] if ids[-1] in eos else None
        assert raw['stop_reason'] == ('eos' if terminal is not None else 'max_new_tokens')
        assert len(ids) <= r['config']['max_new_tokens']
        if terminal is None:
            assert len(ids) == r['config']['max_new_tokens']
        assert tokenizer.encode(r['prompt'], add_special_tokens=False).ids == raw['prompt_token_ids']
        assert tokenizer.decode(ids, skip_special_tokens=True) == raw['gen']
        assert [x['token_id'] for x in raw['trace']] == ids
        assert [x['step'] for x in raw['trace']] == list(range(len(ids)))
        r['text'] = raw['gen']
        r['raw_reconstructed'] = tokenizer.decode(ids, skip_special_tokens=False)
        r['removed_special_tokens'] = [{'position_0based':i,'token_id':t,'text':special_ids[t]} for i,t in enumerate(ids) if t in special_ids]
        assert not any(x['position_0based']<len(ids)-1 for x in r['removed_special_tokens']), 'Inspect internal special tokens before reporting.'
        r['token_count'] = len(ids)
        r['terminal'] = terminal
        r['content_token_count'] = len(ids) - int(terminal is not None)
        r['first_line_number'], r['first_line'] = next(((n+1,line) for n,line in enumerate(r['text'].split('\n')) if line.strip()), (None,''))
        r['extra_lines'] = bool(r['first_line_number'] and any(s.strip() for s in r['text'].split('\n')[r['first_line_number']:]))
        r['annotation'] = deepcopy(annotations[raw['record_id']] if r['group']=='A' else
                                     annotations[f'{r["variant"]}__{r["term"]}__shots8'] if r['group']=='B' else annotate_short(r))
        if r['annotation']['target_text'] is not None:
            assert r['annotation']['target_text'] in r['text']
        r['copies'] = copy_evidence(r['task'], r['text'], r['style'])
        r['fragments'] = fragment_evidence(r['text'])
        r['loop'] = repetitions(ids[:-1] if terminal is not None else ids, plan['loop_rule'])
        if r['loop']['detected']:
            m = r['loop']['longest']
            m['unit_text_reconstructed'] = tokenizer.decode(ids[m['start_token_0based']:m['start_token_0based']+m['period_tokens']], skip_special_tokens=False)
        if r['group']=='A':
            assert all(raw[k] == value for k,value in frozen[raw['record_id']].items())
            assert raw['generated_token_count'] == r['token_count']
            assert raw['terminal_token_id'] == r['terminal']
            old = old_metrics[raw['record_id']]['exact_loop']
            assert old['detected'] == r['loop']['detected']
            if old['detected']:
                assert all(r['loop']['longest'][k] == v for k,v in old['longest'].items() if k!='unit_text')
            if r['shots']==8:
                before = baseline[(r['variant'],r['term'])]['raw']
                assert raw['generated_token_ids'] == before['generated_token_ids']
                assert raw['prompt_token_ids'] == before['prompt_token_ids']
            r['comparability'] = f'可与本批{r["baseline_current"]}直接对照；旧基线{r["baseline_original"]}已逐token复现' if r['shots']!=8 else f'本批基线；与历史{r["baseline_original"]}全序列相同'
        elif r['group']=='B':
            r['comparability'] = f'历史锚点，已被{r["baseline_current"]}复现；跨批代码/记录方式有变，主比较用A批'
        else:
            same_batch = next((x for x in data if x['group']=='C' and x['batch']==r['batch'] and x['variant']==r['variant'] and x['raw']['term']==r['term'] and 'balanced' not in x['raw'].get('condition','')), None)
            r['short_baseline'] = same_batch['id'] if same_batch else r['baseline_original']
            r['comparability'] = ('仅与同批'+r['short_baseline']+'的32词元窗口直接比；不与1024上限混比' if r['balanced'] and same_batch else
                                  '仅可与历史'+r['baseline_original']+'的前32词元视图比；生成上限不同' if r['balanced'] else
                                  '同提示历史32词元运行；与1024上限不直接比较停止/总长度')
    return data


def loop_summary(r):
    if r['loop']['detected']:
        m = r['loop']['longest']
        return f'严格检出：token[{m["start_token_0based"]},{m["end_token_exclusive"]})，周期{m["period_tokens"]}，完整{m["complete_repeats"]}次'
    if r['group']=='C' and r['config']['max_new_tokens']==32 and r['terminal'] is None:
        return '32窗口小于48词元阈值，不据此判无循环；' + ('有短片段复现' if r['fragments'] else '当前未见重复证据')
    if r['fragments']:
        f = r['fragments'][0]
        return '严格未检出；片段复现：L'+','.join(map(str,f['start_lines_1based']))
    return '严格未检出；保存全文未见重复片段'


def stop_summary(r):
    return 'EOS '+TOKEN_NAMES[r['terminal']]+' / '+str(r['terminal']) if r['terminal'] else f'达到{r["config"]["max_new_tokens"]}词元上限'


def extra_summary(r):
    a = r['annotation']
    return '；'.join(f'{k}:{"有" if v else "无"}' for k,v in [('解释',a['explanation']),('例题',a['other_examples']),('无关',a['unrelated']),('复制输入',r['copies']['detected'])])


def table(data):
    headers = ['记录编号','目标词','模型／格式','提示改动','示例数量及保留示例','首行原文','译义初评（Agent非独立）','额外内容','循环证据摘要','生成词元数','停止原因','与基线是否可比']
    result = ['|'+'|'.join(headers)+'|','|'+'|'.join(['---']*len(headers))+'|']
    for r in data:
        a = r['annotation']
        verdict = a['meaning'] + ('（后段辅助；首行不符）' if a.get('first_meaning') else '')
        values = [r['id'],r['term'],LABELS[r['variant']],r['edit'],f"{r['shots']}组："+('、'.join(r['examples']) or '无示例'),
                  r['first_line'],verdict,extra_summary(r),loop_summary(r),r['token_count'],stop_summary(r),r['comparability']]
        values[0] = f'[{r["id"]}](records/{r["id"]}/完整证据.md)'
        result.append('|'+ '|'.join(cell(v) for v in values)+'|')
    return '\n'.join(result)+'\n'


def complete_io(r):
    title = f"#### {r['id']} · {LABELS[r['variant']]} · {r['term']} · {r['shots']}组"
    parts = [title, f"原记录 `{r['raw']['record_id']}`；历史8组锚点 {r['baseline_original']}，本批8组锚点 {r['baseline_current']}。",
             '任务正文（'+r['task_origin']+'；全文）：',fenced(r['task'])]
    if r['style']=='chat':
        messages = [{'role':'system','content':SYSTEM},{'role':'user','content':r['task']}]
        parts += ['消息内容（从已保存的模板字符串重建，非当时单独保存的 messages 数组；system来自默认模板；助手仅开启回答边界）：',
                  fenced(json.dumps(messages,ensure_ascii=False,indent=2),'json'),
                  '模板展开后的实际完整输入（当时保存；末尾为助手回答起始位置，含末尾换行）：',fenced(r['prompt'])]
    else:
        parts += ['普通文本实际完整输入与上面的任务正文逐字节一致；机器可读的 prompt.actual.txt 仍单独保留一份。']
    parts += ['当时保存的完整可见输出 `gen`（已经跳过特殊词元；未经本次清洗、截断、去重或纠错）：',fenced(r['text']),
              f"词元数 **{r['token_count']}**（包含结束词元时已计入；排除输入、无填充）；除末尾结束词元后 **{r['content_token_count']}**。停止：`{stop_summary(r)}`。",
              f"实际输出文本末尾是否换行：{'是' if r['text'].endswith(chr(10)) else '否'}。代码框结束前用于排版的换行不计为生成内容；逐字节文本见 records/{r['id']}/output.saved.txt。",
              '不跳过特殊词元的完整文本可由已保存 token IDs 离线重建，见同目录 output.reconstructed_with_specials.txt；这是重建文本，不是当时额外保存的原始字符串。']
    return '\n\n'.join(parts)+'\n'


def record_detail(r):
    a = r['annotation']
    chunks = [f"# {r['id']} 完整证据", f"批次 `{r['batch']}`；编号是本次整理分配，不修改源记录。",
              '## 核查与事后描述性标注',
              f"提示改动：{r['edit']}。\n\n可比性：{r['comparability']}。",
              f"第一非空行：L{r['first_line_number']}，下框保持原文：",fenced(r['first_line']),
              '目标译词原文：'+(json.dumps(a['target_text'],ensure_ascii=False) if a['target_text'] is not None else '未给出可识别译词')+'。',
              f"译义初评：**{a['meaning']}**；{a['reason']} 本项为Agent非独立、非盲初评。",
              f"额外内容：{extra_summary(r)}。{a['extra_reason']}",
              f"首行后有非空内容：{'是' if r['extra_lines'] else '否'}；这不等同于循环。",
              '严格循环：'+loop_summary(r)+'。']
    if r['loop']['detected']:
        chunks += ['循环单元文本（从上述token区间解码重建；允许起止跨文本行，精确位置以零基token区间为准）：',fenced(r['loop']['longest']['unit_text_reconstructed'])]
    for f in r['fragments']:
        chunks += [f"事后短片段复现证据：每段{f['lines_per_copy']}行；起始行号（从1开始，空行也计数）{f['start_lines_1based']}；{f['copies']}处。可能不相邻，不能直接称为循环。",fenced(f['text'])]
    if r['copies']['detected']:
        chunks += [f"输入复制证据：完整任务正文子串出现{r['copies']['full_task_substring_copies']}次；完整源行的对应位置见metadata.json。模型自己生成的复制文本已全部保留。"]
        for x in r['copies']['matched_source_lines'][:3]:
            chunks += [f"输出L{x['output_lines_1based']}含输入原句：",fenced(x['source_text'])]
    chunks += ['## 运行配置',fenced(json.dumps(r['config'],ensure_ascii=False,indent=2),'json'),
               '## 完整输入与输出',complete_io(r),'## 原始定位',fenced(json.dumps(r['source'],ensure_ascii=False,indent=2),'json')]
    return '\n\n'.join(chunks)+'\n'


def write_records(data):
    all_records = []
    for r in data:
        root = 'records/'+r['id']+'/'
        metadata = {k:v for k,v in r.items() if k not in ['raw','text','raw_reconstructed','task','prompt']}
        metadata['output_state'] = '有输出' if r['text'] else '空输出'
        metadata['raw_record_id'] = r['raw']['record_id']
        metadata['text_evidence_status'] = 'gen为当时保存的skip_special_tokens文本；生成token IDs是保存原始序列；含特殊词元文本仅为本次离线重建'
        metadata['messages_status'] = '重建；运行传入的是prompt字符串，未另存messages数组' if r['style']=='chat' else '不适用'
        for name,text in [('prompt.actual.txt',r['prompt']),('task.txt',r['task']),('output.saved.txt',r['text']),('output.reconstructed_with_specials.txt',r['raw_reconstructed'])]:
            write(root+name,text)
        save(root+'token_ids.json',dict(prompt_token_ids=r['raw']['prompt_token_ids'],generated_token_ids=r['raw']['generated_token_ids']))
        save(root+'metadata.json',metadata)
        if r['style']=='chat':
            save(root+'messages.reconstructed.json',dict(status=metadata['messages_status'],
                 messages=[{'role':'system','content':SYSTEM},{'role':'user','content':r['task']}],
                 assistant_answer_prefix='<|im_start|>assistant\n'))
        detail = record_detail(r)
        write(root+'完整证据.md',detail)
        all_records.append(detail)
    write('全部记录_完整输入输出.md','# 全部52次生成的完整行为证据\n\nA为主补测24条，B为历史长基线8条，C为历史短窗20条；这些不是52个独立样本。\n\n'+'\n\n'.join(all_records))
    write('全量对照总表.md','# 全量对照总表\n\n所有译义与内容标注均为事后Agent非独立初评；严格循环沿用已存规则。\n\n'+table(data))


def main():
    source_index = read('source_index.json')
    for s in source_index:
        assert sha((ROOT/s['package_path']).read_bytes()) == s['package_sha256']
    plan = read('sources/ablation/plan.json')
    status = read('sources/ablation/status.json')
    assert status['status']=='complete' and status['completed']==24
    assert sha((ROOT/'sources/ablation/observations.jsonl').read_bytes()) == status['output_sha256']
    assert sha((ROOT/'sources/ablation/plan.json').read_bytes()) == status['plan_sha256']
    for n,h in plan['code_sha256'].items():
        assert sha((ROOT/'sources/ablation'/n).read_bytes()) == h
    for n,h in plan['frozen_sha256'].items():
        assert sha((ROOT/'sources/ablation/frozen'/n).read_bytes()) == h
    longplan = read('sources/longgen/plan.json')
    assert sha((ROOT/'sources/decoder/replication/run.py').read_bytes())==longplan['decoder_source_sha256']
    for n,h in longplan['helpers_sha256'].items():
        assert sha((ROOT/'sources/decoder/helpers'/n).read_bytes())==h
    assert read('sources/longgen/status.json')['status']=='complete'
    assert read('sources/factorial/status.json')['status']=='complete'
    for batch_path in ['sources/pilot','sources/repeated_baselines']+[f'sources/replication/{v}' for v in ['qwen7b_base_plain','qwen7b_instruct_plain','qwen7b_instruct_chat']]:
        assert read(batch_path+'/observations.status.json')['status']=='complete'
    tok = Tokenizer.from_file(str(ROOT/'sources/tokenizer/tokenizer.json'))
    data = enrich(collect_records(), tok, plan)
    lookup = {r['id']:r for r in data}
    mainrows = [r for r in data if r['group']=='A']
    assert len({r['raw']['record_id'] for r in mainrows})==24
    for r in mainrows:
        b = lookup[r['baseline_current']]
        task_lines = b['task'].split('\n')
        examples = task_lines[1:-3] if r['shots']==8 else task_lines[-6:-3] if r['shots']==1 else []
        assert r['task']=='\n'.join([task_lines[0]]+examples+task_lines[-3:])
        assert r['config']==b['config']
    # Frozen historical long_examples is an export, not another eight calls.
    frozen_old = {(r['variant'],r['term']):r for r in rows('sources/ablation/frozen/original_8shot.jsonl')}
    for r in data:
        if r['group']=='B':
            old = frozen_old[(r['variant'],r['term'])]
            assert old['generated_token_ids']==r['raw']['generated_token_ids']
            assert old['prompt']==r['prompt']
            assert not any(i in [151643,151645] for i in r['raw']['generated_token_ids'][:-1])
    view_map = []
    for v in rows('sources/factorial/selected_32token_views.jsonl'):
        match = next(r for r in data if r['variant']==v['variant'] and r['raw']['record_id']==v['record_id'] and
                     ((r['group']=='B' if v['variant']=='qwen7b_base_chat' and v['source_max_new_tokens']==1024 else r['group']=='C') and
                      r['batch'] in ['replication','factorial']))
        assert match['raw']['generated_token_ids'][:32]==v['generated_token_ids']
        assert tok.decode(v['generated_token_ids'],skip_special_tokens=True)==v['gen']
        view_map.append(dict(variant=v['variant'], source_record_id=v['record_id'], actual_generation_id=match['id'],
                             view_limit=32, source_limit=v['source_max_new_tokens'], independent_generation=False,
                             note='32词元导出视图，不追加计数'))
    save('derived/32词元视图溯源.json',view_map)
    write_records(data)
    maincounts = []
    for shot in [8,1,0]:
        subset = [r for r in mainrows if r['shots']==shot]
        maincounts.append(dict(shots=shot, records=len(subset), eos=sum(r['terminal'] is not None for r in subset),
                               capped=sum(r['terminal'] is None for r in subset), extra_lines=sum(r['extra_lines'] for r in subset),
                               strict_loop=sum(r['loop']['detected'] for r in subset)))
    facts = dict(actual_generation_records=52, main_records=24, historical_long_records=8, historical_short_records=20,
                 distinct_target_terms=2, view_records_not_additional_calls=len(view_map), main_counts=maincounts,
                 rule=plan['loop_rule'], empty_outputs=sum(not r['text'] for r in data),
                 missing_outputs=sum('gen' not in r['raw'] for r in data),
                 scope='Selected two exact sentences, specified four model/format cells and saved prompt variants; not a census of unrelated project tasks.')
    save('derived/统计汇总.json',facts)
    comparisons = []
    for r in mainrows:
        if r['shots']==8:continue
        b=lookup[r['baseline_current']]
        comparisons.append(dict(before=b['id'],after=r['id'],original_8shot=b['baseline_original'],term=r['term'],variant=r['variant'],
                                edit=r['edit'],only_prompt_changed=True,model_changed=False,template_changed=False,
                                decoding_changed=False,max_new_tokens_changed=False,comparable=True,
                                unverified='Instruct提交号、权重完整字节哈希、独立人工译义复核未记录；不影响本批已冻结配置下的描述性对照。',
                                generated_tokens_before=b['token_count'],generated_tokens_after=r['token_count'],
                                eos_before=b['terminal'] is not None,eos_after=r['terminal'] is not None,
                                strict_loop_before=b['loop']['detected'],strict_loop_after=r['loop']['detected'],
                                extra_before=b['extra_lines'],extra_after=r['extra_lines'],
                                meaning_before=b['annotation']['meaning'],meaning_after=r['annotation']['meaning']))
    save('derived/逐组前后对照.json',comparisons)
    # Store behavior-only derived registry. Full text and token IDs remain in records/.
    write('derived/全量记录索引.jsonl',''.join(json.dumps(read('records/'+r['id']+'/metadata.json'),ensure_ascii=False)+'\n' for r in data))
    build_report(data, facts, comparisons)
    save('核查结果.json',dict(status='PASS',checked_utc=datetime.now(timezone.utc).isoformat(),
         source_package_hashes_checked=len(source_index),records_checked=len(data),prompt_token_matches=52,
         saved_gen_decode_matches=52,trace_token_sequence_matches=52,stop_rule_matches=52,
         original_8shot_full_sequence_matches=8,only_demonstrations_deleted_in_main_comparisons=16,
         main_loop_rule_matches_existing_metrics=24,views_linked_without_extra_calls=16,
         model_inference_calls_this_task=0,tokenizer_only=True,notes=['软件版本缺失不补默认值','所有语义与内容标签非独立初评','源记录未改写']))
    print(json.dumps(facts,ensure_ascii=False,indent=2))


def build_report(data, facts, comparisons):
    lookup={(r['variant'],r['term'],r['shots']):r for r in data if r['group']=='A'}
    mainrows=[r for r in data if r['group']=='A']
    historical=[r for r in data if r['group']=='B']
    short=[r for r in data if r['group']=='C']
    coverage=['|模型／格式|craft：8／1／0组|support：8／1／0组|完成情况|','|---|---|---|---|']
    for v in VARIANTS:
        coverage.append('|'+LABELS[v]+'|'+'／'.join(lookup[(v,'craft',s)]['id'] for s in [8,1,0])+'|'+'／'.join(lookup[(v,'support',s)]['id'] for s in [8,1,0])+'|6/6已完成|')
    count_table=['|示例组数|记录数|EOS停止|触及1024上限|首行后有非空内容|严格循环检出|','|---|---:|---:|---:|---:|---:|']
    for g in facts['main_counts']:
        count_table.append('|'+ '|'.join(str(g[k]) for k in ['shots','records','eos','capped','extra_lines','strict_loop'])+'|')
    comp_table=['|模型／格式|词|8组→1组→0组：词元数|停止|严格循环|解读边界|','|---|---|---|---|---|---|']
    boundary={('qwen7b_base_plain','craft'):'0组较短且EOS，但仍重复；1组未缩短。',
              ('qwen7b_base_plain','support'):'1组较短但仍有两次片段重复、译义未改善；0组更长。',
              ('qwen7b_base_chat','craft'):'均达上限；1组含合理译词，复制输入与循环仍在。',
              ('qwen7b_base_chat','support'):'0组较短且EOS，但无可识别目标译词；不能称翻译改善。',
              ('qwen7b_instruct_plain','craft'):'三种均有循环并达上限，续写内容改变。',
              ('qwen7b_instruct_plain','support'):'三种均有循环并达上限；0组首行支持、后段改辅助。',
              ('qwen7b_instruct_chat','craft'):'全为制作并EOS，长度与可见文本未变。',
              ('qwen7b_instruct_chat','support'):'支持→辅助→支持；停止均不变，单例译义改变。'}
    for v in VARIANTS:
        for t in TERMS:
            rr=[lookup[(v,t,s)] for s in [8,1,0]]
            comp_table.append('|'+ '|'.join([LABELS[v],t,'→'.join(str(r['token_count']) for r in rr),'→'.join('EOS' if r['terminal'] else '上限' for r in rr),
                                           '→'.join('检出' if r['loop']['detected'] else '未检出' for r in rr),boundary[(v,t)]])+'|')
    cases=[
      ('案例一：Base的craft变短，但仍没有只交付译词','qwen7b_base_plain','craft',[8,0],
       '选择理由：展示长度缩短和自然停止这一有限变化，同时完整保留仍存在的循环；与案例三可比较两种模型在同一删除操作下的行为。',
       ['把Base＋普通文本的8个完整示例全部删去，任务要求、craft语境、回答前缀和解码设置保持不变。',
        '生成从1024词元上限变为96词元并以<|endoftext|>结束；首行仍表达制作，但模型又复制待译任务，并把自行写出的friend译例重复四遍。',
        '在这个固定案例中，删示例缩短了输出并使它在观察窗口内结束，也说明输入没有已完成示例时仍可能重复。',
        '仍不能把变短等同于按要求交付，也没有排除示例内容、输入长度和位置同时改变的作用，更没有定位复读原因。']),
      ('案例二：同一个support，少一组和零组方向不同','qwen7b_base_plain','support',[8,1,0],
       '选择理由：同时保留较短、变长及严格阈值的漏检边界，防止只挑最短结果。',
       ['在Base＋普通文本下，分别将8组示例减为仅剩sunset，以及删去全部示例。',
        '8／1／0组分别生成146／112／828词元后EOS；首行都是支持这一译法，1组的love与do译例各重复两次，0组则重复艺术家长段落。',
        '这两次修改在同一目标词上给出不同长度变化；1组未达三次连续重复的阈值，却不能因此写成没有重复或翻译成功。',
        '未检验其他单示例、更多语境或采样重复，且内容与长度随删减一起变化，不能归纳成示例越少越好。']),
      ('案例三：Instruct普通文本删示例后仍达到上限','qwen7b_instruct_plain','craft',[8,1,0],
       '选择理由：展示未消除问题的完整对照，并让读者看到例题续写转为解释与答案重复；和案例一构成不同模型反应的比较。',
       ['在Instruct＋普通文本下，将原8组示例分别减为sunset一组和零组，其余设置不变。',
        '三条生成都先出现制作，随后出现额外内容、满足严格循环规则并达到1024词元上限；0组的后段改成反复宣布最终答案。',
        '在该输入与贪心解码条件下，8组示例并不是产生这种长篇重复的必要条件，删除示例没有解决只输出译文的交付问题。',
        '达到上限不证明会无限重复，输出中关于重复原因的自述也不是实验解释；本对照没有研究内部机制。']),
      ('案例四：聊天格式的support长度没变，译词变了','qwen7b_instruct_chat','support',[8,1,0],
       '选择理由：展示译义与停止行为是两个评价维度；这里有单例选词变化，没有可宣称的减少复读效果。',
       ['在Instruct＋聊天格式下，分别保留原8组、仅保留sunset、删除全部示例，完整系统消息及角色边界不变。',
        '8／1／0组分别只生成支持／辅助／支持，均为一个内容词元加<|im_end|>，没有额外文字或观察到的重复。',
        '按本次Agent非独立初评，单示例的辅助更贴合角色语境，但三条的停止行为没有变化。',
        '这不证明sunset或一组示例能普遍改善术语翻译，也没有独立人工审核或更多目标词来估计稳定性。'])]
    sections=[]
    for title,v,t,shots,why,summary in cases:
        sections += ['### '+title,why,'四句话归纳：\n\n'+'\n'.join(f'{i+1}. {s}' for i,s in enumerate(summary))]
        for shot in shots:
            sections.append(complete_io(lookup[(v,t,shot)]))
    source_lines=['|包内位置|原始位置|保存方式|','|---|---|---|']
    for s in read('source_index.json'):
        source_lines.append('|'+ '|'.join(cell(s[k]) for k in ['package_path','source_path','kind'])+'|')
    replacements={
        '{{COVERAGE}}':'\n'.join(coverage), '{{COUNTS}}':'\n'.join(count_table),
        '{{COMPARISONS}}':'\n'.join(comp_table), '{{MAIN_TABLE}}':table(mainrows),
        '{{HISTORICAL_TABLE}}':table(historical), '{{SHORT_TABLE}}':table(short),
        '{{CASES}}':'\n\n'.join(sections), '{{SOURCES}}':'\n'.join(source_lines),
    }
    template=(ROOT/'scripts/report.template.md').read_text()
    for k,v in replacements.items(): template=template.replace(k,v)
    assert not re.search(r'\{\{[A-Z_]+\}\}',template)
    write('提示词调整与重复生成_补测材料.md',template)


if __name__ == '__main__':
    main()
