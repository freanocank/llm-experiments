"""Save at most two article candidate sets with exact source offsets; no article edits."""
from common import ROOT, read_rows, save


def main():
    rows = {r['record_id']: r for r in read_rows(ROOT / 'main_results.jsonl')}
    specs = [
        ('craft', '正文 S 是否是单译词并结束的必要条件',
         '在这个固定 craft 案例中，Instruct 的两种普通文本输入都续写到上限；保留空 system 的完整消息结构与含 S 的结构，都只生成“制作”并发出结束标记。',
         '仅说明这段具体 S 对本例观察到的输出不是必要条件。空 system 角色仍存在；没有隔离单个标记，也不能推广到所有任务或证明内部机制。'),
        ('support', '结束得干净与目标语义可以分离',
         '在这个固定 support 案例中，Instruct 的 A 首先答“辅助位”但继续例题；两种 B 都只答“支持”并结束。',
         '“支持”未表达句内辅助角色是 Agent 非独立初评；A_plus_S 的“支持位”保留不确定。不能用更短或生成 EOS 直接证明翻译质量提高，也不能把 A 的合适首译描述成整条输出符合要求。'),
    ]
    candidates = []
    doc = ['# 正文候选案例（仅两组）', '', '供后续文章选择；本批次没有修改文章。所有摘录来自新生成文本，未把输入回答前缀算进去。完整输入、完整输出和未选中的结果仍在主报告与 records/。语义判断是 Agent 非独立初评。', '']
    for term, title, wording, boundary in specs:
        case = {'term': term, 'family': 'instruct', 'proposed_wording': wording, 'boundary': boundary, 'records': []}
        doc += [f'## {term}：{title}', '', '可采用的表述：' + wording, '', '结论边界：' + boundary, '']
        for condition in ['A', 'A_plus_S', 'B_empty_system', 'B']:
            key = f'instruct__{term}__{condition}'
            r = rows[key]
            full = r['output_with_special_tokens']
            if condition in ['B', 'B_empty_system']:
                quote, kind = full, '完整新生成文本（含结束标记）'
            else:
                quote, kind = '\n'.join(full.split('\n')[:4]), '开头连续摘录；后文完整保留在原记录'
            start = full.index(quote)
            case['records'].append({'record_id': key, 'generated_token_count': r['generated_token_count'],
                'stop_reason': r['stop_reason'], 'source_field': 'output_with_special_tokens',
                'quote_kind': kind, 'quote': quote, 'start_character_zero_based': start,
                'end_character_exclusive': start + len(quote), 'source': f'records/{key}/metadata.json'})
            doc += [f'### {condition}', '', f"新增 {r['generated_token_count']} token；`{r['stop_reason']}`。{kind}：", '',
                    '```text\n' + quote + '\n```', '', f'[完整记录](records/{key}/metadata.json)', '']
        candidates.append(case)
    assert len(candidates) == 2
    save(ROOT / 'analysis/article_candidates.json', candidates)
    (ROOT / '正文候选案例.md').write_text('\n'.join(doc), encoding='utf-8')


if __name__ == '__main__':
    main()
